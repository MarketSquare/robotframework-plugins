# Spec Delta

## Purpose

Defines how the shipped skills and subagents drive the robotcode REPL and debugger step by step from a coding agent: through `robotcode session` first, with a piped fallback, never through an interactive command that waits for input the agent can't send.

## ADDED Requirements

### Requirement: Step-by-step work uses robotcode sessions

Where a shipped skill or subagent tells the agent to run Robot Framework one step at a time (try keywords, explore a live system, debug a run), it SHALL use `robotcode session start repl` or `robotcode session start debug`, then one `robotcode session send <ID> '<input>'` per step, and `robotcode session stop <ID>` when done. It SHALL state that sessions need robotcode 2.9 or later.

#### Scenario: Debug instructions use a session
- **WHEN** a shipped skill or subagent text that tells the agent to debug a test is read
- **THEN** it starts the debugger with `robotcode session start debug`, sends `.where`, `.vars` or a keyword with `robotcode session send`, and ends with `robotcode session stop`

#### Scenario: REPL instructions use a session
- **WHEN** a shipped skill text that tells the agent to try keywords step by step against a running system is read
- **THEN** it uses `robotcode session start repl` and `robotcode session send`, and names robotcode 2.9 as the version that brings sessions

### Requirement: No bare interactive robotcode command

Shipped skills and subagents SHALL NOT tell the agent to start `robotcode repl`, `robotcode robot-debug` or `robotcode run-debug` without input and wait for it to exit. Each such command in their text, also behind a runner prefix such as `uv run`, SHALL have its input piped or redirected in, sit in a sentence that warns against the bare form, or be named without being given as a command to run bare.

#### Scenario: Lint finds a bare debugger command
- **WHEN** a repository test scans the shipped skill and subagent files and their generated variants for `robotcode robot-debug`, `robotcode run-debug` and `robotcode repl` command lines
- **THEN** every match has a pipe or redirection (`|`, `<`, `<<`) on its line, or is in a sentence that says not to run it bare or that routes it through a session; any other match fails the test with the file and line

#### Scenario: Lint finds a removed session command
- **WHEN** the same test finds `robotcode session restart` in a shipped skill, subagent or variant
- **THEN** it fails with the file and line, because robotcode 2.9.0 has no such command

### Requirement: Piped fallback where sessions are unavailable

The texts that teach sessions SHALL also give the fallback for agents whose commands each run in a sandbox of their own, and for a project still on robotcode older than 2.9 until the user upgrades: pipe a fixed sequence of inputs into `robotcode repl`, or into `robotcode robot-debug` ending with `.continue`, `.detach` or `.abort`, with a timeout where the shell has one, and read the exit code.

#### Scenario: robotcode 2.8 project
- **WHEN** an agent following rf-debug-expert finds `No such command 'session'` (as `Error: …` or `[ ERROR ] …`)
- **THEN** the text tells it to ask the user to upgrade to `robotcode[all]>=2.9`, and until then to use a piped `robotcode robot-debug` run with a fixed command sequence ending in `.abort`

#### Scenario: Session fails in a per-command sandbox
- **WHEN** `robotcode session start` exits with 252 and says it can't create the files or the channel of the session, or `robotcode session send` reports that no session with that ID is open right after `session start` succeeded
- **THEN** the text names the per-command sandbox as the cause and the piped fallback as the way on, and does not tell the agent to leave the sandbox

### Requirement: Sessions are cleaned up

Texts that start a session SHALL end it: `robotcode session stop <ID>` after the task, and `robotcode session list` to reuse an open session of the project instead of starting a second one. A subagent SHALL stop every session it started before it returns its report.

#### Scenario: Debug expert leaves no session behind
- **WHEN** `rf-debug-expert`'s method is read
- **THEN** it says to stop the debug session after collecting the evidence and before writing the report, and to run at most one debug session at a time

### Requirement: Generic session rules stay with the robotcode plugin

Shipped texts SHALL write the session commands they rely on inline, but SHALL NOT copy the robotcode plugin's session reference (exit codes, quoting, timeouts, idle timeout, interrupt). For that depth they SHALL point to the robotcode plugin's `robotcode` skill by name. Library skills MAY add traps that are specific to their library in a session.

#### Scenario: No copy of the session reference
- **WHEN** the shipped skill and subagent files are searched for `--idle-timeout`, `session interrupt` and an exit code 124 (`exit code 124`, `` `124` ``)
- **THEN** none is found, and each file that contains `robotcode session start` names the robotcode plugin's `robotcode` skill for the details

#### Scenario: Library trap stays local
- **WHEN** the rf-platynui skill describes that `Query` in a session prints `UiNode(runtime_id=…)` values
- **THEN** that trap is in the rf-platynui skill, stated with the robotcode and PlatynUI versions it was observed on
