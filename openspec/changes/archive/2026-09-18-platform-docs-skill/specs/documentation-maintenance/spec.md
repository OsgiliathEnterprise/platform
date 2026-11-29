## Purpose

Defines the behavior of the `update-platform-docs` opencode skill: how platform documentation (`src/site/asciidoc`) is kept in sync with the codebase through diff-driven and full-audit update modes, auto-generated fact blocks, Diataxis quadrant compliance, C4 diagram synchronization, and quality gates.

## ADDED Requirements

### Requirement: Diff-driven update mode
The skill SHALL support a primary invocation mode that accepts a change description (git range, PR reference, or natural-language description of what changed), classifies the affected documentation pages using a reverse-lookup table from code paths to doc targets, and updates only those pages.

#### Scenario: Update triggered by a git range
- **WHEN** the skill is invoked with a git range (e.g. `HEAD~10`) or PR reference
- **THEN** it lists the changed files, maps each changed path pattern to affected doc pages and auto-generated blocks, and updates only those targets

#### Scenario: Update triggered by natural language
- **WHEN** the skill is invoked with a description such as "I added role tcharl.foo"
- **THEN** it identifies the equivalent source-of-truth changes (new role directory) and applies the same classification as if those paths had changed

#### Scenario: Unrelated change produces no doc edits
- **WHEN** the classified change touches only code paths with no documentation mapping (e.g. internal task file refactors inside a role whose documented behavior is unchanged)
- **THEN** the skill reports that no documentation update is required and makes no edits

### Requirement: Full-audit mode
The skill SHALL support an audit invocation mode that scans all sources of truth, compares them against current documentation content, reports every stale section, and fixes each one.

#### Scenario: Audit finds drift
- **WHEN** the skill runs in full-audit mode and a documented fact (role list, variable table, playbook step) no longer matches its source of truth
- **THEN** it reports the discrepancy with both the doc location and the source evidence, then updates the documentation to match

#### Scenario: Audit finds no drift
- **WHEN** all auto-generated blocks and prose facts match their sources of truth
- **THEN** the skill reports that documentation is current and makes no edits

### Requirement: Auto-generated fact blocks
Mechanical facts (role catalog, per-domain variable tables, repository layout) SHALL be stored inside marked blocks delimited by `// BEGIN AUTO-GENERATED: <name>` and `// END AUTO-GENERATED` comments in `.adoc` files. The skill SHALL regenerate only the content between markers from source data, preserving all surrounding hand-written prose unless its own source of truth changed.

#### Scenario: Variable table regeneration
- **WHEN** a role's `defaults/main.yml` gains or changes variables and an update is triggered
- **THEN** the corresponding variable table inside its auto-generated block is regenerated to match, while prose outside the markers is left untouched unless it references the changed facts

#### Scenario: Markers are never removed
- **WHEN** any documentation edit is applied by the skill
- **THEN** all existing `BEGIN/END AUTO-GENERATED` marker pairs remain intact and balanced in every file

### Requirement: Diataxis quadrant compliance
Every documentation page SHALL belong to exactly one Diataxis quadrant (tutorial, how-to guide, explanation, or reference) and follow that quadrant's writing rules. Variable depth SHALL follow the per-quadrant policy: reference pages list variables exhaustively in tables; how-to guides mention only task-relevant variables inline with defaults; explanations contain no variable tables; tutorials include only what the walkthrough needs verbatim.

#### Scenario: Quadrant is unambiguous
- **WHEN** examining any page produced or updated by the skill
- **THEN** its content matches exactly one quadrant's format (tutorials are hands-on walkthroughs, how-to guides are task-oriented numbered steps, explanations contain no tasks, references are dense factual listings)

#### Scenario: Mixed-quadrant source content is split
- **WHEN** existing content mixes quadrants in a single page (e.g. usage steps followed by concept definitions)
- **THEN** the skill splits it into separate pages, one per quadrant, preserving all information

### Requirement: C4 diagram synchronization
Architecture diagrams SHALL be defined as Structurizr DSL following the C4 model at context and container levels only (no component level), stored in `src/site/diagrams/workspace.dsl`, and compiled to SVG files under `src/site/resources/diagrams/`. The skill SHALL update the DSL when a change alters the architecture (new building block, removed component, changed relationship) and re-render all SVGs whenever the DSL changes.

#### Scenario: Architecture change updates the model
- **WHEN** a change adds or removes a platform building block (e.g. a new role introducing a new service)
- **THEN** the workspace.dsl is updated to reflect it at the appropriate C4 level and all SVGs are re-rendered from the DSL

#### Scenario: Non-architecture change leaves diagrams untouched
- **WHEN** a change does not alter platform architecture (e.g. variable default changes only)
- **THEN** workspace.dsl and rendered SVGs remain unchanged

### Requirement: Quality gates on every run
After applying any documentation update, the skill SHALL verify that `./mvnw site` completes successfully (validating asciidoc syntax and image references), that all auto-generated markers are balanced, and that no personal details (personal usernames, absolute home-directory paths) are present in updated pages.

#### Scenario: Build validation fails
- **WHEN** an edit introduces invalid asciidoc or a broken image reference
- **THEN** the skill detects the failure via `./mvnw site`, fixes the offending page, and re-runs until the build passes before reporting completion

#### Scenario: Personal details are scrubbed
- **WHEN** updated content would contain personal usernames or absolute home-directory paths (e.g. `/Users/<name>/...`)
- **THEN** they are replaced with generic placeholders (e.g. `<your-user>`, `~/.ssh/...`) before the run is reported complete
