# Tasks

## 1. Vhost options and contract validation

- [x] 1.1 Add the three per-vhost options (`verify_upstream_tls`, `proxy_ssl_trusted_certificate`, `upstream_hostname`) to `tcharl.reverse_proxy/tasks/virtual-host.yml` with early contract validation — fail naming the missing element when: proto is not `https`, the CA bundle path does not exist on the proxy host (read-only `stat`), or a redirect vhost declares no `upstream_hostname` — and verify by converging an ad-hoc declaration with each broken contract (expect the named failure) and with a complete contract (expect pass).
- [x] 1.2 Document the new options in the role's README where vhost variables are described, and verify the documented option names match the implemented ones exactly.

## 2. CA staging and verification directives

- [x] 2.1 Add the idempotent staging `copy` of `proxy_ssl_trusted_certificate` into `{{ docker_shared_data_nginx_proxy_certs_path }}/<basename>` in `virtual-host.yml`, ordered before the nginx-proxy container start in `nginx-proxy.yml`, and verify: after an opt-in converge the file exists at the host mount path, and a re-converge (`idempotence-monorepo`) reports no change for it.
- [x] 2.2 Extend `templates/vhost_location.j2` with the conditional block rendering `proxy_ssl_verify on;`, `proxy_ssl_trusted_certificate /etc/nginx/certs/<basename>;`, `proxy_ssl_server_name on;`, and `proxy_ssl_name <upstream_hostname>;` (defaulting `upstream_hostname` to the upstream's host part for hostname-based upstreams), and verify: an ad-hoc opt-in converge renders all four directives in `/etc/nginx/vhost.d/<vhost>_location` inside the container (`docker exec nginx-proxy cat …`), while every non-opting vhost's rendered file is byte-identical to its pre-change output.

## 3. Regression gates

- [x] 3.1 Run the lint gate (`uv tool run --python 3.13 --with tox tox -e lint`) in `tcharl.reverse_proxy` and verify it is green.
- [x] 3.2 Run the full molecule cycle on the host-OS-matched scenario (macOS → `parallels`): `destroy` → `converge-monorepo` → `verify-monorepo`, then a reconverge for idempotence, and verify all existing vhosts behave as before (tests green, re-converge all-changed=0).

## Workflow follow-up

- Functional end-to-end validation of the spec scenarios "Backend presents a certificate signed by the trusted CA" (proxied 200) and "Backend presents an untrusted certificate" (upstream error) is owned by the follow-up `tcharl.fedora_cockpit` change, whose molecule scenario provides a real FreeIPA CA and a real TLS backend; confirm both outcomes there before archiving this change.

- [x] Both outcomes confirmed on 2026-12-01 in the `tcharl.fedora_cockpit` `parallels` scenario: the verifying vhost (trust bundle `/etc/ipa/ca.crt`, realm root PEM) served Cockpit with HTTP 200 through nginx's upstream verification, while an ad-hoc vhost pointed at the same backend with a throwaway CA bundle failed with HTTP 502 and `upstream SSL certificate verify error: (20:unable to get local issuer certificate)` in the nginx-proxy error log. Ad-hoc artifacts were removed afterwards; the scenario reconverges all-changed=0.
