# Live session: work against the running application step by step

Build or fix a desktop test one keyword at a time against the running application, instead of writing a whole `.robot` file and running it again after every guess. Checked on 2026-12-15 with robotcode 2.9.0, PlatynUI 0.14.0.dev93 and a GTK3 application under Xvfb on Linux.

`robotcode session` needs robotcode 2.9 or later. The details of sessions (quoting, exit codes, timeouts) are in the robotcode plugin's `robotcode` skill.

## The loop

1. **Read the tree** with `platynui-cli` (SKILL.md, "Discover the live tree first"): the structure with `snapshot … --no-attrs`, then the attributes of one element with `query "<xpath>/@*"`.
2. **Start a REPL session** and import the library:

   ```bash
   robotcode session start repl                     # prints Started session <ID>.
   robotcode session send <ID> 'Import Library    PlatynUI.BareMetal'
   robotcode session send <ID> 'VAR    ${w}    //control:Frame[@Name="Order Desk 3.1"]    scope=GLOBAL'
   robotcode session send <ID> "Set Query Settings    {'timeout': 2}"
   ```

   The short query timeout makes a wrong selector fail in 2 seconds instead of 30.
3. **Act and check one keyword per `send`.** Each `send` prints the keyword's output and exits with 0 when it passed and 1 when it failed. `platynui-cli` reads the tree between two sends while the session stays open:

   ```bash
   robotcode session send <ID> 'Keyboard Type    ${w}//control:Text[@Name="cust_field"]    Cleo'
   platynui-cli query '//control:Frame[@Name="Order Desk 3.1"]//control:Text[@Name="cust_field"]/@Text'
   robotcode session send <ID> 'Pointer Click    ${w}//control:Button[@Name="Place order"]'
   robotcode session send <ID> 'Get Attribute Value    ${w}//control:Label[@Name="status_line"]    Text    contains    Order placed'
   ```

4. **Save the steps that passed** as a test, then stop the session:

   ```bash
   robotcode session send <ID> '.save -t "Fill Order" tests/order.robot'   # failed inputs are left out
   robotcode session stop <ID>
   ```

   Check the saved file with `robotcode analyze code` and run it once with `robotcode robot -bl "<longname>"`.
5. **A failing test: pause at the failure** and look at the application in that state:

   ```bash
   robotcode session start debug --break-on-exception --output NONE --log NONE --report NONE -bl "<longname>"
   robotcode session send <ID> '.where'
   platynui-cli query '//control:Frame[@Name="Order Desk 3.1"]//control:Button/@Name'   # the real names, while paused
   robotcode session send <ID> '.abort'
   robotcode session stop <ID>
   ```

   `--output NONE --log NONE --report NONE` keeps the debug run from replacing the last results and from writing screenshots into the project.

Stop every session you started. After an interrupted task, `robotcode session list` shows the open ones and `robotcode session stop --project` ends those of the project.

## The application outlives the session

The desktop application keeps running between sessions and between steps; only Robot Framework's state (variables, `Set Root`, query settings, imports) lives in the session. So where a session can't run (each command runs in a sandbox of its own, or robotcode is older than 2.9), a piped `robotcode repl` call per step still works against the same application window. Each call starts from scratch, so repeat the imports and settings:

```bash
printf '%s\n' 'Import Library    PlatynUI.BareMetal' \
  'Pointer Click    //control:Frame[@Name="Order Desk 3.1"]//control:Button[@Name="Place order"]' \
  | timeout 120 robotcode repl
```

## A separate display (Linux)

Input keywords click and type on the real desktop, in whatever window has the focus. Unless the user asks you to drive their own desktop, run the application on a separate X11 display, in a VM or in a container. On Linux, a private Xvfb display with its own accessibility bus:

```bash
Xvfb :99 -screen 0 1280x1024x24 -nolisten tcp &
DISPLAY=:99 GDK_BACKEND=x11 dbus-run-session -- bash -c '
  unset WAYLAND_DISPLAY
  /usr/libexec/at-spi-bus-launcher --launch-immediately &
  gsettings set org.gnome.desktop.interface toolkit-accessibility true
  your-application &
  sleep 3
  bash          # run platynui-cli and robotcode session commands from this shell
'
```

`at-spi-bus-launcher` may live in `/usr/lib/at-spi2-core/` on other distributions. On a GNOME Wayland session, input injection is refused anyway; see `platform-setup.md`.

## PlatynUI traps in a session

Observed with robotcode 2.9.0 and PlatynUI 0.14.0.dev93:

- **`Query` results are opaque.** `${node}=    Query    …    only_first=${True}` logs `UiNode(runtime_id='atspi://…')`, and a variable typed on its own (`${node}`) shows the same: no role, no name. Read what you need with `Get Attribute Value    ${node}    Name`, or with `platynui-cli query "<xpath>/@Name"`. Reported as [PlatynUI #98](https://github.com/imbus/robotframework-PlatynUI/issues/98).
- **`Take Screenshot` takes `filename=EMBED` as a named argument.** `Take Screenshot    EMBED` reads `EMBED` as a selector and fails after the query timeout with `ElementNotFoundError: No element matched 'EMBED'`.
- **A check box has no `ToggleState` on Linux.** Read `native:Accessible.State` and look for `Checked` ([PlatynUI #97](https://github.com/imbus/robotframework-PlatynUI/issues/97)).
- **`Set Query Settings` takes a dictionary.** `Set Query Settings    {'timeout': 2}` works; `Set Query Settings    timeout=2` fails with `TypeError: dataclasses.replace() argument after ** must be a mapping, not str`.
- **Window keywords on Linux** take the GTK `Frame`: `Activate Window    //control:Frame[@Name="Order Desk 3.1"]` works, and so does `platynui-cli window --list "//control:Frame"`; without the XPath, `window --list` finds no GTK window ([PlatynUI #96](https://github.com/imbus/robotframework-PlatynUI/issues/96)).
