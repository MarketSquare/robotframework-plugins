# Spec Delta

## MODIFIED Requirements

### Requirement: Subagents route to the owning skills

Each subagent SHALL contain a routing table. The table maps the kinds of work the subagent delegates to the skill that owns them, or to the robotcode command that answers them, using the skill identifiers of the shipped catalog. Routes:
- test-case and suite design, user keywords, resources, variables and legacy-syntax migration SHALL route to `rf-language`;
- BDD specifications (Given/When/Then suites, step vocabularies, translating Gherkin or acceptance criteria) SHALL route to `rf-bdd`;
- Python keyword libraries and listeners SHALL route to `rf-python-library`;
- keyword name and argument lookup SHALL route to `robotcode doc keywords` / `robotcode doc keyword`;
- reading results SHALL route to `robotcode results`;
- step debugging SHALL route to a debug session, `robotcode session start debug -bl "<longname>"` with `robotcode session send` and `robotcode session stop`;
- trying keywords step by step against a running system SHALL route to a REPL session, `robotcode session start repl`;
- library-specific behavior, and migration from one library to another, SHALL route to the matching library skill, naming its plugin;
- environment problems SHALL route to `rf-setup`.

When a routed library skill is not available, the subagent SHALL name the plugin to install and SHALL NOT continue from memory for library-specific details.

#### Scenario: Test architect delegates design details
- **WHEN** `rf-test-architect` has decided the project layout and must write test suites and shared keywords
- **THEN** its instructions direct it to load `rf-language` for the suites and the resource files, and not to follow an inline syntax guide

#### Scenario: Test architect delegates BDD specifications
- **WHEN** `rf-test-architect` is asked to set up acceptance tests written as Given/When/Then specifications
- **THEN** its routing table sends the suites and step keywords to `rf-bdd`

#### Scenario: Debug expert routes a library-side failure
- **WHEN** `rf-debug-expert` diagnoses "library contains no keywords" or state that resets between tests
- **THEN** its routing table sends that failure class to `rf-python-library`

#### Scenario: Step debugging routes to a session
- **WHEN** the routing tables of `rf-test-architect` and `rf-debug-expert` are read
- **THEN** the step-debugging row names `robotcode session start debug`, and no row names a bare `robotcode robot-debug`

#### Scenario: Every routed skill exists
- **WHEN** the subagent lint test compares the skill identifiers named in all subagent files with the skill directories of every catalogue plugin
- **THEN** every named skill exists, each one outside `rf-core` is named with its plugin, and no retired or merged-away name appears (`rf-keyword-builder`, `rf-testcase-builder`, `rf-resource-architect`, `rf-libdoc-search`, `rf-libdoc-explain`, `rf-libdoc`, `rf-results`, `rf-robotcode`, `rf-keyword-consultant`, and any `robotframework-*` identifier)

#### Scenario: Missing library skill
- **WHEN** only `rf-core` is installed and `rf-migration-guide` is asked to move a suite from SeleniumLibrary to Browser
- **THEN** it says that the steps come from `rf-browser` in the `rf-web` plugin and suggests installing that plugin, before changing any library-specific code

### Requirement: Debug expert is a read-only diagnostician

`rf-debug-expert` SHALL diagnose Robot Framework failures without editing files. Its Claude frontmatter SHALL set `tools: Read, Grep, Glob, Bash`. Its method SHALL be:
1. read the recorded results first (`robotcode results summary --failed`, `results show --failed`), keeping the full run's output file pinned when reruns are needed;
2. group failures by shared cause before looking at single tests;
3. classify each cause with the agent-owned taxonomy: Locator, Timing, Assertion, Environment, Keyword resolution, Library, Driver, Flakiness;
4. debug one representative test per cause in a debug session, `robotcode session start debug -bl "<longname>" --output NONE --log NONE --report NONE`, sending `.where`, `.vars` and keywords with `robotcode session send` and ending it with `robotcode session stop`, only when the recorded log does not name the cause; where a session can't run (a per-command sandbox, or robotcode older than 2.9 until the user upgrades), a piped `robotcode robot-debug` run with a fixed command sequence that ends in `.abort`;
5. return one report block per cause in the fixed format FAILURE / CATEGORY / ROOT CAUSE / EVIDENCE / FIX / PREVENTION.

Its rules SHALL include:
- name the root cause before proposing a fix;
- never recommend `Sleep`;
- recommend retries or longer timeouts only as a documented temporary measure;
- never propose changing an assertion, expected value or tag to make a test pass;
- run at most one debug session at a time, and stop it before returning the report;
- never start `robotcode robot-debug` without input and wait for it to exit.

Applying the proposed fix and re-running SHALL be left to the calling agent.

#### Scenario: Diagnosis without edits
- **WHEN** `rf-debug-expert` is asked why three tests failed in the last run
- **THEN** it reads the results, returns report blocks grouped by cause, and makes no Write or Edit call

#### Scenario: Assertion is not weakened
- **WHEN** a test fails because `Should Be Equal    ${total}    42` received 41
- **THEN** the report's FIX does not change the expected value unless EVIDENCE shows the expectation itself is wrong, and says so explicitly

#### Scenario: Tools restricted
- **WHEN** the Claude frontmatter of `rf-debug-expert.md` is parsed
- **THEN** `tools` lists exactly `Read`, `Grep`, `Glob` and `Bash`

#### Scenario: Debugging through a session
- **WHEN** `rf-debug-expert` needs to see a variable at the failing keyword of one test, on robotcode 2.9
- **THEN** it starts `robotcode session start debug -bl "<longname>" --output NONE --log NONE --report NONE`, sends `.vars` (or `.print ${x}`) with `robotcode session send`, stops the session, and only then writes the report; it never runs a bare `robotcode robot-debug`

#### Scenario: Debugging without a session
- **WHEN** `robotcode session start` fails with `No such command 'session'` (robotcode 2.8) or exits with 252 because each command runs in its own sandbox
- **THEN** it pipes a fixed sequence such as `.where`, `.vars`, `.abort` into `robotcode robot-debug -bl "<longname>" --output NONE --log NONE --report NONE`, and says in its report why no session was possible (on 2.8: that the project needs `robotcode[all]>=2.9`)
