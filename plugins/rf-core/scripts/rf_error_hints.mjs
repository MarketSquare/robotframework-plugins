#!/usr/bin/env node
// rf_error_hints.mjs — PostToolUse hook (matcher: Bash).
//
// Scans a Bash command's output for Robot Framework error messages and, the
// first time each kind of error appears in a session, injects one short hint:
// which rf-agentskills skill to load and the concrete fix. Agents reliably read
// the error they just caused; that is where the pointer to the skill helps.
//
// Schema:
//   stdin  — PostToolUse event JSON for a shell tool, in any agent's shape
//            (see _hook_input.mjs): Claude Code / Codex `Bash`, Cursor `Shell`,
//            VS Code `run_in_terminal`. Output comes from `tool_response`
//            (Copilot CLI: `tool_result`): .stdout / .stderr, or a plain string.
//            Other tools exit silently (VS Code runs every hook for every tool).
//   stdout — Either empty or one JSON object in the calling agent's shape
//            (_hook_output.mjs; Claude Code: hookSpecificOutput.additionalContext).
//   exit   — Always 0. The hook never blocks.
import { readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { normalizeHookInput } from "./_hook_input.mjs";
import { emitContext } from "./_hook_output.mjs";
import { installAdviceText } from "./_install_advice.mjs";

const MAX_SCAN = 20000; // characters of output scanned
const MAX_HINT = 400; // characters per hint
const MAX_NAME = 80; // characters of an offending name quoted in a hint

// kind, pattern (first group = offending name, if any), hint builder (name, project dir)
const SIGNATURES = [
  {
    kind: "no-keyword",
    re: /No keyword with name '([^']*)' found/,
    hint: (name) =>
      `Robot Framework found no keyword '${name}'. If the call carries values inside the name ` +
      "(e.g. 'Select team Los Angeles Lakers'), define an embedded-argument keyword such as " +
      "`Select team ${city} ${team:\\S+}`; the text between arguments is literal, not a regex. " +
      "Load rf-language. Library keyword names: `robotcode doc keywords <Library> <pattern>`.",
  },
  {
    kind: "multiple-keywords",
    re: /Multiple keywords with name '([^']*)' found/,
    hint: (name) =>
      `Keyword '${name}' is defined more than once. Call it qualified (resource.Keyword) or set ` +
      "`Set Library Search Order`, or rename one. See the rf-language skill.",
  },
  {
    kind: "argument-syntax",
    re: /Invalid argument syntax '([^']*)'/,
    hint: (name) =>
      `Invalid argument syntax '${name}'. Typed user-keyword arguments are written \`\${count: int}\` ` +
      "and need RF 7.3+; `${count}: int` is invalid. See the rf-language skill.",
  },
  {
    kind: "variable",
    re: /Resolving variable '([^']*)' failed/,
    hint: (name) =>
      `Variable '${name}' could not be resolved. Check its scope (VAR scope=TEST|SUITE|GLOBAL), ` +
      "the import order of resource/variable files, and `$var` vs `${var}` in expressions. " +
      "See the rf-language skill.",
  },
  {
    kind: "library-import",
    re: /Importing library '([^']*)' failed/,
    hint: (name) =>
      `Library '${name}' could not be imported. Install it into the project environment ` +
      "(e.g. `uv add <package>`) and run robot from that environment. See the rf-setup skill.",
  },
  {
    kind: "robotcode-missing",
    re: /robotcode: (?:command )?not found|No module named '?robotcode|'robotcode' is not recognized/,
    hint: (_name, cwd) =>
      "robotcode is not installed in the project environment. Ask the user, then install " +
      `robotcode[all] into it: ${installAdviceText(cwd)}. Not uvx/pipx: an isolated robotcode ` +
      "can't see the project's libraries. See the rf-setup skill.",
  },
  {
    // robotcode 2.8 writes `Error: No such command 'x'.`, 2.9 and later `[ ERROR ] No such command 'x'.`
    // `session` comes with robotcode 2.9: missing on 2.8, or on 2.9 without the `repl` extra.
    kind: "robotcode-session",
    robotcodeOnly: true,
    re: /(?:Error:|\[ ERROR \]) No such command '(session)'/,
    hint: (_name, cwd) =>
      "`robotcode session` needs robotcode 2.9 or later with the `repl` extra: robotcode here is older, " +
      `or installed without its extras. Ask the user, then install it into the project environment: ${installAdviceText(cwd)}. ` +
      "Until then, pipe a fixed command sequence into `robotcode robot-debug` or `robotcode repl`.",
  },
  {
    kind: "robotcode-extra",
    robotcodeOnly: true,
    re: /(?:Error:|\[ ERROR \]) No such command '(analyze|doc|repl|robot|results|discover|robot-debug|libdoc|rebot|testdoc)'/,
    hint: (name, cwd) =>
      `robotcode has no '${name}' command because it is installed without its extras. ` +
      `Install robotcode[all] into the project environment (ask the user first): ${installAdviceText(cwd)}. ` +
      "Don't retry other spellings of the command.",
  },
];

function outputText(response) {
  if (response == null) return "";
  if (typeof response === "string") return response;
  const parts = [];
  for (const key of ["stdout", "stderr", "output", "content"]) {
    const v = response[key];
    if (typeof v === "string") parts.push(v);
  }
  // Unknown shapes (e.g. VS Code tool results): scan their JSON text.
  return parts.length ? parts.join("\n") : JSON.stringify(response);
}

function main() {
  let raw = "";
  try { raw = readFileSync(0, "utf-8"); } catch { return; }
  if (!raw) return;
  let event;
  try { event = JSON.parse(raw); } catch { return; }
  if (!event || typeof event !== "object") return;
  // Only shell output; a tool name of another kind (read_file, …) is skipped.
  const input = normalizeHookInput(event);
  if (input.tool && !input.isShell) return;

  const text = outputText(event.tool_response ?? event.tool_result).slice(0, MAX_SCAN);
  if (!text) return;

  const sessionId = (event.session_id ?? event.conversationId ?? "").toString(); // Antigravity: conversationId
  const marker = sessionId
    ? join(tmpdir(), `rf-agentskills-hints-${sessionId.replace(/[^A-Za-z0-9._-]/g, "_")}.json`)
    : "";
  let seen = new Set();
  if (marker) {
    try { seen = new Set(JSON.parse(readFileSync(marker, "utf-8")).map(String)); } catch { /* none yet */ }
  }

  // `No such command` comes from many Click-based tools: hint only for robotcode's.
  const fromRobotcode = /\brobotcode\b/.test(input.command) || /Usage: robotcode\b/.test(text);

  const hints = [];
  for (const sig of SIGNATURES) {
    if (seen.has(sig.kind)) continue;
    if (sig.robotcodeOnly && !fromRobotcode) continue;
    const m = sig.re.exec(text);
    if (!m) continue;
    const name = (m[1] ?? "").slice(0, MAX_NAME);
    hints.push(sig.hint(name, input.cwd).slice(0, MAX_HINT));
    seen.add(sig.kind);
  }
  if (!hints.length) return;

  if (marker) {
    try { writeFileSync(marker, JSON.stringify([...seen])); } catch { /* dedupe lost only */ }
  }
  emitContext(event, "PostToolUse", hints.join("\n\n"));
}

try { main(); } catch { /* never block */ }
process.exit(0);
