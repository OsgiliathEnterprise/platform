# Proposal

## Why

The `default` and `kvm` molecule converge playbooks open the Cockpit port with raw `firewall-cmd` shell commands under blanket `failed_when: false` / `changed_when: false` suppression — a pattern the monorepo explicitly forbids (shell over native modules, masked idempotence). The role itself handles the firewall with a `service_facts` check plus a gated `ansible.posix.firewalld` task that silently skips hosts where firewalld is not active. Meanwhile the platform's established pattern for service roles — `tcharl.reverse_proxy`, `tcharl.ansible_orchestration`, `tcharl.nfs_server` — is to include the shared `tcharl.ansible_routing` role inside their own tasks with a `firewalld_zones` declaration, which guarantees deterministic firewall state instead of conditional best-effort.

## What Changes

- Role: replace the `service_facts` check and gated `ansible.posix.firewalld` port task in `tasks/cockpit.yml` with an `include_role: tcharl.ansible_routing` passing `firewalld_zones: [{name: "{{ cockpit_firewalld_zone }}", enabled_ports: [{port: "{{ cockpit_tcp_port }}/tcp"}]}]`, following the `tcharl.reverse_proxy/tasks/nginx-proxy.yml` pattern; delete the comment block that documented the earlier decision not to import the routing role.
- Role: add `tcharl.ansible_routing` to `requirements-standalone.yml`. It is a local monorepo role, so `requirements-monorepo.yml` and `meta/main.yml` dependencies stay unchanged (the same convention `tcharl.reverse_proxy` and `tcharl.ansible_securehost` follow).
- Role: update the `cockpit_tcp_port` / `cockpit_firewalld_zone` comments in `defaults/main.yml` — the "only when firewalld is active" condition no longer applies; the routing role ensures firewalld is installed and active.
- Molecule: remove the entire stale stand-in section (package install, socket enable, and the two `firewall-cmd` tasks) from `molecule/default/converge.yml` and `molecule/kvm/converge.yml`, leaving them structurally identical to the already-clean `molecule/parallels/converge.yml`. *Assumption: full stand-in removal was chosen over removing only the firewall tasks; both playbooks' remaining content is redundant with the implemented role, as the parallels scenario proves.*
- Behavior change: a host converging without firewalld previously kept no firewall changes and the port silently unopened. After this change the role ensures firewalld is installed and active and the Cockpit port is enabled in the configured zone (default `public`). On this platform that is the intended end state: `tcharl.ansible_securehost` already includes `tcharl.ansible_routing` on these hosts during prepare, and the platform-wide playbooks apply it to all managed hosts.

## Capabilities

### New Capabilities
(none)

### Modified Capabilities
- `cockpit-idm-certificate`: the *Cockpit endpoint configuration* requirement changes from conditionally opening the Cockpit TCP port "when firewalld is active on the host" to a guaranteed firewall state — the role includes the shared firewall role, which ensures firewalld is installed and active and enables the Cockpit TCP port in the configured zone.

## Impact

- Code: `tcharl.fedora_cockpit` only — `tasks/cockpit.yml`, `defaults/main.yml`, `requirements-standalone.yml`, `molecule/default/converge.yml`, `molecule/kvm/converge.yml`.
- Dependencies: new role dependency on `tcharl.ansible_routing` (local monorepo role; galaxy entry for standalone delivery). No changes to the routing role itself.
- Behavior: hosts without an active firewalld now receive firewalld installed, enabled, and started, with the Cockpit port opened. No other spec is affected (`upstream-tls-trust` is untouched); no API or inventory changes.
- Verification: full molecule cycle on the host-OS-matched scenario (macOS → `parallels`): destroy → converge-monorepo → verify-monorepo, plus a reconverge proving idempotence; lint gate.
