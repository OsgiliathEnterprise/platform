# Design

## Context

See proposal.md for motivation. The state that shapes the approach:

- `tasks/cockpit.yml` today ends with a `service_facts` check and a gated `ansible.posix.firewalld` port task, preceded by a comment block recording the deliberate decision *not* to import `tcharl.ansible_routing` (its prerequisites were judged too heavy for a plain service endpoint).
- `tcharl.ansible_routing` interface: consumed via `include_role` with a `firewalld_zones` list; each zone entry supports `name`, `nics`, `enabled_services`, `enabled_sources`, `enabled_ports`, `enabled_port_ranges`. Its tasks run `permanent: true, immediate: true, state: enabled` (idempotent by construction) and its defaults are `firewalld_become: true`, `firewalld_default_zone: public`. It unconditionally installs and starts firewalld (`tasks/install.yml`) and sets host forwarding sysctls (`tasks/prereq.yml`).
- Established consumers: `tcharl.reverse_proxy/tasks/nginx-proxy.yml` (zone with NIC + standard services), `tcharl.ansible_orchestration/tasks/firewall.yml` (per-group zones for kube ports), `tcharl.nfs_server/tasks/nfs-server.yml`, and — critically for this topology — `tcharl.ansible_securehost/tasks/freeipa-client.yml`, which includes the routing role on exactly these hosts during molecule prepare, with a trusted-source rule for the IdM master.
- Molecule: `molecule/default/converge.yml` and `molecule/kvm/converge.yml` carry a stale stand-in section (package install, socket enable, raw `firewall-cmd` pair) predating the role's implementation; `molecule/parallels/converge.yml` is already clean and was the E2E-verified scenario.

## Goals / Non-Goals

**Goals:**
- Deterministic firewall contract: after converge, firewalld is installed and active and the Cockpit TCP port is enabled in the configured zone — on any host, with no silent skip path.
- Follow the platform's paved road: consume `tcharl.ansible_routing` inside the role exactly as sibling service roles do.
- Eliminate all shell-based firewall handling from the role's test harness.
- Keep the reconverge idempotent (changed=0).

**Non-Goals:**
- No changes to `tcharl.ansible_routing` itself.
- No NIC-to-zone assignment on the Cockpit host (it has no container network interface).
- No reworking of the trusted-source rule that `tcharl.ansible_securehost` already applies.

## Decisions

**D1 — Include the routing role instead of a self-managed firewalld task.** Replace the `service_facts` check + gated `posix.firewalld` task with:

```yaml
- name: Cockpit | open Cockpit TCP port in firewall zone {{ cockpit_firewalld_zone }}
  ansible.builtin.include_role:
    name: tcharl.ansible_routing
  vars:
    firewalld_zones:
      - name: "{{ cockpit_firewalld_zone }}"
        enabled_services:
          - service: cockpit
```

Rationale: the routing role guarantees its precondition (firewalld installed + active) rather than testing and skipping it, and its port task is idempotent by construction. This mirrors `tcharl.reverse_proxy/tasks/nginx-proxy.yml` line for line. Alternatives considered: keeping the gated self-managed task (status quo — silent skip when firewalld is absent, which is exactly the contract flaw being fixed); using `posix.firewalld` unconditionally without the routing role (a port rule on a host without firewalld installed is either a failure or a permanent-only rule that stays inert until someone starts the service).

**D2 — Distro-provided `cockpit` firewalld service, not a hardcoded port.** The reverse_proxy precedent uses services (`http`, `https`). Whether Fedora's firewalld ships a `cockpit` service definition was initially unverified; it is now verified on the molecule VM (Fedora): `/usr/lib/firewalld/services/cockpit.xml` defines exactly `9090/tcp`, matching what `cockpit.socket` listens on by package default. The role therefore passes `enabled_services: [{service: cockpit}]` to the routing role — the distro owns the port definition and tracks the package, and the spec contract ("the Cockpit TCP port is enabled in the configured zone") holds transitively with no spec wording change. This also removes the `cockpit_tcp_port` default: it was consumed only by the firewall rule (never wired to the socket), so keeping it would be dead code that could drift from the service definition.

**D3 — Dependency declared in `requirements-standalone.yml` only.** `tcharl.ansible_routing` is a local monorepo role: `requirements-monorepo.yml` (external roles only) stays empty and `meta/main.yml` keeps `dependencies: []`. This is the exact convention of both existing consumers that declare it — `tcharl.reverse_proxy` lists it in its standalone requirements but not its monorepo requirements, and `tcharl.ansible_securehost` declares it only in standalone requirements with empty meta dependencies.

**D4 — Remove the entire stale stand-in section from both molecule converges (option A).** Every line of the stand-in block (package install, socket enable, firewall-cmd pair) is redundant with the implemented role, and the parallels converge proves a clean play works. Removing only the firewall lines would leave dead harness code perpetuating the pattern this change exists to eliminate.

**D5 — Keep `cockpit_firewalld_zone` (default `public`); no NIC assignment, no masquerade.** The Cockpit host has no container interface to bind; inbound traffic lands in the default zone, which is where the port rule belongs. The variable already exists and is retained unchanged as the zone knob.

## Risks / Trade-offs

- [Forwarding sysctls + kernel modules applied to a non-forwarding endpoint] → Mitigated in practice: `tcharl.ansible_securehost` (prepare) already applies the routing role to these hosts, and the platform-wide playbooks apply it to all managed hosts — re-including is an idempotent no-op on this topology. For standalone use the role's contract becomes "manages firewalld", which is precisely the behavior change made explicit in the spec delta.
- [Behavior change: hosts without firewalld now get it installed and started] → Intended platform end state; captured as the MODIFIED requirement plus new *Firewall state after converge* scenario. Molecule verify asserts port reachability; the idempotence reconverge proves no drift on re-run.
- [Idempotency of routing-role internals (per-zone `setup` fact gathering, debug verbosity tasks, sysctl reloads)] → Every state-changing task uses an idempotent-by-construction module state (`package: present`, `sysctl: state=present`, `modprobe: persistent`, `service: started/enabled`, `firewalld: state=enabled`); the molecule `idempotence-monorepo` reconverge is the gate.
- [Rollback residue] → Reverting the commit leaves a permanent `cockpit` service entry in the zone on already-converged hosts; harmless (the port was reachable before via the stand-in) and removable with one `firewall-cmd --permanent --remove-service=cockpit` + reload if desired.

## Migration Plan

No data or state migration: the firewall change is additive (one port rule in an existing zone). Deploy by converging the role; verify with the standard molecule cycle on the host-OS-matched scenario (macOS → `parallels`). Rollback: revert the commit; optionally remove the residual permanent port rule.
