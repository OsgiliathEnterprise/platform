# Sources of truth — reverse lookup table (Antora Fragments)

Data file for the `update-platform-docs` skill. Maps changed paths across `platform` and `ansible/roles/tcharl.*` submodules to affected Antora documentation pages and auto-generated blocks.

## Pattern Rules

| Changed path | Doc target(s) | Auto-blocks | Notes |
|---|---|---|---|
| `ansible/roles/tcharl.<name>` (submodule gitlink) | Drill into `git -C ansible/roles/tcharl.<name> diff` and classify against per-role rules below | `role-catalog`, `variables:tcharl.<name>` | Run `git submodule update --init` first on fresh clones |
| `ansible/roles/tcharl.<name>/defaults/*` | `ansible/roles/tcharl.<name>/docs/modules/ROOT/pages/how/reference/role-variables.adoc` | `variables:tcharl.<name>` | Regenerate variable table between markers |
| `ansible/roles/tcharl.<name>/galaxy.yml`, `README.md` | `ansible/roles/tcharl.<name>/docs/modules/ROOT/partials/pitch.adoc`, `docs/modules/ROOT/pages/what/reference/role-catalog.adoc` | `role-catalog` | Regenerate catalog; review pitch if role purpose changed |
| `ansible/roles/tcharl.<name>/{tasks,handlers,templates,files}/*` | `ansible/roles/tcharl.<name>/docs/modules/ROOT/pages/{what,how}/**` — **report-only** unless behavior clearly changed | — | Review architecture SVG and runbooks if behavior changed |
| New role `ansible/roles/tcharl.<new>/` | Ensure `docs/` fragment exists (scaffolded by `create_role.py`), register in `antora-playbook.yml`, link in `docs/modules/ROOT/pages/{index.adoc,toc.adoc,what/explanation/reference-topology-and-roles.adoc}` | `role-catalog`, `variables:tcharl.<new>` | Add component metadata to `ui/helpers/storyPhases.js` & `storyNeighbors.js` if part of core lifecycle |
| `ansible/osgiliath-*.yml`, `ansible/update-all.yml` | `docs/modules/ROOT/pages/how/reference/playbooks-catalog.adoc`, `docs/modules/ROOT/pages/index.adoc` (if play order changed) | `playbook-catalog` | Keep User-Story execution order aligned with playbooks |
| `ansible/inventories/**` | `docs/modules/ROOT/pages/what/explanation/reference-topology-and-roles.adoc`, `docs/modules/ROOT/pages/how/tutorial/first-platform-deployment-user.adoc` | — | Update topology and group_vars examples |
| `packer/**` | `docs/modules/ROOT/pages/what/reference/packer-boxes.adoc`, `docs/modules/ROOT/pages/how/how-to/publish-vagrant-boxes-contributor.adoc` | — | Base VM box matrix & publishing workflow |
| `ansible/role-templates/**` | `docs/modules/ROOT/pages/how/how-to/create-role-contributor.adoc` | — | Role scaffolding options and template conventions |
| `docs/diagrams/workspace.dsl` | Run `scripts/render-diagrams.sh` → `docs/modules/ROOT/images/diagrams/*.svg`; review `docs/modules/ROOT/pages/what/explanation/c4-platform-architecture.adoc` | — | System Context + Container views only |
| `antora-playbook.yml`, `package.json`, `ui/**`, `.github/workflows/documentation*.yml` | `docs/modules/ROOT/pages/how/how-to/setup-dev-environment-contributor.adoc` | — | Site build and publishing pipeline |
| `AGENTS.md`, `CONTRIBUTING.md`, `README.md` | `docs/modules/ROOT/pages/how/reference/coding-best-practices-contributor.adoc` | — | Keep root pointers aligned with Antora docs |

## First-Party Role Fragment Component Map (23 Roles)

| Role directory | Antora component (`name`) | Auto-blocks |
|---|---|---|
| `ansible/roles/tcharl.ansible_volumes` | `volumes` | `role-catalog`, `variables:tcharl.ansible_volumes` |
| `ansible/roles/tcharl.ansible_localuser` | `localuser` | `role-catalog`, `variables:tcharl.ansible_localuser` |
| `ansible/roles/tcharl.fail2ban` | `fail2ban` | `role-catalog`, `variables:tcharl.fail2ban` |
| `ansible/roles/tcharl.ansible_routing` | `routing` | `role-catalog`, `variables:tcharl.ansible_routing` |
| `ansible/roles/tcharl.ansible_virtualization` | `virtualization` | `role-catalog`, `variables:tcharl.ansible_virtualization` |
| `ansible/roles/tcharl.ansible_virtualization_guest` | `virtualization-guest` | `role-catalog`, `variables:tcharl.ansible_virtualization_guest` |
| `ansible/roles/tcharl.ansible_containerization` | `containerization` | `role-catalog`, `variables:tcharl.ansible_containerization` |
| `ansible/roles/tcharl.ansible_hostname` | `hostname` | `role-catalog`, `variables:tcharl.ansible_hostname` |
| `ansible/roles/tcharl.freeipa_server` | `freeipa-server` | `role-catalog`, `variables:tcharl.freeipa_server` |
| `ansible/roles/tcharl.ansible_users` | `users` | `role-catalog`, `variables:tcharl.ansible_users` |
| `ansible/roles/tcharl.ansible_securehost` | `securehost` | `role-catalog`, `variables:tcharl.ansible_securehost` |
| `ansible/roles/tcharl.ansible_nameserver` | `nameserver` | `role-catalog`, `variables:tcharl.ansible_nameserver` |
| `ansible/roles/tcharl.nfs_server` | `nfs-server` | `role-catalog`, `variables:tcharl.nfs_server` |
| `ansible/roles/tcharl.nfs_client` | `nfs-client` | `role-catalog`, `variables:tcharl.nfs_client` |
| `ansible/roles/tcharl.ansible_orchestration` | `orchestration` | `role-catalog`, `variables:tcharl.ansible_orchestration` |
| `ansible/roles/tcharl.ansible_orchestration_cli` | `orchestration-cli` | `role-catalog`, `variables:tcharl.ansible_orchestration_cli` |
| `ansible/roles/tcharl.kube_certmanager` | `kube-certmanager` | `role-catalog`, `variables:tcharl.kube_certmanager` |
| `ansible/roles/tcharl.servicemesh` | `servicemesh` | `role-catalog`, `variables:tcharl.servicemesh` |
| `ansible/roles/tcharl.reverse_proxy` | `reverse-proxy` | `role-catalog`, `variables:tcharl.reverse_proxy` |
| `ansible/roles/tcharl.fedora_cockpit` | `fedora-cockpit` | `role-catalog`, `variables:tcharl.fedora_cockpit` |
| `ansible/roles/tcharl.postgresql` | `postgresql` | `role-catalog`, `variables:tcharl.postgresql` |
| `ansible/roles/tcharl.ceph` | `ceph` | `role-catalog`, `variables:tcharl.ceph` |
| `ansible/roles/tcharl.etchost_append` | `etchost-append` | `role-catalog`, `variables:tcharl.etchost_append` |
