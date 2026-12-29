# Tasks

## 1. Submodule Metadata & Antora Toolchain Bootstrap

- [x] 1.1 Register `ansible/roles/tcharl.fedora_cockpit` in `.gitmodules` (and normalize any mismatched submodule metadata) and verify `git submodule status` exits 0 with no unmapped gitlinks
- [x] 1.2 Add root `package.json` (`docs:build` and `docs:clean` scripts) with `@antora/cli`, `@antora/site-generator`, `@antora/lunr-extension`, and `@asciidoctor/tabs`, update `.gitignore` for `node_modules/` and `build/`, and verify `npm install` completes cleanly
- [x] 1.3 Create root `antora-playbook.yml` configuring `site.start_page: platform::index.adoc`, `@antora/lunr-extension`, `@asciidoctor/tabs`, `runtime.log.failure_level: error`, and `ui.supplemental_files: ./ui`, and verify YAML syntax and playbook options are accepted by `npx antora --version` / dry check

## 2. End-User Supplemental UI Theme & Search UX

- [x] 2.1 Create `./ui` theme stylesheet (`ui/css/osgiliath-theme.css`) and head/footer partials implementing light/dark color tokens, modern typography, ~74ch reading width, sticky right-hand "On this page" TOC, hero/story/card layouts, and styled admonitions, and verify all referenced UI asset paths exist under `./ui`
- [x] 2.2 Implement `./ui/partials/header-content.hbs` and client scripts (`ui/js/`) wiring `@antora/lunr-extension` offline search with `/` and `Cmd+K`/`Ctrl+K` keyboard shortcuts, `localStorage`-persisted light/dark mode toggle, and one-click code-block copy buttons, and verify no missing partial references occur during UI bundling
- [x] 2.3 Implement `./ui/partials/nav-explore.hbs` (persistent lifecycle-ordered Platform Story sidebar keeping phases and active role fragments visible in execution order) and `./ui/partials/article.hbs` (Intent × Diataxis × Persona header badges and sequential Prev/Next story footer links), and verify rendered HTML displays the persistent sidebar, badges, and footer controls on a test build

## 3. Main Platform Aggregate Component & Pilot Role Fragments

- [x] 3.1 Move the Structurizr C4 workspace to `docs/diagrams/workspace.dsl` and compiled System Context and Container SVGs to `docs/modules/ROOT/images/diagrams/`, and verify both SVG files exist and `workspace.dsl` defines zero component-level views
- [x] 3.2 Author pilot Antora fragments in `ansible/roles/tcharl.fail2ban/docs/` and `ansible/roles/tcharl.ansible_routing/docs/` (`antora.yml`, `nav.adoc`, `partials/pitch.adoc`, `images/architecture.svg`, root-only `pages/index.adoc` and `pages/toc.adoc`, migrated `{why,what,how}/{explanation,how-to,reference}/` pages, and auto-generated `how/reference/role-variables.adoc`), register them in `antora-playbook.yml`, and verify `npm run docs:build` passes with only `index.adoc` and `toc.adoc` at each `pages/` root
- [x] 3.3 Author the `platform` aggregate component under `docs/` (`antora.yml`, `nav.adoc`, ordered User-Story `pages/index.adoc`, `pages/toc.adoc`, and cross-cutting `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/` pages migrated from `src/site/asciidoc/` including first-deployment and workload tutorials, C4 architecture, Packer reference, catalogs, and `-contributor` guides), and verify `npm run docs:build` resolves all cross-component `partial$pitch.adoc` includes and `xref:` targets

## 4. Phase 1 Provisioning & Identity Core Role Fragments

- [x] 4.1 Author `docs/` fragments (`antora.yml`, `nav.adoc`, `partials/pitch.adoc`, `images/architecture.svg`, `pages/index.adoc`, `pages/toc.adoc`, `{why,what,how}/<diataxis>/` articles, and `how/reference/role-variables.adoc`) for `tcharl.ansible_volumes`, `tcharl.ansible_localuser`, `tcharl.ansible_virtualization`, `tcharl.ansible_virtualization_guest`, and `tcharl.ansible_containerization`, register them in `antora-playbook.yml`, and verify `npm run docs:build` exits 0
- [x] 4.2 Author `docs/` fragments (splitting multi-audience FreeIPA authentication, DNS, and repair workflows into dedicated `-user` and `-admin` persona pages backed by shared `partials/`) for `tcharl.ansible_hostname`, `tcharl.freeipa_server`, `tcharl.ansible_users`, `tcharl.ansible_securehost`, and `tcharl.ansible_nameserver`, register them in `antora-playbook.yml`, and verify `npm run docs:build` exits 0 with balanced auto-generated markers

## 5. Phase 2 Storage, Kubernetes, Mesh, Edge & Optional Role Fragments

- [x] 5.1 Author `docs/` fragments (separating `-user` mountpoint/kubectl guides from `-admin` Kerberos ticket renewal and cluster teardown guides with shared `partials/`) for `tcharl.nfs_server`, `tcharl.nfs_client`, `tcharl.ansible_orchestration`, and `tcharl.ansible_orchestration_cli`, register them in `antora-playbook.yml`, and verify `npm run docs:build` exits 0
- [x] 5.2 Author `docs/` fragments for `tcharl.kube_certmanager`, `tcharl.servicemesh`, `tcharl.reverse_proxy`, `tcharl.fedora_cockpit`, `tcharl.postgresql`, `tcharl.ceph`, and `tcharl.etchost_append`, complete all 23 cross-component `partial$pitch.adoc` includes and ordered `xref:` links in `platform::index.adoc` and `toc.adoc`, and verify `npm run docs:build` generates HTML and Lunr search index entries across all 24 components

## 6. Role Scaffolding, Documentation Skill, CI Workflows & Maven Retirement

- [x] 6.1 Add the `docs/` Antora fragment template (`antora.yml`, `nav.adoc`, `partials/pitch.adoc`, `pages/index.adoc`, `pages/toc.adoc`, `pages/how/reference/role-variables.adoc`) to `ansible/role-templates/vm/` and `ansible/role-templates/podman/` (updating `create_role.py` if needed) and verify scratch instantiations of both variants emit valid fragment files and clean up scratch directories afterward
- [x] 6.2 Update `.opencode/skills/update-platform-docs/` (`SKILL.md`, `scripts/scan-sources.sh`, `scripts/render-diagrams.sh`, `references/doc-tree.md`, `references/sources-of-truth.md`, `references/structurizr.md`) for the distributed Antora fragment layout and `npm run docs:build` gate, and verify `scan-sources.sh` and marker checks run cleanly against all 24 components
- [x] 6.3 Replace `.github/workflows/documentation-pr.yml` and `.github/workflows/documentation.yml` with submodule-aware Node.js + Antora validation and GitHub Pages publishing workflows, and verify valid workflow YAML with zero Maven invocations
- [x] 6.4 Delete legacy Maven and old site paths (`pom.xml`, `mvnw`, `mvnw.cmd`, `.mvn/`, `src/site/`, `src/main/`, `velocity.log`) and update `AGENTS.md`, `README.md`, and `CONTRIBUTING.md` to document the Antora fragment layout and commands, verifying none of the removed paths remain on disk

## 7. Cross-Cutting Integration & Quality Gate Verification

- [x] 7.1 Execute full verification across `docs/` and all 23 `ansible/roles/tcharl.*/docs/` fragments: verify `npm run docs:build` exits 0, `build/site/search-index.js` is populated, every `pages/` root contains strictly `index.adoc` and `toc.adoc`, every non-root page matches `pages/(why|what|how)/(explanation|tutorial|how-to|reference)/*.adoc`, all `// BEGIN/END AUTO-GENERATED` markers are balanced, and personal-detail scans find zero personal usernames, emails, or `/Users/<name>` paths

## Workflow follow-up

- Commit `docs/` fragment additions inside each modified first-party role submodule and stage the updated submodule pointers in `platform` as part of reviewing and landing the change.
- Archive the `migrate-docs-to-antora-fragments` OpenSpec change after verification and review are complete.
