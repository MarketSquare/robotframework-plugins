// _install_advice.mjs — the robotcode install command for the project's package manager.
//
// One source for the session report, the error hints and the validation notice
// (robotcode-prerequisite, "Install advice follows the project's package manager").
// The installer's `doctor` has a Python port that shares the fixture table in
// plugins/rf-core/tests/fixtures/install_advice.json.
//
// Never recommends uvx, pipx or uv tool: an isolated robotcode can't see the
// project's libraries.
import { existsSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";

export const ROBOTCODE_REQ = "robotcode[all]>=2.9";

function readText(path) {
  try {
    return readFileSync(path, "utf-8");
  } catch {
    return "";
  }
}

// The nearest directory at or above `start` that looks like a Python project root.
function projectDir(start) {
  let dir = start;
  for (let i = 0; i < 20; i++) {
    for (const marker of ["pyproject.toml", "uv.lock", "poetry.lock", "pdm.lock", ".venv", "requirements.txt"]) {
      if (existsSync(join(dir, marker))) return dir;
    }
    const parent = dirname(dir);
    if (parent === dir) break;
    dir = parent;
  }
  return start;
}

/**
 * The package manager of the project at `cwd` and the command that installs robotcode[all] there.
 * @returns {{manager: "uv"|"poetry"|"pdm"|"hatch"|"pip"|"unknown", command: string, note: string}}
 *   `command` is one line to run (Hatch: an instruction); `note` adds what else to do.
 */
export function robotcodeInstallAdvice(cwd, env = process.env) {
  const root = projectDir(cwd || process.cwd());
  const pyproject = readText(join(root, "pyproject.toml"));
  const has = (name) => existsSync(join(root, name));
  const section = (name) => new RegExp(`^\\[tool\\.${name}(\\]|\\.)`, "m").test(pyproject);
  const req = `"${ROBOTCODE_REQ}"`;

  if (has("uv.lock") || section("uv")) {
    return { manager: "uv", command: `uv add --dev ${req}`, note: "" };
  }
  if (has("poetry.lock") || section("poetry")) {
    return { manager: "poetry", command: `poetry add --group dev ${req}`, note: "" };
  }
  if (has("pdm.lock") || section("pdm")) {
    return { manager: "pdm", command: `pdm add -dG dev ${req}`, note: "" };
  }
  if (section("hatch")) {
    return {
      manager: "hatch",
      command: `add ${req} to the dependencies of the Hatch environment that runs the tests`,
      note: "then recreate it (hatch env prune)",
    };
  }
  const venv = (env.VIRTUAL_ENV ?? "").trim() || (has(".venv") ? join(root, ".venv") : "");
  if (venv) {
    // The project's own .venv is named relative to the project root: shorter and stable.
    const shown = venv === join(root, ".venv") ? ".venv" : venv;
    const py = process.platform === "win32" ? join(shown, "Scripts", "python.exe") : join(shown, "bin", "python");
    const reqFile = ["requirements-dev.txt", "dev-requirements.txt", "requirements.txt"].find(has);
    // A venv made by `uv venv` has no pip: install with uv into it.
    const uvVenv = /^uv\s*=/m.test(readText(join(venv, "pyvenv.cfg")));
    return {
      manager: "pip",
      command: uvVenv ? `uv pip install --python ${shown} ${req}` : `${py} -m pip install ${req}`,
      note: reqFile ? `and add ${ROBOTCODE_REQ} to ${reqFile}` : "",
    };
  }
  return { manager: "unknown", command: `uv add --dev ${req}`, note: "or the project's own tool (rf-setup skill)" };
}

/** The advice as one sentence fragment: "<command> (<note>)". */
export function installAdviceText(cwd, env = process.env) {
  const a = robotcodeInstallAdvice(cwd, env);
  return a.note ? `${a.command} (${a.note})` : a.command;
}

const EXTRA_COMMANDS = {
  runner: "robot/discover/results",
  analyze: "analyze code",
  repl: "doc/repl/session/robot-debug",
};

/**
 * What is wrong with robotcode, as one sentence, for a readiness result from
 * robotcodeReadiness() (_python_env.mjs); "" when it is ready.
 */
export function robotcodeProblem(readiness) {
  const r = readiness ?? { state: "missing" };
  if (r.state === "missing") return "robotcode is not installed in the project environment";
  if (r.state === "old") return `robotcode ${r.version} is older than 2.9 (\`robotcode session\` needs 2.9)`;
  if (r.state === "partial") {
    const what = r.missingExtras.map((e) => `${e} (${EXTRA_COMMANDS[e] ?? e})`).join(", ");
    return `robotcode ${r.version ?? ""} is installed without the extras ${what}`.replace("  ", " ");
  }
  return "";
}

/**
 * The model-facing robotcode notice for `cwd`, or "" when robotcode is ready.
 * `lead` prefixes it (e.g. "The edit was applied. "); `companion` adds the plugin pointer.
 */
export function robotcodeNotice(readiness, cwd, { lead = "", companion = false, max = 600 } = {}) {
  const problem = robotcodeProblem(readiness);
  if (!problem) return "";
  const core = [
    lead,
    `Robot Framework project: ${problem}. `,
    "`robotcode doc`, `analyze code`, `results` and the error check on edit need `robotcode[all]`. ",
    `Ask the user first, then install into the project environment: ${installAdviceText(cwd)} `,
    "(not uvx/pipx; rf-setup has details).",
  ].join("");
  const extra = companion ? " Companion plugin: robotcode@robotframework-agent-plugins." : "";
  if (core.length + extra.length <= max) return core + extra;
  return core.length <= max ? core : core.slice(0, max - 1) + "…";
}
