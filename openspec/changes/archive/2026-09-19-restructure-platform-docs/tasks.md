## 1. Prerequisite and skeleton

- [x] 1.1 Verify change `platform-docs-skill` is applied (`.opencode/skills/update-platform-docs/scripts/scan-sources.sh` exists) — verify by listing the skill directory; if missing, apply that change first
- [x] 1.2 Create the new tree skeleton: `index.adoc`, and `user/toc.adoc`, `admin/toc.adoc`, `architecture/toc.adoc`, `contributor/toc.adoc` with section titles — verify all five files exist under `src/site/asciidoc`

## 2. Migrate user/ (from legacy reference/toc.adoc usage steps)

- [x] 2.1 Create `user/tutorial-first-deployment.adoc` (tutorial quadrant: hands-on clone → provision → configure walkthrough) from the usage steps in `reference/toc.adoc`, scrubbing personal details to placeholders — verify every command block from the legacy usage section appears and no `/Users/<name>` or personal username remains
- [x] 2.2 Create `user/howto-configure-vms.adoc` (how-to quadrant: VM provisioning + inventory/ssh configuration tasks) and `user/howto-connect-kubectl.adoc` (how-to quadrant: kubectl context setup) — verify each page is task-oriented numbered steps with no explanation content mixed in
- [x] 2.3 Update `user/toc.adoc` to list the section pages — verify all links resolve to existing files

## 3. Migrate admin/ (from legacy reference/admin, reference/security)

- [x] 3.1 Create `admin/howto-fail2ban.adoc` from `reference/admin/fail2ban.adoc`, reclassified by content (task-oriented → how-to; rationale-only paragraphs moved to an explanation page if substantial) — verify all configuration facts survive and the page is single-quadrant
- [x] 3.2 Create `admin/explanation-freeipa.adoc` from `reference/admin/freeipa.adoc` and `admin/explanation-idm.adoc` from `reference/security/idm.adoc`, splitting any task content into how-to pages — verify all facts survive and quadrants are unambiguous
- [x] 3.3 Update `admin/toc.adoc` to list the section pages — verify all links resolve

## 4. Create architecture/ (building blocks, layout, diagrams)

- [x] 4.1 Migrate building-block pages: `reference/virtualization/*.adoc` → `architecture/reference-virtualization.adoc`, `reference/packer/*.adoc` → `architecture/reference-packer.adoc`, and the containerization/orchestration/storage introductions to their own reference pages; create `architecture/explanation-platform-concepts.adoc` as an orientation page linking them — verify every fact from the six legacy files appears in exactly one new page
- [x] 4.2 Create `src/site/diagrams/workspace.dsl` with C4 context view (developer workstation ↔ platform host) and container view (libvirt VMs, Kubernetes cluster, FreeIPA, NFS, bind9, nginx reverse proxy, container registry), no component views — verify the DSL parses (`structurizr-cli validate` or equivalent)
- [x] 4.3 Render SVGs to `src/site/resources/diagrams/` via `render-diagrams.sh` and reference both diagrams from an architecture page — verify both SVG files exist, are valid SVG, and are referenced by at least one `.adoc` file
- [x] 4.4 Update `architecture/toc.adoc` to list all section pages including the diagram references — verify all links resolve

## 5. Migrate contributor/ and add best practices

- [x] 5.1 Migrate the four legacy contributor pages to single-quadrant how-to pages: `howto-setup-dev-env.adoc`, `howto-create-role.adoc`, `howto-test-role.adoc`, `howto-publish-boxes.adoc` — verify all commands and facts from the legacy pages survive
- [x] 5.2 Create `contributor/reference-best-practices.adoc` distilled from `CONTRIBUTING.md` conventions plus role conventions (molecule/tox/uv patterns, per-role AGENTS.md expectations) — verify it is dense factual reference content with no tutorial steps
- [x] 5.3 Update `contributor/toc.adoc` to list all section pages — verify all links resolve

## 6. Scaffold auto-generated blocks

- [x] 6.1 Run `scan-sources.sh`, create `architecture/reference-role-catalog.adoc` and `architecture/reference-repo-layout.adoc` with the catalog and directory tree inside balanced `// BEGIN/END AUTO-GENERATED` markers — verify every `ansible/roles/tcharl.*` role appears in the catalog block
- [x] 6.2 Add per-domain variable tables (inside auto-generated blocks) to the relevant `admin/` pages, generated from `defaults/main.yml` sources — verify each table matches its source file's variables and defaults

## 7. Navigation and inbound links

- [x] 7.1 Write `index.adoc` landing page linking the four section TOCs with audience descriptions — verify all four links resolve
- [x] 7.2 Update `src/site/site.xml`: replace "Reference Documentation" / "Developer guide" menu items with User guide, Administration, Architecture, Contributor pointing at the new `toc.html` paths; remove references to deleted legacy pages — verify no menu item points at a removed file
- [x] 7.3 Update doc links in `CONTRIBUTING.md` and `README.md` (e.g. `reference/toc.html` → `user/toc.html`) — verify `grep -r "reference/toc" CONTRIBUTING.md README.md` returns no matches

## 8. Root AGENTS.md

- [x] 8.1 Create root `AGENTS.md`: identifies `src/site/asciidoc` as the documentation location, names the four sections, points to `contributor/toc.adoc` as entry point, and instructs running `/update-platform-docs` after significant changes — verify all referenced paths exist

## 9. Legacy removal and final gates

- [x] 9.1 Verify losslessness: grep the new tree for key facts from every legacy page (playbook names `osgiliath-provision.yml`, `osgiliath-configure.yml`, inventory names, each command block) — verify all found before deletion
- [x] 9.2 Delete the fully migrated legacy pages (`reference/` tree; `contributor/` legacy files replaced in place or removed) and confirm no dangling links remain anywhere under `src/site/asciidoc` — verify a link check (or grep for `.adoc` references) finds no broken targets
- [x] 9.3 Run `./mvnw site` and verify exit code 0 with HTML generated for every page of the new tree
- [x] 9.4 Final personal-detail scan across `src/site/asciidoc` (usernames, `/Users/<name>` paths) — verify zero matches
