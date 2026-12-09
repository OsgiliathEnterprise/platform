# Proposal

## Why

`tcharl.reverse_proxy` forwards HTTPS vhosts to backends over TLS (the `redirect_on_group_machine_ip` vhosts proxy through a socat TCP forwarder, so nginx itself performs the upstream TLS handshake), but it never verifies the backend certificate — nginx runs with its default `proxy_ssl_verify off`, so any upstream presenting any certificate is accepted. The `tcharl.fedora_cockpit` scenario needs the proxy to *trust* Cockpit's FreeIPA-issued certificate as its backend certificate, and no mechanism for that exists in the role today: there is no way to place a trusted CA inside the nginx-proxy container or to enable per-vhost upstream verification.

## What Changes

- New opt-in per-vhost options in `tcharl.reverse_proxy` (all default off; existing vhosts are unaffected):
  - `verify_upstream_tls` (bool) — enable upstream certificate verification for a vhost whose `proto` is `https`.
  - `proxy_ssl_trusted_certificate` — absolute path, on the proxy host, of the CA bundle used to verify the upstream. The file is copied into the nginx-proxy container's existing certs mount (`/etc/nginx/certs/<basename>`).
  - `upstream_hostname` — the SNI and verification name for the upstream. Required for redirect vhosts: their `PROXY_PASS` targets the socat container IP, which would otherwise become nginx's default SNI/verification name and could never match a backend certificate SAN.
- `tasks/virtual-host.yml`: when `verify_upstream_tls` is true, copy the trusted CA file into `{{ docker_shared_data_nginx_proxy_certs_path }}` (idempotent `copy`).
- `templates/vhost_location.j2`: conditional block appending `proxy_ssl_verify on;`, `proxy_ssl_trusted_certificate /etc/nginx/certs/<basename>;`, `proxy_ssl_server_name on;`, and `proxy_ssl_name <upstream_hostname>;` to the rendered `<HOST>_location` file that nginx-proxy includes inside the vhost location.
- Validation: fail early when `verify_upstream_tls` is set without an https `proto`, without a resolvable trusted-certificate path, or (for redirect vhosts) without `upstream_hostname`.

## Capabilities

### New Capabilities

- `upstream-tls-trust`: per-vhost verification of upstream (backend) TLS certificates by the nginx proxy — CA distribution into the proxy container, enabling of verification directives, and SNI naming for IP-based upstreams.

### Modified Capabilities

None.

## Impact

- **`tcharl.reverse_proxy`** (target role): `tasks/virtual-host.yml`, `templates/vhost_location.j2`, validation in the vhost include path; no new collections or roles required, no change to the nginx-proxy container definition (the certs directory is already mounted at `/etc/nginx/certs`).
- **Consumers**: the `tcharl.fedora_cockpit` molecule scenario (a separate, follow-up change) opts in with the realm root PEM (`/etc/ipa/ca.crt`) installed on the proxy host at enrollment. All other existing vhosts keep today's behavior (verification off).
