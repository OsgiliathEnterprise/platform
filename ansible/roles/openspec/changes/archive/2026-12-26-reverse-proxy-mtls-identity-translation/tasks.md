# Tasks

## 1. Proxy Lifecycle, Reload Handler, and `vhosts.meta.d` Persistence

- [x] 1.1 Update `roles/tcharl.reverse_proxy/defaults/main.yml` (`docker_shared_data_nginx_proxy_confd_path`, `docker_shared_data_nginx_proxy_meta_path`, `reverse_proxy_resolvers`, `reverse_proxy_idm_group`, `reverse_proxy_cert_renewal_threshold_days`) and create `roles/tcharl.reverse_proxy/handlers/main.yml` (`nginx -t && nginx -s reload` inside `nginx-proxy` when running), and verify `ansible-lint` passes.
- [x] 1.2 Update `roles/tcharl.reverse_proxy/tasks/virtual-host.yml` and `tasks/nginx-proxy.yml` to replace unseeded random `socat` ports + `published_ports` + `changed_when: false` with deterministic name-seeded ports and internal-only `exposed_ports`, mount `conf.d` at `/etc/nginx/conf.d`, persist/delete per-vhost `vhosts.meta.d/<name>.json` fragments (supporting `state: absent`), and compute `nginx-proxy` `volumes`/`DHPARAM_GENERATION`/`DEFAULT_HOST` from the persisted union with strict container comparisons; verify in `molecule/default/tests/test_default.py` that a second converge leaves `socat` container IDs unchanged (`changed=0`), exposes zero host `0.0.0.0` `socat` ports, and preserves earlier-play vhosts.
- [x] 1.3 Fix `roles/tcharl.reverse_proxy/templates/vhost_location.j2` (`default('')` on `referer_suffix`, configurable `client_max_body_size` / `proxy_read_timeout` / `proxy_send_timeout`, and `proxy_ssl_verify_depth {{ virtual_host.proxy_ssl_verify_depth | default(2) }}`), and verify rendered location files in `test_default.py` carry no `__omit_place_holder__` text and reflect per-vhost overrides while keeping non-opting-in vhosts backward-compatible.

## 2. Downstream Client mTLS and Authenticating-Proxy Header Translation

- [x] 2.1 Add fail-closed contract assertions and vhost-scoped CA staging (`<vhost>-client-ca.crt`) for `verify_client_tls` in `tasks/virtual-host.yml`, update `templates/vhost.j2` to render `ssl_client_certificate`, `ssl_verify_client`, and `ssl_verify_depth`, and verify via Molecule negative/positive tests that missing CA bundles fail early and opting-in vhosts render the TLS directives.
- [x] 2.2 Create `roles/tcharl.reverse_proxy/templates/auth_proxy_map.conf.j2` and update `templates/vhost_location.j2` for `authenticating_proxy_headers: true` (RFC 2253 RDN-order-independent `CN`/`O` -> `X-Remote-User`/`X-Remote-Group` extraction, `expected_client_issuer_cn` `$ssl_client_i_dn` pinning, Bearer-token fallback with spoofed `X-Remote-*` stripping, and `401`/`403` edge rejection), and verify with end-to-end `curl` tests against a mock HTTPS backend in Molecule (`401` unauthenticated, `403` wrong-issuer cert, `200` with `X-Remote-User`/`X-Remote-Group` on valid sub-CA cert, and `200` with stripped `X-Remote-*` on Bearer token).

## 3. Upstream Client mTLS and FreeIPA Service-Keytab Renewal

- [x] 3.1 Add static `proxy_ssl_certificate` / `proxy_ssl_certificate_key` validation, staging (`0644`/`0600`), and `vhost_location.j2` rendering, plus `roles/tcharl.reverse_proxy/tasks/ipa-certificates.yml` and `templates/reverse-proxy-cert-renew.{sh,service,timer}.j2` for `ipa_upstream_client_cert` (non-rotating `kadmin.local` service-keytab export `0600`, local CSR + `ipacert` enrollment, unattended timer reload) and `ipa_frontend_cert` (non-ACME `:443` fullchain frontend cert); document the new options in `roles/tcharl.reverse_proxy/README.md` and verify `ansible-lint` and `yamllint` pass.

## 4. End-to-End Molecule & Coexistence Verification

- [x] 4.1 Run the full host-OS-matched Molecule cycle on `roles/tcharl.reverse_proxy` (`destroy -> converge-monorepo -> verify-monorepo -> idempotence-monorepo -> destroy` on `--scenario-name=parallels`) and verify all tests and idempotence pass.
- [x] 4.2 Run the `roles/tcharl.fedora_cockpit` Molecule verification cycle (`destroy -> converge-monorepo -> verify-monorepo -> destroy` on `--scenario-name=parallels`) without modifying `tcharl.fedora_cockpit` and verify zero regression on Cockpit coexistence tests.

## Workflow follow-up

- Archive the change once `tcharl.reverse_proxy` and `tcharl.fedora_cockpit` Molecule cycles are green.
