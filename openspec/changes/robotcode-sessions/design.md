# Design

## Context

See proposal.md for the motivation. Facts that shape the approach, checked between 2026-12-06 and 2026-12-15:

- **robotcode 2.9.0 is a final release on PyPI (2026-12-14) and brings `robotcode session`.** It runs `robotcode repl` or `robotcode robot-debug` in the background:
  - `start` prints the ID;
  - `send` returns the output up to the next prompt, with exit code 0 (passed), 1 (failed, also a failed dot command), 124 (timeout) or 252 (robotcode error);
  - `stop`, `list`, `status`, `wait`, `interrupt` and `result` manage it;
  - an idle session ends after 15 minutes;
  - `robotcode --format json session send` prints `{"output", "status"}`;
  - `session restart` was removed before the release; a run is repeated with `stop` and a new `start`;
  - `.abort` and `session stop` now leave an `output.xml` that `robotcode results` can read.
- **Where sessions can't run** (robotcode guide `/guides/cli/sessions/`): with a sandbox for each command (Codex by default, Claude Code and Copilot CLI when turned on), `session start` exits 252 and says why. The guide says Claude Code and Copilot CLI "have to find another way"; the robotcode plugin's skill says "work out another way yourself".
- **What worked live against a GTK3 app with PlatynUI 0.14.0.dev26:**
  - a whole `FOR … END` block as one `send`;
  - `.kw` and `.save`;
  - `platynui-cli` reading the tree while a session was open;
  - a debug session paused by `--break-on-exception` that accepted `Query` and `.where`.
- **The robotcode plugin 2.9.0** (`main` of `robotcodedev/robotframework-agent-plugins`, `metadata.version: "2.9.0"`) teaches sessions: when to use them, quoting, exit codes, the per-command sandbox limit. Its upstream guidance: read the results of the last run first; for a test that exists, use the debugger, not the REPL.
- **robotcode 2.9.0 output changes that our code reads** (checked with 2.9.0 installed):
  - `robotcode nosuch` prints `[ ERROR ] No such command 'nosuch'.` (exit code 2); 2.8 printed `Error: No such command 'nosuch'.`;
  - `robotcode analyze code` reports failed imports as `LibraryNotFound`, `ResourceNotFound`, `VariablesNotFound` or `…ImportFailed`; the message still starts with `Importing library '…' failed`;
  - inline Python in import paths is no longer evaluated by the analysis: `VariableNeedsPythonEvaluation` (a warning).
- **Current state of the repository:**
  - `uv.lock` pins robotcode 2.8.0; CI's pip lines (`>=2.8`) now install 2.9.0;
  - `>=2.8` or "2.8 or later" appears in about 50 tracked files (skills' `compatibility`, rf-setup recipes and examples, `_install_advice.mjs` and its fixture, `ROBOTCODE_MIN`, READMEs, installer assets, tests);
  - `rf-debug-expert.md:52` runs a bare `robotcode robot-debug -bl …`;
  - every robotcode.io link in the repository returns 200, including `/guides/cli/sessions/`.
- **PlatynUI on PyPI:** `robotframework-PlatynUI` 0.14 exists only as dev builds (`dev17` to `dev93` as of 2026-12-15); its latest final release is 0.9.2 without `PlatynUI.BareMetal`. Old dev builds are deleted, not yanked (`0.12.0.dev330`). Each build pins `platynui-native` and its extras (`platynui-cli`, `platynui-inspector`) to the same dev version, and those packages have only dev releases.
- **Open PRs:** PR #53 (another contributor) pins PlatynUI `0.14.0.dev66` in CI and renames `Get Attribute` to `Get Attribute Value`. PR #52's branch has the same rename with `dev26` in commit `2585407`. PR #52 is open, and its `robotcode-install-guidance` change is complete but not archived.

## Goals / Non-Goals

**Goals:**
- Every step-by-step instruction in shipped content works for an agent that can't write to a running process.
- The repository, its lock and its CI run the robotcode version the texts teach.
- Hooks and the eval harness read robotcode 2.9's output correctly.
- A deleted PlatynUI dev build doesn't break users or CI.

**Non-Goals:**
- Copying the robotcode plugin's session reference into our skills.
- A session wrapper of our own. Any helper here calls `robotcode session`.
- Session guidance in the Browser, Selenium, Appium and API skills beyond what the shared rules require. Their library-specific session traps can follow as found.
- Markdown suites (`.robot.md`, Robot Framework 7.5.1+) and the size of the skill listing: separate changes.
- Changing the installer or the marketplace manifests.

## Decisions

### D1: The floor is robotcode 2.9

**Decision:** every user-facing install command, `compatibility` field, README, hook minimum (`ROBOTCODE_MIN = "2.9"`), install advice and test states `robotcode[all]>=2.9`, in one sweep. A project still on 2.8 is reported as older than the floor, with the upgrade command; the edit-time `analyze` check keeps running on 2.8, because it works there.

**Version comparison:** the hooks compare only the release segments (major, minor, patch), each read as its leading integer, so `2.9.0`, `2.9.0.dev264` and `2.9.0-dev.264` all meet the 2.9 floor (a 2.9.0 dev build already has `robotcode session`), `2.10.0` and `2.10.0-dev.1` meet it, and `2.8.9` doesn't. Install commands still say `>=2.9`, which installers resolve to final releases.

**Why:** 2.9.0 is final, so no prerelease handling is needed, and sessions are what the subagents and skills now rely on.

**Alternative:** keep `>=2.8` and say that sessions need 2.9. Rejected: two floors in the texts, and `rf-debug-expert` would fall back to piped input on every 2.8 project without the user hearing why.

### D2: Lock and CI on 2.9

**Decision:** `pyproject.toml` requires `robotcode[all]>=2.9`, `uv lock` moves the lock to 2.9.0, and CI's pip lines install `robotcode[all]>=2.9`. CI adds a smoke step: `robotcode session start repl`, `send 'Log    ok'`, `stop`.

The smoke step stops its session in a shell `trap … EXIT` and runs each command with a timeout, so a failed `send` can't leave a background session holding the job open.

**Why:** with the lock on 2.8.0 and CI on 2.9.0, a check can pass locally and fail in CI. No prerelease setting is needed.

### D3: The fallback is piped input, written once per text

**Decision:** each text that teaches a session gives, in one short paragraph, the fallback for agents whose commands each run in a sandbox of their own and for a project on robotcode 2.8 until the user upgrades: a fixed command sequence piped into `robotcode robot-debug` or `robotcode repl`, ending in a resuming command (`.continue`, `.detach`, `.abort`), with the exit code as the result. The sandbox case is recognised by `session start` exiting 252 with a reason, or by the next command finding no open session; the old-version case by `No such command 'session'` in either error form.

The sequence ends in `.abort` (or `.continue`), and the command gets a timeout where the shell has one (`timeout 120 …` on Linux), because a breakpoint that is never reached or a keyword that blocks would otherwise keep the pipe waiting. On Windows the input comes from a PowerShell here-string (`@'…'@ | robotcode robot-debug …`), not `printf`.

**Why:** it works in every agent, including Claude Code with its sandbox on, where the upstream guidance gives no concrete way. We also offer it upstream (task group 7: [robotcodedev/robotframework-agent-plugins#3](https://github.com/robotcodedev/robotframework-agent-plugins/issues/3)). This is the one generic robotcode trap our texts keep (see the `robotcode traps are handed upstream` delta), until the robotcode plugin documents a fallback.

**Not chosen:** a FIFO-fed background REPL. It worked in the probe, but the robotcode skill tells agents not to use it, and in a per-command sandbox it can't outlive its command either.

### D4: A lint test for bare interactive commands

**Decision:** a repository test scans every line of the shipped skills, subagents and their generated variants for `robotcode repl`, `robotcode robot-debug` or `robotcode run-debug`, also behind a runner prefix (`uv run`, `poetry run`, `hatch run`, `pdm run`). `robotcode session start repl|debug` doesn't match these words, so sessions pass. A match is accepted when:
- its input comes from a pipe or redirection (`|`, `<`, `<<`) on the same line;
- it sits in a sentence with a warning word ("never", "don't", "not");
- it sits in a table cell or sentence that names the command without telling the agent to run it bare (for example "`robotcode robot-debug`, through a session").

Everything else fails with the file and line. The same test fails on `session restart`, which robotcode 2.9.0 doesn't have.

**Alternative:** review only. It already missed the bug once.

### D5: rf-platynui gets a `live-session.md` reference

**Decision:**
- **SKILL.md** keeps a short "Discover first" section before the keyword reference (spec: Discover the live tree before writing selectors) and a short "Live session" section that links `references/live-session.md`.
- **`references/live-session.md`** holds the loop, the sandbox advice (Xvfb + `dbus-run-session` + `at-spi-bus-launcher`, `GDK_BACKEND=x11`, `WAYLAND_DISPLAY` unset), the debug pause, and the PlatynUI traps with versions. On robotcode 2.9 a variable typed alone (`${node}`) shows its value, which replaces printing `Query` results in a log line.
- **Linux AT-SPI facts** go into `locators-and-queries.md` (roles, attributes) and `cli-and-inspector.md` (`window --list`).

**Why:** the size budget of SKILL.md; the loop is needed only for live work.

The skill-C variant from the experiment is the starting text for "Discover first". It had the best Haiku results: about 75 s against about 98 s, and no full snapshots.

### D6: robotcode 2.9 output is matched in both forms

**Decision:**
- The `No such command` patterns (the hint in `rf_error_hints.mjs`, the rf-setup advice, the hooks README) match `(?:Error:|\[ ERROR \]) No such command '…'` and include `session`. For `session` the hint says to upgrade robotcode to 2.9, not to install an extra.
- The eval scoring counts a diagnostic as a failed import when its code is `DataError` with a message starting `Importing `, or one of `LibraryNotFound`, `ResourceNotFound`, `VariablesNotFound`, `LibraryImportFailed`, `ResourceImportFailed`, `VariablesImportFailed`, `ImportContainsErrors`. Recorded on 2.9.0 (task 2.2): a library or variables file that raises while it is imported is `ImportContainsErrors`, as on 2.8, where the scoring ignored it; on 2.9.0 the scoring also ignored a missing library, which the existing test `test_library_that_does_not_install_is_unresolved` caught.
- For `session`, one hint covers both causes: robotcode older than 2.9 (`Error:` form), or 2.9 without the `repl` extra (`[ ERROR ]` form); both are fixed by `robotcode[all]>=2.9`.
- The hint fires only when the Bash command ran `robotcode` or the output contains `Usage: robotcode`, so other Click-based tools that print `No such command` don't get it.
- `_python_env.mjs` and `validate_robot.mjs` are checked for any other reading of `No such command`.
- The eval scoring's mapping is checked against every diagnostic code robotcode 2.9.0 emits for argument, import, variable and syntax errors, and `VariableNeedsPythonEvaluation` (a warning) is counted as neither.
- The test fixtures get 2.9.0 samples next to the 2.8 ones, so both forms stay covered.

**Why:** users upgrade at different times; matching both costs one alternation.

### D7: PlatynUI as a range with a dev lower bound

**Decision:** shipped install commands, `pyproject.toml`, CI and the eval fixture require `robotframework-PlatynUI>=0.14.0.dev26,<0.15`, with `[cli]` where the CLI is needed (`[inspector]` for the inspector). The texts name the builds they were verified on (`dev26` to the newest checked) instead of one pin. The warning that an install without a version gets 0.9.2 without `BareMetal` stays.

**Why:**
- the `.dev26` in the lower bound is the prerelease opt-in, for PlatynUI only, in pip and in uv. uv also takes `platynui-native` and `platynui-cli` as dev builds without a flag, because they have no final release (checked: `uv pip compile` and `pip install --dry-run` resolve `dev93`, and no other package comes as a prerelease);
- a deleted or yanked build is skipped, and the newest build in the range is used;
- `<0.15` also excludes `0.15.0.devN` (PEP 440), so an API break in 0.15 doesn't reach users; 0.14.0 final, when it comes, wins over its dev builds;
- `uv.lock` keeps the repository reproducible, and CI's pip line gets the newest build, so `check-skill-keywords --require-all` and the rf-desktop tests catch an API change early;
- Poetry 2.4 resolves the same range to `dev93` without `allow-prereleases` (checked).

**Alternatives:**
- Exact pin (`==0.14.0.devN`): breaks when the build is deleted (PR #53).
- `--prerelease allow`: allows prereleases of every dependency in the project.

## Risks / Trade-offs

- **[PlatynUI deletes the build `uv.lock` pins]** → `uv sync --locked` then fails for contributors and any job that uses the lock. The fix is `uv lock --upgrade-package robotframework-PlatynUI`, which CONTRIBUTING.md names; CI's pip lines aren't affected.
- **[robotcode 2.9.0 changed more diagnostic codes than the import codes]** → Task 2.2 audits every code 2.9.0 emits against the eval scoring before relying on it.
- **[Leftover sessions]** → Every text stops its sessions; `live-session.md` and `rf-debug-expert` name `robotcode session list` and `stop --project` for cleanup after an interrupted task.
- **[Output files from live sessions]** → Debug sessions in our texts pass `--output NONE --log NONE --report NONE`, so `.abort` and `stop` don't leave an `output.xml` with embedded desktop screenshots in the project.
- **[Eval trigger baselines name `robotcode--v2.8.0`]** → `plugins/*/evals/baselines/` are committed by a maintainer from the skill-evaluation artifact (AGENTS.md), so this change leaves them; the next baseline refresh records 2.9.0.

- **[A new PlatynUI dev build changes the keyword surface]** → CI installs the newest build in the range; `check-skill-keywords --require-all` and the rf-desktop tests fail on a missing or renamed keyword, and the floor or the texts move in a follow-up PR.
- **[Sessions don't work in an agent's per-command sandbox]** → Every text gives the piped fallback (D3). Codex can drive a terminal directly, which the robotcode plugin covers.
- **[Users on robotcode 2.8]** → The environment report names the upgrade; the edit-time check keeps working; the fallback covers debugging until they upgrade.
- **[Agents drive the user's real desktop]** → `live-session.md` recommends a separate X11 display unless the user asks otherwise. On GNOME Wayland, input is refused anyway.
- **[Spec conflicts with the unarchived `robotcode-install-guidance`]** → Archive that change first. This change modifies only the documented-prerequisite requirement of `robotcode-prerequisite` and adds requirements next to that change's hook requirements.
- **[PR #53 and PR #52 conflict on the same PlatynUI lines]** → Merge #53 first; rebase #52 and keep only what #53 lacks; D7 then replaces both exact pins.

## Migration Plan

1. Merge PR #53. Rebase PR #52 onto it, merge it, and archive `robotcode-install-guidance`.
2. Implement this change on a branch from `main`, or stacked on PR #52's branch while that PR is open; ship it in the next minor release. Users on robotcode 2.8 see the upgrade line in the environment report and keep working through the fallback until they upgrade.
3. Rollback is reverting the PR; the floor and the lock go back with it.

## Open Questions

None. The robotcode guide has a sessions page (`https://robotcode.io/guides/cli/sessions/`), which the `AGENTS.md` row links.
