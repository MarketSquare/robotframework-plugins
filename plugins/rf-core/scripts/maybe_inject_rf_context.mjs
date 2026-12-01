#!/usr/bin/env node
// maybe_inject_rf_context.mjs — Conditional UserPromptSubmit hook.
//
// Reads the Claude Code UserPromptSubmit event JSON on stdin, inspects
// the user's prompt for Robot Framework signals, and only emits an
// additionalContext injection when at least one signal is present.
// The injection is a short routing text (<= 450 characters): which skill
// to load for which kind of work, keyword lookup via `robotcode doc keyword`,
// results via `robotcode results`, and a one-line RF 7 syntax reminder.
//
// Schema:
//   stdin  — UserPromptSubmit event JSON (Antigravity: PreInvocation, prompt in `lastUserInput`).
//   stdout — Either empty (no injection) or one JSON object in the calling agent's
//            shape (_hook_output.mjs; Claude Code: hookSpecificOutput.additionalContext).
//   exit   — Always 0. The hook is non-blocking by design.
import { createHash } from "node:crypto";
import { existsSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { detectAgent, emitContext } from "./_hook_output.mjs";

let raw = "";
try { raw = readFileSync(0, "utf-8"); } catch { process.exit(0); }
if (!raw) process.exit(0);

let event;
try { event = JSON.parse(raw); } catch { process.exit(0); }
// Antigravity's PreInvocation event carries the prompt as `lastUserInput`.
const prompt = (event?.prompt ?? event?.lastUserInput ?? "").toString();
if (!prompt) process.exit(0);

// Robot Framework signal regex (case-insensitive). Conservative on
// purpose — better to under-inject than over-inject. Categories covered:
//   - Direct RF mentions: "robot framework", "robot-framework"
//   - File extensions: .robot, .resource
//   - Library names: SeleniumLibrary, Browser Library, AppiumLibrary,
//     RequestsLibrary, RESTinstance, PlatynUI
//   - skill ids: rf-setup, rf-language, rf-bdd, rf-python-library (rf-core);
//     rf-browser, rf-selenium (rf-web); rf-requests, rf-restinstance (rf-api);
//     rf-appium (rf-mobile); rf-platynui (rf-desktop)
//   - rf-core subagent ids: rf-test-architect, rf-debug-expert,
//     rf-migration-guide
//   - Tooling: libdoc, robotidy, robocop, rfbrowser, robotcode,
//     robot-debug, robot.toml
//   - Python library API: @keyword, robot.api.deco, ROBOT_LIBRARY_SCOPE (and
//     other ROBOT_LIBRARY_* / ROBOT_LISTENER_* settings), "contains no keywords",
//     "robot listener" / "listener API" (bare "listener" is too generic)
//   - RF section headers pasted into the prompt: *** Settings ***, *** Variables ***,
//     *** Test Cases ***, *** Tasks ***, *** Keywords ***, *** Comments ***
//     (singular legacy spellings included)
// Things NOT matched: bare "test" (too noisy), bare "RF" (ambiguous), and
// Gherkin words on their own ("Given", "Scenario", "Cucumber").
const RF_REGEX = /robot[ -]?framework|\.robot\b|\.resource\b|\b(selenium|browser|appium|requests)library\b|\brestinstance\b|\b(selenium|browser|appium|requests) library\b|\bplatynui\b|\blibdoc\b|\b(robotidy|robocop|rfbrowser|robotcode)\b|\brobot-debug\b|\brobot\.toml\b|@keyword\b|\brobot\.api\.deco\b|\bROBOT_(LIBRARY|LISTENER)_[A-Z_]+|contains no keywords|\brobot( framework)? listeners?\b|\blistener api\b|\brf-(setup|language|bdd|python-library|browser|selenium|appium|requests|restinstance|platynui)\b|\brf-(test-architect|debug-expert|migration-guide)\b|\*\*\*\s*(settings?|variables?|test cases?|tasks?|keywords?|comments?)\s*\*\*\*/i;

if (!RF_REGEX.test(prompt)) process.exit(0);

// Routing text (<= 450 characters, ~80 tokens). Skill descriptions are already in
// the agent's context and subagents are listed by the Task tool; what the model
// lacks is which skill to load when. Names only rf-core skills and the
// technology plugins (tests check it): a library skill may not be installed,
// so library work routes generically and to installing its plugin.
const CONTEXT = [
  "RF context. Load the skill first: ",
  "tests, suites, keywords, resources, variables -> rf-language; ",
  "Given/When/Then specs, Gherkin -> rf-bdd; ",
  "Python libraries/listeners -> rf-python-library; installs -> rf-setup; ",
  "a library -> its own skill; if missing, suggest its plugin (rf-web, rf-api, rf-mobile, rf-desktop). ",
  "Keywords: `robotcode doc keyword`, not memory; results: `robotcode results`, not output.xml. ",
  "Write RF 7 syntax: RETURN, VAR, IF, Test Tags.",
].join("");

// Antigravity runs this on PreInvocation, before every model call of a turn, and keeps
// injected steps in the conversation: inject once per prompt there.
if (detectAgent(event) === "antigravity") {
  const conv = String(event.conversationId ?? "").replace(/[^A-Za-z0-9._-]/g, "_");
  const digest = createHash("sha256").update(prompt).digest("hex").slice(0, 16);
  const marker = conv ? join(tmpdir(), `rf-agentskills-prompt-${conv}-${digest}`) : "";
  if (marker && existsSync(marker)) process.exit(0);
  if (marker) {
    try { writeFileSync(marker, "1"); } catch { /* inject again next time */ }
  }
}
emitContext(event, "UserPromptSubmit", CONTEXT);
process.exit(0);
