// _python_env.mjs — shared Python interpreter resolution for the hook scripts.
//
// Not a hook itself (the leading underscore marks a helper). Imported by
// validate_robot.mjs, validate_robot_project.mjs and check_rf_environment.mjs.
// findRobotcode() resolves the `robotcode` executable the same way: robotcode has
// no `python -m robotcode` entry point, so the executable next to each
// interpreter (bin/robotcode, Scripts\robotcode.exe) is used.
//
// Resolution order (first interpreter that can import the needed module wins):
//   1. the active virtual environment ($VIRTUAL_ENV)
//   2. the project's .venv under the event's working directory
//      (POSIX: .venv/bin/python, Windows: .venv\Scripts\python.exe)
//   3. the installer-recorded interpreter (python_runtime.json next to this file,
//      plus its fallbacks)
//   4. python3 / python on PATH
//
// The project environment wins so that Robocop and `robot` see the project's
// Robot Framework version. A package manager (`uv run`, `poetry run`) is never
// started: it can create environments, sync dependencies or reach the network.
//
// Every probe has a timeout (5 s by default). RF_AGENTSKILLS_HOOK_TIMEOUT_MS is a
// test-only override that caps every hook timeout (probes, Robocop, dry run).
import { existsSync, readFileSync } from "node:fs";
import { spawnSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import { basename, dirname, join } from "node:path";

const HERE = dirname(fileURLToPath(import.meta.url));
const IS_WIN = process.platform === "win32";

export const PROBE_TIMEOUT_MS = 5000;

// Timeout for a spawned process: the given default, capped by the test-only
// override when it is a positive integer.
export function timeoutMs(defaultMs) {
  const raw = (process.env.RF_AGENTSKILLS_HOOK_TIMEOUT_MS ?? "").trim();
  const n = /^\d+$/.test(raw) ? Number(raw) : 0;
  return n > 0 ? Math.min(n, defaultMs) : defaultMs;
}

// Options shared by every spawnSync in the hooks: bounded time and output.
export function spawnOptions(defaultTimeoutMs, extra = {}) {
  return {
    timeout: timeoutMs(defaultTimeoutMs),
    killSignal: "SIGKILL",
    maxBuffer: 1024 * 1024,
    windowsHide: true,
    ...extra,
  };
}

function venvPython(root) {
  return IS_WIN
    ? join(root, "Scripts", "python.exe")
    : join(root, "bin", "python");
}

function installerInterpreters() {
  const out = [];
  try {
    const cfg = JSON.parse(readFileSync(join(HERE, "python_runtime.json"), "utf-8"));
    if (typeof cfg.interpreter === "string" && cfg.interpreter) out.push(cfg.interpreter);
    for (const fb of cfg.fallbacks ?? []) {
      if (typeof fb === "string" && fb) out.push(fb);
    }
  } catch {
    // Config missing or unreadable (plugin checkout) — PATH fallbacks only.
  }
  return out;
}

// Ordered, de-duplicated interpreter candidates for a project directory.
export function pythonCandidates(cwd) {
  const candidates = [];
  const add = (py) => {
    if (py && !candidates.includes(py)) candidates.push(py);
  };
  const venv = (process.env.VIRTUAL_ENV ?? "").trim();
  if (venv) {
    const py = venvPython(venv);
    if (existsSync(py)) add(py);
  }
  const root = cwd || process.cwd();
  const projectPy = venvPython(join(root, ".venv"));
  if (existsSync(projectPy)) add(projectPy);
  for (const py of installerInterpreters()) add(py);
  add("python3");
  add("python");
  return candidates;
}

function scriptsExe(binDir, name) {
  return join(binDir, IS_WIN ? `${name}.exe` : name);
}

// Ordered, de-duplicated `robotcode` executable candidates for a project
// directory, in the same order as pythonCandidates(): the active venv, the
// project's .venv, the installer interpreter's directory, then PATH.
export function robotcodeCandidates(cwd) {
  const out = [];
  const add = (exe) => {
    if (exe && !out.includes(exe)) out.push(exe);
  };
  const venv = (process.env.VIRTUAL_ENV ?? "").trim();
  if (venv) {
    const exe = scriptsExe(join(venv, IS_WIN ? "Scripts" : "bin"), "robotcode");
    if (existsSync(exe)) add(exe);
  }
  const root = cwd || process.cwd();
  const projectExe = scriptsExe(join(root, ".venv", IS_WIN ? "Scripts" : "bin"), "robotcode");
  if (existsSync(projectExe)) add(projectExe);
  for (const py of installerInterpreters()) {
    if (basename(py) === py) continue; // bare command name: covered by PATH below
    const exe = scriptsExe(dirname(py), "robotcode");
    if (existsSync(exe)) add(exe);
  }
  add("robotcode");
  return out;
}

// First robotcode candidate that answers `--version`, as {exe, version}
// ("2.8.0"), or null. Paths that exist are trusted without a probe unless the
// version is wanted; the bare PATH name is always probed.
export function findRobotcode(cwd, { withVersion = false } = {}) {
  for (const exe of robotcodeCandidates(cwd)) {
    if (!withVersion && exe !== "robotcode") return { exe, version: null };
    const r = spawnSync(exe, ["--version"], {
      ...spawnOptions(PROBE_TIMEOUT_MS),
      encoding: "utf-8",
      stdio: ["ignore", "pipe", "ignore"],
    });
    // Not found: try the next candidate. Found but too slow to answer (a cold start
    // under a short timeout): it is installed, version unknown, not missing.
    if (r.error?.code === "ENOENT" || r.error?.code === "EACCES") continue;
    if (r.error || r.signal) return { exe, version: null };
    // A venv's robotcode that fails `--version` is installed but broken (unknown version);
    // a failing bare `robotcode` on PATH counts as absent.
    if (r.status !== 0) {
      if (exe !== "robotcode") return { exe, version: null };
      continue;
    }
    const m = /(\d+\.\d+(?:\.\d+)?)/.exec(r.stdout ?? "");
    return { exe, version: m ? m[1] : null };
  }
  return null;
}

// The extras `robotcode[all]` brings, by the distribution that provides them,
// and the commands each one adds (robotcode 2.9.0).
export const ROBOTCODE_EXTRAS = [
  { extra: "runner", dist: "robotcode-runner", commands: ["robot", "discover", "results", "libdoc"] },
  { extra: "analyze", dist: "robotcode-analyze", commands: ["analyze"] },
  { extra: "repl", dist: "robotcode-repl", commands: ["doc", "repl", "session", "robot-debug"] },
];
// 2.9 is the first version with `robotcode session`, which the subagents and skills use.
export const ROBOTCODE_MIN = "2.9";

const DIST_PROBE = [
  "import json",
  "from importlib import metadata as m",
  "def v(n):",
  "    try: return m.version(n)",
  "    except Exception: return None",
  `print(json.dumps({n: v(n) for n in ${JSON.stringify(["robotcode", "robotframework-robocop", ...ROBOTCODE_EXTRAS.map((e) => e.dist)])}}))`,
].join("\n");

// Installed versions of robotcode, its extras and Robocop in `py` ({dist: version|null}),
// or null when the interpreter can't answer (missing, a stub, a timeout).
export function robotcodeDistributions(py) {
  if (!py) return null;
  const r = spawnSync(py, ["-c", DIST_PROBE], {
    ...spawnOptions(PROBE_TIMEOUT_MS),
    encoding: "utf-8",
    stdio: ["ignore", "pipe", "ignore"],
  });
  if (r.error || r.status !== 0) return null;
  try {
    const obj = JSON.parse((r.stdout ?? "").trim().split(/\r?\n/).pop() ?? "");
    return obj && typeof obj === "object" ? obj : null;
  } catch {
    return null;
  }
}

/**
 * Whether robotcode is ready in the project environment.
 * `py` is the project interpreter (the one with Robot Framework); the extras are read
 * from the interpreter next to the robotcode executable when it lives in a venv.
 * @returns {{state: "missing"|"old"|"partial"|"ready", exe: string|null, version: string|null,
 *            missingExtras: string[], robocop: boolean|null}}
 *   missingExtras/robocop are only known when the metadata probe answered
 *   (robocop: null = unknown).
 */
export function robotcodeReadiness(cwd, py) {
  const rc = findRobotcode(cwd, { withVersion: true });
  let probePy = py;
  if (rc && rc.exe !== "robotcode") {
    const sibling = join(dirname(rc.exe), IS_WIN ? "python.exe" : "python");
    if (existsSync(sibling)) probePy = sibling;
  }
  const dists = robotcodeDistributions(probePy);
  const version = rc?.version ?? dists?.robotcode ?? null;
  const installed = rc !== null || Boolean(dists?.robotcode);
  const missingExtras = dists?.robotcode ? ROBOTCODE_EXTRAS.filter((e) => !dists[e.dist]).map((e) => e.extra) : [];
  const robocop = dists ? Boolean(dists["robotframework-robocop"]) : null;
  let state = "ready";
  if (!installed) state = "missing";
  else if (version && !versionAtLeast(version, ROBOTCODE_MIN)) state = "old";
  else if (missingExtras.length) state = "partial";
  return { state, exe: rc?.exe ?? null, version, missingExtras, robocop };
}

// True when `version` is at least `min` ("2.9"). Only the release segments
// count, each read as its leading integer, so a dev build of 2.9.0 ("2.9.0.dev264"
// from Python packaging, "2.9.0-dev.264" from `robotcode --version`) meets 2.9:
// it already has the commands the floor stands for.
function releaseSegments(text) {
  const release = String(text ?? "").trim().match(/^\d+(?:\.\d+)*/);
  return release ? release[0].split(".").map(Number) : [];
}

export function versionAtLeast(version, min) {
  const a = releaseSegments(version);
  const b = releaseSegments(min);
  for (let i = 0; i < Math.max(a.length, b.length); i++) {
    const x = a[i] || 0;
    const y = b[i] || 0;
    if (x !== y) return x > y;
  }
  return true;
}

// The event's working directory (falls back to the process cwd).
export function projectRoot(event) {
  const cwd = event && typeof event.cwd === "string" ? event.cwd : "";
  if (cwd && existsSync(cwd)) return cwd;
  return process.cwd();
}

// First candidate for which `import <module>` succeeds, or null.
export function findInterpreterWith(moduleName, cwd) {
  for (const py of pythonCandidates(cwd)) {
    const probe = spawnSync(py, ["-c", `import ${moduleName}`], {
      ...spawnOptions(PROBE_TIMEOUT_MS),
      stdio: ["ignore", "ignore", "ignore"],
    });
    if (probe.error) continue; // missing interpreter, timeout, …
    if (probe.status === 0) return py;
  }
  return null;
}

// First candidate that exists at all (`--version` answers), or null.
export function firstPython(cwd) {
  for (const py of pythonCandidates(cwd)) {
    const r = spawnSync(py, ["--version"], {
      ...spawnOptions(PROBE_TIMEOUT_MS),
      stdio: "ignore",
    });
    if (!r.error) return py;
  }
  return null;
}
