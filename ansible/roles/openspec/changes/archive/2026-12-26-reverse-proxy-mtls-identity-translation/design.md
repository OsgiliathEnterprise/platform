# Design

## Context

See `proposal.md` — Why. Architectural constraints in `roles/tcharl.reverse_proxy`:

- `nginx-proxy` runs the official `openresty/openresty` image with the full upstream `nginxproxy/nginx-proxy` `nginx.tmpl` staged by the role, paired with a separate `nginxproxy/docker-gen` sidecar and optional `nginxproxy/acme-companion`. OpenResty provides `headers-more-nginx-module`; only the sidecar receives the Docker socket.
- External non-container backends use a per-vhost `alpine/socat` container (`tasks/virtual-host.yml`) so `docker-gen` and `acme-companion` discover the vhost identically to containerized workloads.
- Today `virtual-host.yml` draws an unseeded `65534 | random(1025)` port on every run, binds `0.0.0.0:<port>` on the host (`published_ports`), and hides the resulting container recreation with `changed_when: false`. No NGINX reload handler exists because container churn masked config reloads.
- `nginx-proxy.yml` derives `volumes`, `DHPARAM_GENERATION`, and `DEFAULT_HOST` solely from the `virtual_hosts` list passed in the current play, causing partial-list runs across independent roles to strip sibling mounts/env when the container is created or recreated.
- OpenSSL in NGINX differs from Go's `crypto/x509`: `ssl_client_certificate /etc/ipa/ca.crt` requires `ssl_verify_depth 2` to accept `[leaf + FreeIPA sub-CA]` client chains, and because `/etc/ipa/ca.crt` is the realm root, NGINX accepts *any* realm-chained certificate at the TLS handshake unless `$ssl_client_i_dn` is checked against the expected sub-CA CN (e.g. `kubeclusteradm`).

## Goals / Non-Goals

**Goals:**
- Keep `tcharl.reverse_proxy` 100% generic (no hardcoded Kubernetes concepts; configurable identity headers defaulting to `X-Remote-User` / `X-Remote-Group` and configurable FreeIPA CA/principal/profile parameters).
- True zero-churn steady-state idempotence (`changed=0` on reconverge, no `socat` recreation, no host `0.0.0.0` port leaks, truthful change reporting + graceful `HUP` reload).
- Cross-play vhost state durability without requiring sibling endpoint roles (`tcharl.fedora_cockpit`) to be modified.

**Non-Goals:**
- No subpath (`VIRTUAL_PATH`) rewriting — dedicated hostname vhosts (`VIRTUAL_HOST`) preserve native `/` root semantics for streaming protocols (HTTP/2, WebSockets, SPDY/3.1).
- No changes to `tcharl.fedora_cockpit` or `tcharl.ansible_routing`.

## Decisions

### D1 — OpenResty/docker-gen split, directory-mounted `conf.d`, and RDN-order-independent `map` translation
Docker single-file bind mounts pin the file's inode at container start, so Ansible `template:` atomic renames leave the container reading stale content. Mounting `{{ docker_shared_data_nginx_proxy_path }}/conf.d` as a directory at `/etc/nginx/conf.d` avoids stale inodes while allowing `docker-gen` to write `/etc/nginx/conf.d/default.conf` alongside role-managed `10-auth-proxy-<vhost>.conf` files.

For each vhost enabling `authenticating_proxy_headers: true`, `templates/auth_proxy_map.conf.j2` renders `http {}`-level `map` blocks uniquely suffixed by `<vhost_slug>`:
1. **Verification & Issuer Pin**: Combines `$ssl_client_verify:$ssl_client_i_dn` to set `$auth_cert_ok_<slug> = 1` iff `$ssl_client_verify == "SUCCESS"` and (when `expected_client_issuer_cn` is set) `$ssl_client_i_dn` matches `(^|,)CN=<expected_client_issuer_cn>(,|$)`.
2. **Subject Extraction**: Maps `$auth_cert_ok_<slug>:$ssl_client_s_dn` with `(?:^|,)CN=([^,]+)` -> `$auth_user_<slug>` and `(?:^|,)O=([^,]+)` -> `$auth_group_<slug>` (handles both ASN.1 and RFC 2253 RDN orderings; evaluates to `""` whenever `$auth_cert_ok_<slug> == 0`, causing NGINX `proxy_set_header` to strip client-sent `X-Remote-User` / `X-Remote-Group`).
3. **Edge Gate & Bearer Fallback**:
   - If `$ssl_client_verify != "NONE"` and `$auth_cert_ok_<slug> == 0` -> `return 403;` (bad/expired cert or wrong FreeIPA sub-CA).
   - If `$auth_cert_ok_<slug> == 0` and `$http_authorization !~ "^Bearer "` -> `return 401;` (blocks anonymous internet probes at NGINX).
   - `$auth_bearer_<slug>` evaluates to `""` when `$auth_cert_ok_<slug> == 1` (preventing ambiguous dual credentials) and `$http_authorization` when `$ssl_client_verify == "NONE"`.

### D2 — Upstream client mTLS & service-keytab renewal (`ipa_upstream_client_cert`)
When `virtual_host.ipa_upstream_client_cert` (`ca`, `principal`, `profile_id`, e.g. `HTTPS/platform.osgiliath.net`) is set:
- Mirrors `tcharl.fedora_cockpit/tasks/certificate-renewal.yml`: probes `kadmin.local getprinc` on `idm` (`groups[reverse_proxy_idm_group] | first`), runs `ktadd` on first export and `ktadd -norandkey` thereafter, shuttles the keytab `0600` to `/etc/reverse-proxy/pki/<vhost>.keytab`, and sweeps the staging file on `idm`.
- Generates `/etc/reverse-proxy/pki/<vhost>-upstream-client.key` (`0600`) locally, mints a pre-cleared scratch ticket (`/run/krb5cc/<slug>.cert_enroll.ccache`) via `community.general.krb_ticket`, enrolls `/etc/reverse-proxy/pki/<vhost>-upstream-client.crt` via `freeipa.ansible_freeipa.ipacert` (gated on issuer + `reverse_proxy_cert_renewal_threshold_days`, `LC_ALL: C`), and stages both into `docker_shared_data_nginx_proxy_certs_path`.
- Installs `reverse-proxy-cert-renew.{sh,service,timer}` (`StateDirectory=reverse-proxy-cert-renew`) to renew all `/etc/reverse-proxy/pki/*.conf` descriptors unattended, restage into `pki/`, and run `docker exec nginx-proxy nginx -s reload`.
- When `gen_certs: false` and `ipa_frontend_cert: true`, uses the same keytab flow to populate `<certs_path>/<vhost>.{crt,key}` (fullchain) so Molecule tests exercise HTTPS `:443` + client mTLS without Let's Encrypt.

### D3 — Deterministic internal-only `socat` ports and graceful reload handler
- Port formula: `{{ 65000 | random(start=10000, seed=virtual_host.name) }}` (deterministic across runs and plays).
- Replace `published_ports` with `exposed_ports: ["{{ vhost_socat_port }}"]` and remove `changed_when: false`. `nginx-proxy` connects over `docker0` to the container IP and `VIRTUAL_PORT`; external LAN hosts can no longer reach `socat` directly.
- `handlers/main.yml` runs `docker exec nginx-proxy nginx -t && docker exec nginx-proxy nginx -s reload` (only when `nginx-proxy` is already running; initial start loads all rendered files natively).

### D4 — On-disk `vhosts.meta.d` registry
- `virtual-host.yml` writes `{{ docker_shared_data_nginx_proxy_path }}/vhosts.meta.d/{{ virtual_host.name }}.json` (`{name, volumes, gen_certs, default_host, order}`) for `state: present` (default), or deletes the fragment, `vhost.d/<name>*`, `conf.d/*<name>*`, and `socat` container when `state: absent`.
- `nginx-proxy.yml` globs `vhosts.meta.d/*.json`, reads them via `slurp`, and computes `volumes`, `DHPARAM_GENERATION`, and `DEFAULT_HOST` from the persisted union with `comparisons: {volumes: strict, env: strict}` on `community.docker.docker_container`.

## Risks / Trade-offs

- [Two distinct vhost names hash to the same seeded port in `[10000, 65000]`] → Since each `socat` container has its own isolated network namespace and IP on `docker0` (no host `published_ports`), identical `VIRTUAL_PORT` numbers across two different `socat` containers **cannot collide**! Removing `published_ports` eliminates port collisions completely.
- [`X-Remote-Extra-*` wildcard headers sent alongside a Bearer token] → The official OpenResty image includes `headers-more-nginx-module`, whose `more_clear_input_headers 'X-Remote-Extra-*'` supports trailing-wildcard input clearing. The separate docker-gen sidecar holds the Docker socket; the public NGINX container does not. `kube-apiserver`'s RequestHeader authenticator ignores `X-Remote-Extra-*` when `X-Remote-User` is empty, so Bearer requests must have all spoofed `X-Remote-*` headers removed.
- [First converge after upgrade recreates `nginx-proxy` once to add the `/etc/nginx/conf.d` volume mount and recreates `socat` once to drop `published_ports`] → One-time container recreation during rollout; subsequent converges are `changed=0`.

## Migration Plan

1. Land in `roles/tcharl.reverse_proxy`; verify with `tcharl.reverse_proxy` Molecule suite plus `tcharl.fedora_cockpit` Molecule coexistence suite (`parallels` on macOS) to prove zero regression on `cockpit`.
2. Rollout to `rpi3` proceeds after `tcharl.ansible_orchestration` provisions `HTTPS/<public_hostname>` on `kubernetes-front-proxy-ca`.
