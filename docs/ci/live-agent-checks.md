# Live agent checks: robotcode install guidance

What each agent showed in a live session, for the change `robotcode-install-guidance`. Re-run these before a release that touches the hooks or the installer, and update the README channel table from the results.

Every check ran in a scratch project whose `.venv` has Robot Framework 7.5 but no robotcode, unless the row says otherwise.

## Results

| Agent (version) | Date | Check | Result |
|---|---|---|---|
| Claude Code (2.1.331) | 2026-12-01 | `claude --plugin-dir plugins/rf-core -p "Quote any robotcode notice"` | Notice in context (`SessionStart hook additional context: Robot Framework project: robotcode is not installed …`), with the venv command `.venv/bin/python -m pip install "robotcode[all]>=2.8"`. |
| Claude Code (2.1.331) | 2026-12-01 | Task "look up the arguments of `Should Be Equal As Numbers` with robotcode, add a test, run the suite", without Bash | The agent stopped and asked for permission to install `robotcode[all]`. |
| Claude Code (2.1.331) | 2026-12-01 | Same session continued with "Yes, install it" (Bash allowed only for the venv's pip and robotcode) | Installed into the venv: `robotcode` 2.8.0 with `runner`, `analyze`, `repl` and Robocop 9.4.0. Then ran `robotcode analyze code`, `robotcode robot` and `robotcode results summary`. |
| Claude Code (2.1.331) | 2026-12-01 | `tests/live/claude_dependency.sh` | All five cases match: default install, upstream added late, allowlist, blocklist, same-named mirror. |
| Codex (0.162.1) | 2026-11-24 | Probe plugin after `/hooks` trust, `codex exec` | `hookSpecificOutput.additionalContext` reaches the model; a top-level `additionalContext` and a combined object don't. |
| Codex (0.162.1) | 2026-12-01 | rf-core from the working tree (`codex plugin marketplace add <checkout>`), hooks trusted with `/hooks`, then `codex exec` | The model quotes the robotcode notice with `.venv/bin/python -m pip install "robotcode[all]>=2.8"` and the companion plugin. Codex trusted the hooks of `hooks/hooks.json` only, so the Antigravity `hooks.json` at the plugin root doesn't affect it. |
| Antigravity CLI (1.5.0) | 2026-12-01 | `agy plugin import` of rf-core | Edit matcher `write_to_file\|write_file\|replace_file_content\|edit_file`, shell `run_command`. PostToolUse input: `toolCall`, `conversationId`, no tool output. PostToolUse `injectSteps` don't reach the model. |
| Antigravity CLI (1.5.20) | 2026-12-01 | `robotframework-plugins install --agent antigravity --plugins rf-core,rf-web`, then `agy -p` | `agy plugin validate --strict` passes (4 skills, 3 subagents, 1 hook). The session lists the three `rf-` subagents and the rf-core and rf-web skills, gets the prompt routing (`PreInvocation`) and the robotcode notice. `uninstall` removes the folder. |
| OpenCode (1.15.12) | 2026-11-24 | Probe through the generated hook plugin | `hookSpecificOutput.additionalContext` shows in the first tool output. |
| OpenCode (1.15.12) | 2026-12-01 | `uvx --from ./installer robotframework-plugins install --agent opencode --plugins rf-core --robotcode-source <clone>`, then `opencode run` (OpenRouter, Claude Haiku 4.5) | `install` reports robotcode missing with the venv's pip command. The robotcode notice is appended to the first tool output (`ls`). The robotcode skill copied from the clone is available, with its description. |
| Copilot CLI (1.0.91) | 2026-11-24 | Probe plugin, both hook formats, all output shapes | The hook runs, but no SessionStart output reaches the model. |
| Copilot CLI (1.0.91) | 2026-12-01 | `copilot --plugin-dir plugins/rf-core -p` writing two `.robot` files | The first edit returns `The edit was applied. a.robot was not checked for errors: … .venv/bin/python -m pip install "robotcode[all]>=2.8"`; the file stays, and the second edit gets no notice. |
| Copilot CLI (1.0.91) | 2026-12-01 | Probe plugin on `UserPromptSubmit`, `hookSpecificOutput` and top-level `additionalContext` | Neither reaches the model, so the first-edit notice stays Copilot's only channel (design D3). |

## Notes

- The installer pins the interpreter it runs with (`scripts/python_runtime.json`), and the hooks look for robotcode next to it too. Run the installer as users do (`uvx robotframework-plugins …`, or `uvx --from ./installer …` from a checkout). Run from this repository's own `.venv`, which has `robotcode[all]`, it reports robotcode as ready in any project.
- agy updated itself from 1.5.0 to 1.5.20 during the checks; the results held on both. 1.5.20 fixed `agy plugin install` writing a Claude plugin's hooks in a shape its loader skips. Subagents are still copied unconverted and skipped: [antigravity-cli#2069](https://github.com/google-antigravity/antigravity-cli/issues/2069).
