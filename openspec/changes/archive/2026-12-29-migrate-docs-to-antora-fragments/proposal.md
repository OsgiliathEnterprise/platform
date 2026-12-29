# Proposal

## Why

Osgiliath's documentation is currently built as a monolithic Maven Site (`src/site/asciidoc`, `pom.xml`, `maven-fluido-skin` 1.8) locked to an aging Java/Maven toolchain, even though the platform itself is a modular ecosystem of 23+ independent Ansible role repositories orchestrated in a strict two-phase deployment sequence. Moving to **Antora documentation fragments** co-locates each building block's documentation (`Why` value pitch, illustrated `What` architecture, and `How` runbooks/reference organized by Diataxis and persona) inside its own repository while aggregating everything into a searchable, visually appealing end-user documentation site driven by the true provisioning-and-configuration user story.

## What Changes

- **Introduce per-repository Antora fragments (`docs/`)**: Add an Antora component fragment (`docs/antora.yml` + `docs/modules/ROOT/`) to every first-party `tcharl.*` role repository (23 roles under `ansible/roles/`, excluding `tcharl.test_role` and upstream forks under `ansible/roles/oss/` and `packer/bento`), plus scaffold `docs/` automatically in `ansible/role-templates/` (`vm/` and `podman/` variants via `create_role.py`).
- **Enforce the `{why, what, how} × Diataxis` fragment layout with meaningful files**:
  - Restrict root `pages/` files in every fragment and in the main platform component strictly to `pages/index.adoc` (concise `Why` pitch, illustrated `What` snapshot, `How` entry) and `pages/toc.adoc` (structured Table of Contents).
  - Organize all subdocuments under `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/<meaningful-name>.adoc` (creating only populated subdirectories, never empty stubs).
  - Target multiple populations cleanly by creating **one page per persona** (e.g. `user`, `admin`, `architect`, `contributor`) when audiences diverge, sharing common text and reusable pitches via Antora `partials/` (`include::partial$...[]`).
- **Build the Main Platform Aggregate (`docs/`) around the ordered User Story**:
  - Author `docs/modules/ROOT/pages/index.adoc` and `toc.adoc` / `nav.adoc` to narrate the complete deployment story in true dependency order: prerequisites & Packer images → Phase 1 `osgiliath-provision.yml` (`ansible_volumes` → `ansible_localuser` → `fail2ban` *before* `ansible_routing` firewall → `ansible_virtualization` & `_guest` → `ansible_containerization`) → static DHCP router intermission → Phase 2 `osgiliath-configure.yml` (fleet baseline → `freeipa_server` & `ansible_users` → `ansible_securehost` & `ansible_nameserver` → Kerberos `nfs_server`/`nfs_client` → `ansible_orchestration` & `_cli` → `kube_certmanager` & `servicemesh` → `reverse_proxy` & `fedora_cockpit`) → day-2 workloads & optional services (`postgresql`, `ceph`, `etchost_append`).
  - Transclude each role fragment's `partial$pitch.adoc` into the aggregate user story and cross-link directly into each fragment.
- **Embed Antora search and a modern end-user UI theme**:
  - Integrate `@antora/lunr-extension` for zero-backend, offline full-text search across all fragments, persona guides, and variable tables.
  - Ship an in-repo `ui/` supplemental theme over the Antora UI bundle providing modern typography, light/dark mode, `⌘K`/`/` search shortcut, Intent × Diataxis × Persona badges, `@asciidoctor/tabs`, copy-code buttons, right-hand scrollspy TOC, and a **persistent Platform User-Story sidebar** with sequential Prev/Next story navigation so readers never lose lifecycle context inside a fragment.
- **Migrate all existing documentation losslessly & repair submodule metadata**:
  - Redistribute all 43 existing `.adoc` pages from `src/site/asciidoc/**`, C4 Structurizr diagrams (`workspace.dsl` + compiled SVGs), and auto-generated blocks into `docs/` and the corresponding role `docs/` fragments, keeping personal details scrubbed.
  - Register the missing `.gitmodules` mapping for `ansible/roles/tcharl.fedora_cockpit` so fresh clones and CI check out every fragment deterministically.
- **BREAKING — Retire Maven completely & modernize CI/CD and tooling**:
  - Delete `pom.xml`, `mvnw`, `mvnw.cmd`, `.mvn/`, `src/site/`, `src/main/`, and Maven entries in `.gitignore`.
  - Replace `.github/workflows/documentation.yml` and `.github/workflows/documentation-pr.yml` with Node.js + Antora build and GitHub Pages publishing workflows.
  - Update `.opencode/skills/update-platform-docs`, `AGENTS.md`, `README.md`, and `CONTRIBUTING.md` to target the distributed Antora fragments and gate on `npm run docs:build`.

## Capabilities

### New Capabilities
- `antora-site-ui-and-publishing`: Antora playbook aggregation across local role submodule fragments, `@antora/lunr-extension` offline search indexing, modern end-user UI theme with persistent user-story navigation and dark mode, and GitHub Actions PR verification + GitHub Pages deployment.

### Modified Capabilities
- `platform-documentation`: Replaces the monolithic four-folder `src/site/asciidoc` Maven site layout with distributed per-repo `docs/` Antora fragments + the `platform/docs/` user-story aggregate, enforcing `index.adoc`/`toc.adoc`-only roots, `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/` subdocuments, persona-dedicated pages backed by `partials/`, illustrated `What` architecture diagrams, role-template `docs/` scaffolding, and Maven retirement.
- `documentation-maintenance`: Updates `/update-platform-docs` (`scan-sources.sh`, `render-diagrams.sh`, reverse-lookup mappings, and quality gates) to regenerate auto-generated blocks across distributed Antora fragments and validate via the Antora build instead of `./mvnw site`.

## Impact

- **Removed**: `pom.xml`, `mvnw`, `mvnw.cmd`, `.mvn/`, `src/site/**`, `src/main/**`, `velocity.log`
- **Added (platform root)**: `package.json`, `package-lock.json`, `antora-playbook.yml`, `ui/**` (supplemental themepartials/CSS/JS), `docs/**` (main platform Antora component + C4 diagrams)
- **Added (23 role submodules + role templates)**: `ansible/roles/tcharl.*/docs/**` and `ansible/role-templates/{vm,podman}/docs/**` + `ansible/role-templates/create_role.py`
- **Modified**: `.gitmodules` (add `tcharl.fedora_cockpit`), `.github/workflows/documentation.yml`, `.github/workflows/documentation-pr.yml`, `.opencode/skills/update-platform-docs/**`, `AGENTS.md`, `README.md`, `CONTRIBUTING.md`, `.gitignore`
- **BREAKING**: Published GitHub Pages URLs change from Maven Site HTML paths (`user/toc.html`, `admin/toc.html`, etc.) to Antora component/module routes (`platform/index.html`, `<fragment>/index.html`, `<fragment>/how/how-to/...`); `./mvnw site` is replaced by `npm run docs:build`.
