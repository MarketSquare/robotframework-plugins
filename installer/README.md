# robotframework-plugins

Installs the Robot Framework plugins (skills, subagents and hooks for coding agents) into the folders each agent reads, for eight agents:

| Agent | What it gets |
|---|---|
| Claude Code | skills, subagents, hooks |
| GitHub Copilot (CLI and VS Code) | skills, subagents, hooks |
| OpenAI Codex | skills, TOML subagents, hooks (after you trust them with `/hooks`) |
| Cursor | skills, subagents, hooks |
| OpenCode | skills, subagents; edit validation, error hints and the environment report through its JS plugin |
| Project Goose | skills, plus the subagents folded into `.goosehints` |
| Claude Desktop | one upload-ready ZIP per skill (Customize → Skills → Upload a skill) |
| Antigravity CLI | a plugin folder (`.agents/plugins/` or `~/.gemini/config/plugins/`): skills, subagents, the environment report and prompt routing |

This package was called `rf-agentskills` up to 0.8.0. That name now forwards here.

## Install

Run it without installing anything first:

```bash
uvx robotframework-plugins install        # or: pipx run robotframework-plugins install
```

In a terminal, `install` asks which agents to set up, with the ones found on your machine already selected. It installs `rf-core` plus the plugins for the libraries your `pyproject.toml` or `requirements*.txt` declares, into the current project.

### Choose the plugins

```bash
robotframework-plugins catalog                         # what's available, with tiers and versions
robotframework-plugins install --plugins rf-core,rf-web
robotframework-plugins install --plugins all           # every verified plugin
```

On an upgrade, `install` keeps the plugins that cover what's already installed and adds the ones your project now declares. Narrow the set with `--plugins`; the summary lists the skills and plugins it removed.

### Without prompts (CI, scripts)

No prompt appears when you pass an explicit selection, `--yes`, or when stdin isn't a terminal:

```bash
robotframework-plugins install --agents claude-code,cursor   # explicit list
robotframework-plugins install --agents all                  # every known agent
robotframework-plugins install --agents detected --yes       # only the agents found here
robotframework-plugins install --agent claude-code           # one agent
```

`--agents none` does nothing. With no agent found and no selection, the command exits non-zero and lists the valid agents.

### Project or user scope

Installs go into the current project by default (for example `./.claude/`), so they can be reviewed and committed. Use `--scope user` to install for every project under your home directory:

```bash
robotframework-plugins install --agents all                  # into ./<agent folders>
robotframework-plugins install --agents all --scope user     # into ~/<agent folders>
```

The installer records what it wrote in `<project>/.rf-agentskills/` (or a per-user data folder for user scope), so `uninstall` removes exactly its own files.

### Marketplace settings instead of files

For agents with a plugin marketplace, `--mode plugin` writes the marketplace settings instead of copying files, so updates come through the agent:

```bash
robotframework-plugins install --agent claude-code --mode plugin
robotframework-plugins install --agent claude-code --mode plugin --ref v5.1.0   # pin a release
```

### The robotcode plugin or skill

The plugins build on the RobotCode project's `robotcode` plugin, which teaches the agent the robotcode CLI. In plugin mode the installer adds it too: it registers the `robotframework-agent-plugins` marketplace and enables `robotcode@robotframework-agent-plugins` (Claude Code also gets `rf-stack`, which installs `rf-core` and `robotcode` together). Codex gets the two extra `codex plugin` commands, Cursor the steps. `--no-robotcode` leaves it out.

File-mode installs make no network call, so they copy the robotcode skill only when you say where it comes from:

```bash
git clone --depth 1 --branch robotcode--v2.8.0 https://github.com/robotcodedev/robotframework-agent-plugins
robotframework-plugins install --agent opencode --robotcode-source ./robotframework-agent-plugins   # a local clone: no network
robotframework-plugins install --agent opencode --robotcode-source https://git.example.com/mirror/robotframework-agent-plugins
robotframework-plugins install --agent opencode --robotcode-source github                          # downloads the tag's archive
```

The skill keeps its `LICENSE`, is recorded like the other files, and `uninstall` removes it. A later install without the flag leaves it as it is. In plugin mode, `--robotcode-source` with a folder or a git URL registers that internal mirror instead of GitHub.

### Upgrading

Run `install` again with the same agent and scope. Files the previous install wrote that the new version no longer ships are removed when you haven't changed them; files you changed are kept and reported. `--dry-run` shows them as `remove` and `keep` rows first. An install made by `rf-agentskills` 0.8.0 or earlier is moved to the new layout the same way.

### Pre-releases

Pre-releases need an opt-in: `pipx install --pip-args=--pre robotframework-plugins`, `uv tool install --prerelease allow robotframework-plugins`, or an exact pin such as `robotframework-plugins==2026.12.0rc1`. If uv or pip can't find a release published the same day, refresh the index cache: `uv cache clean robotframework-plugins` or `pip install --no-cache-dir`.

## Commands

```
robotframework-plugins install   [--agents all|none|detected|<csv> | --agent <name> | --all]
                                 [--plugins <csv>|all] [--scope project|user] [--project DIR]
                                 [--mode files|plugin] [--ref TAG] [--what skills,agents,hooks]
                                 [--no-robotcode] [--robotcode-source DIR|GIT-URL|github]
                                 [--yes] [--no-input] [--dry-run] [--force]
robotframework-plugins uninstall --agent <name> [--scope project|user] [--project DIR]
robotframework-plugins catalog   [--json]   # the plugins this version bundles
robotframework-plugins list                 # what's installed where
robotframework-plugins targets              # which agents are found on this machine
robotframework-plugins doctor               # what works and what needs your attention
robotframework-plugins version              # the release version and the bundled plugins
```

## Python API

Other tools can depend on `robotframework-plugins` and read the plugins it bundles, for example to serve the official skills from an MCP server. The public module is `robotframework_plugins.bundle`:

| Name | What it gives you |
|---|---|
| `CATALOG_FORMAT` | The catalogue format, `1`. Check it at runtime. |
| `catalog()` | The bundled plugins (active and deprecated): `name`, `version`, `status`, `tier`, `summary`, `libraries` (`name`, `package`, `versions`, and `skills`: the plugin's skills that cover the library; absent means all of them), `robotframework`, `dependencies`, and `bundle` and `bundled` (always `false` and `[]` since 5.0.0, which removed the only bundle; kept while `CATALOG_FORMAT` is 1). A new list on each call. |
| `skills_dirs()` | `{plugin: Path}` of each active plugin's `skills/` folder, `rf-core` first. The folders exist for the life of the process. |
| `fetch(ref="stable", *, source=None, token=None)` | The same for a branch, tag or commit of this repository: a `Snapshot` with `ref`, `commit`, `catalog_format`, `catalog()` and `skills_dirs()`. `source` and `token` are for mirrors (see below). Raises `FetchError` on any failure. |

```python
from packaging.specifiers import SpecifierSet
from robotframework_plugins import bundle

assert bundle.CATALOG_FORMAT == 1

# Which plugins match the libraries a project has installed?
installed = {"robotframework-browser": "20.1.0"}
for plugin in bundle.catalog():
    for lib in plugin["libraries"]:
        if lib["package"] in installed:
            print(plugin["name"], lib["name"], lib.get("skills", "all skills"),
                  installed[lib["package"]] in SpecifierSet(lib["versions"]))

# Skill folders, each holding <skill>/SKILL.md and references/
skills = bundle.skills_dirs()

# Optional: newer content from GitHub, with the bundled copy as the fallback
try:
    skills = bundle.fetch("main").skills_dirs()
except bundle.FetchError:
    pass
```

**Compatibility.** The names above are public. Removing or renaming one, or removing or changing the meaning of a listed catalogue field, bumps `CATALOG_FORMAT` and is named in the [changelog](https://github.com/MarketSquare/robotframework-plugins/blob/main/CHANGELOG.md). New fields and new plugins don't. The skill folder layout (`<skills dir>/<skill>/SKILL.md`, with `references/` and other files next to it) follows the [Agent Skills format](https://agentskills.io) and is part of the contract. The package follows semantic versioning, so pin a major range such as `robotframework-plugins>=5,<6` and check `CATALOG_FORMAT` at runtime. Everything else in the package, including `robotframework_plugins._assets`, is private and can change in any release.

**`fetch()` and the network.** `fetch()` is the only part of the API that uses the network, and only when you call it: importing the module, `catalog()` and `skills_dirs()` read the installed package. It resolves the ref to a commit on GitHub, downloads that commit's archive once, checks it (only plain files and folders, no paths outside the snapshot, a valid `catalog.yaml` and `plugin.json` for every plugin), and keeps it in `~/.cache/robotframework-plugins/snapshots/<commit>/` (`%LOCALAPPDATA%` on Windows; `cache_dir=` changes it). A commit SHA that is already cached needs no network. Nothing in a snapshot is run.

**Snapshots and the catalogue format.** A snapshot records the catalogue format it was built with (`Snapshot.catalog_format`, and `catalog_format` and `built_by` in its `snapshot.json`). `fetch()` only returns snapshots in the running package's `CATALOG_FORMAT`: a cached snapshot in another format, or from before this was recorded, is downloaded and built again, once.

**Company networks: mirror, token, proxy.** `fetch()` works through GitHub Enterprise or an artifact manager's GitHub remote (Artifactory, Nexus) and with a token:

| Setting | Argument | Environment variable | Default |
|---|---|---|---|
| Source: base URL of a GitHub-compatible API | `source=` | `ROBOTFRAMEWORK_PLUGINS_SOURCE` | `https://api.github.com` |
| Token, sent as `Authorization: Bearer …` | `token=` | `ROBOTFRAMEWORK_PLUGINS_TOKEN`, then `GITHUB_TOKEN` with the default source only | none |

```python
bundle.fetch("stable", source="https://ghe.example.com/api/v3")
```

- **What the source must serve:** the GitHub REST paths `/repos/MarketSquare/robotframework-plugins/commits/<ref>` and `/repos/MarketSquare/robotframework-plugins/tarball/<sha>`. GitHub Enterprise and the GitHub remotes of artifact managers do.
- **Where the token goes:** only to the source's own host. It is not passed on to a host the source redirects to, and never sent over plain `http://`, except to the local machine.
- **Why a token helps:** without one, GitHub allows 60 API calls an hour per IP address, which developers behind one company address share. With one, the limit is 5,000. `token=""` sends no token, even if a variable is set.
- **Proxy:** `HTTPS_PROXY` and `NO_PROXY` are honoured.
- **Company CA:** if the proxy re-signs TLS with a company CA, point `SSL_CERT_FILE` to a bundle that includes it, or install `truststore` and call `truststore.inject_into_ssl()` to use the system's store.

Choose the ref deliberately:

- `stable` holds the latest release; every release moves it. If it is ever missing, `fetch()` raises `FetchError: ref 'stable' not found …`, and the message names the alternatives: a release tag such as `v5.0.0`, or `main`.
- A release tag such as `v5.0.0` never moves: every plugin at that release.
- `main` holds everything merged: reviewed and checked by CI, but not released. The version there can be ahead of any release, the full evaluations run later, and a change can still be reverted. Skills ship scripts that agents run, so serve `main` only where that is acceptable, and report `Snapshot.commit` so you know what you served.

## No telemetry

The installer sends nothing anywhere. It only touches the network for the marketplace and package operations you ask for, and for `--robotcode-source` with a git URL or `github`. The `bundle.fetch()` function of the Python API downloads from GitHub, or the source you configure, only when a program calls it; the installer's commands never do.

## More

The plugins, their tiers and the per-agent marketplace steps are described in the [repository README](https://github.com/MarketSquare/robotframework-plugins#readme). Every release, with what changed: [CHANGELOG.md](https://github.com/MarketSquare/robotframework-plugins/blob/main/CHANGELOG.md). How releases are made: [RELEASING.md](https://github.com/MarketSquare/robotframework-plugins/blob/main/RELEASING.md).
