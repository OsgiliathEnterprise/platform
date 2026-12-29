# Design

## Context

Osgiliath currently builds 43 AsciiDoc pages under `src/site/asciidoc/` with `asciidoctor-maven-plugin` 1.5.7 and `maven-fluido-skin` 1.8 via `./mvnw site` (`pom.xml` enforces JDK `[1.8,14)` and has no remaining Java code or active assembly sources). Meanwhile, the platform codebase is organized into 23 first-party `tcharl.*` Ansible role git submodules under `ansible/roles/` (plus 3 upstream forks under `ansible/roles/oss/`, `packer/bento`, and `tcharl.test_role`), orchestrated by `ansible/osgiliath-provision.yml` and `ansible/osgiliath-configure.yml`. Two repository realities constrain the migration:
1. `ansible/roles/tcharl.fedora_cockpit` is tracked as a `160000` gitlink in the index without an entry in `.gitmodules` (causing `git submodule status` to fail until registered).
2. `.gitmodules` uses `git@github.com:OsgiliathEnterprise/...` URLs, and CI (`documentation.yml`) already holds `secrets.GITHUBRSA` for repository access and `gh-pages` deployment.

See `proposal.md` for motivation and `specs/` for normative requirements.

## Goals / Non-Goals

**Goals:**
- Co-locate each first-party role's documentation fragment (`docs/`) inside its own git repository (and scaffold `docs/` in `ansible/role-templates/` for new roles) while aggregating all 23 role fragments + `platform/docs/` into a single unified Antora site.
- Guarantee deterministic offline local and CI builds against the exact submodule commits checked out in `platform`.
- Deliver an appealing, modern end-user UI with `@antora/lunr-extension` offline search, light/dark mode, Intent × Diataxis × Persona badges, and a persistent ordered User-Story sidebar.
- Migrate all 43 existing pages losslessly into the `{why,what,how}/{explanation,tutorial,how-to,reference}/` + persona-partial hierarchy and completely retire Maven (`pom.xml`, `mvnw*`, `.mvn/`, `src/`).

**Non-Goals:**
- Adding custom Osgiliath `docs/` commits to upstream forks (`ansible/roles/oss/*`, `packer/bento`) or internal test fixtures (`tcharl.test_role`).
- Maintaining a separate external repository/build pipeline for a forked Gulp Antora UI bundle.
- Requiring external SaaS search backends (Algolia/Typesense) or Java/Maven during standard site builds (`npm run docs:build`).

## Decisions

### D1: Multi-Component Antora over Local Worktree `start_paths` (`url: .`)
Each first-party role repository owns a standalone Antora component at `docs/antora.yml` (`name: <component-slug>`, `version: ~`, `nav: [modules/ROOT/nav.adoc]`), and the root repository owns `docs/antora.yml` (`name: platform`, `version: ~`, set as `site.start_page: platform::index.adoc`). In `antora-playbook.yml`, `content.sources` mounts `url: .` (`branches: HEAD`) with explicit `start_paths` listing `docs` and every `ansible/roles/tcharl.<role>/docs`.
- **Rationale**: Using `url: .` with checked-out submodules builds deterministically against the exact submodule SHAs pinned in `platform`, works 100% offline, and previews uncommitted worktree edits across both `platform` and role submodules. Note: because Antora's git collector ignores nested gitlinks when reading git trees unless reading the worktree, `url: .` with `branches: HEAD` reads the local worktree for uncommitted/submodule directories when each submodule is either listed as its own local `url: ./ansible/roles/tcharl.<role>` (`start_path: docs`) or collected via worktree sources. Using `url: ./ansible/roles/tcharl.<role>` (`branches: HEAD`, `start_path: docs`) per submodule repo guarantees Antora's isomorphic-git resolver reads each submodule's own git repository and local worktree cleanly!
- **Alternatives considered**:
  - *Remote GitHub URLs in `antora-playbook.yml`*: Breaks offline builds and cannot test unpushed PR/local edits across submodules.
  - *Single shared `name: platform` distributed component*: Forces non-standard module names (`modules/<role>/`) inside standalone role repos instead of idiomatic `modules/ROOT/`.

### D2: Component Slugs, Lifecycle Metadata, and Persistent User-Story Navigation
Stock Antora hides other components inside a bottom-left switcher drawer sorted alphabetically, which breaks the deployment narrative when clicking into a role fragment. Instead, each component's `antora.yml` declares `asciidoc.attributes` metadata (`page-story-phase`, `page-story-order`, `page-story-step`, and `page-role-name`), while `ui/helpers/storyNeighbors.js` defines the canonical lifecycle order and computes previous/next links from the available component map. `ui/` overrides `partials/nav-explore.hbs` / `nav-menu.hbs` to render a **persistent ordered Platform Story sidebar** grouping components by lifecycle phase (`0. Prerequisites`, `1. Provision Bare Metal`, `2. Configure Fleet`, `3. Optional & Day-2 Workloads`), expanding the active component's `nav.adoc` inline in its true execution slot (e.g., `1.3 Fail2ban` right before `1.4 Firewall & Routing`).
- **Component slug convention**: Strip `tcharl.` and `ansible_` noise where clearer while keeping 1:1 traceability in `antora.yml` `title` and role catalog (e.g., `volumes`, `localuser`, `fail2ban`, `routing`, `virtualization`, `virtualization-guest`, `containerization`, `hostname`, `freeipa-server`, `users`, `securehost`, `nameserver`, `nfs-server`, `nfs-client`, `orchestration`, `orchestration-cli`, `kube-certmanager`, `servicemesh`, `reverse-proxy`, `fedora-cockpit`, `postgresql`, `ceph`, `etchost-append`, plus `platform`).

### D3: Strict `{why, what, how} × Diataxis` Matrix + Persona `partials/`
Every component (`platform` and all 23 role fragments) enforces the exact same file layout under `docs/modules/ROOT/`:
- `pages/index.adoc` and `pages/toc.adoc` are the **only** files at the root of `pages/`.
  - `pages/index.adoc` presents the concise executive **Why** (transcluding `partial$pitch.adoc`), **What** (embedding the architecture SVG), and **How** (minimal inventory/playbook usage + links to subdocuments, plus sequential Prev/Next story cards).
  - `pages/toc.adoc` renders the complete human-scannable TOC organized by `Why`, `What`, and `How`.
- All deeper articles live under `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/<meaningful-topic>[-<persona>].adoc`. Unpopulated subdirectories are omitted.
- When multiple personas (`user`, `admin`, `architect`, `contributor`) need distinct guidance on the same capability, each persona gets its own page (`-user.adoc`, `-admin.adoc`, etc.) and shared mechanics live in `partials/<topic>.adoc`.
- `platform::index.adoc` composes the full User Story by transcluding each role's pitch via `include::<slug>:ROOT:partial$pitch.adoc[]` and linking to `xref:<slug>::index.adoc[]`.

### D4: Search & End-User Theme Architecture (`@antora/lunr-extension` + Supplemental `ui/`)
- **Toolchain**: Root `package.json` pins `@antora/cli`, `@antora/site-generator`, `@antora/lunr-extension`, and `@asciidoctor/tabs` (Node 22 LTS).
- **Search**: `@antora/lunr-extension` runs during `antora antora-playbook.yml`, generating a static Lunr index (`search-index.js`) across all 24 components including variable reference tables, wired to a header search bar with `/` and `Cmd+K` / `Ctrl+K` keyboard shortcut support.
- **Supplemental UI (`./ui`)**: Overlays Antora's default UI bundle via `ui.supplemental_files: ./ui`:
  - Custom Handlebars partials: `header-content.hbs` (brand, instant search input, persona/journey quick links, light/dark toggle, GitHub link), `nav.hbs` / `nav-explore.hbs` (persistent lifecycle-ordered component + active-fragment tree), `article.hbs` (Intent + Diataxis + Persona pill badges derived from `page-intent` / path attributes, clean ~74ch typography, Prev/Next story footer), `head-styles.hbs`, and `footer-scripts.hbs`.
  - Modern CSS token system (`ui/css/osgiliath-theme.css`) evolving the palette from legacy `site.css` with full `[data-theme="dark"]` support, Inter/system-ui + JetBrains Mono stack, elevated `.hero-banner`, `.story-step`, `.doc-card`, styled admonitions, sticky right-hand "On this page" TOC, and one-click clipboard copy on all listing blocks.

### D5: Legacy Page Routing & Diagram Strategy
- **43 legacy pages routing**:
  - *Cross-cutting pages → `platform` (`docs/modules/ROOT/pages/`)*: `index.adoc` + `user/explanation-topology-and-roles.adoc` → `index.adoc`, `why/explanation/two-phase-deployment.adoc`, `what/explanation/reference-topology-and-roles.adoc`; `architecture/explanation-platform-concepts.adoc` → `what/explanation/c4-platform-architecture.adoc` (embedding C4 Context & Container SVGs from `docs/diagrams/workspace.dsl`); `architecture/reference-repo-layout.adoc` & `reference-role-catalog.adoc` → `what/reference/`; `architecture/reference-packer.adoc` & `contributor/howto-publish-boxes.adoc` → `what/reference/packer-images.adoc` & `how/how-to/publish-vagrant-boxes-contributor.adoc`; `user/tutorial-first-deployment.adoc` & `tutorial-deploy-kubernetes-workload.adoc` → `how/tutorial/`; `contributor/*` → `how/how-to/*-contributor.adoc` & `how/reference/best-practices-contributor.adoc`.
  - *Role-owned pages → corresponding role `docs/` fragments*: e.g. `admin/explanation-fail2ban.adoc` + `admin/howto-fail2ban.adoc` → `tcharl.fail2ban`; `user/howto-configure-routing-firewall.adoc` → `tcharl.ansible_routing`; `admin/explanation-freeipa.adoc` + `explanation-idm.adoc` + `howto-repair-idm.adoc` + `user/explanation-idm-as-dns.adoc` + `user/howto-authenticate-freeipa.adoc` → split cleanly across `tcharl.freeipa_server`, `tcharl.ansible_securehost`, and `tcharl.ansible_nameserver` by persona (`-user` / `-admin`) with shared `partials/`; `user/howto-manage-volumes.adoc` + `architecture/reference-storage.adoc` → `tcharl.ansible_volumes` / `tcharl.ceph`; `user/howto-configure-mountpoint.adoc` + `admin/howto-renew-nfs-tickets.adoc` → `tcharl.nfs_server` & `tcharl.nfs_client`; `admin/howto-manage-vms.adoc` + `user/howto-configure-vms.adoc` + `architecture/reference-virtualization.adoc` → `tcharl.ansible_virtualization` & `_guest`; `architecture/reference-containerization.adoc` → `tcharl.ansible_containerization`; `architecture/reference-orchestration.adoc` + `user/howto-connect-kubectl.adoc` + `admin/howto-uninstall-kubernetes.adoc` → `tcharl.ansible_orchestration` & `_cli`; `user/howto-issue-certificates-certmanager.adoc` → `tcharl.kube_certmanager`; `user/howto-use-service-mesh.adoc` → `tcharl.servicemesh`; `user/howto-expose-service-proxy.adoc` → `tcharl.reverse_proxy`; `user/howto-configure-postgresql-datasources.adoc` → `tcharl.postgresql`; `admin/reference-variables.adoc` → distributed per-role `how/reference/role-variables.adoc` auto-generated blocks.
- **Diagrams**: Platform C4 SVGs remain compiled from `docs/diagrams/workspace.dsl` via `render-diagrams.sh`. Each of the 23 role fragments includes a clean, self-contained architectural SVG (`docs/modules/ROOT/images/architecture.svg`) illustrating its daemon/network/storage flow so `npm run docs:build` has zero runtime Graphviz/Java/network dependency.

### D6: CI Publishing & Tooling Gate Migration
- Repair `.gitmodules` by adding `ansible/roles/tcharl.fedora_cockpit` (`git@github.com:OsgiliathEnterprise/fedora_cockpit.git` or matching origin; verified during apply).
- Update `.github/workflows/documentation-pr.yml` (checkout with submodules → `actions/setup-node` → `npm ci` → `npm run docs:build` with `--attribute page-pagination` and strict `failure_level: error` on broken xrefs).
- Update `.github/workflows/documentation.yml` to build `./build/site` via Antora on pushes to `master`/`tags/*` and publish directly to `gh-pages` (preserving existing GitHub Pages repository branch configuration while eliminating Maven `scm-publish`).

## Risks / Trade-offs

- **[Submodule checkout in CI over SSH `.gitmodules` URLs]** → Configure SSH key (`secrets.GITHUBRSA` via `webfactory/ssh-agent` or existing key setup) or HTTPS `insteadOf` fallback before `git submodule update --init --recursive` so CI reliably checks out all 23 role fragments.
- **[24-repository commit coordination]** → Committing `docs/` inside 23 role submodules advances submodule pointers in `platform`; keep changes inside each submodule strictly scoped to `docs/**` so role runtime tasks/tests are untouched, and stage updated submodule pointers atomically in `platform`.
- **[Broken legacy external bookmarks (`user/toc.html`)]** → Accepted breaking URL transition (noted in `proposal.md`); root `index.html` redirects via Antora `site.start_page` directly to the new User-Story landing page (`platform/index.html`), and `README.md` / `CONTRIBUTING.md` links are updated in the same change.
- **[Sidebar density with 24 components]** → Group role fragments under collapsible lifecycle phases (`Provision`, `Configure`, `Optional Workloads`) in the persistent sidebar so only the active phase and active fragment expand by default.

## Migration Plan

1. **Bootstrap Antora & Theme**: Add `package.json`, `antora-playbook.yml` (`failure_level: error`), `@antora/lunr-extension`, `@asciidoctor/tabs`, and `./ui` supplemental theme; repair `.gitmodules` for `tcharl.fedora_cockpit`.
2. **Scaffold `platform/docs/` & Pilot Fragments**: Move C4 `workspace.dsl` + SVGs into `docs/`, author the ordered `platform` User Story + cross-cutting pages, and build two pilot fragments (`tcharl.fail2ban` and `tcharl.ansible_routing`) end-to-end to validate layout, cross-repo `partial$pitch.adoc` transclusion, search indexing, and theme UX.
3. **Populate Remaining 21 First-Party Role Fragments & Role Templates**: Migrate all remaining role-specific content, architecture SVGs, and auto-generated `variables:<role>` reference pages across `ansible/roles/tcharl.*/docs/`; add `docs/` skeleton to `ansible/role-templates/{vm,podman}/` and `create_role.py`.
4. **Update Automation, CI & Retire Maven**: Update `.opencode/skills/update-platform-docs` (`scan-sources.sh`, `render-diagrams.sh`, references, quality gates), replace `.github/workflows/documentation*.yml`, update `AGENTS.md` / `README.md` / `CONTRIBUTING.md`, delete `pom.xml`, `mvnw*`, `.mvn/`, `src/`, and run all verification gates.
