# Proposal

## Why

Exposing a mutual-TLS backend such as `kube-apiserver` behind `tcharl.reverse_proxy` on port `443` requires the proxy to terminate public ACME/TLS, validate client X.509 certificates issued by a specific FreeIPA sub-CA, translate verified client identities (`CN`/`O`) into Kubernetes Authenticating-Proxy headers (`X-Remote-User`/`X-Remote-Group`) while allowing Bearer-token passthrough and blocking unauthenticated traffic at the edge, and authenticate upstream using a FreeIPA service certificate (`HTTPS/<public_hostname>`) with unattended renewal. At the same time, five existing defects in `tcharl.reverse_proxy` — random `socat` ports masked by `changed_when: false` and bound to `0.0.0.0`, missing NGINX reload handlers, multi-play vhost state loss, a `default(omit)` template rendering bug and fixed body/verify-depth limits in `vhost_location.j2`, and a hardcoded `8.8.8.8` resolver — undermine idempotence, streaming reliability, and multi-endpoint coexistence.

## What Changes

- **Downstream Client mTLS & Authenticating-Proxy Identity Translation (`verify_client_tls`, `authenticating_proxy_headers`)**: Add opt-in per-vhost client certificate validation (`ssl_client_certificate`, `ssl_verify_client`, `ssl_verify_depth`) paired with `http {}`-level `conf.d` `map` rules that pin the immediate issuer CN (`expected_client_issuer_cn`, preventing sibling/root IPA CAs from passing), extract RFC 2253 Subject `CN` and `O` into `X-Remote-User` and `X-Remote-Group`, strip spoofed `X-Remote-*` headers, fall through cleanly to `Authorization: Bearer` tokens when no client cert is presented, and reject unauthenticated (`401`) or untrusted-cert (`403`) requests at NGINX.
- **Upstream Client mTLS & Automated FreeIPA Service-Keytab Lifecycle (`proxy_ssl_certificate`, `ipa_upstream_client_cert`, `ipa_frontend_cert`)**: Support static host cert/key staging or automated FreeIPA enrollment + non-rotating service-keytab export (`HTTPS/<vhost_name>`) + unattended `reverse-proxy-cert-renew.timer` systemd renewal (and optional `ipa_frontend_cert` for non-ACME `:443` testing in Molecule and private networks).
- **Deterministic Internal-Only `socat` & Graceful NGINX Reloads**: Replace unseeded random `socat` ports + `published_ports` (`0.0.0.0` leak) + `changed_when: false` with deterministic name-seeded ports exposed only on the internal Docker bridge (`exposed_ports`), mount `conf.d` as a host directory, and add a `nginx -t && nginx -s reload` handler for config/certificate updates.
- **Persistent Multi-Play Vhost Registry (`vhosts.meta.d`)**: Persist per-vhost container contributions (`volumes`, `gen_certs`, `default_host`) on disk under `vhosts.meta.d/<name>.json` (with `state: absent` cleanup) and enable strict `docker_container` volume/env comparisons so independent endpoint plays never strip sibling state.
- **Location Template & Two-Tier PKI Hardening**: Fix `default(omit)` -> `default('')` on `referer_suffix` in `vhost_location.j2`, expose per-vhost `client_max_body_size`, `proxy_read_timeout`, `proxy_send_timeout`, and `proxy_ssl_verify_depth` (default `2`), and extract `reverse_proxy_resolvers` (default `"8.8.8.8"`).

## Capabilities

### New Capabilities
- `authenticating-mtls-proxy`: Per-vhost client X.509 mTLS verification with issuer-CN pinning, RFC 2253 `CN`/`O` -> `X-Remote-User`/`X-Remote-Group` translation, Bearer-token fallback, edge `401`/`403` gating, and upstream mTLS client certificates (static or FreeIPA service-keytab managed with unattended renewal and optional IdM frontend cert).
- `proxy-state-lifecycle`: Deterministic internal-only `socat` container ports, directory-mounted `conf.d` with graceful NGINX reload handling, and on-disk `vhosts.meta.d` multi-play vhost state persistence and removal.

### Modified Capabilities
- `upstream-tls-trust`: Adds configurable `proxy_ssl_verify_depth` (default `2` for two-tier FreeIPA sub-CA chains) and hardens `vhost_location.j2` (`referer_suffix` `default('')` fix and per-vhost body-size/timeout overrides) while keeping default non-opting-in vhosts backward-compatible.

## Impact

- **Role**: `roles/tcharl.reverse_proxy/` (`defaults/main.yml`, `handlers/main.yml` [new], `tasks/nginx-proxy.yml`, `tasks/virtual-host.yml`, `tasks/ipa-certificates.yml` [new], `templates/vhost.j2`, `templates/vhost_location.j2`, `templates/auth_proxy_map.conf.j2` [new], `templates/reverse-proxy-cert-renew.{sh,service,timer}.j2` [new], `README.md`, and Molecule scenarios/tests).
- **Sibling roles**: Zero changes required in `tcharl.fedora_cockpit`, `tcharl.ansible_routing`, or `tcharl.freeipa_server`; existing vhosts without the new opt-in keys keep their current behavior.
