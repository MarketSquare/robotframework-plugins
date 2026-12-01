# Tasks

## 1. Per-agent hook output (D1)

- [x] 1.1 Add `plugins/rf-core/scripts/_hook_output.mjs` with caller detection and the shapes from design D1. Unit tests in `plugins/rf-core/tests/` must cover: an Antigravity input (`conversationId`, `hookEventName`) gives an `injectSteps` object with no other top-level key; a Cursor input (`cursor_version`) gives `additional_context`; a Claude input gives `hookSpecificOutput`; malformed input gives the Claude shape and exit 0. Verify with `python -m pytest plugins/rf-core/tests -k hook_output -v`.
- [x] 1.2 Switch `check_rf_environment.mjs`, `maybe_inject_rf_context.mjs` and `rf_error_hints.mjs` to the helper. The full report stays on stderr, and the model-facing notice is ≤ 600 characters. Verify: the existing hook tests pass, and a new test asserts that the SessionStart stdout of a project without robotcode parses as JSON with the notice.
- [x] 1.3 Make `build-agent-variants.py` set `RF_HOOK_AGENT=opencode` in the OpenCode hook plugin, and regenerate the variants. Verify: `python scripts/build-agent-variants.py --check` and `bash scripts/check-drift.sh` pass, and the variant test sees the notice in the first tool output.

## 2. robotcode readiness and install advice (D4, D5)

- [x] 2.1 Add the readiness probe (distributions `robotcode`, `robotcode-runner`, `robotcode-analyze`, `robotcode-repl`, `robotframework-robocop`) to `_python_env.mjs`. Verify with fixture venvs in tests: none, base `robotcode` 2.8, `robotcode[all]` 2.8, `robotcode` 2.7. Each must report the right state, and base 2.8 must no longer say "errors are checked on every edit".
- [x] 2.2 Add package-manager detection (uv, Poetry, PDM, Hatch, venv + pip, fallback). Verify: a table-driven test over fixture projects returns the command from the `robotcode-prerequisite` table, and the venv + pip fixture produces no `uv add`.
- [x] 2.3 Rewrite the robotcode part of `check_rf_environment.mjs`: readiness, the project's command, "ask the user before installing", `rf-setup`, and the companion plugin when it is not installed for the current agent. Verify against the scenarios "robotcode missing", "robotcode without extras", "robotcode too old" and "robotcode ready" in `plugins/rf-core/tests`.
- [x] 2.4 Update the `rf-setup` skill and the README Prerequisites section with the PDM and Hatch forms and the ask-first rule. Verify: `python scripts/validate-skills.py --channel all`, `python -m pytest tests/test_robotcode_prerequisite.py -v` and `python scripts/check-docs-voice.py` pass.

## 3. Hints and the validation notice (D3)

- [x] 3.1 Add the `robotcode: command not found` / `No module named robotcode` and `Error: No such command '<cmd>'` kinds to `rf_error_hints.mjs`, once per session each. Verify against the scenarios "Missing extra" and "Once per session".
- [x] 3.2 In `validate_robot.mjs`, treat missing robotcode, version < 2.8 or `No such command 'analyze'` as a disabled check: send the once-per-session notice through `_hook_output.mjs`, and on Copilot (`RF_HOOK_AGENT=copilot` or detected input) through `decision`/`reason`, starting with "The edit was applied." Verify against "Base robotcode without extras" and "Copilot CLI first edit without robotcode" with recorded hook inputs, and confirm the unparsable-output scenarios still give no output.
- [x] 3.3 Update the README hooks section with a channel table per agent and version (Claude Code, Codex, Copilot CLI, VS Code Copilot, Cursor, OpenCode, Antigravity), marking unverified cells. Verify: the README test asserts the table names all seven agents, and `python scripts/check-docs-voice.py` passes.

## 4. rf-stack and the cross-marketplace dependency (D2)

- [x] 4.1 Add `plugins/rf-stack/` (`catalog.yaml` with `agents: [claude-code]`, `.claude-plugin/plugin.json` with `["rf-core", "robotcode@robotframework-agent-plugins"]`, `README.md`). Verify: `claude plugin validate plugins/rf-stack` passes.
- [x] 4.2 Extend `scripts/build-catalog.py`: accept the dependency-only plugin and the one external dependency, emit `allowCrossMarketplaceDependenciesOn`, support `agents` in `catalog.yaml`, refuse other marketplaces and version ranges. Regenerate. Verify: `python scripts/build-catalog.py --check` passes, and new tests cover "rf-stack accepted without content", "Empty plugin refused" and "Dependency-only plugin checked".
- [x] 4.3 Replace `test_manifests_declare_no_plugin_dependency` in `tests/test_robotcode_prerequisite.py` with the "Manifests checked" scenario. Verify with `python -m pytest tests/test_robotcode_prerequisite.py tests/test_marketplace_validation.py -v`.
- [x] 4.4 Add a test script `tests/live/claude_dependency.sh` that replays the D2 simulations against an isolated `CLAUDE_CONFIG_DIR`, using a throwaway marketplace built from the working tree: default install, upstream missing then added, ours-only allowlist and upstream blocklist via `--managed-settings`, and a same-named mirror. Verify: the script prints the expected `claude plugin list` states for each case and exits 0.
- [x] 4.5 README: update the Claude Code block and the project-scope `settings.json` example, add `robotcode` installs to the Copilot CLI, Codex and Cursor blocks, and add the section "Organisations that restrict marketplaces" with the five routes and the admin setting per agent. Add `rf-stack` under `## Unreleased` in CHANGELOG. Verify: the README tests for "Claude Code block" and "Project settings example" pass, and `python scripts/check-docs-voice.py` and `python scripts/check-governance.py` pass.

## 5. Installer: robotcode companion and doctor (D7)

- [x] 5.1 Add `--no-robotcode` and `--robotcode-source`. In plugin mode, Claude Code gets the upstream marketplace entry and `rf-stack` + `robotcode` merged into settings; Codex, Copilot CLI and Cursor get the printed (or, with `--yes`, run) upstream commands. Skip `rf-stack` for other agents and in file mode. Verify: installer tests for "Mirror source" and "Installer skips rf-stack outside Claude Code".
- [x] 5.2 In file mode, copy the robotcode skill and `LICENSE` only with `--robotcode-source <folder|git-url|github>` (design D7); record them in the manifest, remove them on uninstall, and without the flag print the commands that add the skill. Verify: a test against a local fixture repo covers "File mode copies the skill from a local source" with sockets blocked, `test_no_network.py` still passes ("File mode stays offline by default"), and uninstall leaves no `robotcode/` folder.
- [x] 5.3 Make `install` and `doctor` report robotcode readiness with the package-manager command (Python port of D5, sharing the fixture table with 2.2). Verify: the "Doctor reports the CLI" test passes, and `uv run pytest tests/installer -v` is green.

## 6. Antigravity support (D6)

- [x] 6.1 Run `agy plugin import` on a copy of rf-core, and record in design D6 the agy tool names its converted `PostToolUse` matchers use for edits and shell. Verify: design D6 names the edit tools, and the copy is removed with `agy plugin uninstall`.
- [x] 6.2 Generate `.antigravity-plugin/plugin.json` (`build-catalog.py`) and the agy-format root `hooks.json` (`build-agent-variants.py`) for each content plugin. Hooks run with relative paths and `RF_HOOK_AGENT=antigravity`. Verify: `agy plugin validate plugins/rf-core --strict --json` reports no error, `--check` modes pass, and `claude --plugin-dir` / `copilot --plugin-dir` still run only `hooks/hooks.json` (scenario "Other agents unaffected").
- [x] 6.3 Add the installer `antigravity` adapter: copy the assembled plugin folder (design D6) to `.agents/plugins/<plugin>/` or `~/.gemini/config/plugins/<plugin>/`, manifest-tracked. Verify: adapter tests for both scopes and uninstall; the written folder passes `agy plugin validate --strict` when `agy` is available; the "Antigravity install" scenario run live in 7.3.
- [x] 6.4 README Antigravity section (install, ported and not-ported hooks, `pluginControls`, version checked). Report the `agy plugin install` hooks-conversion bug upstream and link it in the section. Verify: `python scripts/check-docs-voice.py` passes and the section names the issue link.

## 7. Live verification across agents

Run each in a scratch project with Robot Framework in `.venv` and no robotcode, then again after the agent installed `robotcode[all]`. Record the agent version, command and observed result in `docs/ci/live-agent-checks.md`.

- [x] 7.1 Claude Code: `claude --plugin-dir plugins/rf-core -p "Quote any robotcode notice in your context"` shows the notice. `tests/live/claude_dependency.sh` passes. A task prompt ("check the arguments of Should Be Equal As Numbers, then run the suite") ends with the agent asking to install, then running the project's command. Verify: the results are recorded in the doc.
- [x] 7.2 Codex (needs the maintainer, see below): with rf-core installed from the working tree, a `codex exec` run quotes the notice. The channel itself was confirmed on 2026-11-24 with a probe (`hookSpecificOutput` seen; top-level and combined not), so a miss here points at the rf-core install or hook trust. Verify: the result is recorded in `docs/ci/live-agent-checks.md`.
- [x] 7.3 Antigravity: `robotframework-plugins install --agent antigravity --plugins rf-core --yes`, then `agy -p "Quote any robotcode notice in your context"` shows it, and `uninstall` removes the plugin. Verify: the results are recorded.
- [x] 7.4 OpenCode: install with `robotframework-plugins install --agent opencode --mode files --yes`; `opencode run` with one shell command shows the notice in the tool output; the robotcode skill is listed. Verify: the results are recorded.
- [x] 7.5 Copilot CLI: `copilot --plugin-dir plugins/rf-core -p "Create tests/a.robot with one test, then tell me any notice you received"` reports the "edit was applied" notice once. Also re-test `userPromptSubmitted` additionalContext (design D3). Verify: the results are recorded.
- [x] 7.6 Raise upstream: the missing `version` in the `robotcode` marketplace entry (blocks version ranges) at `robotcodedev/robotframework-agent-plugins`. Verify: the issue link is in design D2.
- [x] 7.7 Shorten the requirements that `openspec validate --strict` flags as over 500 characters (move detail into scenarios). Verify: `openspec validate robotcode-install-guidance --strict` reports no issues, and all checks in AGENTS.md pass.

## Commands the maintainer runs

These need a person: an interactive trust step, or root.

```bash
# 7.2 Codex: trust the plugin hooks once (interactive), then check
codex plugin marketplace add "$PWD"            # from a checkout of this branch
codex plugin add rf-core@robotframework-plugins
codex                                          # in the TUI: /hooks -> trust rf-core's hooks, then quit
cd <scratch project> && codex exec "Quote any robotcode notice in your context, or say NONE"

# Real managed-settings check (D2 risk): applies to all your sessions while present
sudo mkdir -p /etc/claude-code
echo '{"strictKnownMarketplaces":[{"source":"github","repo":"MarketSquare/robotframework-plugins"}]}' \
  | sudo tee /etc/claude-code/managed-settings.json
CLAUDE_CONFIG_DIR=/tmp/cc-ent claude plugin marketplace add robotcodedev/robotframework-agent-plugins   # expect: blocked by enterprise policy
sudo rm /etc/claude-code/managed-settings.json
```

## Workflow follow-up

- After the PR merges, archive the change with `openspec archive robotcode-install-guidance`.
