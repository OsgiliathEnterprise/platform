# Proposal

## Why

Running two or more `parallels` Molecule test suites concurrently across Ansible roles currently fails because roles collide on both Parallels VM names and DNS/FreeIPA domains:

- **Duplicate VM names**: Across the 22 `parallels` scenarios (21 roles), `idm.osgiliath.test` appears 11 times, `master.osgiliath.test` 6 times, `node1.osgiliath.test` 6 times, and `client`/`datastore`/`freeipa-server`/`node2` twice each. `vagrant-parallels` registers VMs using Molecule's platform `name`, causing immediate `prlctl` / `~/Parallels/` name collisions.
- **Single shared domain**: All 44 VMs hardcode `osgiliath.test` (and Kerberos realm `OSGILIATH.TEST`) while sharing the same Parallels Host-Only DHCP network (`private_network`), risking DNS/FreeIPA/Kerberos cross-talk.
- **Hardcoded playbooks & shared tests**: 16 of 21 roles symlink `molecule/parallels/tests -> ../default/tests`, and `prepare.yml`, `converge.yml`, and 25 `test_*.py` files hardcode `osgiliath.test` and FQDN host targets.

## What Changes

- **Dynamic per-role, per-commit domain (`<slug>-<short-hash>.test`)**: Parameterize every VM scenario (`default`, `kvm`, `parallels`) across all 21 roles using `${MOLECULE_DOMAIN:-<slug>.test}` for platform FQDNs (e.g. `idm.${MOLECULE_DOMAIN:-orch.test}`), and inject `MOLECULE_DOMAIN=<slug>-<7-char-git-hash>.test` from `tox.ini` (with `pass_env = MOLECULE_DOMAIN` so explicit caller overrides always win).
- **Gitignored scenario pointer file (`.molecule-domain.<scenario>`)**: Persist the active domain per scenario on `create`/`test-exec`, reuse it on `converge`/`verify`/`idempotence`/`destroy`, and delete it on successful `destroy` (or successful `test-exec`), preventing orphaned VMs if commits happen mid-cycle. Add `.molecule-domain.*` to `.gitignore`.
- **Group-based playbooks and domain-aware Testinfra**: Refactor `prepare.yml` and `converge.yml` across all 21 roles to target Ansible inventory groups (`ipaservers`, `kube_master`, `kube_node`, etc.) and derive `company_domain` and service FQDNs from `MOLECULE_DOMAIN` / group hostnames. Refactor `tests/test_*.py` to select hosts via Ansible groups (`ansible://<group>`) and read the active domain dynamically so `parallels/tests -> ../default/tests` symlinks remain intact.
- **Role-template scaffolding update**: Update `ansible/role-templates/vm/` (`molecule.yml`, `prepare.yml`, `converge.yml`, `tests/`, `tox.ini`, `.gitignore`) and `ansible/role-templates/create_role.py` so every newly scaffolded VM role inherits parallel-safe domain/VM naming and pointer lifecycle out of the box.

## Non-Goals

- **Segregating shared Ansible Galaxy paths**: `ANSIBLE_ROLES_PATH` (`../community:../oss:..`) and `ANSIBLE_COLLECTIONS_PATH` (`../community-collections`) remain shared across roles because requirements are identical across all roles.
- **Podman-only roles**: Roles that only define a `podman` scenario without a `parallels` scenario are out of scope.
- **Custom Parallels virtual networks**: All scenarios continue using Parallels `private_network` (`type: dhcp`); isolation is achieved through unique VM names, DNS zones, and Kerberos realms.

## Capabilities

### New Capabilities
- `parallel-molecule-execution`: Contract for running multiple VM-based Molecule scenarios (especially `parallels`) concurrently across roles and commits via git-hash-scoped `MOLECULE_DOMAIN`, gitignored scenario pointer files, group-targeted playbooks, and domain-aware Testinfra suites.

### Modified Capabilities
- `role-templates`: Extend the `vm` template variant and `create_role.py` to scaffold `MOLECULE_DOMAIN`-parameterized platform names, `tox.ini` git-hash domain resolution with `.molecule-domain.<scenario>` pointer management, `.gitignore` rules, and group/domain-aware playbooks and tests.

## Impact

- **Role templates**: `ansible/role-templates/vm/` (`molecule/{default,kvm,parallels}/*`, `tox.ini`, `.gitignore`) and `ansible/role-templates/create_role.py`.
- **Roles (21 total — 19 git submodules + 2 in-repo roles `tcharl.postgresql` and `tcharl.test_role`)**: `molecule/{default,kvm,parallels}/molecule.yml`, `prepare.yml`, `converge.yml`, `tests/test_*.py`, `tox.ini`, and `.gitignore` in each role.
- **No breaking changes to standalone `molecule` usage**: Running `molecule test -s parallels` without `tox` falls back to `<slug>.test` (unique per role), and passing `MOLECULE_DOMAIN=...` overrides both `tox` and `molecule.yml`.
