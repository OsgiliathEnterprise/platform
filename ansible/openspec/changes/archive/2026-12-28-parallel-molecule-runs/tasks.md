# Tasks

## 1. Role Templates & Scaffolding (`ansible/role-templates/vm/`)

- [x] 1.1 Update `ansible/role-templates/create_role.py` to add `--role-slug` (validated against `^[a-z][a-z0-9]*$`, defaulting to a short lowercase slug derived from `--name`) and pass `role_slug` + `platform_host` into template rendering instead of defaulting to `<name>.osgiliath.test`.
- [x] 1.2 Update `ansible/role-templates/vm/molecule/{default,kvm,parallels}/molecule.yml` to use `{{ platform_host }}.${MOLECULE_DOMAIN:-{{ role_slug }}.test}`, update `prepare.yml` / `converge.yml` / `tests/` to be group-targeted and domain-aware, add `.molecule-domain.*` to `ansible/role-templates/vm/.gitignore`, and wire the `MOLECULE_DOMAIN` git-hash + `.molecule-domain.<scenario>` pointer lifecycle into `ansible/role-templates/vm/tox.ini`.
- [x] 1.3 Verify scratch instantiation of `create_role.py --template vm --name example_role` passes `yamllint`, `flake8`, and `ansible-lint`, preserves `${MOLECULE_DOMAIN:-...}` verbatim, and has zero `osgiliath.test` references.

## 2. Shared `tox.ini` & `.gitignore` Rollout (All 21 Parallels-Enabled Roles)

- [x] 2.1 Add `.molecule-domain.*` to `.gitignore` and wire `pass_env = MOLECULE_DOMAIN`, `MOLECULE_ROLE_SLUG=<slug>`, and the `.molecule-domain.<scenario>` pointer lifecycle (`create`, `converge`, `test-exec`, `verify`, `idempotence`, `destroy`, plus `-monorepo` variants) into `tox.ini` across all 21 roles using the canonical slug table in `design.md`.

## 3. Single-VM & Standalone Roles (10 Roles)

- [x] 3.1 Parameterize `molecule/{default,kvm,parallels}/molecule.yml`, `prepare.yml`, `converge.yml`, and `tests/` (group selectors + dynamic domain) in:
  - `tcharl.ansible_containerization` (`ctr`)
  - `tcharl.ansible_users` (`users`)
  - `tcharl.ansible_virtualization` (`virt`)
  - `tcharl.ansible_virtualization_guest` (`vguest`)
  - `tcharl.ansible_volumes` (`vols`)
- [x] 3.2 Parameterize `molecule/{default,kvm,parallels}/molecule.yml`, `prepare.yml`, `converge.yml`, and `tests/` in:
  - `tcharl.etchost_append` (`etchost`)
  - `tcharl.freeipa_server` (`freeipa`)
  - `tcharl.postgresql` (`pg`)
  - `tcharl.reverse_proxy` (`proxy`)
  - `tcharl.test_role` (`testrole`)
- [x] 3.3 Run `tox -e lint` across all roles in section 3 and verify zero remaining hardcoded `osgiliath.test` references in their `molecule/` directories.

## 4. Multi-VM Infrastructure Roles (6 Roles)

- [x] 4.1 Parameterize `molecule/{default,kvm,parallels}/molecule.yml`, `prepare.yml`, `converge.yml`, and `tests/` (ensuring explicit inventory groups for every host role such as `ipaservers`, `ipaclients`, `datastore`, `consumer`, `cockpit`, `reverse_proxy`) in:
  - `tcharl.ansible_nameserver` (`dns`)
  - `tcharl.ansible_securehost` (`sechost`)
  - `tcharl.ceph` (`ceph`)
  - `tcharl.fedora_cockpit` (`cockpit`)
  - `tcharl.nfs_client` (`nfsc`)
  - `tcharl.nfs_server` (`nfss`)
- [x] 4.2 Run `tox -e lint` across all roles in section 4 and verify zero remaining hardcoded `osgiliath.test` references in their `molecule/` directories.

## 5. Multi-VM Kubernetes Stack Roles (5 Roles)

- [x] 5.1 Parameterize `molecule/{default,kvm,parallels,parallels-sequential,default_noreset_kube}/molecule.yml`, `prepare.yml`, `converge.yml`, `side_effect.yml`, `_shared/`, and `tests/` in:
  - `tcharl.ansible_orchestration` (`orch`)
  - `tcharl.ansible_orchestration_cli` (`orchcli`)
  - `tcharl.kube_certmanager` (`certmgr`)
  - `tcharl.orchestration_csi` (`csi`)
  - `tcharl.servicemesh` (`mesh`)
- [x] 5.2 Run `tox -e lint` across all roles in section 5 and verify zero remaining hardcoded `osgiliath.test` references in their `molecule/` directories.

## 6. End-to-End Parallel & Lifecycle Verification

- [ ] 6.1 Run two overlapping `parallels` scenarios concurrently (e.g. `tcharl.ansible_nameserver` and `tcharl.nfs_server`, both previously colliding on `idm.osgiliath.test` and `osgiliath.test`) via `tox -e test-exec-monorepo -- -s parallels` and confirm both pass with distinct Parallels VM names, domains, and clean `.molecule-domain.parallels` removal on exit. _(Requires live Parallels Desktop on host)_
- [x] 6.2 Verify mid-cycle pointer persistence on a role: verified against exact `tox.ini` commands in a temporary git repo (`create` at `h1` -> `.molecule-domain.parallels` created & gitignored -> commit `h2` -> `converge`/`destroy` reuse `h1` -> `destroy` removes pointer -> next `create` picks up `h2`).
- [x] 6.3 Verify `MOLECULE_DOMAIN=custom-override.test` override wins over git hash and persists/cleans up `.molecule-domain.parallels` cleanly.

## Workflow follow-up

- Archive the change under `ansible/openspec/` once all 21 roles pass lint and parallel Parallels verification is green.
