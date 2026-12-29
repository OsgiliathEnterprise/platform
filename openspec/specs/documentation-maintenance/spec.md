## Purpose

Defines the behavior of the `update-platform-docs` opencode skill: how platform documentation (`src/site/asciidoc`) is kept in sync with the codebase through diff-driven and full-audit update modes, auto-generated fact blocks, Diataxis quadrant compliance, C4 diagram synchronization, and quality gates.

## Requirements

### Requirement: Diff-driven update mode
The skill SHALL support a primary invocation mode that accepts a change description (git range, submodule diff, PR reference, or natural-language description of what changed), classifies the affected documentation pages across both `docs/` (platform aggregate) and `ansible/roles/tcharl.*/docs/` (per-role Antora fragments) using a reverse-lookup table, and updates only those targets.

#### Scenario: Update triggered by a git range
- **WHEN** the skill is invoked with a git range (e.g. `HEAD~10`), submodule diff, or PR reference
- **THEN** it lists the changed files across `platform` and `ansible/roles/tcharl.*`, maps each path pattern to affected pages and auto-generated blocks in `docs/` and the owning role fragment's `docs/`, and updates only those targets

#### Scenario: Update triggered by natural language
- **WHEN** the skill is invoked with a description such as "I added role tcharl.foo"
- **THEN** it identifies the new role directory, verifies its `docs/` fragment and `antora-playbook.yml` registration, and updates only the affected documentation targets

#### Scenario: Unrelated change produces no doc edits
- **WHEN** the classified change touches only code paths with no documentation mapping (e.g. internal task refactors whose documented behavior is unchanged)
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
Mechanical facts (role catalog, playbook catalog, repository layout, and per-role variable tables) SHALL live inside `// BEGIN AUTO-GENERATED: <name>` and `// END AUTO-GENERATED` markers in `reference/` pages only. Platform blocks SHALL be regenerated in `docs/modules/ROOT/pages/`, while per-role `variables:<role>` blocks SHALL be regenerated in `ansible/roles/<role>/docs/modules/ROOT/pages/how/reference/`, preserving surrounding prose.

#### Scenario: Variable table regeneration
- **WHEN** a role's `defaults/main.yml` gains or changes variables and an update is triggered
- **THEN** the `variables:<role>` table inside that role fragment's `how/reference/` page is regenerated to match, while prose outside the markers is left untouched unless it references the changed facts

#### Scenario: Markers are never removed
- **WHEN** any documentation edit is applied by the skill across `docs/` or any role fragment
- **THEN** all existing `BEGIN/END AUTO-GENERATED` marker pairs remain intact and balanced in every file

### Requirement: Diataxis quadrant compliance
Every non-root documentation page SHALL reside under `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/` with `index.adoc` and `toc.adoc` as the sole root files under `pages/`, belong strictly to the Diataxis quadrant encoded by its parent directory, and use dedicated persona pages with shared `partials/` whenever multiple audiences are targeted.

#### Scenario: Quadrant is unambiguous
- **WHEN** examining any page produced or updated by the skill
- **THEN** `pages/` contains only `index.adoc` and `toc.adoc` at its root, and every subdocument matches the single Diataxis quadrant format of its `{why,what,how}/<quadrant>/` directory

#### Scenario: Mixed-quadrant source content is split
- **WHEN** content mixes Diataxis quadrants or blends distinct audience personas in a single page
- **THEN** the skill splits it into separate single-quadrant, persona-specific pages and extracts shared prose into `docs/modules/ROOT/partials/`

### Requirement: C4 diagram synchronization
Architecture diagrams SHALL be defined as Structurizr DSL following the C4 model at context and container levels only (no component level), stored in `docs/diagrams/workspace.dsl`, and compiled to SVG files under `docs/modules/ROOT/images/diagrams/`. The skill SHALL update the DSL when a change alters platform architecture and re-render all SVGs whenever the DSL changes.

#### Scenario: Architecture change updates the model
- **WHEN** a change adds or removes a platform building block (e.g. a new role introducing a new service)
- **THEN** `docs/diagrams/workspace.dsl` is updated at the appropriate C4 level and all SVGs under `docs/modules/ROOT/images/diagrams/` are re-rendered

#### Scenario: Non-architecture change leaves diagrams untouched
- **WHEN** a change does not alter platform architecture (e.g. variable default changes only)
- **THEN** `docs/diagrams/workspace.dsl` and rendered SVGs remain unchanged

### Requirement: Quality gates on every run
After applying any documentation update, the skill SHALL verify that `npm run docs:build` completes successfully (validating AsciiDoc syntax and Antora `xref:`/`partial$`/`image::` resolution), that `pages/` roots contain only `index.adoc` and `toc.adoc`, that all auto-generated markers are balanced, and that no personal details appear in `docs/` or `ansible/roles/tcharl.*/docs/`.

#### Scenario: Build validation fails
- **WHEN** an edit introduces invalid AsciiDoc, an unresolved Antora `xref:` or `partial$`, or a broken image reference
- **THEN** the skill detects the failure via `npm run docs:build`, fixes the offending file, and re-runs until the build passes before reporting completion

#### Scenario: Personal details are scrubbed
- **WHEN** updated content would contain personal usernames, personal emails, or `/Users/<name>/...` paths
- **THEN** they are replaced with generic placeholders (`<your-user>`, `<local-user>`, `<ipa-user>`, `~/.ssh/id_osgiliath`) before the run is reported complete
