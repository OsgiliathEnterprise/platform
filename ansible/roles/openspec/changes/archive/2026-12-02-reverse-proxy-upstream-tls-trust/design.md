# Design

## Context

See proposal.md for motivation. Mechanics that shape the approach:

- The nginx-proxy image generates each vhost's `location` block from container labels (`VIRTUAL_PROTO`, `VIRTUAL_PORT`) and then includes `/etc/nginx/vhost.d/<HOST>_location` *inside* that location, after the generated `proxy_pass`. The role already renders exactly that file per vhost (`templates/vhost_location.j2`), so it is the natural extension point.
- For `redirect_on_group_machine_ip` vhosts the upstream of record is a **socat container IP** (random port per converge); socat forwards bytes transparently, so nginx's TLS peer is effectively the backend host. nginx's default `proxy_ssl_name` would be that socat IP — which matches no certificate SAN — and its default trust store contains no internal CAs.
- The proxy host in the target scenario is itself a FreeIPA client, so the realm root PEM already exists locally (`/etc/ipa/ca.crt`, installed by ipa-client at enrollment). The anchor `tcharl.ansible_securehost` drops into ca-trust (`/etc/pki/ca-trust/source/anchors/ipa-ca.pem`) is PKCS#7, which nginx's OpenSSL cannot load (`nginx -t` emerg), so the scenario points the vhost at `/etc/ipa/ca.crt`. No cross-host distribution is required: the role accepts a local path.
- `docker_shared_data_nginx_proxy_certs_path` is already mounted into the container at `/etc/nginx/certs`.

## Goals / Non-Goals

**Goals:**
- A generic, opt-in per-vhost mechanism to verify upstream TLS certificates, with no FreeIPA-specific knowledge in the role.
- Zero behavior change for vhosts that do not opt in (byte-identical rendered config).
- Early, named failure when the verification contract is incomplete.

**Non-Goals:**
- Frontend (client-facing) certificate management — still `gen_certs`/ACME territory.
- OCSP stapling, protocol pinning (`proxy_ssl_protocols`), or session caching — nginx defaults are acceptable.
- Any change to the socat forwarder or the nginx-proxy container definition.

## Decisions

1. **Extend the `<HOST>_location` include; do not use `_location_override`.** The override file replaces the *entire* location block, which would force duplicating `proxy_pass`, timeouts, and the random socat-port wiring that labels already provide. Appending four `proxy_ssl_*` directives to the existing rendered include is minimal, composes with current headers, and stays within a file the role already owns per vhost.

2. **CA source is an absolute path on the proxy host, staged by copy into the existing `/etc/nginx/certs` mount.** Keeps the role protocol-agnostic (works for any CA bundle: FreeIPA anchor, internal PKI, corporate root). Rejected alternatives: passing CA *content* through vhost vars (bloats inventory, risks secret sprawl) and fetching from a directory service inside the role (couples `tcharl.reverse_proxy` to FreeIPA).

3. **Explicit `proxy_ssl_name` + `proxy_ssl_server_name on`, required for redirect vhosts.** Without it, verification can never succeed for IP-routed upstreams. For hostname-based upstreams (`virtual_host.upstream` with a name), the declared `upstream_hostname` defaults to the upstream's host part so consumers need not repeat it.

4. **In-container path is `/etc/nginx/certs/<basename of source path>`.** Stable, predictable, and trivially greppable in `nginx -T`. Accepted limitation: two vhosts staging *different* CAs under the same basename collide (last write wins) — consumers must name CA files distinctly per CA.

5. **Contract validation at converge time** (proto must be https; CA file must exist on the proxy host; redirect vhosts need an `upstream_hostname`): a 502-at-runtime is strictly worse than a named converge failure, and the three checks are cheap reads.

## Risks / Trade-offs

- [Transient window: nginx-proxy regenerates its config when containers appear/disappear, and would render a broken config if a staged CA file were missing] → staging happens in `virtual-host.yml`, which runs before the nginx-proxy container is (re)started in `nginx-proxy.yml`; steady-state re-converges report no change.
- [Verification enabled but backend cert rotated/renewed out from under the trust anchor] → that is a correct 502, not a role defect; the consumer (cockpit change) owns renewal so the chain stays valid.
- [Basename collision between two different CAs] → documented limitation (Decision 4); no mechanism added in v1.

## Migration Plan

Purely additive and opt-in: deploy the role change first (no consumer behavior changes), then enable the options per vhost from consuming playbooks/scenarios. Rollback = remove the three vhost keys (rendered config returns to today's output) or revert the role; no state to migrate.

## Open Questions

None — remaining unknowns (exact nginx version behavior of `proxy_ssl_verify` in the pinned image) are verified during implementation by the molecule cycle, not by design changes.
