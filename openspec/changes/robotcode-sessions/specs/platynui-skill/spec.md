# Spec Delta

## MODIFIED Requirements

### Requirement: Skill documents CLI tooling and platform setup

The skill SHALL document the `platynui-cli` / `platynui-inspector` locator-development loop and the platform runtime requirements (Linux AT-SPI2, X11 vs Wayland, the mock provider). It SHALL install the CLI into the project environment through the library's extra, `robotframework-PlatynUI[cli]` (and `[inspector]` for the inspector), with the same version range as the library, so that the CLI version matches the library version.

#### Scenario: CLI loop documented
- **WHEN** the CLI reference is read
- **THEN** it shows the core `platynui-cli` commands for developing/debugging locators (e.g. `query`, `snapshot`, `highlight`)

#### Scenario: CLI installed with the library extra
- **WHEN** the install guidance in SKILL.md, `references/install.md`, `references/platform-setup.md` and `references/cli-and-inspector.md` is read
- **THEN** the CLI is installed as `robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15` in the project environment, and `uv tool install … platynui-cli` appears only as an alternative for use outside a project

#### Scenario: Platform requirements documented
- **WHEN** the platform-setup reference is read
- **THEN** it states that Linux requires a running AT-SPI2 bus, recommends X11 (or XWayland) over a pure Wayland session and explains why, and describes the mock provider as the deterministic/display-less path

### Requirement: Skill targets new_core PlatynUI.BareMetal only

The skill SHALL document the `new_core` branch's `Library    PlatynUI.BareMetal` keyword surface, and SHALL NOT present the high-level `PlatynUI` library or the older PyPI `PlatynUI` keyword surface as usable.

#### Scenario: BareMetal is the documented import
- **WHEN** the SKILL.md Library Import section is read
- **THEN** it specifies `Library    PlatynUI.BareMetal` (with its import arguments such as `use_mock` and `auto_activate`)
- **AND** it states that the high-level `PlatynUI` library is a not-yet-implemented placeholder

#### Scenario: Preview status is disclosed
- **WHEN** the skill's status/installation guidance is read
- **THEN** it states that PlatynUI `new_core` is preview/unreleased and published only as dev builds, installed with the range `>=0.14.0.dev26,<0.15` (whose dev lower bound opts in to them), needs Python 3.12+, and that the older released PyPI surface differs

## ADDED Requirements

### Requirement: Discover the live tree before writing selectors

SKILL.md SHALL tell the agent, before the keyword reference, to read the running application's tree before it writes a selector: a compact `platynui-cli snapshot "<app-or-window xpath>" --no-attrs` for the structure, then `platynui-cli query "<xpath>/@*"` for one element's attributes. It SHALL warn against a full `snapshot` with attributes, which prints tens of kilobytes for a small window.

#### Scenario: Discovery section present
- **WHEN** SKILL.md is read up to the Core Keywords Quick Reference
- **THEN** it contains the `snapshot … --no-attrs` and `query "<xpath>/@*"` commands and the warning about a full snapshot

#### Scenario: No guessed attribute names
- **WHEN** the discovery section is read
- **THEN** it says to read the attribute list with `query "<xpath>/@*"` instead of trying attribute names one by one, because every wrong name waits for the query timeout

#### Scenario: Discovery without the CLI
- **WHEN** `platynui-cli` is not installed
- **THEN** the skill names the fallback: `Query` and `Get Attribute Value` in a `robotcode session` REPL, not throwaway `.robot` files

### Requirement: Live-session loop for desktop applications

The skill SHALL describe how an agent works against a running desktop application step by step:
- read the tree with `platynui-cli`;
- act and check one keyword at a time in a `robotcode session start repl` session that imports `PlatynUI.BareMetal`;
- save the working steps with `.save`;
- on a failing test, pause with `robotcode session start debug --break-on-exception` and look at the live UI;
- stop every session at the end.

#### Scenario: Loop documented with commands
- **WHEN** the live-session section (in SKILL.md or a reference it links) is read
- **THEN** it shows `robotcode session start repl`, a `robotcode session send` with a PlatynUI keyword, a `platynui-cli query` between two sends, `.save`, `robotcode session start debug --break-on-exception`, and `robotcode session stop`

#### Scenario: The application outlives the session
- **WHEN** the live-session section is read
- **THEN** it says that the desktop application keeps running between sessions and steps, so where a session can't run (a per-command sandbox, or robotcode older than 2.9) a piped `robotcode repl` call per step works, with only Robot Framework state (variables, `Set Root`, query settings) lost between calls

#### Scenario: Debug pause shows the live UI
- **WHEN** a test fails on a wrong locator and the agent follows the section
- **THEN** it starts a debug session that pauses at the failing keyword, reads the real names with `platynui-cli query` or `Query` while paused, and ends the session with `robotcode session stop`

#### Scenario: Agent works on the real desktop
- **WHEN** the section is read
- **THEN** it says that input keywords click and type on the user's real desktop, and recommends a separate X11 display (Xvfb, a VM or a container) unless the user asked to drive their own desktop

### Requirement: PlatynUI traps in a session are documented

The skill SHALL list the PlatynUI-specific traps observed in sessions, each with the robotcode and PlatynUI versions it was observed on:
- `Query` returns `UiNode(runtime_id=…)` values that show neither role nor name;
- `Take Screenshot` takes `filename=EMBED` as a named argument;
- `Set Query Settings` takes a dict (`{'timeout': 2}`), not `timeout=2`.

#### Scenario: Opaque Query output
- **WHEN** the traps are read
- **THEN** they say to read names with `Get Attribute Value    <node>    Name` or `platynui-cli query "<xpath>/@Name"`, and that a variable typed alone in a robotcode 2.9 session (`${node}`) shows its value but still not the role or name

#### Scenario: Named arguments
- **WHEN** the traps are read
- **THEN** they show `Take Screenshot    filename=EMBED` and `Set Query Settings    {'timeout': 2}`, and say that the positional form is read as a selector or fails with a TypeError

### Requirement: Linux AT-SPI roles and attributes are stated correctly

The skill SHALL NOT present Windows UIA roles or attributes as cross-platform where Linux AT-SPI differs. On Linux (GTK) it SHALL state:
- top-level windows have the role `Frame`, not `Window`;
- single-line entries have the role `Text`, not `Edit`;
- entry and spin button text is in `@Text`;
- there is no `Value` or `ToggleState` attribute;
- a check box's state is only in `native:Accessible.State`;
- the native role is `native:Accessible.Role`.

#### Scenario: Window example works on Linux
- **WHEN** the locator reference and SKILL.md show a window selector
- **THEN** either it works on both platforms or the Linux form `//control:Frame[...]` is shown next to the Windows form

#### Scenario: Check box state on Linux
- **WHEN** the skill explains how to read whether a check box is checked
- **THEN** on Linux it uses `native:Accessible.State` containing `Checked`, and it does not tell the agent to read `ToggleState` there

#### Scenario: window --list on GTK
- **WHEN** the CLI reference describes `platynui-cli window --list`
- **THEN** it says that without an XPath the command looks for `control:Window` elements and so lists no GTK windows, and gives `platynui-cli window --list "//control:Frame"` instead
