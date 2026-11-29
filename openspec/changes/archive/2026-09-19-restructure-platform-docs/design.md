## Context

See proposal.md for motivation. Constraints shaping this design:

- The build pipeline (`./mvnw site` → asciidoctor-maven-plugin → fluido skin → gh-pages) is unchanged by this work; only content and `site.xml` menus move.
- Change `platform-docs-skill` provides the tooling this migration relies on: `scan-sources.sh` (fact extraction), `render-diagrams.sh` (Structurizr → SVG), and the auto-block convention. **This change must be applied after `platform-docs-skill`.**
- The legacy tree is small (16 `.adoc` files), which makes a single-shot cutover feasible in one PR.

## Goals / Non-Goals

**Goals:**
- Cut over completely to the four-section Diataxis tree in one change, with zero information loss from legacy pages
- Introduce C4 context + container diagrams (Structurizr DSL → committed SVGs)
- Scaffold all auto-generated blocks populated from live code sources
- Create root `AGENTS.md` and fix all inbound links (`CONTRIBUTING.md`, `README.md`)

**Non-Goals:**
- No new deep-dive content beyond what legacy pages already contain plus auto-block facts — writing fresh tutorials/how-tos in depth is follow-up work; this change migrates, splits, scrubs, and scaffolds
- No CI workflow changes (existing build/publish workflows keep working)
- No C4 component level

## Decisions

### D1: Single-shot cutover — build new tree alongside legacy, remove legacy in the same PR

Build all new pages first, verify losslessness against the mapping table (D2), then delete the legacy `reference/` tree and update `site.xml` in the same change.
Rationale: a mixed old+new tree would confuse readers and break the skill's first-run detection; the tree is small enough that one PR is reviewable.
Alternative considered: incremental multi-PR migration — rejected (long-lived ambiguity, duplicated content during transition).

### D2: Explicit legacy → new content mapping table

| Legacy page | New location(s) | Quadrant |
|---|---|---|
| `reference/toc.adoc` — usage steps (clone, provision VMs, configure VMs, kubectl) | `user/tutorial-first-deployment.adoc`, `user/howto-configure-vms.adoc`, `user/howto-connect-kubectl.adoc` | tutorial / how-to |
| `reference/toc.adoc` — platform concepts list | `architecture/explanation-platform-concepts.adoc` (orientation page linking to building-block pages) | explanation |
| `reference/virtualization/{virtualmachines,containers}.adoc`, `reference/packer/*.adoc` | `architecture/reference-virtualization.adoc`, `architecture/reference-packer.adoc` | reference |
| `reference/containerization/introduction.adoc`, `reference/orchestration/introduction.adoc`, `reference/storage/introduction.adoc` | `architecture/reference-containerization.adoc`, `architecture/reference-orchestration.adoc`, `architecture/reference-storage.adoc` | reference |
| `reference/admin/fail2ban.adoc`, `reference/admin/freeipa.adoc`, `reference/security/idm.adoc` | `admin/howto-fail2ban.adoc`, `admin/explanation-freeipa.adoc`, `admin/explanation-idm.adoc` (+ how-to pages where task content exists) | how-to / explanation |
| `contributor/setup/install.adoc` | `contributor/howto-setup-dev-env.adoc` | how-to |
| `contributor/implement/role.adoc` | `contributor/howto-create-role.adoc` | how-to |
| `contributor/run/role-test.adoc` | `contributor/howto-test-role.adoc` | how-to |
| `contributor/publish/vagrant.adoc` | `contributor/howto-publish-boxes.adoc` | how-to |

New pages with no legacy source: `index.adoc`, section `toc.adoc` files, `architecture/reference-repo-layout.adoc` (auto-block), `architecture/reference-role-catalog.adoc` (auto-block), per-domain variable tables in `admin/` (auto-blocks), `contributor/reference-best-practices.adoc` (distilled from `CONTRIBUTING.md` + role conventions), `diagrams/workspace.dsl`, root `AGENTS.md`.

Rationale: an explicit table makes losslessness checkable (verification task greps key facts) and keeps the migration reviewable page-by-page.
Personal-detail scrubbing applies to every migrated page: usernames → `<your-user>`, `/Users/<name>/...` → `~/...` or generic paths, example hostnames kept but de-personalized where they encode a personal identity.

### D3: C4 diagram content — context + container levels only

- **Context view**: developer workstation (ssh/kubectl) ↔ Osgiliath Platform (single host); external: internet (package/container pulls).
- **Container view** (on the host): libvirt VMs (master/worker), Kubernetes cluster, FreeIPA server, NFS server, bind9 DNS, nginx reverse proxy (docker container), container registry; storage volumes as data stores.
- No component level (per project decision).

### D4: Auto-block population via the skill's scan script

Run `scan-sources.sh` from change `platform-docs-skill` and place its output inside marked blocks in `architecture/reference-role-catalog.adoc`, `architecture/reference-repo-layout.adoc`, and per-domain variable tables under `admin/`. Blocks are regenerated, never hand-edited.
Rationale: guarantees the "blocks match sources" requirement by construction; keeps this change from duplicating extraction logic.

### D5: Navigation — `site.xml` menus + `index.adoc` landing

Replace the two legacy menu items with four (User guide, Administration, Architecture, Contributor) pointing at each section's `toc.html`. `index.adoc` links all four TOCs with a one-line audience description each.

## Risks / Trade-offs

- [Content loss during migration] → D2 mapping table + verification task: before deleting legacy pages, grep the new tree for key facts (playbook names, inventory names, every command block) and confirm presence; review the full diff before merge.
- [Published-site URL breakage (`reference/toc.html` → `user/toc.html`)] → update all inbound links in `CONTRIBUTING.md`/`README.md` in the same change; acceptable for an internal platform (flagged BREAKING in proposal).
- [structurizr-cli unavailable on the authoring machine] → install locally or render via Docker; SVGs are committed so CI and readers never need the CLI.
- [Large single diff] → tasks ordered skeleton-first, section-by-section, so each review chunk is coherent; legacy deletion is the final task after verification.

## Migration Plan

1. Apply change `platform-docs-skill` (prerequisite — provides scan/render scripts).
2. Execute this change's tasks in order: skeleton → per-section migration → diagrams → auto-blocks → navigation/links → AGENTS.md → legacy deletion → build gate.
3. Rollback = revert the PR; legacy files are deleted within the same PR, so `git restore` recovers them.

## Open Questions

None — quadrant assignments for borderline pages (e.g. fail2ban as how-to vs explanation) are resolved in D2 by content inspection at migration time: task-oriented content becomes how-to, rationale-only content stays explanation.
