# Spec Delta

## ADDED Requirements

### Requirement: Per-repository Antora fragment ownership
Every first-party `tcharl.*` role repository (excluding `tcharl.test_role` and upstream forks under `ansible/roles/oss/` and `packer/bento`) and the root `platform` repository SHALL contain a `docs/` Antora component (`docs/antora.yml` and `docs/modules/ROOT/`), and `.gitmodules` SHALL map every submodule role including `tcharl.fedora_cockpit`.

#### Scenario: First-party role repositories contain valid Antora descriptors
- **WHEN** inspecting `docs/antora.yml` and `docs/modules/ROOT/nav.adoc` across `docs/` and every first-party `ansible/roles/tcharl.*/` directory
- **THEN** every repository defines a valid Antora component descriptor and navigation file, and `git submodule status` succeeds without unmapped gitlinks

### Requirement: Role templates scaffold Antora fragments
Role templates under `ansible/role-templates/` (`vm` and `podman` variants) SHALL automatically scaffold the `docs/` Antora fragment structure for newly instantiated roles.

#### Scenario: Role scaffolding generates fragment skeleton
- **WHEN** `create_role.py` instantiates a new `vm` or `podman` role
- **THEN** the generated role includes `docs/antora.yml`, `docs/modules/ROOT/nav.adoc`, `partials/pitch.adoc`, `pages/index.adoc`, `pages/toc.adoc`, and `pages/how/reference/role-variables.adoc`

### Requirement: Strict root-file and Why-What-How Diataxis page hierarchy
Within every Antora module's `pages/` directory (`platform` and each role fragment), `index.adoc` and `toc.adoc` SHALL be the only root files. All subdocuments SHALL have meaningful filenames placed under `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/`, where each page belongs to the single Diataxis quadrant of its parent directory and empty directories are omitted.

#### Scenario: Only index.adoc and toc.adoc exist at pages root
- **WHEN** listing regular files directly inside any `docs/modules/ROOT/pages/` directory
- **THEN** only `index.adoc` and `toc.adoc` exist at that level, referencing the Level-1 `why`, `what`, and `how` sections

#### Scenario: Subdocuments match their Why-What-How and Diataxis path
- **WHEN** examining any non-root `.adoc` page inside `pages/`
- **THEN** its path matches `pages/(why|what|how)/(explanation|tutorial|how-to|reference)/<meaningful-name>.adoc` and its content conforms strictly to that single Diataxis quadrant

### Requirement: Persona-specific pages with shared partials
Whenever a topic in `platform` or a role fragment targets multiple populations (`user`, `admin`, `architect`, or `contributor`), the documentation SHALL provide a dedicated page per persona rather than mixing audiences in one article, and common text shared across personas SHALL reside in `docs/modules/ROOT/partials/` and be included via Antora `partial$` directives.

#### Scenario: Multi-persona workflow uses separate pages and shared partial
- **WHEN** a capability documents distinct workflows for end users and administrators
- **THEN** each persona has its own meaningfully named page under `{why,what,how}/<diataxis>/` and shared mechanics are transcluded from `partials/` without duplicated prose

#### Scenario: Reusable fragment pitch partial exists
- **WHEN** examining any first-party role fragment's `docs/modules/ROOT/partials/` directory
- **THEN** `pitch.adoc` exists and states the role's pitch sentence, target host group, and concrete added value

### Requirement: Main platform user-story aggregate in execution order
The root `platform` component (`docs/modules/ROOT/pages/index.adoc`, `toc.adoc`, and `nav.adoc`) SHALL narrate the end-to-end deployment user story in true playbook execution order across prerequisites, Phase 1 provisioning (`osgiliath-provision.yml`), router static DHCP intermission, Phase 2 fleet configuration (`osgiliath-configure.yml`), and day-2 workloads, transcluding role pitches and linking into each role fragment.

#### Scenario: Execution dependencies are explained in order
- **WHEN** reading the `platform` landing user story and table of contents
- **THEN** Phase 1 precedes Phase 2 and dependent roles appear in true playbook order (volumes, local user, `fail2ban` before `ansible_routing` firewall, virtualization/VMs, containers, then baseline, FreeIPA, enrollment/DNS, Kerberos NFS, Kubernetes, `cert-manager`/Istio, and reverse proxy/Cockpit) with working `xref:` links to each fragment

### Requirement: Illustrated fragment architecture
Every role fragment's `What` coverage (in `pages/index.adoc` or `pages/what/explanation/`) SHALL embed at least one architectural illustration depicting the role's runtime components, ports, files, or trust boundaries on its target machine.

#### Scenario: Role fragment embeds architecture visual
- **WHEN** inspecting a first-party role fragment's `What` documentation
- **THEN** it renders a valid architectural diagram stored under `docs/modules/ROOT/images/` illustrating how the role operates

### Requirement: Legacy Maven site artifacts retired
All legacy Maven site and wrapper files (`pom.xml`, `mvnw`, `mvnw.cmd`, `.mvn/`, `src/site/`, `src/main/`, and `velocity.log`) SHALL be removed from the repository, and root `README.md` and `CONTRIBUTING.md` links SHALL point to the Antora documentation structure and build commands.

#### Scenario: No Maven build files remain
- **WHEN** checking the repository root after migration
- **THEN** `pom.xml`, `mvnw`, `mvnw.cmd`, `.mvn/`, and `src/site/` no longer exist

## MODIFIED Requirements

### Requirement: Lossless migration of existing content
All information present in legacy `src/site/asciidoc/` pages SHALL appear across the `docs/` platform aggregate and `ansible/roles/tcharl.*/docs/` fragments under `{why,what,how}/{explanation,tutorial,how-to,reference}/`. Personal details — personal usernames, personal email addresses, and `/Users/<name>/...` paths — SHALL be replaced with generic placeholders.

#### Scenario: Legacy usage steps preserved
- **WHEN** comparing every tutorial, how-to recipe, explanation, and reference topic from `src/site/asciidoc/` against `docs/` and `ansible/roles/tcharl.*/docs/`
- **THEN** every step, command, and configuration example is present in `docs/` or the owning role's `docs/` fragment

#### Scenario: No personal details remain
- **WHEN** searching all files under `docs/` and `ansible/roles/tcharl.*/docs/` for personal usernames, personal emails, or absolute home-directory paths
- **THEN** no matches are found and examples use generic placeholders (`<your-user>`, `<local-user>`, `<ipa-user>`, `~/.ssh/id_osgiliath`)

### Requirement: Auto-generated blocks match code sources
The role catalog, playbook catalog, repository layout, and per-role variable tables SHALL use `// BEGIN AUTO-GENERATED: <name>` and `// END AUTO-GENERATED` markers inside `reference/` pages only. Platform catalogs SHALL live in `docs/modules/ROOT/pages/`, while each role's `variables:<role>` block SHALL live in `ansible/roles/<role>/docs/modules/ROOT/pages/how/reference/` matching `defaults/main.yml`.

#### Scenario: Role catalog is complete
- **WHEN** comparing the auto-generated role catalog block in `docs/` against first-party `ansible/roles/tcharl.*` directories
- **THEN** every role appears in the catalog with its version, purpose, and fragment `xref:`, and no removed role remains listed

#### Scenario: Variable tables match defaults
- **WHEN** comparing a role fragment's `variables:<role>` table block against that role's `defaults/main.yml`
- **THEN** every variable (name and default) matches, including additions and removals

### Requirement: C4 diagrams at context and container levels
A Structurizr DSL workspace SHALL exist at `docs/diagrams/workspace.dsl` defining a C4 context-level view (developer workstation ↔ platform host) and a C4 container-level view (virtualization VMs, Kubernetes cluster, FreeIPA, NFS, DNS, reverse proxy, Cockpit), with no component-level views. Compiled SVG files SHALL be committed under `docs/modules/ROOT/images/diagrams/` and referenced from `docs/` `what/` pages.

#### Scenario: Both C4 levels rendered
- **WHEN** examining `docs/modules/ROOT/images/diagrams/` after the migration
- **THEN** context-level and container-level SVG files exist, are valid SVGs, and are referenced by at least one `what/` page in `docs/`

#### Scenario: No component level
- **WHEN** examining `docs/diagrams/workspace.dsl`
- **THEN** it defines system-context and container views only, with no component views

### Requirement: Root AGENTS.md points at the documentation
A root-level `AGENTS.md` SHALL exist at the repository root identifying `docs/` and `ansible/roles/tcharl.*/docs/` as the Antora documentation locations, documenting the `index.adoc`/`toc.adoc` root rule, `{why,what,how} × Diataxis` hierarchy, and persona/partials conventions, pointing to the contributor guide, and referencing `/update-platform-docs` and `npm run docs:build`.

#### Scenario: AGENTS.md entry points
- **WHEN** reading `AGENTS.md` at the repository root
- **THEN** it documents `docs/` and `ansible/roles/tcharl.*/docs/`, links to the contributor documentation, and mentions invoking `/update-platform-docs` and verifying with `npm run docs:build`

## REMOVED Requirements

### Requirement: Four-section Diataxis-compliant tree
**Reason**: The monolithic four-folder `src/site/asciidoc/{user,admin,architecture,contributor}` layout is superseded by per-repository Antora `docs/` fragments and the `platform/docs/` user-story aggregate organized by `{why,what,how}/{explanation,tutorial,how-to,reference}/` with dedicated pages per persona.
**Migration**: Content moves into `docs/modules/ROOT/pages/` and `ansible/roles/tcharl.*/docs/modules/ROOT/pages/` under `{why,what,how}/<diataxis>/` with persona-specific pages and shared `partials/`.

### Requirement: Site build passes with the new structure
**Reason**: Maven Site (`./mvnw site`) and `src/site/site.xml` are retired completely in favor of Antora.
**Migration**: Replaced by `Legacy Maven site artifacts retired` in `platform-documentation` and `Antora playbook aggregates platform and role fragments` in `antora-site-ui-and-publishing`.
