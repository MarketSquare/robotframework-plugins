// _hook_output.mjs — write model-facing hook text in the shape the calling agent reads.
//
// Each agent reads a different JSON shape from a hook's stdout (live checks,
// 2026-11-24), and one combined object fails: Antigravity and Codex drop an
// object with fields they don't expect.
//
//   Claude Code, Codex, OpenCode*  {"hookSpecificOutput": {"hookEventName", "additionalContext"}}
//   Antigravity CLI                {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
//   Cursor                         {"additional_context": text}
//   Copilot CLI                    hookSpecificOutput, but it passes no SessionStart text
//                                  to the model; only PostToolUse `decision`/`reason` reach it.
//   * OpenCode runs the scripts through the generated hook plugin, which reads hookSpecificOutput.
//
// stderr never reaches the model on exit 0; keep it for text meant for the person.

/**
 * Which agent runs this hook.
 * Order: explicit RF_HOOK_AGENT (set by generated wrappers), input shape, environment.
 * Copilot CLI is checked before Claude Code because it also sets CLAUDE_PLUGIN_ROOT.
 * @returns {"claude"|"codex"|"copilot"|"cursor"|"antigravity"|"opencode"} ("codex" only when named)
 */
export function detectAgent(event, env = process.env) {
  const named = String(env.RF_HOOK_AGENT ?? "").trim().toLowerCase();
  if (["claude", "codex", "copilot", "cursor", "antigravity", "opencode"].includes(named)) return named;
  const ev = event && typeof event === "object" ? event : {};
  if ("cursor_version" in ev) return "cursor";
  if ("conversationId" in ev && "hookEventName" in ev && !("hook_event_name" in ev)) return "antigravity";
  if (env.COPILOT_CLI || env.COPILOT_PLUGIN_ROOT) return "copilot";
  if (env.PLUGIN_ROOT && !env.CLAUDE_PLUGIN_ROOT) return "antigravity";
  // Codex reads the same shape as Claude Code, so it needs no detection of its own.
  return "claude";
}

/** Whether the agent passes this event's context text to the model at all. */
export function hasContextChannel(agent, hookEventName) {
  return !(agent === "copilot" && hookEventName !== "PostToolUse");
}

/** The JSON object that carries `text` to the model for this agent and event. */
export function contextPayload(agent, hookEventName, text) {
  switch (agent) {
    case "antigravity":
      return { injectSteps: [{ systemMessage: { systemMessage: text } }] };
    case "cursor":
      return { additional_context: text };
    default:
      return { hookSpecificOutput: { hookEventName, additionalContext: text } };
  }
}

/** Write `text` as model-facing context for the calling agent; nothing when empty. */
export function emitContext(event, hookEventName, text, env = process.env) {
  if (!text) return;
  const agent = detectAgent(event, env);
  process.stdout.write(JSON.stringify(contextPayload(agent, hookEventName, text)) + "\n");
}
