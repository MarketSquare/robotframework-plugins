# Proposal

## Why

The robotcode CLI (`robotcode[all]`) and the RobotCode project's `robotcode` agent plugin are the base the Robot Framework plugins build on, but agents are not guided to install them. Live checks on 2026-11-24 showed the gaps:
- The `SessionStart` environment report writes only to stderr. In Claude Code (2.1.331) the model saw nothing of it; with the same text on stdout, it saw the whole report. OpenCode's hook plugin reads only stdout JSON, so the report is lost there too.
- A base `robotcode` without `[all]` is reported as "available; errors are checked on every edit", although `analyze` and `doc` fail with `Error: No such command`. The validation hook then passes a broken file silently.
- The install advice is always `uv add`, also in venv + pip projects.
- Users have to install the `robotcode` plugin from a second marketplace by hand, on every agent. Many companies block third-party marketplaces, and the docs give them no route.

## What Changes

- **Hook output reaches the model on every agent that supports it.** The context hooks (environment report, prompt routing, error hints) write the JSON each agent reads, chosen by which agent is calling: `hookSpecificOutput.additionalContext` for Claude Code, Codex and OpenCode, `injectSteps` for Antigravity, and `additional_context` for Cursor. One combined object does not work: Antigravity drops output that has extra fields. The long human report stays on stderr.
- **Copilot CLI** (1.0.91) passes no `SessionStart` output to the model in any shape we tested, so the robotcode notice reaches Copilot once per session through the channel it does read (the validation hook's `decision`/`reason` on the first `.robot` edit).
- **robotcode readiness instead of presence:** the report checks for the `runner`, `analyze` and `repl` extras and Robocop, says which commands are missing, and gives the one command that fixes it. That command follows the project's package manager (uv, Poetry, PDM, Hatch, venv + pip).
- **Ask, then install:** the notice tells the agent to ask the user once, then install `robotcode[all]` into the project environment. This matches the robotcode skill's own rule and our fixed choice of `[all]`.
- **Just-in-time hints:** `robotcode: command not found` and `Error: No such command '…'` in command output get a one-time hint, and the validation hook says once that its error check is off, instead of passing silently.
- **New `rf-stack` plugin (Claude Code):** it ships no content and depends on `rf-core` and `robotcode@robotframework-agent-plugins`, so one install brings both. `rf-core` and the technology plugins stay free of the external dependency. In simulated enterprise policies, a dependency on `rf-core` disabled every Robot Framework plugin; with `rf-stack`, only `rf-stack` fails, with an error that names the fix (design.md, decision D2). This drops the `robotcode-prerequisite` rule that forbids the dependency today.
- **Enterprise and alternative install routes**, documented and checked: an internal mirror under the same marketplace name (verified to satisfy the dependency), the installer's file mode with the robotcode skill copied from a pinned tag, `npx skills add`, the RobotCode VS Code extension, and plain skill folders.
- **Antigravity CLI (`agy`)** becomes a supported agent: plugins ship an `.antigravity-plugin/plugin.json` and a root `hooks.json` in Antigravity's format, next to the Claude-format files, which the other agents ignore (checked).
- **Installation verified live** on Claude Code, Codex, OpenCode and Antigravity with a recorded checklist.

## Capabilities

### New Capabilities
- `hook-output-channels`: how each hook delivers model-facing text per agent (detection of the calling agent, the JSON shape per agent, the fallback where an agent has no channel), so every context hook uses one helper.
- `companion-plugin-dependency`: how the plugins declare and resolve the `robotcode` plugin across marketplaces, and the routes for environments where that marketplace is blocked.
- `antigravity-support`: Antigravity CLI as a supported agent (manifest, hooks format, install commands).

### Modified Capabilities
- `robotcode-prerequisite`: drops "No plugin dependency on the robotcode plugin"; the session report checks extras, not just the binary; install advice follows the package manager; ask-before-install.
- `rf-session-context-hooks`: the environment report is model-facing per agent instead of stderr-only; robotcode readiness and package-manager-specific commands.
- `rf-validation-hooks`: when robotcode or its `analyze` extra is missing, the hook tells the agent once that the error check is off.
- `agent-plugin-marketplace`: the marketplace allows cross-marketplace dependencies on `robotframework-agent-plugins`, and the per-agent install docs add the second marketplace and `rf-stack`.
- `plugin-split`: a dependency-only plugin (`rf-stack`) is allowed, for Claude Code only.
- `plugin-catalogue`: the catalogue checks accept the one external dependency and the Antigravity manifest.
- `installer-plugin-bootstrap`: the installer handles the robotcode plugin or skill for each agent, including blocked-marketplace environments, and Antigravity.

## Impact

- **Hook scripts** in `plugins/rf-core/scripts/` (`check_rf_environment.mjs`, `maybe_inject_rf_context.mjs`, `rf_error_hints.mjs`, `validate_robot.mjs`, `_python_env.mjs`), plus a new shared output helper.
- **Generated variants:** `scripts/build-agent-variants.py`, the OpenCode hook plugin, and the new Antigravity hooks file and manifest per plugin.
- **Manifests:** `.claude-plugin/marketplace.json` (`allowCrossMarketplaceDependenciesOn`) and a new `plugins/rf-stack/`. `scripts/build-catalog.py` `content_problems()` must accept a dependency-only plugin and the one external dependency. `tests/test_robotcode_prerequisite.py` changes with the rule.
- **Installer:** adapters for the robotcode plugin or skill, and a new Antigravity adapter.
- **Docs:** README (Install, Prerequisites, a new enterprise section), the `rf-setup` skill, and CHANGELOG `## Unreleased`.
- **robotcode commands used:** `robotcode --version`, `robotcode discover info`, `robotcode analyze code` (readiness probe and validation), `robotcode doc` (presence of the `repl` extra). No new parsing of Robot Framework files.
- **Upstream:** the Antigravity bug where `agy plugin install` copies a Claude `hooks/hooks.json` into a root `hooks.json` that its own loader rejects gets reported to Antigravity. The missing `version` in the robotcode marketplace entry, which blocks version ranges, gets raised at `robotcodedev/robotframework-agent-plugins`.
