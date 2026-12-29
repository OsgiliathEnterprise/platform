# parallel-molecule-execution Specification

## Purpose

Defines the naming, domain-isolation, `tox.ini` pointer-file, playbook, and Testinfra contracts that allow multiple VM-based Molecule scenarios (especially `parallels`) from different roles or commits to execute concurrently on the same host without VM name or DNS/FreeIPA collisions.

## Requirements

### Requirement: Parameterized per-role platform FQDNs

Every VM-based Molecule scenario (`default`, `kvm`, `parallels`, and any additional Parallels variants) in the 21 Parallels-enabled roles SHALL define every platform `name` using the runtime environment variable `${MOLECULE_DOMAIN:-<slug>.test}` (for example `idm.${MOLECULE_DOMAIN:-orch.test}`), where `<slug>` is a unique lowercase alphabetic-leading identifier for the role (matching `^[a-z][a-z0-9]*$`). No VM scenario SHALL hardcode `osgiliath.test` as a platform domain.

#### Scenario: Concurrent runs of different roles produce disjoint Parallels VM names and domains

- **WHEN** two different roles (such as `tcharl.ansible_nameserver` and `tcharl.nfs_client`) run `tox -e test-exec-monorepo -- -s parallels` concurrently
- **THEN** each role resolves a distinct `MOLECULE_DOMAIN` (`<slug>-<short-hash>.test`), resulting in disjoint Parallels VM names, DNS zones, and FreeIPA/Kerberos realms

#### Scenario: Direct molecule execution without tox remains collision-free across roles

- **WHEN** `molecule create -s parallels` is invoked directly without `tox` and without `MOLECULE_DOMAIN` set
- **THEN** each role falls back to `<slug>.test`, which is unique per role and contains no all-numeric DNS labels

#### Scenario: Explicit MOLECULE_DOMAIN override takes precedence

- **WHEN** a caller runs `MOLECULE_DOMAIN=custom-run.test tox -e create -- -s parallels`
- **THEN** Molecule creates platforms under `custom-run.test` instead of `<slug>-<short-hash>.test`

### Requirement: Git-commit-scoped domain injection via tox with safe DNS labels

Every Parallels-enabled role's `tox.ini` SHALL pass through `MOLECULE_DOMAIN` (`pass_env = MOLECULE_DOMAIN`) and, when `MOLECULE_DOMAIN` is unset and no active scenario pointer file exists, compute `MOLECULE_DOMAIN` as `<slug>-<short-hash>.test` where `<short-hash>` is `git rev-parse --short=7 HEAD` (falling back to `local` outside a git worktree). The resulting domain label SHALL always start with an ASCII letter `[a-z]` so all-numeric or digit-leading git commit hashes remain RFC 1123 and FreeIPA/Kerberos valid.

#### Scenario: All-numeric commit hash produces a valid domain

- **WHEN** a role's `HEAD` short hash is all digits (such as `0494436` in `tcharl.kube_certmanager`)
- **THEN** `tox` computes `certmgr-0494436.test`, which starts with a letter and is accepted by DNS, FreeIPA, Kerberos, and Kubernetes

#### Scenario: Non-submodule roles on the same parent commit remain distinct

- **WHEN** `tcharl.postgresql` and `tcharl.test_role` run concurrently from the same parent repository commit
- **THEN** their computed domains (`pg-<hash>.test` and `testrole-<hash>.test`) are distinct

### Requirement: Gitignored per-scenario domain pointer lifecycle

Each role's `tox.ini` SHALL manage a per-scenario pointer file at `.molecule-domain.<scenario>` (where `<scenario>` is parsed from `-s <name>` / `--scenario-name <name>` in `{posargs}`, defaulting to `default`), and `.gitignore` SHALL ignore `.molecule-domain.*`.

- On `create` and `test-exec` (including `-monorepo` variants): the resolved `MOLECULE_DOMAIN` SHALL be written to `.molecule-domain.<scenario>` before invoking Molecule.
- On `converge`, `verify`, and `idempotence` (including `-monorepo` variants): if `MOLECULE_DOMAIN` is unset in the caller's environment and `.molecule-domain.<scenario>` exists, its value SHALL be read and exported as `MOLECULE_DOMAIN`.
- On `destroy` (and on successful exit `0` of `test-exec` / `test-exec-monorepo`): the pointer file SHALL be read (when `MOLECULE_DOMAIN` is unset) so the active VMs are destroyed, and `.molecule-domain.<scenario>` SHALL be removed upon exit `0`.

#### Scenario: Commit between create and converge/destroy targets the existing VMs

- **WHEN** a developer runs `tox -e create -- -s parallels` at commit `aaaa111`, creates a new commit `bbbb222`, and then runs `tox -e converge -- -s parallels` followed by `tox -e destroy -- -s parallels`
- **THEN** `converge` and `destroy` read `<slug>-aaaa111.test` from `.molecule-domain.parallels`, operate on the existing VMs, and `destroy` removes `.molecule-domain.parallels` on success

#### Scenario: Failed test-exec preserves the pointer for debugging and cleanup

- **WHEN** `tox -e test-exec-monorepo -- -s parallels` fails during `converge` or `verify`
- **THEN** `.molecule-domain.parallels` remains on disk so subsequent `tox -e verify` or `tox -e destroy` calls target the same VMs without requiring manual `MOLECULE_DOMAIN` lookup

#### Scenario: Pointer files remain untracked by git

- **WHEN** `.molecule-domain.parallels` exists in a role directory
- **THEN** `git status --short` does not list it as untracked

### Requirement: Group-targeted playbooks and dynamic domain wiring

Molecule playbooks (`prepare.yml`, `converge.yml`, and any `side_effect.yml`) across all VM scenarios SHALL target Ansible inventory groups (such as `ipaservers`, `ipaclients`, `kube_master`, `kube_node`, `datastore`, `consumer`) rather than hardcoded FQDNs, and SHALL derive `company_domain` and any domain-dependent variables (such as `kube_public_hostname`, `nfs_mountpoints[*].host`, reverse-proxy vhost names) dynamically from `MOLECULE_DOMAIN` (defaulting to `<slug>.test`) and inventory groups.

#### Scenario: Playbook runs against any dynamically named domain

- **WHEN** `prepare.yml` and `converge.yml` execute with `MOLECULE_DOMAIN=orch-9f423fc.test`
- **THEN** every play matches its intended hosts via inventory groups and configures `company_domain` as `orch-9f423fc.test` with zero references to `osgiliath.test`

### Requirement: Group-based, domain-aware Testinfra verification

Testinfra suites (`tests/test_*.py`) SHALL select target hosts via Ansible inventory groups (rather than hardcoded `*.osgiliath.test` FQDNs) and SHALL derive the expected domain dynamically from the target host's FQDN or `MOLECULE_DOMAIN`. Symlinks from `molecule/parallels/tests` to `../default/tests` SHALL remain intact and functional across `default`, `kvm`, and `parallels`.

#### Scenario: Shared Testinfra suite passes under any domain

- **WHEN** `tox -e verify-monorepo -- -s parallels` runs with `MOLECULE_DOMAIN=dns-f630428.test`
- **THEN** Testinfra resolves `ipaservers` and `ipaclients` from the Molecule inventory and asserts DNS/FreeIPA/TLS state against `dns-f630428.test`
