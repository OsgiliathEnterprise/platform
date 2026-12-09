# Tasks

## 1. Role contract (defaults, task files, requirements)

- [x] 1.1 Add the proxy-side defaults to `tcharl.fedora_cockpit/defaults/main.yml`: `cockpit_proxy_virtual_hosts` (the vhost entry minus `nic_name`, carrying the TLS-trust and SNI why-comments moved from the old parallels play), `cockpit_proxy_upstream_group: cockpit`, and `cockpit_proxy_upstream_nic: ""` — verify the file still parses (`python3 -c "import yaml; yaml.safe_load(open('defaults/main.yml'))"`) and the three keys are present.
- [x] 1.2 Create `tcharl.fedora_cockpit/tasks/reverse-proxy.yml`: `include_role tcharl.reverse_proxy` with `standalone_role: false` hardcoded and `virtual_hosts` built from `cockpit_proxy_virtual_hosts` merged with `nic_name` only when `cockpit_proxy_upstream_nic` is non-empty (`map('combine', ...)` conditional) — verify the file parses as YAML and its include shape matches the `tcharl.ansible_routing` include in `tasks/cockpit.yml`.
- [x] 1.3 Split `tasks/main.yml` into the two-import dispatcher: move the existing imports verbatim into a new `tasks/cockpit-host.yml`; `main.yml` imports `cockpit-host.yml` gated on `inventory_hostname in groups[cockpit_proxy_upstream_group] | default([])` and `reverse-proxy.yml` unguarded — verify every task file under `tasks/` is still referenced (no dead files) and the moved sections are byte-identical to before.
- [x] 1.4 Add `tcharl.reverse_proxy` to `requirements-standalone.yml`, leaving `requirements-monorepo.yml`'s roles list empty (local role) — verify `grep tcharl.reverse_proxy requirements-standalone.yml` matches and the monorepo file still lists no local roles.

## 2. Molecule wiring (three converge plays)

- [x] 2.1 Rewrite the proxy play in `molecule/parallels/converge.yml`: `hosts: reverse_proxy`, vars reduced to `cockpit_proxy_upstream_nic: enp0s5`, body is a plain `include_role tcharl.fedora_cockpit` (same entry point as play 1, no `tasks_from`); delete the inline `virtual_hosts` spec and the dead `preferred_nic` — verify the play parses as YAML.
- [x] 2.2 Apply the same rewrite to `molecule/default/converge.yml` and `molecule/kvm/converge.yml` with `cockpit_proxy_upstream_nic: ens5` (these two converge on macOS only by parse/lint — their providers are unavailable here; the lifted contract is identical data through the same role path parallels exercises) — verify `grep -rn "virtual_hosts\|preferred_nic" molecule/*/converge.yml` returns nothing.

## 3. End-to-end verification (parallels — host OS macOS)

- [x] 3.1 Run the full cycle on the `parallels` scenario: destroy → converge-monorepo → verify-monorepo (`uv tool run --python 3.13 --with tox tox -e <env> -- --scenario-name=parallels`) — verify all green, including `test_nginx_proxy_running`, `test_proxy_forwards_to_cockpit` (200 through the TLS-verified vhost), and `test_proxy_unknown_host_is_not_cockpit`.
- [x] 3.2 Run the idempotence pass: `tox -e idempotence-monorepo -- --scenario-name=parallels` — verify zero changed tasks on the reverse-proxy side of the reconverge.

## 4. Docs and commit

- [x] 4.1 Run `/update-platform-docs` to regenerate the role catalog and per-role variable tables for the new defaults — verify the `./mvnw site` gate is green and no auto-generated block was hand-edited.
- [x] 4.2 Commit the role repo in conventional-commit style (e.g. `feat: own the cockpit reverse-proxy endpoint in tcharl.fedora_cockpit`) — verify `git log -1 --oneline` shows the commit and the working tree is clean.

## Workflow follow-up

- Validate the change once implementation is complete: `openspec validate --change cockpit-reverse-proxy-ownership`.
- Archive the change after the user confirms E2E green, then verify the archived result (delta merged into `openspec/specs/cockpit-idm-certificate/spec.md`).
