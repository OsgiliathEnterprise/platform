# Proposal

## Why

The cockpit role's public endpoint is only half-owned by the role. The IdM-issued certificate, unattended renewal, and firewall routing all live in `tcharl.fedora_cockpit`, but the reverse-proxy vhost that actually exposes `cockpit_public_hostname` is written inline in each molecule scenario's converge play — and the three scenarios have drifted: `parallels` converges the full TLS-verified contract (upstream certificate verified against the realm root), while `default` and `kvm` converge a minimal vhost without upstream verification. Endpoint semantics therefore depend on which scenario happens to run, and no role task owns them.

## What Changes

- New `tasks/reverse-proxy.yml` in `tcharl.fedora_cockpit`: the proxy side of the endpoint contract — an `include_role tcharl.reverse_proxy` call whose vhost spec is built from new role defaults, mirroring the include pattern the firewall change established with `tcharl.ansible_routing`.
- `tasks/main.yml` becomes a two-import dispatcher by host type: the existing sections move verbatim into a new `tasks/cockpit-host.yml`, gated on `inventory_hostname in groups[cockpit_proxy_upstream_group] | default([])`; `tasks/reverse-proxy.yml` is imported unguarded and no-ops off the proxy host via `tcharl.reverse_proxy`'s own group gate.
- New defaults: `cockpit_proxy_virtual_hosts` (the vhost entry), `cockpit_proxy_upstream_group` (default `cockpit`; also the cockpit-host discriminator for the dispatcher gate), and `cockpit_proxy_upstream_nic` (empty → reverse-proxy's `default_ipv4` fallback; molecule pins it per scenario).
- Molecule: both plays in all three scenarios apply the role through a plain `include_role tcharl.fedora_cockpit` (one entry point, no `tasks_from`); the proxy play's vars shrink to the public hostname and the per-scenario NIC pin, the inline specs are deleted, and `default`/`kvm` are lifted to the full TLS-verified contract (one endpoint semantics across scenarios). The dead `preferred_nic` var is dropped from all three plays.
- `requirements-standalone.yml` gains `tcharl.reverse_proxy`; `requirements-monorepo.yml` stays empty (local role resolved from the monorepo).
- Delete the orphaned `tasks/validate.yml`: unreferenced since the initial commit (dead code); misconfiguration it would have caught early now surfaces through the existing fail-closed asserts.
- No changes to `tcharl.reverse_proxy` itself — cockpit-only ownership of its own endpoint configuration.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `cockpit-idm-certificate`: adds a requirement for public endpoint exposure via the reverse proxy — vhost serving the public hostname, upstream TLS verified against the realm root (fail-closed contract), idempotent re-converge.

## Impact

- Affected code: `tcharl.fedora_cockpit` only — `defaults/main.yml`, new `tasks/reverse-proxy.yml` and `tasks/cockpit-host.yml`, restructured `tasks/main.yml`, `requirements-standalone.yml`, and the three molecule scenario `converge.yml` plays.
- Dependencies: adds `tcharl.reverse_proxy` to the standalone requirement list (already a sibling role in this monorepo; no external fetch).
- Behavior: `default`/`kvm` scenarios gain upstream TLS verification on the proxy endpoint (stricter, not looser); `parallels` behavior is unchanged except that its vhost spec moves from the play into the role.
- Out of impact: `tcharl.reverse_proxy`, `molecule/*/prepare.yml`, testinfra tests — untouched.
