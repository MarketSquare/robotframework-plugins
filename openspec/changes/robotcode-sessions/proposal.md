# Proposal

## Why

Agents that can't type into a running terminal, Claude Code among them, have had no good way to run Robot Framework step by step. A plain `robotcode repl` or `robotcode robot-debug` waits at its prompt forever, and piped input gives up the back-and-forth. robotcode 2.9.0 (released on PyPI on 2026-12-14) adds `robotcode session`: a REPL or debug run that keeps running in the background, with one `send` per step that returns the answer and an exit code. The robotcode plugin (`robotcodedev/robotframework-agent-plugins`, released as 2.9.0) and the robotcode guides (`/guides/cli/sessions/`, `/guides/ai-agents/`) teach it.

Our skills and subagents still describe the old way:
- `rf-debug-expert` tells a subagent to start a bare `robotcode robot-debug`, which hangs an agent without terminal input.
- The `plugin-subagents` spec requires that route.
- `AGENTS.md` and rf-setup don't mention sessions.
- The rf-platynui skill doesn't explain how to work against a live desktop application at all.

robotcode 2.9.0 also changed output that our code reads:
- An error that stops a command is now printed as `[ ERROR ] No such command 'analyze'.` instead of `Error: No such command 'analyze'.`. The just-in-time hint in `rf_error_hints.mjs` (from PR #52) and the rf-setup advice match only the old form.
- A failed `Library`, `Resource` or `Variables` import now has its own diagnostic code (`LibraryNotFound`, `ResourceNotFound`, `VariablesNotFound`, `…ImportFailed`) instead of `DataError`. The eval scoring in `src/rf_skill_eval/scoring/keyword_resolution.py` still looks for `DataError`.
- `uv.lock` pins robotcode 2.8.0, while CI's `pip install "robotcode[all]>=2.8"` now gets 2.9.0, so local checks and CI run different versions.

A live check on 2026-12-06 (robotcode 2.9.0.dev264, PlatynUI 0.14.0.dev26, GTK3 app under Xvfb) confirmed that sessions work against a desktop application:
- a REPL session kept its variables across separate shell calls;
- `platynui-cli` read the tree while the session was open;
- `.save` turned the steps into a runnable test;
- `session start debug --break-on-exception` paused at a wrong locator with the application still in that state.

Experiments with Sonnet and Haiku (19 runs) showed that agents write correct desktop tests faster when they read the live tree first. Without that, agents guessed attribute names one at a time, and each wrong guess cost a 30-second timeout. Haiku without `platynui-cli` needed 3× more robot runs. The same runs showed that the skill describes Windows UIA where Linux AT-SPI differs: windows are `Frame` (not `Window`), entry fields are `Text` (not `Edit`), and there is no `Value` or `ToggleState`.

PlatynUI deletes old dev builds from PyPI: `0.12.0.dev330` disappeared and broke every CI run (PR #53). An exact `==0.14.0.devN` pin will break the same way. Builds `dev26` and `dev93` of 0.14 have the same 32 keywords in `PlatynUI.BareMetal`.

## What Changes

- **robotcode 2.9 is the floor.** Every install command, `compatibility` field, hook minimum (`ROBOTCODE_MIN`), README and test states `robotcode[all]>=2.9`. Skills, subagents and docs teach `robotcode session` as the way to drive a REPL or a debug run from an agent. `uv.lock` and CI move to 2.9.0, so local checks and CI run the same version.
- **A fallback where sessions aren't available:** when each command runs in its own sandbox (Codex by default, Claude Code and Copilot CLI with their sandbox on), or in a project still on robotcode 2.8 until the user upgrades, pipe a fixed sequence of statements into `robotcode repl` or `robotcode robot-debug` that ends with `.continue`, `.detach` or `.abort`. Never start either command bare and wait for it to exit. `robotcode session restart` no longer exists and is not taught.
- **`rf-debug-expert` fix:** step 4 of its method becomes `robotcode session start debug -bl "<longname>" --output NONE --log NONE --report NONE`, one `send` per debug command, and `robotcode session stop`. The routing in `rf-debug-expert` and `rf-test-architect` names sessions.
- **robotcode 2.9 output changes are handled:**
  - the `No such command` hint and the rf-setup advice match both the `Error:` and the `[ ERROR ]` form, and know `session`;
  - the eval scoring treats the new import codes as failed imports;
  - the environment report on robotcode 2.8 says that it is older than 2.9 and that `robotcode session` needs 2.9, with the upgrade command, while the edit-time checks keep running.
- **`AGENTS.md` capability map** gets a row for `robotcode session`, linking `https://robotcode.io/guides/cli/sessions/`.
- **rf-platynui gets a live-session loop:**
  - read the tree with compact `platynui-cli` commands (`snapshot --no-attrs`, `query '<xpath>/@*'`);
  - act and check one step at a time in a `robotcode session` REPL;
  - `.save` the working steps as a test;
  - on a failure, pause with `session start debug --break-on-exception` and look at the live UI;
  - stop the sessions at the end.

  It also gets the PlatynUI-specific traps (`Query` results print as opaque `UiNode` ids; `Take Screenshot` needs `filename=EMBED`; `Set Query Settings` takes a dict), Linux AT-SPI notes in place of the Windows-only claims, a "discover first, no full snapshot" section, and installing the CLI through `robotframework-PlatynUI[cli]` in the project environment. The skill relies on the robotcode plugin for the generic session rules.
- **PlatynUI is required as a range, not an exact build:** `robotframework-PlatynUI>=0.14.0.dev26,<0.15` (with `[cli]` where the CLI is needed) in the skill's install commands, `pyproject.toml`, CI and the eval fixture. The `.dev26` lower bound opts in to dev builds for PlatynUI only, a deleted or yanked build is skipped, and `<0.15` keeps 0.15 and its dev builds out.
- **Upstream (drafts shown to the user before filing):**
  - `robotcodedev/robotframework-agent-plugins`: the piped fallback for agents with a per-command sandbox, where the skill now says "work out another way yourself";
  - retest the user's issue #2 (no version on the marketplace entry) with the 2.9.0 plugin's `plugin.json`, then close or update it;
  - issue #1 (`--wrapper` with `xvfb-run`) gets a link to the separate-display advice in `live-session.md`;
  - PlatynUI: `window --list` defaulting to `//control:Window`, the duplicate `Name` in `snapshot --attrs default`, no normalized toggle state or `Value` on AT-SPI, opaque `UiNode` output.

robotcode commands used: `robotcode session start repl|debug`, `send`, `wait`, `status`, `result`, `stop`, `list`; `robotcode repl` and `robotcode robot-debug` with piped input as the fallback; `robotcode doc keyword` and the session's `.kw` for argument checks. No custom code replaces any of them.

## Capabilities

### New Capabilities
- `robotcode-sessions`: how shipped skills and subagents drive the robotcode REPL and debugger step by step: sessions first, the piped fallback, never a bare interactive command, stopping sessions afterwards, and deferring the generic rules to the robotcode plugin.

### Modified Capabilities
- `robotcode-prerequisite`: the floor is `robotcode[all]>=2.9`; the `repl` extra also brings `session`; the repository's lock and CI run 2.9; the session-start report on 2.8 says what needs 2.9; the installer checks the 2.9 floor and fetches the robotcode plugin from `robotcode--v2.9.0`.
- `bdd-skill`, `language-skill`, `skill-metadata-conformance`: their `compatibility` requirements name `robotcode[all]>=2.9`.
- `plugin-subagents`: step debugging routes to a `robotcode session start debug` session; `rf-debug-expert`'s method step 4 changes accordingly.
- `contributor-guidance`: the `AGENTS.md` capability map includes `robotcode session`.
- `setup-skill`: the robotcode step installs `robotcode[all]>=2.9`; rf-setup explains that sessions need 2.9 and gives the upgrade command for `No such command 'session'`, in both error forms.
- `rf-session-context-hooks`: the just-in-time `No such command` hint matches robotcode 2.9's `[ ERROR ]` form.
- `platynui-skill`: the live-session loop, discovery-first guidance with compact CLI commands, Linux AT-SPI accuracy, and the `[cli]` extra install.
- `library-skill-install-guidance`: rf-platynui shows a version range with a dev lower bound instead of an exact build or `--prerelease allow`.

## Impact

- **Plugin content:**
  - `plugins/rf-core/agents/rf-debug-expert.md` and `rf-test-architect.md`, with the generated variants (`scripts/build-agent-variants.py`);
  - `plugins/rf-core/skills/rf-setup/` and every skill `compatibility` field with the robotcode floor;
  - `plugins/rf-desktop/skills/rf-platynui/`: SKILL.md, `references/cli-and-inspector.md`, `locators-and-queries.md`, `platform-setup.md`, `install.md`, `status-and-migration.md`, and a new `references/live-session.md`.
- **Hooks:** `plugins/rf-core/scripts/` (`ROBOTCODE_MIN`, `_install_advice.mjs` and its fixture, `rf_error_hints.mjs`, environment report text), `plugins/rf-core/hooks/README.md`, with tests in `plugins/rf-core/tests/`.
- **Eval harness:** `src/rf_skill_eval/scoring/keyword_resolution.py` and its tests; `eval/fixtures/sut-platynui/pyproject.toml`.
- **Repository:**
  - `AGENTS.md`;
  - `pyproject.toml` and `uv.lock`;
  - `.github/workflows/ci.yml` (robotcode and PlatynUI install lines);
  - READMEs, installer assets, `docs/ci/desktop-live-check.md`, `CHANGELOG.md`.
- **Tests:** subagent lint and spec tests (`tests/`), `tests/test_library_install_guidance.py`, `plugins/rf-desktop/tests/test_platynui_skill.py`, rf-core setup, hint and readiness tests.
- **Dependency on other work:**
  - PR #53 (PlatynUI `0.14.0.dev66` and `Get Attribute Value`) merges first, because it unblocks CI for every open PR.
  - PR #52 (`robotcode-install-guidance`) then rebases onto it, dropping its duplicate PlatynUI edits, merges, and its change is archived. Its deltas rewrite the same `robotcode-prerequisite` and hook requirements, and the deltas here are written against that result.
- **Installer:** `installer/src/robotframework_plugins/_robotcode_env.py` (requirement `robotcode[all]>=2.9`, the "older than" text), `adapters/_base.py` (`ROBOTCODE_PLUGIN_TAG = "robotcode--v2.9.0"`), the comment in `cli.py`, and `tests/installer/`.
- **No change to:** the marketplace manifests or `rf-stack`.
