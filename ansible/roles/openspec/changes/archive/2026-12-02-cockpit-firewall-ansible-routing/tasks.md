# Tasks

## 1. Role changes

- [x] 1.1 Add `tcharl.ansible_routing` to `requirements-standalone.yml`; leave `requirements-monorepo.yml` and `meta/main.yml` dependencies unchanged (design D3) — verify: `grep -c "name: tcharl.ansible_routing" requirements-standalone.yml` returns 1 and role lint still passes
- [x] In `tasks/cockpit.yml`, replace the `service_facts` check and gated `ansible.posix.firewalld` port task with an `include_role: tcharl.ansible_routing` passing `firewalld_zones: [{name: "{{ cockpit_firewalld_zone }}", enabled_services: [{service: cockpit}]}]` (design D1/D2), delete the comment block documenting the earlier decision not to import the routing role, and remove the now-unused `cockpit_tcp_port` default — verify: converge succeeds and on the VM `sudo firewall-cmd --zone=public --list-services` contains `cockpit`
- [x] 1.3 Update the firewall comment in `defaults/main.yml` to state the guaranteed-firewall contract (firewalld installed and active via the routing role; Cockpit's TCP port opened through firewalld's distro-provided `cockpit` service) instead of "only when firewalld is active" — verify: no remaining "when firewalld is active" wording in `defaults/main.yml`

## 2. Molecule harness cleanup

- [x] 2.1 Remove the entire stale stand-in section (stand-in comment, package install, socket enable, both `firewall-cmd` tasks) from `molecule/default/converge.yml`, leaving the cockpit play structurally identical to `molecule/parallels/converge.yml` (design D4) — verify: side-by-side diff against the parallels cockpit play shows only the expected scenario-specific vars differences; `grep -rn "firewall-cmd" molecule/` returns nothing
- [x] 2.2 Apply the same removal to `molecule/kvm/converge.yml` — verify: same checks as 2.1 (note: default/kvm scenarios cannot be E2E-run on this macOS host; verification is structural parity with the E2E-verified parallels play)

## 3. Integration verification

- [x] Run the full molecule cycle on the host-OS-matched scenario (macOS → `parallels`): destroy → converge-monorepo → verify-monorepo — verify: all green, verify suite passes
- [x] Idempotence: reconverge and confirm both plays report changed=0 — verify: second converge summary shows no changed tasks
- [x] 3.3 Lint gate on the role — verify: lint exits 0

## 4. Docs & commit

- [x] Run `/update-platform-docs` (the role gained a dependency; auto-generated catalogs/variable tables may reference it) — verify: `./mvnw site` gate passes and generated blocks show no unexplained drift
- [x] Commit the role repo with a message describing the firewall-via-ansible-routing change — verify: `git status` clean and the commit appears in `git log --oneline -1`

## Workflow follow-up

- After all tasks are complete and verified: sync the `cockpit-idm-certificate` delta into the main spec (`openspec/specs/cockpit-idm-certificate/spec.md`, MODIFIED requirement), verify the merge, then archive the change with a date prefix (e.g. `2026-12-02-cockpit-firewall-ansible-routing` or the actual completion date).
