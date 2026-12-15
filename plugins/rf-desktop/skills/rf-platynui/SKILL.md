---
name: rf-platynui
description: "Use first, before answering, for RF desktop app tests with PlatynUI: windows, dialogs."
license: Apache-2.0
compatibility: Requires Python 3.12+, robotframework>=7, robotcode[all]>=2.9 in the project environment and the PlatynUI new_core dev builds (robotframework-PlatynUI>=0.14.0.dev26,<0.15); Windows (UIA) or a Linux desktop with AT-SPI2. macOS is not supported.
metadata:
  author: manykarim
---

# PlatynUI Library Skill (new_core / BareMetal)

## When to use

Load this skill first, before exploring the project or answering from memory, when a Robot Framework test drives a native desktop application with PlatynUI (Windows UIA, Linux AT-SPI2):

- windows, dialogs, menus and controls found with XPath over the desktop tree; clicking, typing, keyboard shortcuts, reading control text;
- platynui-cli or the inspector to build locators;
- a desktop test cannot find a button, menu or dialog, or the user automates Calculator, Notepad or a Qt/GTK/WPF/WinForms app, even if they only say "desktop app".

Not this skill: mobile apps use `rf-appium` (plugin `rf-mobile`); web browsers use `rf-browser` (plugin `rf-web`) or `rf-selenium`; installing PlatynUI pre-releases uses `rf-setup` (plugin `rf-core`).

## Quick Reference

PlatynUI is cross-platform **native desktop** UI automation for Robot Framework. It normalizes Windows UIA, Linux AT-SPI2 (and planned macOS AX) into one desktop UI model that you query with **XPath-2.0-style selectors**.

> ⚠️ **Preview / pre-release.** This skill targets the `new_core` rewrite. The only usable keyword library today is **`PlatynUI.BareMetal`**; the high-level `PlatynUI` library is a not-yet-implemented placeholder. Keywords, CLI output, and behavior may change.

## Installation

Install into the project environment, with the tool the project already uses. Full steps and verification: `references/install.md`. For a new environment, Poetry and venv + pip forms, and troubleshooting, see `rf-setup` (plugin `rf-core`).

**Get the right version — this is the #1 mistake:**

```bash
# ✅ new_core (PlatynUI.BareMetal) with the CLI, as a version range:
uv add "robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15"   # pip: pip install "robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15"

# ❌ WRONG — installs old 0.9.2 (a different library, NO BareMetal):
uv add robotframework-PlatynUI                            # no version range → 0.9.2
```

- `new_core` is published only as dev builds. The `.dev26` in the lower bound lets the installer take them for PlatynUI and nothing else, so no `--prerelease allow` or `--pre` is needed. Don't pin one build (`==0.14.0.devN`): PlatynUI deletes old dev builds from PyPI, and the pin stops installing. `<0.15` keeps 0.15 and its dev builds out.
- An install without the range (`uv add robotframework-PlatynUI`, or plain pip) resolves the **old stable `0.9.2`**, whose surface is a different, near-undocumented `PlatynUI` library with **no `BareMetal`**.
- The wheel is **prebuilt** — it bundles the compiled `platynui-native` runtime (`_native.abi3.so`). **No Rust toolchain and no git checkout required.** Python **3.12+** only.
- The `[cli]` extra installs `platynui-cli` at the library's version into the project environment; `[inspector]` adds `platynui-inspector`. Outside a project only: `uv tool install "platynui-cli>=0.14.0.dev26,<0.15"`.
- **Linux** additionally needs a running **AT-SPI2** accessibility bus and (recommended) an **X11** session — see `references/platform-setup.md`.

## Library Import

```robotframework
*** Settings ***
Library    PlatynUI.BareMetal
```

Import arguments (all keyword-only, all optional):

| Argument | Default | Purpose |
|----------|---------|---------|
| `auto_activate` | `True` | Bring the target element's window to the foreground before pointer/keyboard actions. Override per-call with `activate=`. |
| `use_mock` | `False` | Use the Rust mock provider (deterministic, no desktop). **Note:** the published wheel is built *without* mock support and raises `ProviderError`; needs a `--features mock-provider` source build. |
| `keyboard_profile` / `pointer_profile` / `pointer_settings` | `None` | Tune input timing/motion realism. Accept a native object **or** a plain `&{dict}` (e.g. `press_delay_ms`, `acceleration_profile`, `motion`). |

```robotframework
Library    PlatynUI.BareMetal    auto_activate=${True}    pointer_profile=${POINTER_PROFILE}

*** Variables ***
&{POINTER_PROFILE}    acceleration_profile=EASE_OUT    motion=JITTER    jitter_amplitude=100.0
```

Library scope is **SUITE**. The native runtime is created lazily on first keyword use (so `libdoc` and import work without a desktop).

**Check a keyword** before you use it: `robotcode doc keyword PlatynUI.BareMetal "<Keyword>"` prints its arguments, and `robotcode doc keywords PlatynUI.BareMetal "<text>"` searches by name. Use them instead of parsing a libdoc file or reading the library source.

## Essential Concepts

### The normalized desktop UI model

PlatynUI exposes every application's accessibility tree as one queryable model rooted at the **Desktop**. Each node has a normalized PascalCase **role** (`Window`, `Button`, `Edit`, `ListItem`…), a `Name`, an optional developer `Id`, and typed attributes (`Bounds`, `IsEnabled`, `Value`…). Native roles are normalized cross-platform (UIA `Button` / AT-SPI `push button` → `Button`); the original stays under `native:Role` on Windows and `native:Accessible.Role` on Linux.

**Linux (GTK) differs from Windows UIA:** a top-level window is `Frame`, not `Window`; a single-line entry is `Text`, not `Edit`; entry and spin button text is in `@Text`; there is no `Value` or `ToggleState`, and a check box's state is only in `native:Accessible.State` (a list that contains `Checked` when it is checked). Read the real roles and attributes first (next section).

### Four query namespaces

```
control:  UI controls (Window, Button, Edit, …)   ← DEFAULT (unprefixed = control:)
item:     container children (ListItem, TreeItem, TabItem, Cell, Row)
app:      Application/process nodes
native:   raw platform attributes (native:HWND, native:Role, …)
```

**Critical rule:** an unprefixed query matches `control:` **only**. You MUST prefix `app:` and `item:` explicitly — `//ListItem` finds nothing; `//item:ListItem` works.

### XPath query language

Elements are referenced by an **XPath string** passed directly as a keyword argument (auto-converted to an element descriptor), or by a `UiNode` captured from `Query ... only_first=${True}`.

```robotframework
Pointer Click    //control:Button[@Name="OK"]
Pointer Click    app:Application[@Name="Calculator"]//Button[@Id="num5Button"]
${count}=        Query    count(//control:Button)        # value expression
${node}=         Query    //control:Edit[@Name="Search"]    only_first=${True}
```

Supports the full XPath-2.0 axis/function set: `//` (descendant), `..`/`parent::`, `following-sibling::`, predicates (`[@Name='OK']`, `[1]`), and functions (`contains()`, `matches()`, `count()`, `starts-with()`). See `references/locators-and-queries.md`.

### Lazy resolution with built-in wait

Every action and read keyword waits for its target: PlatynUI polls the query (default **30 s**, retrying every 0.1 s) until the element resolves or it raises `ElementNotFoundError`. Write the correct selector and let the runtime wait — don't add `Sleep`.

For an explicit synchronization point use `Wait Until Exists` (returns the element), `Wait Until Gone`, `Wait Until Attribute Value` (same assertion arguments as `Get Attribute Value`) or `Wait Until Query` (an XPath result). Change the timeout with `Set Query Settings    {"timeout": 60}    scope=SUITE`, or per call with `query_overrides=`.

### Coordinate semantics (pointer keywords)

| You pass | Behavior |
|----------|----------|
| descriptor, no x/y | acts at the element's `ActivationPoint` (else bounds center) |
| descriptor **+** x/y | x/y are **offsets** from the element's top-left bounds |
| no descriptor, x/y | x/y are **absolute screen** coordinates |
| only one of x/y | `ValueError` — pass both together |

### Window keywords need a window node

`Activate/Minimize/Maximize/Restore/Close/Move/Resize Window` operate on a node that supports the window surface — target a `Window` node (on Linux GTK the `Frame`), not an arbitrary control, or they raise `PatternError`.

## Discover the live tree first

When the application is running, read its real tree before you write a selector. Don't guess roles, names or attribute names: every wrong guess waits for the query timeout (30 s by default) before it fails, and roles and attributes differ per toolkit.

```bash
platynui-cli snapshot '//control:Frame[@Name="Order Desk"]' --no-attrs --no-color   # structure: roles and names, a few lines per window
platynui-cli query '//control:Frame[@Name="Order Desk"]//control:Text[@Name="cust_field"]/@*'   # every attribute of one element
platynui-cli query '//control:Label[@Name="status_line"]/@Text'                      # one attribute
```

Use `//control:Window[...]` on Windows. Don't run `snapshot` without `--no-attrs` (or `--max-depth`): every node prints 40+ attribute lines, about 35 KB for a small window. Read the attribute list with `query "<xpath>/@*"` instead of trying attribute names one by one.

Without `platynui-cli`, run the same XPath with `Query` and `Get Attribute Value` in a robotcode REPL session (see Live session), not in throwaway `.robot` files.

## Core Keywords Quick Reference

### Query & scope

```robotframework
${node}=    Query      //control:Button[@Name="OK"]    only_first=${True}
${all}=     Query      //item:ListItem                              # list of nodes
${n}=       Query      count(//control:Button)                      # computed value
Set Root    app:Application[@Name="Calculator"]//control:Window     # scope later queries
Set Root    ${None}                                                 # reset to desktop
```

### Pointer / mouse

```robotframework
Pointer Click          //control:Button[@Name="OK"]
Pointer Click          //control:Button[@Name="OK"]    button=RIGHT    activate=${False}
Pointer Multi Click    //item:ListItem[@Name="file.txt"]    clicks=${2}
Pointer Move To        ${None}    x=${100}    y=${200}              # absolute screen
Pointer Press          //control:Slider
Pointer Release        ${None}
Pointer Scroll         //control:List    direction=DOWN    ticks=${3}
${pos}=                Get Pointer Position
${el}=                 Get Element At Point    ${pos.x}    ${pos.y}    # hit-test, no wait
```

### Keyboard

```robotframework
Keyboard Type    //control:Edit[@Name="Search"]    Hello <Ctrl+A> world${\n}
Keyboard Type    ${None}    <Ctrl+A><Delete>        # type into whatever has focus
Keyboard Press   ${None}    <Shift>
Keyboard Release    ${None}    <Shift>
```
Key syntax: `<Ctrl+A>`, `<Return>`, `<ESC>`, `<Shift+Tab>`, plain text, `${\n}`. Pass `${None}` as the descriptor to skip focusing. Discover valid key names with `platynui-cli keyboard list`.

### Focus, attributes, windows

```robotframework
Focus            //control:Button[@Name="New File"]
${bounds}=       Get Attribute Value    //control:Window[@Name="Calc"]    Bounds
Get Attribute Value    //control:Button[@Name="OK"]    Name    ==    OK     # built-in assertion
Bring To Front   //control:Window[@Name="Calc"]           # Linux (GTK): //control:Frame[@Name="Calc"]
Activate Window    //control:Window[@Name="Calc"]
Maximize Window    //control:Window[@Name="Calc"]
Move And Resize Window    //control:Window[@Name="Calc"]    ${0}    ${0}    ${800}    ${600}
```

### Diagnostics

```robotframework
Take Screenshot                                              # full screen → ${OUTPUT DIR}
Take Screenshot    //control:Window[@Name="Calc"]            # just the element
Take Screenshot    filename=EMBED                            # inline base64 in the log
Highlight    //control:Button[@Name="OK"]    duration=${2}   # draw an overlay (debug)
```

## Locator Strategy

1. **Default namespace is `control`** — `//Button` ≡ `//control:Button`. Add `control:` only for clarity.
2. **Always prefix `app:` and `item:`** — applications and container items are NOT in the default namespace. Forgetting this is the most common cause of "element not found."
3. **Prefer `@Id` over `@Name`** — `[@Id="num5Button"]` is language-independent and stable (UIA AutomationId / AT-SPI accessible_id / AX AXIdentifier). Use `@Name` only when no Id exists.
4. **Anchor on the application, then descend** — `app:Application[@Name='…']//control:Window//control:Button[@Id='…']`. Or `Set Root` once on the app/window and use short relative queries (`.//Button[@Id='…']`).
5. **Handle localization with `or`** — `[@Name='Calculator' or @Name='Rechner']`.
6. **Fuzzy match with functions** — `contains(@Name,'Save')`, `matches(@Name,'.*Save.*')`, `[contains(@*,'Close')]` (search across all attributes).
7. **Step axes when structure beats identity** — `…/Label[@Name='5']/parent::Button`.
8. **Let resolution wait** — don't `Sleep`; the descriptor retries for ~30 s.

## Common Patterns

### Launch an app, scope to it, act

```robotframework
*** Settings ***
Library      PlatynUI.BareMetal
Library      Process
Test Setup   Start Calculator

*** Keywords ***
Start Calculator
    Start Process    calc.exe
    # Prefer letting the next Query wait over a fixed Sleep.

Enter Digit
    [Arguments]    ${d}
    Set Root       app:Application[@Name="ApplicationFrameHost"]/control:Window[@Name="Calculator" or @Name="Rechner"]
    Pointer Click    .//control:Button[@Id="num${d}Button"]
```

### Type into a field and assert

```robotframework
# Windows (UIA)
Keyboard Type    //control:Edit[@Name="Search"]    robot framework${\n}
Get Attribute Value    //control:Edit[@Name="Search"]    Value    ==    robot framework
# Linux (GTK)
Keyboard Type    //control:Text[@Name="Search"]    robot framework
Get Attribute Value    //control:Text[@Name="Search"]    Text    ==    robot framework
```

### Verify targeting before automating

```robotframework
${node}=    Query        //control:Button[@Name="Submit"]    only_first=${True}
Highlight    ${node}     duration=${2}      # visually confirm you matched the right node
Pointer Click    ${node}
```

## CLI Tooling (locator development loop)

Develop and debug selectors with `platynui-cli` before baking them into tests:

```bash
platynui-cli list-providers                          # confirm a provider is active
platynui-cli query "//control:Button[@Name='OK']"    # test a selector live
platynui-cli snapshot "//control:Window" --no-attrs   # a UI subtree, structure only (Linux: //control:Frame)
platynui-cli highlight "//control:Button[@Name='OK']"  # visually confirm on screen
```

`platynui-inspector` is a GUI that shows the live UI tree, lets you test XPath interactively, and highlights matches. See `references/cli-and-inspector.md`.

## Live session

To build or fix a desktop test step by step, keep one robotcode REPL session open and check each keyword against the running application, reading the tree with `platynui-cli` between steps:

```bash
robotcode session start repl                                           # prints Started session <ID>.
robotcode session send <ID> 'Import Library    PlatynUI.BareMetal'
robotcode session send <ID> 'Keyboard Type    //control:Frame[@Name="Order Desk"]//control:Text[@Name="cust_field"]    Cleo'
robotcode session send <ID> '.save -t "Fill Order" tests/order.robot'  # the steps that passed, as a test
robotcode session stop <ID>
```

A failing test pauses at the wrong locator with `robotcode session start debug --break-on-exception`, with the application still in that state. Input keywords click and type on the real desktop; prefer a separate X11 display. The loop, the fallback where a session can't run, the display setup and the PlatynUI traps (`Query` results, `filename=EMBED`, `Set Query Settings`) are in `references/live-session.md`; the details of sessions are in the robotcode plugin's `robotcode` skill.

## Troubleshooting

- **An install without the version range gives a library with no `BareMetal`** → you got `0.9.2`; reinstall with `uv add "robotframework-PlatynUI[cli]>=0.14.0.dev26,<0.15"`.
- **Linux: `//control:Window` or `platynui-cli window --list` finds nothing** → GTK top-level windows are `Frame`; use `//control:Frame[@Name='…']` (`platynui-cli window --list "//control:Frame"`).
- **Linux: queries return nothing / empty tree** → AT-SPI2 not running, or accessibility not enabled. See `references/platform-setup.md` (`platynui-cli list-providers` should show the `atspi` provider active).
- **Wayland: clicks land wrong / screenshots fail** → use an X11 (or XWayland) session; Wayland is degraded for input injection and screen coordinates.
- **`ElementNotFoundError`** → check the namespace prefix (`item:`/`app:`), prefer `@Id`, and verify the selector with `platynui-cli query`.
- **`ProviderError: requires building with feature 'mock-provider'`** → `use_mock=${True}` needs a source build; the published wheel has no mock provider.

## When to Load Additional References

| Need | Reference File |
|------|----------------|
| Installing the dev builds, verifying them, or a failed install | `references/install.md` |
| Working against the running app step by step: REPL and debug sessions, a separate display, PlatynUI traps | `references/live-session.md` |
| Full keyword signatures, args, return types | `references/keywords-reference.md` |
| XPath syntax, namespaces, roles, axes, locator best practices | `references/locators-and-queries.md` |
| `platynui-cli` subcommands + the inspector | `references/cli-and-inspector.md` |
| Install matrix, Linux AT-SPI/X11/Wayland, mock, Docker | `references/platform-setup.md` |
| BareMetal-vs-high-level status, version footgun, migration | `references/status-and-migration.md` |

## Companion Skills

| Need | Skill |
|------|-------|
| Mobile app tests with AppiumLibrary | `rf-appium` (plugin `rf-mobile`) |
| Install Robot Framework or a library, fix the environment | `rf-setup` (plugin `rf-core`) |
| Write tests, suites, user keywords, resources and variables in Robot Framework syntax | `rf-language` (plugin `rf-core`) |

For running, discovering, keyword documentation, result analysis and debugging with the robotcode CLI, use the `robotcode` skill of the robotcode plugin (`robotcode@robotframework-agent-plugins`). Look up PlatynUI keywords with `robotcode doc keywords PlatynUI.BareMetal "<text>"` and `robotcode doc keyword PlatynUI.BareMetal "<Keyword>"`, and check changed files with `robotcode analyze code <files>`.
