---
name: rf-setup
description: "Use first, before reading pyproject.toml, to install or fix Robot Framework and libraries (uv, pip, venv)."
license: Apache-2.0
compatibility: Requires one of uv (preferred), Python 3.10+ with venv and pip, or Poetry 1.8+; network access to PyPI. Installs robotcode[all]>=2.9 into the project environment, which the other Robot Framework skills and the rf-core hooks require.
metadata:
  author: manykarim
---

# Robot Framework Setup Skill

## When to use

Load this skill first, before reading pyproject.toml or answering from memory, when Robot Framework, a test library or its tooling has to be installed, added as a dependency or repaired:

- the project's tool: uv by default, venv + pip, or Poetry; Python version floors;
- which package a test library needs, and which skill and plugin give its post-install steps;
- a new Robot Framework project or CI setup;
- `ModuleNotFoundError` / No module named '...', `robot: command not found` after installing, externally-managed-environment, a wrong interpreter.

Not this skill: when the user asks for a test to be written or fixed, use the library skills (for example `rf-browser` in plugin `rf-web`, `rf-requests` in plugin `rf-api`), even if the library is not installed yet.

## Quick Reference

Install Robot Framework **into the project's own environment**, never into the system Python, and verify it before writing tests. Every other Robot Framework skill assumes this setup works.

Recipes verified on 2026-09-26 with uv 0.9.26, Poetry 2.4.1, pip 26, Python 3.12, Robot Framework 7.5.

## Step 1: Use the tool the project already uses

Look at the project root before installing anything:

| You find | Tool | Reference |
|---|---|---|
| `uv.lock` (or `[tool.uv]` / `[dependency-groups]` with a uv workflow) | **uv** | `references/uv.md` |
| `poetry.lock` or `[tool.poetry]` in `pyproject.toml` | **Poetry** | `references/poetry.md` |
| `requirements*.txt`, or an existing `.venv/` without a lockfile | **venv + pip** | `references/venv-pip.md` |
| Nothing (new project) | **uv** (default) | `references/uv.md` |

Don't switch a project to another tool unless the user asks. Converting `requirements.txt` to uv is shown in `references/uv.md`.

## Step 2: Pick the Python version

**Recommend Python 3.12.** It satisfies every library the plugins of this marketplace cover. Floors checked on PyPI on 2026-09-26:

| Package | Python |
|---|---|
| robotframework 7.5 | ≥ 3.8 |
| robotframework-browser 20.x, robotframework-seleniumlibrary 6.9, robotcode 2.9, robotframework-robocop 9.x | ≥ 3.10 |
| RESTinstance 1.8 | ≥ 3.11 |
| robotframework-PlatynUI (new_core pre-release) | ≥ 3.12 |

On Debian/Ubuntu, `python3.12 -m venv` needs the `python3.12-venv` package. uv avoids this by installing its own Python (`uv python install 3.12`).

## Step 3: Install (new project with uv)

```bash
uv init --bare --python 3.12          # pyproject.toml only; --python avoids requires-python >= newest
uv python pin 3.12                    # writes .python-version; without it uv may pick a newer Python
uv add robotframework                 # then the test libraries, Step 4
uv add --dev "robotcode[all]>=2.9"    # required: robotcode CLI (+ Robocop), see below
uv run robot --version                # "Robot Framework 7.5 (Python 3.12…)"; exit code 251 is normal here
uv run robotcode --version            # "robotcode, version 2.9.…"
```

Commit `pyproject.toml`, `uv.lock` and `.python-version`. On another machine or in CI: `uv sync --locked`.

venv + pip and Poetry equivalents: `references/venv-pip.md`, `references/poetry.md`.

## Required: robotcode in the project environment

The other Robot Framework skills and the rf-core validation hooks run the robotcode CLI (`robotcode doc`, `robotcode analyze code`, `robotcode results`, and `robotcode session` to drive `robotcode repl` and `robotcode robot-debug` step by step). Install it in every new or repaired setup, right after Robot Framework, with the tool the project uses. In an existing project, ask the user before installing:

| Tool (project signal) | Command |
|---|---|
| uv (`uv.lock`) | `uv add --dev "robotcode[all]>=2.9"` |
| Poetry (`poetry.lock`) | `poetry add --group dev "robotcode[all]>=2.9"` |
| PDM (`pdm.lock`) | `pdm add -dG dev "robotcode[all]>=2.9"` |
| Hatch (`[tool.hatch]`) | add `robotcode[all]>=2.9` to the test environment's `dependencies` |
| venv + pip | `pip install "robotcode[all]>=2.9"` (venv active; also add it to `requirements-dev.txt`) |
| venv made by `uv venv` (no pip) | `uv pip install --python .venv "robotcode[all]>=2.9"` |

- **`No such command 'analyze'`** (or `doc`, `results`, …), written `Error: No such command …` by robotcode 2.8 and `[ ERROR ] No such command …` by 2.9, means robotcode is installed without its extras: install `robotcode[all]` with the same command. Don't try other spellings of the command.
- **`No such command 'session'`** with `robotcode --version` at 2.8.x means robotcode is too old, not that an extra is missing: ask the user, then run the same command (it requires `robotcode[all]>=2.9` and upgrades robotcode). Don't reinstall `robotcode[all]` at 2.8.

- **Why `[all]`:** the base `robotcode` package only has `config` and `profiles`. The skills need the `runner` extra (`robot`, `discover`, `results`, `libdoc`), `analyze` (`analyze code`) and `repl` (`doc`, `repl`, `session`, `robot-debug`), and the hooks need Robocop. Only `[all]` brings all of them.
- **Why ≥ 2.9:** `robotcode session`, which drives the REPL and the debugger step by step for an agent, first ships in 2.9 (`robotcode doc` in 2.8). For an older install, run the same command again: it raises the lower bound and upgrades robotcode, with no prerelease option.
- **CI that only runs tests** can install `robotcode[runner]` instead.
- Verify with `uv run robotcode --version` and `uv run robotcode discover info` (the Python and Robot Framework it reports must be the project's).
- For how to drive robotcode (running, discovery, keyword docs, results, debugging), install the robotcode plugin from `robotcodedev/robotframework-agent-plugins` next to rf-core.

## Step 4: Add libraries

One row per library a plugin of this marketplace covers. The library's skill has the full post-install steps and their verification, in its own `install.md` reference. If that skill isn't available, suggest installing its plugin instead of answering from memory.

| Library | Install (uv form) | After installing | Skill (plugin) |
|---|---|---|---|
| Browser (Playwright) | `uv add "robotframework-browser[bb]"` | `[bb]` BrowserBatteries with `rfbrowser install`, or Node.js LTS with plain `robotframework-browser` and `rfbrowser init` | `rf-browser` (plugin `rf-web`) |
| SeleniumLibrary | `uv add robotframework-seleniumlibrary` | A browser; Selenium Manager resolves the driver | `rf-selenium` (plugin `rf-web`) |
| AppiumLibrary | `uv add robotframework-appiumlibrary` | Appium server and platform drivers via npm | `rf-appium` (plugin `rf-mobile`) |
| RequestsLibrary | `uv add robotframework-requests` | Nothing | `rf-requests` (plugin `rf-api`) |
| RESTinstance | `uv add RESTinstance` | Python ≥ 3.11 | `rf-restinstance` (plugin `rf-api`) |
| PlatynUI (preview) | `uv add "robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15"` | Dev builds only; the range opts in to them; Python ≥ 3.12 | `rf-platynui` (plugin `rf-desktop`) |

Poetry and pip forms, robotcode, and other packages: `references/libraries.md`.

## ⚠️ Never install test libraries globally

- No `sudo pip install`, no `pip install --break-system-packages`, no `pip install --user` for project dependencies.
- **Don't use `pipx`, `uvx` or `uv tool` for test libraries or robotcode.** Those create isolated environments that `robot` in the project can't import from. They are only for standalone CLIs such as `robotframework-plugins` (see `references/cli-tools.md`).
- Run tools through the project environment: `uv run …`, `poetry run …`, or `.venv/bin/python -m …` / an activated venv.

## Step 5: Verify before handing over

```bash
uv run robot --version                           # right interpreter? (poetry run … / .venv/bin/python -m robot …)
uv run robotcode discover info                   # Python, RF and robotcode actually used
uv run robot --outputdir results tests/smoke.robot           # smoke test (assets/examples/smoke.robot)
uv run robotcode analyze code tests                          # all suites parse, imports and keywords resolve
```

`robotcode analyze code` catches missing libraries, misspelled keywords and wrong arguments without running anything, and it reads `robot.toml`. Report the versions from `robotcode discover info` to the user.

## Project layout

```text
my-tests/
  pyproject.toml   uv.lock   .python-version     # or poetry.lock / requirements.txt
  robot.toml                                      # shared robot options + profiles
  tests/           resources/        libraries/   variables/
  results/                                        # output (gitignored)
```

Details and example files: `references/project-layout.md`, `assets/examples/`.

## When to Load Additional References

| Need | Reference File |
|------|----------------|
| uv: init, pin, add, lock, sync, upgrade, adopt requirements.txt | `references/uv.md` |
| venv + pip: create, activate (bash/PowerShell/cmd), requirements, pin | `references/venv-pip.md` |
| Poetry: non-package mode, groups, run, install from lock | `references/poetry.md` |
| Standalone CLIs with `uv tool` / `uvx` / `pipx` | `references/cli-tools.md` |
| Poetry/pip forms, robotcode, other packages; where each library's install steps live | `references/libraries.md` |
| Folder structure, `robot.toml`, `.gitignore` | `references/project-layout.md` |
| GitHub Actions and other CI | `references/ci.md` |
| Errors: wrong interpreter, PEP 668, old Python, PowerShell policy | `references/troubleshooting.md` |

Examples in `assets/examples/`: `pyproject.uv.toml`, `pyproject.poetry.toml`, `requirements.txt`, `robot.toml`, `gitignore.txt`, `smoke.robot`, `github-actions-robot.yml`.

## Companion Skills

| Need | Skill |
|------|-------|
| Web UI tests with Browser Library (Playwright) | `rf-browser` (plugin `rf-web`) |
| Web UI tests with SeleniumLibrary (WebDriver) | `rf-selenium` (plugin `rf-web`) |
| Mobile app tests with AppiumLibrary | `rf-appium` (plugin `rf-mobile`) |
| API tests with RequestsLibrary | `rf-requests` (plugin `rf-api`) |
| API tests with RESTinstance / JSON Schema | `rf-restinstance` (plugin `rf-api`) |
| Native desktop tests with PlatynUI | `rf-platynui` (plugin `rf-desktop`) |
| Write tests, suites, user keywords, resources and variables in Robot Framework syntax | `rf-language` |
| Write or fix a Python keyword library or listener | `rf-python-library` |

For running, discovering, keyword documentation, result analysis and debugging with the robotcode CLI, use the `robotcode` skill of the robotcode plugin (`robotcode@robotframework-agent-plugins`).
