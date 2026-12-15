# Tasks

## 1. robotcode 2.9 floor, lock and CI (D1, D2)

- [x] 1.1 Change the dev dependency in `pyproject.toml` to `robotcode[all]>=2.9` and run `uv lock`. Verify: `uv sync --all-packages` succeeds without flags, `uv run robotcode --version` prints 2.9.x, and `uv.lock` has no robotcode 2.8.
- [x] 1.2 Change the robotcode install lines in `.github/workflows/ci.yml` to `robotcode[all]>=2.9` and add a smoke step after the install of the repository-tests job: `robotcode session start repl`, `send` of `Log    ok`, `stop`, with the stop in a `trap … EXIT` and a `timeout` on each command. Verify:
  - the step's script, copied from `ci.yml`, runs locally in the synced environment with exit code 0 and leaves no session in `robotcode session list`;
  - a test asserts that all three robotcode install lines in `ci.yml` say `robotcode[all]>=2.9`;
  - the PR's CI run is green before merge.
- [x] 1.3 Set `ROBOTCODE_MIN = "2.9"`; make `versionAtLeast` compare only the release segments, each read as its leading integer; change the "older than" text in `_install_advice.mjs` and `validate_robot.mjs` to 2.9 (`robotcode session` needs it) and update their fixtures and tests in the same step. Add `versionAtLeast` cases against "2.9": 2.8.0 and 2.8.9 (false); 2.9.0, 2.9.0.dev264, 2.9.0-dev.264, 2.10.0, 2.10.0-dev.1, 2.10-dev.1 and 3.0.0 (true). Verify: `python -m pytest plugins/rf-core/tests -v` passes, and the `2.10-dev.1` case fails on the old implementation.
- [x] 1.4 Replace every robotcode 2.8 floor with 2.9 in shipped texts, skill `compatibility` fields, READMEs (`README.md`, `installer/README.md`, `plugins/rf-core/README.md`), installer assets, rf-setup examples and references (`pyproject.poetry.toml` with `>=2.8.0,<3.0.0`, `pyproject.uv.toml`, `poetry.md`, `uv.md`, `venv-pip.md`, `libraries.md`, `requirements.txt`), `docs/ci/desktop-live-check.md`, the `## Unreleased` lines of `CHANGELOG.md`, and tests (`tests/test_catalog.py`, `tests/test_skill_validation.py`, `tests/installer/`, `plugins/rf-core/tests/`); rebuild generated files with `python scripts/build-catalog.py` and `python scripts/build-agent-variants.py`. Verify:
  - `git grep -n ">=2\.8\|2\.8 or later\|older than 2\.8\|needs 2\.8\|robotcode--v2\.8\|(2, 8)"` finds nothing outside released `CHANGELOG.md` sections, `openspec/` (the main specs change when the change is archived), `docs/archive`, `docs/ci/live-agent-checks.md` (a dated record) and `plugins/*/evals/baselines/`;
  - the "One floor everywhere" scenario test in `tests/test_robotcode_prerequisite.py` passes;
  - `python -m pytest tests/ --ignore=tests/eval` and `python -m pytest plugins/*/tests` pass.

- [x] 1.5 In the installer, set the requirement to `robotcode[all]>=2.9`, `MIN_VERSION` and the "older than" text to 2.9, the comment in `cli.py`, and `ROBOTCODE_PLUGIN_TAG` to `robotcode--v2.9.0` (also in `README.md` and `installer/README.md` where the tag is named); update `tests/installer/` including `test_robotcode_companion.py`. Verify: `python -m pytest tests/installer -v` passes, and `curl -sI https://github.com/robotcodedev/robotframework-agent-plugins/archive/refs/tags/robotcode--v2.9.0.tar.gz` answers with a redirect or 200 (the tag exists).

## 2. robotcode 2.9 output (D6)

- [x] 2.1 Make the `No such command` pattern in `plugins/rf-core/scripts/rf_error_hints.mjs` match `Error:` and `[ ERROR ]`, add `session` with its own hint (`robotcode[all]>=2.9`), and fire only when the command ran `robotcode` or the output contains `Usage: robotcode`; update `plugins/rf-core/hooks/README.md`. Check `_python_env.mjs` and `validate_robot.mjs` for any other reading of `No such command`, and add a 2.9-form partial-extras case to `test_robotcode_readiness.py`. Verify: `python -m pytest plugins/rf-core/tests/test_hook_scripts.py plugins/rf-core/tests/test_robotcode_readiness.py -v` passes with cases for the four "Hints recognise robotcode 2.9 error output" scenarios.
- [x] 2.2 Run `robotcode analyze code` 2.9.0 on a scratch suite with a missing library, resource and variables file, a library that fails to import, a wrong argument count, an undefined variable and inline Python in an import, and record each code. Make `src/rf_skill_eval/scoring/keyword_resolution.py` map them: treat `LibraryNotFound`, `ResourceNotFound`, `VariablesNotFound`, `LibraryImportFailed`, `ResourceImportFailed` and `VariablesImportFailed` as failed imports, next to `DataError` with an `Importing ` message. and count `VariableNeedsPythonEvaluation` as neither an import nor an argument error. Add a test with the recorded 2.9.0 diagnostics. Verify: `uv run pytest tests/eval -k keyword_resolution`, `uv run ruff check src tests/eval` and `uv run mypy` pass.
- [x] 2.3 Check `scripts/check-skill-keywords.py` and `plugins/rf-core/scripts/validate_robot.mjs` against robotcode 2.9.0 output (failed imports, `VariableNeedsPythonEvaluation`). Verify: `python scripts/check-skill-keywords.py --require-all` passes on 2.9.0; a unit test feeds `check-skill-keywords.py`'s parser the recorded 2.9.0 diagnostics from 2.2; a 2.9.0 analyze fixture in `plugins/rf-core/tests/fixtures/hooks/` with `LibraryNotFound`, `LibraryImportFailed` and `VariableNeedsPythonEvaluation` gives the expected blocking and advisory output in `test_hook_scripts.py`.

## 3. Shared session rules and the lint test (D3, D4)

- [x] 3.1 Add `tests/test_robotcode_sessions.py`:
  - the bare-command lint from the "Lint finds a bare debugger command" scenario, over `plugins/*/skills`, `plugins/*/agents` and `plugins/*/variants`;
  - the `session restart` check;
  - the "No copy of the session reference" check (`--idle-timeout`, `session interrupt`, exit code `124`).

  Verify: on the current tree it fails at `plugins/rf-core/agents/rf-debug-expert.md` and that file's variants (expected until group 4).

## 4. Subagents use debug sessions

- [x] 4.1 Rewrite `rf-debug-expert.md` step 4:
  - `robotcode session start debug -bl "<longname>" --output NONE --log NONE --report NONE`;
  - `send` `.where`, `.vars` and keywords;
  - `stop` before the report;
  - at most one session;
  - the fallback where a session can't run (per-command sandbox, robotcode 2.8): a piped `robotcode robot-debug` ending in `.abort`;
  - a pointer to the robotcode plugin's `robotcode` skill.

  Update the routing tables of `rf-debug-expert.md` and `rf-test-architect.md` (step debugging to a debug session, step-by-step keywords to a REPL session). Run `python scripts/build-agent-variants.py`. Verify:
  - `python scripts/build-agent-variants.py --check` and `bash scripts/check-drift.sh` pass;
  - `tests/test_robotcode_sessions.py` passes;
  - `plugins/rf-core/tests/test_subagents.py` passes, with new assertions for "Step debugging routes to a session", "Debugging through a session" and "Debugging without a session".
- [x] 4.2 Check the size budget and the voice of both subagents. Verify: `python -m pytest plugins/rf-core/tests/test_subagents.py -v` and `python scripts/check-docs-voice.py` pass.
- [x] 4.3 Live check: in a scratch project with a failing test, on robotcode 2.9.0, call `rf-debug-expert` through `claude -p`. Verify: the transcript shows `robotcode session start debug`, at least one `send`, a `stop` before the report, and no bare `robotcode robot-debug`. Record the run in the PR description.

## 5. AGENTS.md, rf-setup and the environment report

- [x] 5.1 Add the `robotcode session` row to the `AGENTS.md` capability map (start repl/debug, send, stop; needs 2.9; link `https://robotcode.io/guides/cli/sessions/`). Add `session` to the expected commands in `tests/test_contributor_guidance.py`. Verify: `python -m pytest tests/test_contributor_guidance.py -v` and `python scripts/check-docs-voice.py` pass.
- [x] 5.2 In `rf-setup` SKILL.md: robotcode 2.9 or later is required, `robotcode session` needs it, `No such command` in both forms, the separate trap for `No such command 'session'` (upgrade, not reinstall at 2.8), `session` in the `repl` extra's command list, and `robotcode session` next to `robotcode robot-debug` in the list of commands the skills run (rf-setup SKILL.md and the matching sentence in `README.md`). Verify: `python -m pytest plugins/rf-core/tests/test_setup_skill.py -v` passes with new assertions for the three `setup-skill` scenarios, and `python scripts/validate-skills.py --channel all` passes.
- [x] 5.3 Make the environment report on robotcode 2.8 with extras say that it is older than 2.9 and that `robotcode session` needs 2.9, with the upgrade command from `_install_advice.mjs`. Verify: cases in `plugins/rf-core/tests/test_robotcode_readiness.py` for "robotcode 2.8 with extras", "Edit check on robotcode 2.8" and "robotcode 2.9 or later" pass.
- [x] 5.4 Update `README.md` (prerequisites: `>=2.9`; the `repl` extra includes `session`), `plugins/rf-core/README.md`, and add a `CHANGELOG.md` entry under `## Unreleased`. Verify: `python -m pytest tests/test_robotcode_prerequisite.py -v`, `python scripts/check-docs-voice.py` and `python scripts/check-governance.py` pass.

## 6. rf-platynui: discovery, live sessions, Linux accuracy, version range (D5, D7)

- [x] 6.1 Add the "Discover first" section to SKILL.md, before the Core Keywords Quick Reference, based on the experiment's skill-C text:
  - `snapshot "<xpath>" --no-attrs`;
  - `query "<xpath>/@*"`;
  - the full-snapshot warning;
  - no guessing attribute names;
  - the no-CLI fallback (`Query` / `Get Attribute Value` in a REPL session).

  Verify: new tests in `plugins/rf-desktop/tests/test_platynui_skill.py` for the three "Discover the live tree" scenarios pass.
- [x] 6.2 Write `references/live-session.md`:
  - the loop (CLI → REPL session → `.save` → debug session with `--break-on-exception` → `stop`);
  - the application outliving the session, and the piped per-step fallback where a session can't run;
  - the separate X11 display recipe (Xvfb, `dbus-run-session`, `at-spi-bus-launcher --launch-immediately`, `GDK_BACKEND=x11`, `WAYLAND_DISPLAY` unset) with the real-desktop warning;
  - the PlatynUI traps with versions (`UiNode` output, `filename=EMBED`, the `Set Query Settings` dict);
  - `--output NONE --log NONE --report NONE` on debug sessions, and `robotcode session list` / `stop --project` after an interrupted task.

  Link it from a short "Live session" section in SKILL.md and from "When to Load Additional References". Verify:
  - tests for the "Live-session loop" and "PlatynUI traps" scenarios pass;
  - `python scripts/check-skill-keywords.py --require-all`, `python3 scripts/check-plugin-references.py`, `python scripts/check-robotcode-first.py` and `tests/test_robotcode_sessions.py` pass.
- [x] 6.3 Fix the Linux AT-SPI accuracy in `references/locators-and-queries.md`, SKILL.md and `references/cli-and-inspector.md`:
  - `Frame` vs `Window`, `Text` vs `Edit`;
  - `@Text`, with no `Value` or `ToggleState`;
  - `native:Accessible.State` and `native:Accessible.Role`;
  - `window --list` finds no GTK windows with its default XPath; use `window --list "//control:Frame"` instead.

  Verify: tests for the three "Linux AT-SPI" scenarios pass.
- [x] 6.4 Switch every PlatynUI install to the range `robotframework-PlatynUI>=0.14.0.dev26,<0.15` (`[cli]` for the CLI, `[inspector]` for the inspector) in SKILL.md, `install.md`, `platform-setup.md`, `cli-and-inspector.md`, `keywords-reference.md`, `status-and-migration.md` (verified builds dev26 to the newest checked), `assets/examples/calculator.robot`, `README.md`, rf-setup SKILL.md, `docs/ci/desktop-live-check.md`, `eval/fixtures/README.md`, the `## Unreleased` lines of `CHANGELOG.md`, `pyproject.toml` and both CI jobs (each replacing the separate `platynui-cli==…` entry with the `[cli]` extra), and `eval/fixtures/sut-platynui/pyproject.toml`; drop `--prerelease allow` and exact pins everywhere except in a sentence that warns against them; add the `uv lock --upgrade-package robotframework-PlatynUI` fix for a deleted locked build to CONTRIBUTING.md; update `tests/test_library_install_guidance.py`. Run `uv lock`. Verify:
  - the "library-skill-install-guidance" and "CLI installed with the library extra" scenario tests pass;
  - `uv lock` succeeds without a prerelease setting and the only prereleases in `uv.lock` are the PlatynUI packages;
  - `uv pip compile` and `pip install --dry-run "robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15"` (no `--pre`) in a scratch directory resolve the newest 0.14 dev build;
  - `git grep -n "robotframework-PlatynUI==\|platynui-cli==\|prerelease allow"` finds nothing outside archives, released `CHANGELOG.md` sections and warning sentences.
- [x] 6.5 Run the rf-desktop checks. Verify, after `uv sync` on the new lock: `python -m pytest plugins/rf-desktop/tests -v`, `python scripts/check-skill-keywords.py --require-all`, `python scripts/validate-skills.py --channel all`, `python scripts/build-catalog.py --check`, `python scripts/check-docs-voice.py` and `robotcode analyze code` on the skill's examples pass.
- [x] 6.6 Live recheck of the skill's Linux claims and the loop with `platynui-cli` and a robotcode 2.9.0 session against the sandbox GTK3 app under Xvfb. Verify: each Linux claim and the loop's commands behave as written; record the commands in the PR.

## 7. Upstream (drafts shown to the user; filed and linked only after approval, and not blocking 8.1)

- [x] 7.1 Draft an issue or PR for `robotcodedev/robotframework-agent-plugins`: the piped fallback for agents with a per-command sandbox (Claude Code, Copilot CLI), where `references/repl.md` now says "work out another way yourself". Verify: the user approved the text before it is filed, and the URL is linked in design.md. Filed as https://github.com/robotcodedev/robotframework-agent-plugins/issues/3.
- [x] 7.2 Retest the user's issue #2 (marketplace entry without a version) with the 2.9.0 plugin and the installed Claude Code; draft a comment that closes or updates it. Verify: the result of the retest is in the draft, and the user approved it before it is posted. Posted: https://github.com/robotcodedev/robotframework-agent-plugins/issues/2#issuecomment-7738444102.
- [x] 7.3 Draft a comment on issue #1 (`--wrapper` with `xvfb-run`) linking the separate-display advice. Verify: the user approved it before it is posted. Posted: https://github.com/robotcodedev/robotframework-agent-plugins/issues/1#issuecomment-7738444943.
- [x] 7.4 Draft an issue for PlatynUI:
  - `window --list` without an XPath defaults to `//control:Window` and finds no GTK window;
  - `snapshot --attrs default` prints `Name` twice;
  - there is no normalized toggle state or `Value` on AT-SPI;
  - `Query` results print as opaque `UiNode(runtime_id=…)`.

  Verify: the user approved it before it is filed, and the URL is linked in `references/live-session.md` next to the trap it covers. Filed as four issues, one topic each: imbus/robotframework-PlatynUI #95 (duplicate `Name`), #96 (`window --list`), #97 (`ToggleState`), #98 (`UiNode` repr).

## 8. Integration

- [x] 8.1 Run the full CI check list from `AGENTS.md`, plus `openspec validate robotcode-sessions` and `openspec validate robotcode-sessions --strict`. Verify:
  - every CI check passes;
  - the plain validation passes;
  - strict validation reports at most the length warnings on MODIFIED requirements whose existing text was already over 500 characters.

## Workflow follow-up

- PR #53 merges first; PR #52 rebases onto it, merges, and `robotcode-install-guidance` is archived before this change is archived.
- Until PR #52 merges, this change is implemented on a branch stacked on PR #52's branch.
- Archive this change after its PR merges.
