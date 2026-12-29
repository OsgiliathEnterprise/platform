# Design: Parallel Molecule Runs

## Context

The platform monorepo contains 21 Ansible roles with `parallels` Molecule scenarios (19 git submodules plus 2 in-repo roles: `tcharl.postgresql` and `tcharl.test_role`) and a canonical VM role template at `ansible/role-templates/vm/`. Today, all 44 VM platforms share the `osgiliath.test` domain and reuse identical short names (`idm`, `master`, `node1`, `node2`, `client`, `datastore`, `freeipa-server`).

Empirical audit of current role `HEAD` commits surfaced two constraints that directly shape the design:
1. **All-numeric and digit-leading git hashes**: `tcharl.kube_certmanager` currently sits on `HEAD = 0494436` (100% numeric), and several other roles start with a digit (`91f6859`, `335101c`, `29eb91a`). Bare `<hash>.test` labels violate RFC 1123 / FreeIPA / Kerberos expectations for non-numeric, letter-leading labels.
2. **Non-submodule roles share parent `HEAD`**: `tcharl.postgresql` and `tcharl.test_role` live in the parent repo and therefore share the same `git rev-parse --short=7 HEAD`.
3. **Shared test symlinks**: 16 of 21 roles symlink `molecule/parallels/tests -> ../default/tests`. Because `tox.ini` is shared across `default`, `kvm`, and `parallels`, all VM scenarios in a role must use the same `MOLECULE_DOMAIN` contract so `tox` and shared tests never disagree.

## Goals / Non-Goals

**Goals:**
- Run `tox -e test-exec-monorepo -- -s parallels` (or `create`/`converge`/`verify`/`destroy`) concurrently across any combination of the 21 roles with zero Parallels VM name or DNS/FreeIPA domain collisions.
- Support running the same role concurrently from different git commits/worktrees (different `HEAD` hashes) or via explicit `MOLECULE_DOMAIN` override.
- Preserve mid-cycle lifecycle safety (`create` → commit → `converge`/`verify`/`destroy`) using a gitignored per-scenario pointer file.
- Keep all FQDNs well within DNS (63-char label / 253-char FQDN) and X.509 CN (64-char) limits.
- Bake the exact same convention into `ansible/role-templates/vm/` and `create_role.py`.

**Non-Goals:**
- Segregating `ANSIBLE_ROLES_PATH` / `ANSIBLE_COLLECTIONS_PATH` (requirements are identical across roles).
- Changing Parallels networking topology (`private_network` DHCP remains unchanged).
- Modifying podman-only roles.

## Decisions

### 1. Domain Format: `<slug>-<short-hash>.test`

- **Format**: `<slug>-<7-char-git-hash>.test` when invoked through `tox` (e.g. `orch-9f423fc.test`, `certmgr-0494436.test`, `pg-c63f7e6.test`).
- **Fallback outside git**: `<slug>-local.test` if `git rev-parse` fails.
- **Fallback outside `tox` (direct `molecule` invocation)**: `${MOLECULE_DOMAIN:-<slug>.test}` in `molecule.yml`.
- **Rationale**:
  - Starting with `<slug>-` (`[a-z][a-z0-9]*`, max 10 chars) guarantees a valid RFC 1123 letter-leading, non-numeric DNS label and FreeIPA/Kerberos realm (`CERTMGR-0494436.TEST`).
  - Combining `<slug>` with `<short-hash>` disambiguates both non-submodule roles (`pg-c63f7e6.test` vs `testrole-c63f7e6.test`) and multi-worktree runs of the same role.
  - Using a 2-label `.test` domain avoids nested parent-zone DNS assumptions and keeps the longest FQDN (`virtualization-guest.vguest-733e069.test`, 40 chars) safely under the 63-char DNS and 64-char X.509 CN limits.

### 2. Canonical Role Slug Table

| Role | Slug |
|---|---|
| `tcharl.ansible_containerization` | `ctr` |
| `tcharl.ansible_nameserver` | `dns` |
| `tcharl.ansible_orchestration` | `orch` |
| `tcharl.ansible_orchestration_cli` | `orchcli` |
| `tcharl.ansible_securehost` | `sechost` |
| `tcharl.ansible_users` | `users` |
| `tcharl.ansible_virtualization` | `virt` |
| `tcharl.ansible_virtualization_guest` | `vguest` |
| `tcharl.ansible_volumes` | `vols` |
| `tcharl.ceph` | `ceph` |
| `tcharl.etchost_append` | `etchost` |
| `tcharl.fedora_cockpit` | `cockpit` |
| `tcharl.freeipa_server` | `freeipa` |
| `tcharl.kube_certmanager` | `certmgr` |
| `tcharl.nfs_client` | `nfsc` |
| `tcharl.nfs_server` | `nfss` |
| `tcharl.orchestration_csi` | `csi` |
| `tcharl.postgresql` | `pg` |
| `tcharl.reverse_proxy` | `proxy` |
| `tcharl.servicemesh` | `mesh` |
| `tcharl.test_role` | `testrole` |

Note: `tcharl.ansible_containerization` currently uses `Fedora-Molecule-Containerization-Parallels` (not an FQDN); it will also be normalized to `ctr.${MOLECULE_DOMAIN:-ctr.test}` (or retain its single-host role behavior under the parameterized domain) so its Parallels VM name is commit-scoped too.

### 3. `tox.ini` Domain Resolution & Gitignored Pointer File (`.molecule-domain.<scenario>`)

Because `tox` 4 does not shell-expand `$(...)` inside `setenv`, each role's `tox.ini` will:
1. Declare `pass_env = MOLECULE_DOMAIN` on all Molecule testenvs (`create`, `converge`, `test-exec`, `verify`, `idempotence`, `destroy`, and `-monorepo` variants) and `allowlist_externals = mkdir, sh`.
2. Define a reusable `[molecule-domain]` section (or inline POSIX `sh -c` helper invoked in `commands`) parameterized by `MOLECULE_ROLE_SLUG = <slug>` in `[common-ansible-path]`:
   - **Scenario extraction**: Parse `{posargs}` for `-s <name>` or `--scenario-name <name>` (or `--scenario-name=<name>`); default to `default`.
   - **Pointer path**: `{toxinidir}/.molecule-domain.<scenario>`.
   - **Resolution precedence**:
     1. Explicit `MOLECULE_DOMAIN` from caller environment (highest priority).
     2. Existing `.molecule-domain.<scenario>` file (when non-empty).
     3. Computed `<slug>-$(git rev-parse --short=7 HEAD 2>/dev/null || echo local).test`.
   - **Pointer lifecycle**:
     - `create`: resolve domain → write `.molecule-domain.<scenario>` → `exec molecule create "$@"`.
     - `converge` / `verify` / `idempotence`: resolve domain (reusing pointer if present) → `exec molecule <cmd> "$@"`.
     - `destroy`: resolve domain (reusing pointer if present) → run `molecule destroy "$@"` → if exit 0, `rm -f .molecule-domain.<scenario>`.
     - `test-exec`: resolve domain → write `.molecule-domain.<scenario>` → run `molecule test "$@"` → if exit 0, `rm -f .molecule-domain.<scenario>` (if `molecule test` fails mid-run, the pointer remains so the user can inspect, `converge`, `verify`, or `destroy` even after committing a fix).
3. Add `.molecule-domain.*` to every role's `.gitignore` (and to `ansible/role-templates/vm/.gitignore`).

### 4. Platform Naming Across All VM Scenarios (`default`, `kvm`, `parallels`, `parallels-sequential`, etc.)

In every VM scenario's `molecule.yml`:
- Replace `.<old-domain>` with `.${MOLECULE_DOMAIN:-<slug>.test}`, e.g.:
  - `idm.${MOLECULE_DOMAIN:-orch.test}`
  - `master.${MOLECULE_DOMAIN:-orch.test}`
  - `node1.${MOLECULE_DOMAIN:-orch.test}`
- Ensure every platform belongs to an explicit Ansible group in `platforms[*].groups` so playbooks and Testinfra never need to hardcode FQDNs (e.g. add `nfs_servers` / `nfs_clients` or `datastore` / `consumer` where a role previously targeted `datastore.osgiliath.test` / `consumer.osgiliath.test` directly).
- For `tcharl.ansible_orchestration`, which has both `parallels` and `parallels-sequential` scenarios, each scenario gets its own pointer file (`.molecule-domain.parallels` vs `.molecule-domain.parallels-sequential`). If someone runs both scenarios of `tcharl.ansible_orchestration` simultaneously on the same commit, they can pass `MOLECULE_DOMAIN=orch-seq.test` on one of them.

### 5. Playbook Parameterization (`prepare.yml`, `converge.yml`, `side_effect.yml`)

- **Host targeting**: Replace hardcoded FQDN `hosts:` entries (`idm.osgiliath.test`, `client.osgiliath.test`, `datastore.osgiliath.test`, `consumer.osgiliath.test`, `freeipa-server.osgiliath.test`, `fedora-cockpit.osgiliath.test`, `reverse-proxy.osgiliath.test`, etc.) with Ansible group names (`ipaservers`, `ipaclients`, `kube_master`, `kube_node`, etc.).
- **Domain variable**: Replace literal `company_domain: osgiliath.test` with:
  ```yaml
  company_domain: "{{ lookup('env', 'MOLECULE_DOMAIN') | default('<slug>.test', true) }}"
  ```
- **Derived host variables**:
  - `kube_public_hostname: "platform.{{ company_domain }}"`
  - `nfs_mountpoints[*].host: "{{ groups['ipaservers'] | first }}"` (or `{{ groups['datastore'] | first }}` for `tcharl.nfs_client`)
  - Any other `*.osgiliath.test` strings in playbooks (e.g. reverse proxy vhost names, cockpit URLs, `/etc/hosts` entries) derive from `{{ company_domain }}`.

### 6. Testinfra Parameterization (`tests/test_*.py`)

- **Host selection**: Replace hardcoded FQDN lists like `testinfra_hosts = ["idm.osgiliath.test"]` with group-based inventory selectors:
  ```python
  testinfra_hosts = testinfra.utils.ansible_runner.AnsibleRunner(
      os.environ["MOLECULE_INVENTORY_FILE"]
  ).get_hosts("ipaservers")
  ```
  (Note: verify whether existing tests already use `AnsibleRunner` or plain group names like `testinfra_hosts = ["ansible://ipaservers"]` — `AnsibleRunner(os.environ['MOLECULE_INVENTORY_FILE']).get_hosts('<group>')` is the standard Molecule+Testinfra pattern already supported by `pytest-testinfra`.)
- **Domain lookup**: Derive `DOMAIN` from `os.environ.get("MOLECULE_DOMAIN", "<slug>.test")` (or from `host.ansible.get_variables()["inventory_hostname"].split(".", 1)[1]` so it is always 100% consistent with the actual VM hostname even if invoked without `MOLECULE_DOMAIN` in the environment!).
  - Deriving `domain = inventory_hostname.split(".", 1)[1]` directly from the target host's FQDN is even stronger than reading an env var, because it works identically whether `pytest` was invoked via `tox`, `molecule verify`, or standalone `pytest`.
- **Cross-host assertions** (e.g. `test_server.py` inspecting `client.<domain>`): resolve the peer host via `AnsibleRunner(os.environ["MOLECULE_INVENTORY_FILE"]).get_hosts("<peer_group>")[0]` instead of hardcoding `client.osgiliath.test`.

## Risks / Trade-offs

- **19 git submodules**: Updating all 21 roles spans 19 submodule repositories plus the parent repo. Rollout should be batched cleanly (template first, then single-VM roles, then multi-VM FreeIPA/NFS/Ceph/Cockpit roles, then the K8s stack) with `yamllint` + `flake8` + `ansible-lint` verification per role.
- **Role-specific test nuances**: Complex test suites (`tcharl.reverse_proxy` with 28 `osgiliath.test` refs, `tcharl.ansible_orchestration` with 14 refs, `tcharl.ansible_nameserver` with 12 refs, `tcharl.fedora_cockpit` with 13 refs) may assert exact SANs, DNS zones, or kubeconfig filenames — each must be audited carefully so assertions stay equally strict against the dynamic domain.
- **Same-role, same-commit concurrent runs**: Automatically disambiguated across different roles and across different commits/worktrees; running the *exact same role at the exact same commit* twice simultaneously still requires passing a distinct `MOLECULE_DOMAIN` and `MOLECULE_EPHEMERAL_DIRECTORY` explicitly.
