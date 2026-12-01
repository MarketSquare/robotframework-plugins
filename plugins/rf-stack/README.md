# rf-stack plugin

One install for Claude Code that brings `rf-core` and the RobotCode project's [`robotcode` plugin](https://github.com/robotcodedev/robotframework-agent-plugins), which teaches the agent the robotcode CLI. The plugin has no skills, subagents or hooks of its own.

## Install

Add both marketplaces, then install `rf-stack` and the technology plugins you need:

```bash
claude plugin marketplace add MarketSquare/robotframework-plugins
claude plugin marketplace add robotcodedev/robotframework-agent-plugins
claude plugin install rf-stack@robotframework-plugins   # brings rf-core and robotcode
claude plugin install rf-web@robotframework-plugins
```

Claude Code installs dependencies, but it doesn't add a marketplace for you. If you install `rf-stack` before you add `robotframework-agent-plugins`, `rf-core` still works and `rf-stack` reports that `robotcode@robotframework-agent-plugins` is missing. Adding the marketplace afterwards installs it.

## If your organisation blocks the robotcode marketplace

Install `rf-core` and the technology plugins directly instead; they don't depend on anything outside this marketplace. The [repository README](https://github.com/MarketSquare/robotframework-plugins#organisations-that-restrict-marketplaces) lists the other ways to get the robotcode skill: an allowlist entry, an internal mirror, or a plain skill folder.

## Other agents

Copilot CLI, VS Code, Codex, Cursor, OpenCode and Antigravity don't install plugin dependencies. Install `rf-core` and the `robotcode` plugin there one by one; the repository README has the commands per agent.
