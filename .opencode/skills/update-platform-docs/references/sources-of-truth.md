# Sources of truth — reverse lookup table

Data file for the `update-platform-docs` skill. Maps changed code paths to affected doc pages (per `doc-tree.md`) and auto-generated blocks. Classification: normalize input to a path list, match each path against this table (most specific pattern wins), union the targets. Paths not matching any row are reported as unmapped — never silently ignored.

## Submodule mechanics (verified against `git ls-files -s`)

All 25 `tcharl.*` roles except `tcharl.test_role` are **git submodules** (mode 160000), as are the `roles/oss/*` entries and `packer/bento`. Consequences:

- A parent-repo diff never shows file paths inside a role — it shows a single gitlink entry (`M ansible/roles/tcharl.<name>`). Classify that path with the per-role rows below.
- To see *what* changed inside a role between two pins, drill down: `git -C ansible/roles/tcharl.<name> diff <old-pin>..<new-pin>` (pins from the parent diff or `git submodule status`). Use this to decide whether prose review is warranted; the doc targets stay the same.
- Fresh clones need `git submodule update --init` before scanning, otherwise role directories are empty and `scan-sources.sh` reports missing roles.
- File-level patterns below (`defaults/*`, `galaxy.yml`, …) apply when drilling into a submodule or for plain-directory roles (`tcharl.test_role`).

## Pattern rules

| Changed path | Doc target(s) | Auto-blocks | Notes |
|---|---|---|---|
| `ansible/roles/tcharl.<name>` (gitlink entry in a parent-repo diff) | Per-role row below: page + blocks; **report-only** prose review unless submodule drill-down shows behavior change | `role-catalog`, `variables:tcharl.<name>` | Pin changed = role content may have changed; regenerate variable block from working tree after `git submodule update` |
| `ansible/roles/tcharl.<name>/defaults/*` (drill-down or plain-dir role) | `admin/roles/<name>.adoc` (variable table section) | `variables:tcharl.<name>` | Regenerate block from `scan-sources.sh`; prose untouched |
| `ansible/roles/tcharl.<name>/galaxy.yml`, `ansible/roles/tcharl.<name>/README.md` | `admin/roles/<name>.adoc` (description), `admin/roles/toc.adoc` (catalog entry) | `role-catalog` | Regenerate catalog; update description line if changed |
| `ansible/roles/tcharl.<name>/{tasks,handlers,templates,files}/*` | `admin/roles/<name>.adoc` — **report-only** by default | — | Behavior may have changed; report the page for human review unless the diff is clearly cosmetic (comments, formatting) |
| New directory `ansible/roles/tcharl.<new>/` | Create `admin/roles/<new>.adoc` scaffold (description from galaxy.yml + empty variable block), add catalog entry, **add a row to this table** | `role-catalog`, `variables:tcharl.<new>` | Scaffold = minimal page; prose filled by human or follow-up run |
| Removed directory `ansible/roles/tcharl.<name>/` | Delete `admin/roles/<name>.adoc`, remove catalog entry, **remove the row from this table** | `role-catalog` | Report if the page had hand-written content (do not delete prose silently) |
| `ansible/osgiliath-*.yml`, `ansible/update-all.yml` (any top-level playbook) | `admin/playbooks.adoc` (catalog entry + description) | `playbook-catalog` | Regenerate catalog; update the playbook's description paragraph if its purpose changed |
| `ansible/inventories/*` | `admin/inventories.adoc` | — | Prose rewrite when inventory structure changes; report-only otherwise |
| `.github/workflows/documentation.yml` | `contributor/testing.adoc` (site build & publish section) | — | Build/publish pipeline facts |
| `.github/workflows/*.yml` (other workflows) | `contributor/contributing.adoc` or `contributor/testing.adoc`, whichever matches the workflow's purpose; **report-only** if unclear | — | |
| `packer/*` (incl. `bento/`) | `architecture/building-blocks/provisioning.adoc` + `user/tutorial-first-deployment.adoc` (provisioning steps) | — | Packer builds the base VM images; changes affect both the building-block description and the consumption-path tutorial |
| `kubernetes/charts/*`, `kubernetes/system-configuration/*` | `architecture/building-blocks/orchestration.adoc` + relevant `admin/roles/tcharl.ansible_orchestration*.adoc` pages | — | Chart/config changes are reference updates; report-only for prose |
| `docker-compose/*` | `architecture/building-blocks/compose.adoc` | — | Compose-based deployment building block |
| Root scripts: `configure`, `configure-mac*`, `git-clone`, `git-prepare-commit`, `pip-install.sh`, `platform-properties.sh` | `user/tutorial-first-deployment.adoc` + `user/howto-consume-a-service.adoc` (commands section) | — | These are the consumption-path entry points; command changes must be reflected verbatim |
| `CONTRIBUTING.md` (root), `README.md` (root) | `contributor/` section pages (content migration target); root files stay as short pointers to the site | — | During first-run migration, content moves into `contributor/*.adoc`; afterwards these files only change if contributor workflow changes → update matching `contributor/` page |
| `AGENTS.md` | Must point at `contributor/best-practices.adoc` (Section 4 entry point) | — | Verify the pointer exists on every audit run; report if missing or stale |
| `src/site/diagrams/workspace.dsl` | Re-render SVGs via `render-diagrams.sh`; update `architecture/overview.adoc` / `containers.adoc` narrative only if diagram content changed | — | See `structurizr.md` |
| `pom.xml`, `.github/workflows/documentation.yml` (site build) | `contributor/testing.adoc` | — | Build command changes |

## Per-role rows (explicit, audited against `scan-sources.sh`)

Every directory under `ansible/roles/tcharl.*` must have a row here. Uniform mapping: page = `admin/roles/<name>.adoc`, blocks = `role-catalog` + `variables:tcharl.<name>`. The audit compares this list against the role catalog emitted by `scan-sources.sh`; new or removed roles are reported for table maintenance (design risk: table staleness).

| Role directory | Doc page | Auto-blocks |
|---|---|---|
| `ansible/roles/tcharl.ansible_container_registry` | `admin/roles/tcharl.ansible_container_registry.adoc` | `role-catalog`, `variables:tcharl.ansible_container_registry` |
| `ansible/roles/tcharl.ansible_containerization` | `admin/roles/tcharl.ansible_containerization.adoc` | `role-catalog`, `variables:tcharl.ansible_containerization` |
| `ansible/roles/tcharl.ansible_directory` | `admin/roles/tcharl.ansible_directory.adoc` | `role-catalog`, `variables:tcharl.ansible_directory` |
| `ansible/roles/tcharl.ansible_hostname` | `admin/roles/tcharl.ansible_hostname.adoc` | `role-catalog`, `variables:tcharl.ansible_hostname` |
| `ansible/roles/tcharl.ansible_iam` | `admin/roles/tcharl.ansible_iam.adoc` | `role-catalog`, `variables:tcharl.ansible_iam` |
| `ansible/roles/tcharl.ansible_localuser` | `admin/roles/tcharl.ansible_localuser.adoc` | `role-catalog`, `variables:tcharl.ansible_localuser` |
| `ansible/roles/tcharl.ansible_nameserver` | `admin/roles/tcharl.ansible_nameserver.adoc` | `role-catalog`, `variables:tcharl.ansible_nameserver` |
| `ansible/roles/tcharl.ansible_orchestration` | `admin/roles/tcharl.ansible_orchestration.adoc` | `role-catalog`, `variables:tcharl.ansible_orchestration` |
| `ansible/roles/tcharl.ansible_orchestration_cli` | `admin/roles/tcharl.ansible_orchestration_cli.adoc` | `role-catalog`, `variables:tcharl.ansible_orchestration_cli` |
| `ansible/roles/tcharl.ansible_routing` | `admin/roles/tcharl.ansible_routing.adoc` | `role-catalog`, `variables:tcharl.ansible_routing` |
| `ansible/roles/tcharl.ansible_securehost` | `admin/roles/tcharl.ansible_securehost.adoc` | `role-catalog`, `variables:tcharl.ansible_securehost` |
| `ansible/roles/tcharl.ansible_users` | `admin/roles/tcharl.ansible_users.adoc` | `role-catalog`, `variables:tcharl.ansible_users` |
| `ansible/roles/tcharl.ansible_virtualization` | `admin/roles/tcharl.ansible_virtualization.adoc` | `role-catalog`, `variables:tcharl.ansible_virtualization` |
| `ansible/roles/tcharl.ansible_virtualization_guest` | `admin/roles/tcharl.ansible_virtualization_guest.adoc` | `role-catalog`, `variables:tcharl.ansible_virtualization_guest` |
| `ansible/roles/tcharl.ansible_volumes` | `admin/roles/tcharl.ansible_volumes.adoc` | `role-catalog`, `variables:tcharl.ansible_volumes` |
| `ansible/roles/tcharl.bind9` | `admin/roles/tcharl.bind9.adoc` | `role-catalog`, `variables:tcharl.bind9` |
| `ansible/roles/tcharl.etchost_append` | `admin/roles/tcharl.etchost_append.adoc` | `role-catalog`, `variables:tcharl.etchost_append` |
| `ansible/roles/tcharl.fail2ban` | `admin/roles/tcharl.fail2ban.adoc` | `role-catalog`, `variables:tcharl.fail2ban` |
| `ansible/roles/tcharl.freeipa_server` | `admin/roles/tcharl.freeipa_server.adoc` | `role-catalog`, `variables:tcharl.freeipa_server` |
| `ansible/roles/tcharl.kube_certmanager` | `admin/roles/tcharl.kube_certmanager.adoc` | `role-catalog`, `variables:tcharl.kube_certmanager` |
| `ansible/roles/tcharl.nfs_client` | `admin/roles/tcharl.nfs_client.adoc` | `role-catalog`, `variables:tcharl.nfs_client` |
| `ansible/roles/tcharl.nfs_server` | `admin/roles/tcharl.nfs_server.adoc` | `role-catalog`, `variables:tcharl.nfs_server` |
| `ansible/roles/tcharl.orchestration_csi` | `admin/roles/tcharl.orchestration_csi.adoc` | `role-catalog`, `variables:tcharl.orchestration_csi` |
| `ansible/roles/tcharl.postgresql` | `architecture/reference-role-catalog.adoc`, `admin/reference-variables.adoc` | `role-catalog`, `variables-tcharl-postgresql` |
| `ansible/roles/tcharl.reverse_proxy` | `admin/roles/tcharl.reverse_proxy.adoc` | `role-catalog`, `variables:tcharl.reverse_proxy` |
| `ansible/roles/tcharl.servicemesh` | `admin/roles/tcharl.servicemesh.adoc` | `role-catalog`, `variables:tcharl.servicemesh` |
| `ansible/roles/tcharl.test_role` | `admin/roles/tcharl.test_role.adoc` | `role-catalog`, `variables:tcharl.test_role` |

## Per-playbook rows (explicit)

Every top-level playbook in `ansible/*.yml` must have a row. Uniform mapping: catalog entry + description paragraph in `admin/playbooks.adoc`, block = `playbook-catalog`.

| Playbook | Doc target |
|---|---|
| `ansible/osgiliath-play.yml` | `admin/playbooks.adoc#osgiliath-play` |
| `ansible/osgiliath-provision.yml` | `admin/playbooks.adoc#osgiliath-provision` |
| `ansible/osgiliath-configure.yml` | `admin/playbooks.adoc#osgiliath-configure` |
| `ansible/osgiliath-configure-thin.yml` | `admin/playbooks.adoc#osgiliath-configure-thin` |
| `ansible/osgiliath-unsubscribe-clients.yml` | `admin/playbooks.adoc#osgiliath-unsubscribe-clients` |
| `ansible/update-all.yml` | `admin/playbooks.adoc#update-all` |

## Classification precedence and fallbacks

1. Most specific pattern wins (e.g. `roles/tcharl.X/defaults/*` beats a hypothetical `roles/**`).
2. A path matching multiple rows contributes the union of targets.
3. No match → report as unmapped with the closest candidate row; do not guess.
4. Prose edits are restricted to pages whose mapped source changed (design D2); when uncertain, report instead of editing.
