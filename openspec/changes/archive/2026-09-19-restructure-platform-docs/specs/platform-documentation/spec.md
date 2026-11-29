## Purpose

Defines the required structure and content of the Osgiliath platform documentation under `src/site/asciidoc`: a four-section Diataxis-compliant tree covering end-user consumption, administration, architecture, and contribution; lossless migration from the legacy layout with personal details scrubbed; auto-generated fact blocks matching code sources; C4 context/container diagrams compiled to SVG; and a root AGENTS.md entry point.

## ADDED Requirements

### Requirement: Four-section Diataxis-compliant tree
The documentation SHALL consist of an `index.adoc` landing page and four sections under `src/site/asciidoc`: `user/` (end-user experience along the consumption path), `admin/` (configuration and administration), `architecture/` (repository structure and building blocks), and `contributor/` (contributor documentation and best practices). Each section SHALL contain a `toc.adoc`. Every page SHALL belong to exactly one Diataxis quadrant, following that quadrant's format.

#### Scenario: Section layout exists
- **WHEN** examining `src/site/asciidoc` after the migration
- **THEN** `index.adoc`, `user/toc.adoc`, `admin/toc.adoc`, `architecture/toc.adoc`, and `contributor/toc.adoc` all exist

#### Scenario: Pages are single-quadrant
- **WHEN** examining any page in the new tree
- **THEN** its content matches exactly one Diataxis quadrant (tutorial walkthrough, task-oriented how-to steps, explanation without tasks, or dense factual reference) and no page mixes quadrants

### Requirement: Lossless migration of existing content
All information present in legacy pages (`reference/`, `contributor/`) SHALL appear in the new tree, with mixed-quadrant content split across appropriate pages. Personal details — personal usernames (e.g. `charliemordant`, `cmordantlocal`) and absolute home-directory paths (e.g. `/Users/<name>/...`) — SHALL be replaced with generic placeholders.

#### Scenario: Legacy usage steps preserved
- **WHEN** comparing the deployment steps previously in `reference/toc.adoc` against the new `user/` section
- **THEN** every step, command, and configuration example is present in a tutorial or how-to page under `user/`

#### Scenario: No personal details remain
- **WHEN** searching all files under `src/site/asciidoc` for personal usernames or absolute home-directory paths
- **THEN** no matches are found; examples use generic placeholders (e.g. `<your-user>`, `~/.ssh/...`)

### Requirement: Auto-generated blocks match code sources
The role catalog, per-domain variable tables, and repository layout pages SHALL contain auto-generated blocks delimited by `// BEGIN AUTO-GENERATED: <name>` / `// END AUTO-GENERATED` markers. Block content SHALL match the corresponding code sources: role catalog from `ansible/roles/*/galaxy.yml` and README first lines, variable tables from `defaults/main.yml`, repository layout from the directory tree.

#### Scenario: Role catalog is complete
- **WHEN** comparing the auto-generated role catalog block against `ansible/roles/tcharl.*` directories
- **THEN** every role appears in the catalog with its purpose and status, and no removed role remains listed

#### Scenario: Variable tables match defaults
- **WHEN** comparing a domain's variable table block against that domain's role `defaults/main.yml` files
- **THEN** every variable (name and default) matches, including additions and removals

### Requirement: C4 diagrams at context and container levels
A Structurizr DSL workspace SHALL exist at `src/site/diagrams/workspace.dsl` defining a C4 context-level view (developer workstation ↔ platform host) and a C4 container-level view (host services: virtualization VMs, Kubernetes cluster, FreeIPA, NFS, DNS, reverse proxy). No component-level views SHALL be defined. Compiled SVG files SHALL be committed under `src/site/resources/diagrams/` and referenced from pages in the `architecture/` section.

#### Scenario: Both C4 levels rendered
- **WHEN** examining `src/site/resources/diagrams/` after the migration
- **THEN** context-level and container-level SVG files exist, are valid SVGs, and are referenced by at least one page under `architecture/`

#### Scenario: No component level
- **WHEN** examining `workspace.dsl`
- **THEN** it defines system-context and container views only, with no component views

### Requirement: Root AGENTS.md points at the documentation
A root-level `AGENTS.md` SHALL exist at the repository root. It SHALL identify `src/site/asciidoc` as the documentation location, point to the contributor guide (`contributor/toc.adoc`) as the entry point for contributors and agents, and reference the `/update-platform-docs` skill as the mechanism for keeping documentation current after changes.

#### Scenario: AGENTS.md entry points
- **WHEN** reading `AGENTS.md` at the repository root
- **THEN** it links to `src/site/asciidoc/contributor/toc.adoc`, names the four documentation sections, and mentions invoking `/update-platform-docs` after significant changes

### Requirement: Site build passes with the new structure
After the migration, `./mvnw site` SHALL complete successfully. `site.xml` menus SHALL list the four sections (replacing the legacy "Reference Documentation" and "Developer guide" items), and all image references in `.adoc` files SHALL resolve to existing files under `src/site/resources`.

#### Scenario: Build succeeds
- **WHEN** running `./mvnw site` after the migration
- **THEN** it exits with code 0 and generates HTML for every page of the new tree

#### Scenario: Menus match sections
- **WHEN** examining `site.xml`
- **THEN** its documentation menu contains items for the user, admin, architecture, and contributor sections and no longer references removed legacy pages
