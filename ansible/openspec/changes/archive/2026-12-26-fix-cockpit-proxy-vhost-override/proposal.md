# Proposal

## Why

The cockpit role's proxy face (`tasks/reverse-proxy.yml`) calls `include_role: tcharl.reverse_proxy` with `virtual_hosts` overridden to contain **only** the cockpit vhost. `tcharl.reverse_proxy` derives the nginx-proxy container's volumes (union of each vhost's `volumes`) and its env (`DEFAULT_HOST`, `DHPARAM_GENERATION`) from exactly that list, so on a proxy that also serves other endpoints the cockpit converge recreates the nginx-proxy container stripped of the other vhosts' mounts. In production (`rpi3`, which also serves `idm.osgiliath.net` with a required `/etc/ipa:/etc/ipa:ro` mount), every run of the cockpit play on the proxy host silently breaks idm's rendered `proxy_ssl_trusted_certificate /etc/ipa/ca.crt` — the nginx reload fails, the old config keeps serving, and idm goes down at the next nginx-proxy restart. Molecule never catches this because its converge defines no second vhost.

## What Changes

- `tasks/reverse-proxy.yml` composes the `virtual_hosts` set handed to `tcharl.reverse_proxy` by **merging** the caller-provided (inventory) `virtual_hosts` with the role's `cockpit_proxy_virtual_hosts` entries, instead of replacing it. On a name collision the role's entry wins: the role owns the cockpit endpoint definition.
- The composition is computed in a pre-task (`set_fact`) so the include's `vars` never self-reference `virtual_hosts`; `standalone_role: false` and the `reverse_proxy_group` self-gating behavior are unchanged.
- Molecule proxy scenarios gain a "foreign" vhost (declaring custom `volumes` and `default_host`) alongside the cockpit vhost, with testinfra coverage asserting the nginx-proxy container keeps the foreign vhost's mount and both vhost files render.
- One additive role default: `cockpit_proxy_vhost_default_host` (default `false`) combined into the role's contract entry, so deployments that run cockpit as the nginx-proxy default host keep `DEFAULT_HOST` across container recreations. Standalone use (default `false`) behaves exactly as before.
- The role's contract entry gains `additional_nginx_headers` (websocket upgrade pair, `proxy_http_version 1.1`, `proxy_buffering off`, `gzip off`, per design D6) — the headers production's proven manual entry carried and the Cockpit console requires; without them the replacement would regress the web console.
- A second additive role default: `cockpit_proxy_vhost_gen_certs` (default `false`, per design D7) overriding the contract entry's `gen_certs`, so deployments whose acme companion manages the cockpit vhost's browser-facing certificate keep that management after the manual entry goes away.
- No changes to the cockpit-host certificate pipeline or to `tcharl.reverse_proxy` itself.

## Capabilities

### New Capabilities

- `cockpit-endpoint`: exposing Cockpit behind the platform reverse proxy with an IdM-issued certificate — the endpoint contract on both sides of the proxy, including coexistence with other proxy endpoints served by the same nginx-proxy instance.

### Modified Capabilities

_(none — no existing spec covers cockpit or reverse-proxy behavior)_

## Impact

- **Role**: `roles/tcharl.fedora_cockpit/tasks/reverse-proxy.yml` (behavior fix), `molecule/<scenario>/converge.yml` and `molecule/<scenario>/tests/` (coexistence coverage).
- **Consumers**: the `configure-vms` production inventory (`reverse_proxy` = rpi3, `cockpit` = host) — this change unblocks the PKI-backed `infra.osgiliath.net` rollout; until it lands, any playbook run that executes the cockpit play against rpi3 carries the latent idm outage.
- **Interfaces**: two additive role defaults (`cockpit_proxy_vhost_default_host`, `cockpit_proxy_vhost_gen_certs`, both default `false`, standalone behavior unchanged); the `tcharl.reverse_proxy` vhost contract is unchanged and standalone use (no inventory `virtual_hosts`) behaves exactly as before.
