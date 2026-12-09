# Ansible Roles Monorepo - Agent Instructions

## Context

This directory contains a monorepo of Ansible roles under `roles/`. Each role is tested via molecule with multiple virtualization backends (parallels, kvm, etc). Shared dependencies live in `community/`, `oss/`, and `community-collections/`.

## Execution Commands

All role execution uses tox environments. Replace `<tech>` with the virtualization backend (e.g., `parallels`, `kvm`):

| Action | Command |
|--------|---------|
| Destroy VMs | `uv tool run --python 3.13 --with tox tox -e destroy -- --scenario-name=<tech>` |
| Converge | `uv tool run --python 3.13 --with tox tox -e converge-monorepo -- --scenario-name=<tech>` |
| Verify | `uv tool run --python 3.13 --with tox tox -e verify-monorepo -- --scenario-name=<tech>` |
| Idempotence | `uv tool run --python 3.13 --with tox tox -e idempotence-monorepo -- --scenario-name=<tech>` |

## Inspecting Molecule VMs (ad-hoc commands)

To run ad-hoc commands on a running molecule VM (inspect state, read files, run `kubectl`/`crictl`, reproduce a failing test's command), use **vagrant directly** — do not attempt raw SSH to the VM IP. Molecule provisions with its own generated key, so the box default password and the vagrant insecure key both fail; `vagrant ssh` handles auth automatically.

1. List machines and read each one's **ID**:
   ```bash
   vagrant global-status
   # id       name                  provider  state    directory
   # dc9dd44  master.osgiliath.test parallels running ~/.cache/molecule/<role>/<scenario>
   ```
2. Run a command by ID from any working directory (no need to `cd` into the molecule cache dir):
   ```bash
   vagrant ssh <id> -c "<command>"
   # e.g. vagrant ssh dc9dd44 -c "sudo kubectl get nodes"
   ```

Privileged commands need `sudo` (the `vagrant` user has passwordless sudo; testinfra tests run via `host.sudo()`). Molecule stores VM state under `~/.cache/molecule/<role>/<scenario>/`.

## Scenario Selection (by host OS)

Pick the scenario (`<tech>`) to match the **host operating system** — each scenario targets the virtualization backend available on that OS:

| Host OS | Scenario (`--scenario-name`) | Provider |
|---------|------------------------------|----------|
| macOS | `parallels` | parallels |
| Linux | `kvm` | libvirt |
| Windows | `default` | virtualbox |

Select the scenario by the OS you are running on. Only run the scenario whose provider is available on that OS; do not ask about or attempt a scenario tied to a different OS (e.g., no `kvm` on macOS/Windows, no `parallels` on Linux/Windows).

## Rules

1. **Understand dependencies first** - Before any task, inspect `requirements-standalone.yml` and `requirements-monorepo.yml` in the target role, plus locally installed roles in `../community` and `../oss`, to understand the overall context.

2. **Standard workflow** - Run the full cycle: destroy → converge-monorepo → verify-monorepo. If idempotence is not supported by the role, reconverge and reverify.

3. **Prepare failures** - If a role fails during the prepare/converge phase, destroy and retry once. If the retry after destroy also fails, ask the user for guidance.

4. **Cross-role changes** - If you need to amend another role to make the current one work, create an openspec change on the target role instead of editing it directly.

5. **Use openspec** - Use openspec skills and agents whenever available for proposing, applying, and archiving changes.

6. **Monorepo suffix** - Use `-monorepo` suffix for converge and verify environments (e.g., `converge-monorepo`, `verify-monorepo`).

7. **Scenario selection by host OS** - Choose the molecule scenario from the host operating system (see *Scenario Selection*): macOS→`parallels`, Linux→`kvm`, Windows→`default`. Only run the scenario whose provider is available on the current OS; never ask about or attempt a scenario tied to a different OS.

8. **Destroy after green** - Tear the scenario down (`uv tool run --python 3.13 --with tox tox -e destroy -- --scenario-name=<tech>`) once the verification cycle is green; never leave molecule VMs running after the work is done. Keep them up only while the very next step inspects them (see *Inspecting Molecule VMs*), and destroy as the final step once inspection ends.

## Practices

These apply to all roles in this monorepo.

**Prefer native modules over shell.** When a native Ansible module or collection module covers the operation, use it: it is idempotent by construction and reports changes truthfully. Reach for `shell`/`command` only when no native equivalent exists (see the exception rule below).

| Shell pattern | Native equivalent |
|---------------|-------------------|
| `touch file` (e.g. static-pod restart trigger) | `file: state: touch` |
| `sed -i` in-place text patch | `replace` (regex, multi-line) or `lineinfile` (single line) |
| `cat a b > c` file concatenation | `slurp` each source + `copy: content:` |
| `for i in $(seq ...); do sleep; done` polling | `uri`/`command` + `retries`/`delay`/`until` |
| `openssl x509` cert field inspection | `community.crypto.x509_certificate_info` |
| `kubectl get`/`list` with explicit credentials | `kubernetes.core.k8s_info` |
| `echo pw \| kinit admin` ticket acquisition | `community.general.krb_ticket` into a pre-cleared per-purpose scratch cache, with `environment: KRB5CCNAME:` on the CLI queries that consume the ticket |

Every row above is a pattern observed in this repo's task files (e.g. `touch`/`sed -i` in `tcharl.ansible_orchestration/tasks/certs/ipa-pki-swap.yml`, `slurp` + `copy: content=` in `tasks/certs/ipa-certs.yml`, `wait_for` in `tasks/certs/ipa-pki-swap.yml`).

**Derived values live in `tasks/facts.yml`.** Compute every reusable value once — normalized names, DNS zone/record names, paths, any expression over host facts — as a `set_fact` in `tasks/facts.yml` (included early from `tasks/main.yml`, before the tasks that consume it) and reference the fact at all call sites; never copy-paste a Jinja expression across tasks. Divergent copies of one derivation are how defects survive review: the malformed-PTR bug in `tcharl.ansible_nameserver` persisted because the short-name derivation was duplicated at five call sites, and the fix (archived openspec change `simplify-dns-name-normalization`) collapsed them into shared facts. Exemplar: `tcharl.ansible_nameserver/tasks/facts.yml`.

**Prefer `template:` for deployed file content.** Choose the file-writing module by content shape:

| Content shape | Module |
|---------------|--------|
| Content rendered from a `templates/*.j2` file (incl. the `copy: content: "{{ lookup('template', 'x.j2') }}"` detour) | `template: src:` |
| Multi-line config text inlined as a `copy: content: \|` heredoc | extract to `templates/*.j2` + `template: src:` |
| Shuttled result bytes: `slurp`ed content via `b64decode` (certs, CSRs, keytabs, CA bundles, incl. concatenations) | `copy: content:` (exempt) |
| Content computed at runtime from command stdout (e.g. the derived containerd config) | `copy: content:` (exempt) |
| Static text file, no variables | `copy: src:` from `files/` |
| Attributes only (directory, remove, touch, mode/owner) | `file:` — it never writes content |

`template:` keeps config as code: lintable, highlightable, diffable in check mode, with a `validate:` hook. The exemption is load-bearing: shuttled bytes must not go through Jinja string handling (binary keytabs/certs would corrupt), so the `slurp` + `copy: content:` row above stays canonical for shuttled bytes (consistent with the `cat a b > c` row — concatenating *shuttled result bytes* stays `copy: content:`; the table above routes *config text* to `template:`). When migrating a `copy: content:` task to `template:`, the rendered file must be byte-identical (including the trailing newline) so the steady-state reconverge stays all-changed=0.

**Shell exception rule** - When no native equivalent exists, the shell task must carry a comment stating why. Known legitimate exceptions: `openssl verify` chain validation (no chain-validation module in community.crypto; see `tasks/certs/ipa-certs.yml`), `kubeadm reset`, `kinit` (ticket acquisition: still shell in `tcharl.ansible_securehost` and `tcharl.nfs_server`; `tcharl.ansible_nameserver` and `tcharl.ansible_orchestration` no longer contribute task usage sites — their tasks acquire tickets with `community.general.krb_ticket` into pre-cleared per-purpose scratch caches and authenticate the CLI queries that consume them via `environment: KRB5CCNAME:`, the pattern to follow for new ticketing work), `kubectl config set-credentials` (writes credentials into a kubeconfig file), `ipactl restart`.

**Idempotency** - Do not mask non-idempotent shell tasks with blanket `changed_when: true`/`false`; make the task itself idempotent (gate on a read-only check, or use a module that is idempotent by construction). Blanket suppression is only allowed on strictly read-only commands. Example: the `community.general.krb_ticket` scratch-cache tasks in `tcharl.ansible_orchestration/tasks/` may use `changed_when: false` (they renew an ephemeral per-purpose `/tmp` credential cache, no persistent state), while a static-pod restart trigger must be a `file: state: touch` task, not `shell: touch` + blanket suppression.

**No dead code** - Every task file under `tasks/` must be referenced by an `include_tasks`/`import_tasks`; every `register`ed variable must be consumed downstream. Orphaned task files and unused registered variables are review findings, not acceptable residue. Example: `tcharl.ansible_orchestration` currently has zero orphaned task files; the standing guard against regression is the full molecule cycle on the host-OS-matched scenario (macOS→`parallels`, Linux→`kvm`, Windows→`default`) — `destroy → converge-monorepo → verify-monorepo` plus a reconverge for idempotence, with `verify` green as the gate (the previously documented `tests/static_gate.py` never existed in that role's git history).

## Role Structure

Each role typically has:
- `molecule/<scenario>/` - Molecule test scenarios
- `tasks/` - Role tasks
- `defaults/` - Default variables
- `meta/` - Role metadata and dependencies
- `tox.ini` - Tox configuration for molecule environments

## Platform Architecture (C4)

ASCII diagrams (≤72 columns; box characters limited to `+ - |`, arrows `-->`). Keep them in sync with the task files when the topology changes (hosts, ports, paths, CAs): a diagram line that cannot be verified in code is not included. The L3 task-flow graph for `tcharl.ansible_orchestration` lives in that role's AGENTS.md.

### L1 — Context

```
                +-----------------------+
                | Ansible control node  |
                | (tox + molecule)      |
                +------------+----------+
                             |
                             | SSH
           +-----------------+-----------------+
           |                 |                 |
     +---------+       +---------+       +---------+
     | idm.osg. |       | master. |       | node1.  |
     | .test   |       | .test   |       | .test   |
     | IPA srv |       | K8s ctrl|       | K8s node|
     | NFS srv |       | IPA cli |       | IPA cli |
     +---------+       +---------+       +---------+

```
