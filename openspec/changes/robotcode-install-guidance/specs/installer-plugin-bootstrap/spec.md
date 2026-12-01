# Spec Delta

## ADDED Requirements

### Requirement: Installer sets up the robotcode companion in plugin mode

In plugin mode, `robotframework-plugins install` SHALL register the `robotframework-agent-plugins` marketplace and enable `robotcode@robotframework-agent-plugins` next to the Robot Framework plugins, unless `--no-robotcode` is given. Only for Claude Code SHALL it also enable `rf-stack`. With `--robotcode-source <folder|git-url>` it SHALL register that mirror instead of GitHub.

#### Scenario: Claude Code
- **WHEN** `install --agent claude-code --mode plugin --yes` runs in a project
- **THEN** `.claude/settings.json` registers both marketplaces and enables `rf-stack@robotframework-plugins` and `robotcode@robotframework-agent-plugins`

#### Scenario: Copilot CLI
- **WHEN** `install --agent copilot --mode plugin --yes` runs
- **THEN** both settings files enable `robotcode@robotframework-agent-plugins` and neither enables `rf-stack`

#### Scenario: Codex and Cursor
- **WHEN** plugin mode runs for Codex or Cursor
- **THEN** Codex gets `codex plugin marketplace add robotcodedev/robotframework-agent-plugins` and `codex plugin add robotcode@robotframework-agent-plugins` (run with `--yes`), and Cursor gets the steps printed

#### Scenario: Mirror source
- **WHEN** `--robotcode-source https://git.example.com/mirror/robotframework-agent-plugins` is given in plugin mode for Claude Code
- **THEN** the `robotframework-agent-plugins` entry in `.claude/settings.json` uses that git URL

#### Scenario: Opt out
- **WHEN** `--no-robotcode` is given
- **THEN** no settings file names `robotframework-agent-plugins`, `robotcode` or `rf-stack`

### Requirement: File mode copies the robotcode skill only from a named source

In file mode, the installer SHALL copy the `robotcode` skill, with its `LICENSE`, only when `--robotcode-source` names a local folder, a git URL or `github`, and SHALL record it in the manifest so that `uninstall` removes it. Without the flag, file mode SHALL make no network call and SHALL print the commands that add the skill.

#### Scenario: File mode copies the skill from a local source
- **WHEN** `robotframework-plugins install --agent opencode --mode files --robotcode-source <clone of robotframework-agent-plugins> --yes` runs
- **THEN** the opencode skills directory holds `robotcode/SKILL.md` with its `LICENSE`, the manifest records it, `uninstall` removes it, and no network call is made

#### Scenario: File mode stays offline by default
- **WHEN** `robotframework-plugins install --agent opencode --mode files --yes` runs with every network connection refused
- **THEN** the install succeeds without the robotcode skill and prints the commands that add it

#### Scenario: Remote sources download on request
- **WHEN** `--robotcode-source github` is given
- **THEN** the skill comes from the archive of the upstream tag `robotcode--v<version>`, and only `plugins/robotcode/` is extracted

### Requirement: Installer reports robotcode readiness

The installer SHALL NOT install the robotcode CLI. `install` (project scope) and `doctor` SHALL report whether `robotcode[all]>=2.8` is ready in the project environment and print the install command for the project's package manager.

#### Scenario: Doctor reports the CLI
- **WHEN** `robotframework-plugins doctor` runs in a uv project without robotcode
- **THEN** it reports robotcode as missing and prints `uv add --dev "robotcode[all]>=2.8"`

### Requirement: Installer supports Antigravity

The installer SHALL have an `antigravity` agent that copies each selected plugin as an Antigravity plugin folder, `<project>/.agents/plugins/<plugin>/` or `~/.gemini/config/plugins/<plugin>/`, with its subagents in Antigravity's format, recorded in the manifest. It SHALL need no `agy` on PATH.

#### Scenario: Antigravity install
- **WHEN** `robotframework-plugins install --agent antigravity --plugins rf-core --yes` runs in a project
- **THEN** `.agents/plugins/rf-core/` passes `agy plugin validate --strict` with 4 skills, 3 subagents and 1 hook, a new `agy` session there receives the robotcode notice and lists the `rf-` subagents, and `uninstall` removes the folder
