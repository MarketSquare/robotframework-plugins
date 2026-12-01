# Design

## Context

See proposal.md for the motivation. The evidence below comes from live checks on 2026-11-24. The probe plugins and test marketplaces are in the session scratchpad, and the commands are repeated in tasks.md.

What each agent did with a `SessionStart` hook's stdout. The marker came from a probe plugin; the model was asked to quote it.

| Agent (version) | Plain stdout | `hookSpecificOutput.additionalContext` | top-level `additionalContext` | `injectSteps` | stderr, exit 0 |
|---|---|---|---|---|---|
| Claude Code 2.1.331 | seen | seen | ignored | n/a | **not seen** |
| OpenCode 1.15.12 (our generated hook plugin) | n/a | seen | ignored | n/a | not seen |
| Antigravity CLI 1.5.0 | n/a | dropped | dropped | seen, **only when it is the only field** | n/a |
| Copilot CLI 1.0.91 | not seen | not seen | not seen | n/a | not seen (the hook runs, with `CLAUDE_PLUGIN_ROOT` set) |
| Codex 0.162.1 (`codex exec`, plugin hook trusted once with `/hooks`) | docs: seen | seen; **a combined object with extra fields is not seen** | ignored | n/a | not tested |
| Cursor | docs: `additional_context` | n/a | n/a | n/a | not tested: no `cursor-agent` on the machine |

Cross-marketplace dependency in Claude Code 2.1.331 (isolated `CLAUDE_CONFIG_DIR`; policy simulated with the `--managed-settings` flag):

| Placement | Upstream added | Upstream blocked or missing |
|---|---|---|
| on `rf-core` | all load (`+ 1 dependency: robotcode`) | **`rf-core` and every technology plugin fail to load**; the session has no skills |
| on technology plugins | all load | `rf-core` loads, technology plugins fail |
| in the marketplace entry | all load | install refused; nothing installed |
| thin `rf-stack` (`plugin.json`) | all load (`+ 2 dependencies`) | `rf-core` and technology plugins load; only `rf-stack` fails, and heals when a same-named marketplace is added |
| version range `>=2.8.0` | **fails**: "installed version unknown" (upstream entry has no `version`) | fails |

Other observations:
- A same-named mirror of `robotframework-agent-plugins` satisfies the dependency.
- A plain skill folder in `~/.claude/skills/robotcode` loads under a marketplace allowlist.
- `agy plugin install` of a Claude-format plugin writes a root `hooks.json` that keeps the `"hooks"` wrapper, and agy's own loader skips it. A folder with `.antigravity-plugin/plugin.json` and an agy-format root `hooks.json` installs and runs natively. Claude Code and Copilot ignore those two files.

## Goals / Non-Goals

**Goals:**
- Every agent that has a channel receives a short robotcode notice at session start; Copilot CLI receives it on the first edit.
- The notice is right: it checks the extras, gives the command for the project's package manager, and says to ask first.
- In Claude Code, one install brings rf-core and the robotcode plugin, and an organisation that blocks upstream loses nothing else.
- Antigravity CLI is supported, and installs are checked live on Claude Code, Codex, OpenCode and Antigravity.

**Non-Goals:**
- Installing the robotcode CLI without the user's consent. Hooks never run `pip` or `uv`; the agent asks the user.
- Re-listing or vendoring the robotcode plugin in our marketplace (option (d) below).
- Teaching the robotcode CLI. That stays the robotcode plugin's job; our skills keep their inline commands.

## Decisions

### D1. One output helper picks the shape by the calling agent

A shared `_hook_output.mjs` gets `(event, text)` and writes one JSON object. The caller is detected in this order:

| Signal | Agent | Shape |
|---|---|---|
| input has `conversationId` and camel-case `hookEventName`, or env `PLUGIN_ROOT` without `CLAUDE_PLUGIN_ROOT` | Antigravity | `injectSteps[{systemMessage:{systemMessage}}]` |
| input has `cursor_version` | Cursor | `additional_context` |
| env `RF_HOOK_AGENT` set by a generated wrapper (OpenCode plugin) | as named | per table |
| anything else | Claude Code, Codex, Copilot | `hookSpecificOutput.additionalContext` |

**Alternative: one combined object with every field.** Rejected: Antigravity and Codex both drop it (tested); only Claude Code accepted it.
**Alternative: per-agent copies of each script.** Rejected: the scripts would drift. The generated variants pass only the agent name.

The full human report stays on stderr. The model-facing notice is at most 600 characters and is emitted only when something is missing.

### D2. The cross-marketplace dependency lives on a new dependency-only plugin, `rf-stack`

`plugins/rf-stack/.claude-plugin/plugin.json` declares `["rf-core", "robotcode@robotframework-agent-plugins"]` as bare strings. `marketplace.json` gets `allowCrossMarketplaceDependenciesOn: ["robotframework-agent-plugins"]`. `catalog.yaml` has `agents: [claude-code]`.

The simulations decided this; see the Context table. Rejected alternatives:
- **(a) dependency on `rf-core`:** it takes down all Robot Framework content where upstream is blocked, including installs that existed before the policy arrived;
- **(c) dependency on the technology plugins:** it moves the same failure to the library skills;
- **in the marketplace entry:** a missing upstream then refuses the whole install;
- **(d) re-list robotcode in our marketplace (`git-subdir` source pinned by `sha`):** this works under an ours-only allowlist, and it is the only one-command install. We don't take it, because it fetches third-party content past what an admin approved, and it makes us re-pin and vouch for upstream on every release. Raise it with the RobotCode maintainer as a future joint option.

No version range is used, because upstream's marketplace entry has no `version` (raised upstream: https://github.com/robotcodedev/robotframework-agent-plugins/issues/2). The ≥ 2.8 check stays on the CLI, in the session report.

### D3. Copilot CLI gets the notice on the first edit

Copilot CLI 1.0.91 passes no SessionStart output to the model, but it does pass the PostToolUse `decision`/`reason`. The validation hook therefore sends the robotcode notice once per session on the first `.robot`/`.resource` edit. On Copilot the reason starts with "The edit was applied." to keep the agent from reverting it. On the other agents the same once-per-session notice goes through D1's channel as context, not as a block. The `reason` channel is used only on Copilot.

**Alternative: the `userPromptSubmitted` additionalContext.** Not used: the README records that Copilot passes only `decision`/`reason`. Re-test it in task 7, and switch if it works.

### D4. Readiness is checked from installed distributions

One Python call in the resolved interpreter reads `importlib.metadata` for `robotcode`, `robotcode-runner`, `robotcode-analyze`, `robotcode-repl` and `robotframework-robocop`, and their versions. That is fast enough for the 15-second SessionStart budget, and it parses no robotcode output. The validation hook additionally treats `Error: No such command` from `robotcode analyze code` as "extra missing" (D3/D5 notice), not as a silent no-op.

**Alternative: run `robotcode --help` and parse the command list.** Rejected: it is slower, and the help format is not an interface.

### D5. The package manager is read from project files

From the project root, in this order: `uv.lock` or `[tool.uv]`, then `poetry.lock` or `[tool.poetry]`, then `pdm.lock`, then `[tool.hatch]`, then a `.venv` or `VIRTUAL_ENV` (pip, plus `requirements-dev.txt` if present), else uv. One helper serves the session report, the error hints, the validation notice and the installer's `doctor`, which uses a Python port of it covered by the same fixture tests.

### D6. Antigravity files are generated next to the Claude ones

`build-catalog.py` writes `.antigravity-plugin/plugin.json`. `build-agent-variants.py` writes the root `hooks.json` in agy format. Event mapping:
- `SessionStart` maps to `SessionStart`;
- `PostToolUse` `Write|Edit` maps to the agy edit tools (names confirmed with `agy plugin import` on rf-core in task 6.1);
- `PostToolUse` `Bash` maps to `run_command`;
- `Stop` maps to `Stop`;
- `UserPromptSubmit` maps to `PreInvocation`, which supports `injectSteps`.

Hook commands use paths relative to the plugin root (agy runs hooks there). The caller is recognised from agy's input (`conversationId`, `hookEventName`), so the commands set no environment variable, which wouldn't work in `cmd.exe` anyway. `UserPromptSubmit` routing runs on `PreInvocation`, which fires before every model call, so the hook injects once per prompt there.

agy's loader rejects the Claude subagent format (`tools: Read, Grep` must be a YAML list), and `agy plugin import` copies the files unchanged, so they are skipped either way. The generator writes `variants/antigravity/agents/*.md` with list-form `tools`. The installer's `antigravity` adapter copies an assembled folder (skills, scripts, manifest, root `hooks.json`, those subagents) to `<project>/.agents/plugins/<plugin>/` or `~/.gemini/config/plugins/<plugin>/`; agy loads both without `agy plugin install` (checked live), and the copy needs no `agy` on PATH.

Task 6.1 findings (2026-12-01, agy 1.5.0, `agy plugin import` of rf-core, then live `agy -p` sessions):
- **Edit matcher:** `write_to_file|write_file|replace_file_content|edit_file`. Shell: `run_command`. `UserPromptSubmit` is skipped ("there is no UserPromptSubmit event"); SessionStart and Stop are converted.
- **PostToolUse input:** `toolCall: {name, args}` with `args.Path` (writes) and `args.CommandLine` (shell), `conversationId` instead of `session_id`, and **no tool output**. `_hook_input.mjs` reads this shape, and the session markers fall back to `conversationId`. The Bash error hints can't work on agy: there is no output to scan.
- **What reaches the model:** the SessionStart notice (`injectSteps`), confirmed live. PostToolUse `injectSteps` is ignored: a replayed input made `validate_robot.mjs` emit the right object, and the model saw nothing. So on agy the robotcode notice comes at session start only, and validation feedback after edits doesn't reach the model. The README says so.
- **Upstream (2026-12-01, agy 1.5.20):** `agy plugin install` now converts a Claude plugin's hooks (it didn't on 1.5.0). Both `install` and `import` still copy the subagents unchanged and report them as installed while the loader skips them; reported as https://github.com/google-antigravity/antigravity-cli/issues/2069.

### D7. The robotcode skill fallback is opt-in, from a source the user names

File-mode installs stay offline: adoption-reporting ("No telemetry") and installer-python-api promise it, and `tests/installer/test_no_network.py` checks it. The skill is therefore copied only with `--robotcode-source`:
- a local folder (a clone, or a checkout of an internal mirror): no network;
- a git URL (a mirror): `git clone --depth 1 --branch robotcode--v2.8.0`;
- `github`: the upstream tag's archive.

The installer pins `ROBOTCODE_PLUGIN_TAG = "robotcode--v2.8.0"`, takes `plugins/robotcode/skills/robotcode/` plus `LICENSE` (extracting only that folder, with the same member checks as `bundle.fetch()`), and records the files in the manifest. Without the flag, it prints the commands that add the skill. A release bumps the pin after checking the new upstream tag. Nothing is committed to this repository. Decided with the maintainer on 2026-12-01; the alternatives were bundling the skill into the wheel (the build needs network, and we would re-pin every release) and fetching by default (it breaks the offline promise).

## Risks / Trade-offs

- **[Agents change hook semantics between versions]** → Each claim in the README names the version that was checked. Task 7 makes the live checks a release step.
- **[Antigravity's hook format is young]** → It is generated and checked with `agy plugin validate --strict` in CI when `agy` is available, and the bug in the `plugin install` conversion is reported upstream.
- **[`rf-stack` shows as an empty plugin in Copilot, Codex and Cursor]** → Its description says "Claude Code only", the catalogue marks it, and the installer skips it elsewhere.
- **[The Copilot `reason` notice reads like an error]** → It is worded as information ("The edit was applied. …"), sent once, and only on Copilot.
- **[Upstream renames the marketplace or the skill path]** → `rf-stack` then fails visibly with a named dependency, and rf-core is unaffected. The installer pin makes the skill path explicit.
- **[`--managed-settings` is a hidden SDK flag]** → It is used only for local simulation. Task 7 includes the real `/etc/claude-code/managed-settings.json` check, which the maintainer runs.

## Migration Plan

- Existing installs keep working: `rf-core` and the technology plugins don't change their dependencies. The README recommends `rf-stack` for new Claude Code installs.
- `installer --mode plugin` merges the upstream marketplace and `rf-stack` into an existing `.claude/settings.json` only when it runs again; `--no-robotcode` opts out.
- Rollback: remove `rf-stack` from the catalogue and the `allowCrossMarketplaceDependenciesOn` key. Nothing else depends on them.

## Open Questions

- Cursor: whether `additional_context` from `sessionStart` reaches the model. There is no `cursor-agent` here, so it gets checked on a machine with Cursor, and the README marks it unverified until then. This doesn't change the design: D1's helper already has the shape.
Resolved on 2026-11-24: Codex 0.162.1 honours `hookSpecificOutput.additionalContext` from a trusted plugin's `SessionStart` hook in `codex exec`, and ignores a top-level `additionalContext` or a combined object.
