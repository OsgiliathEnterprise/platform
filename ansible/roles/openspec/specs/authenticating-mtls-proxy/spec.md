# authenticating-mtls-proxy Specification

## Purpose

Enables per-vhost mutual TLS client authentication, immediate-issuer CN pinning, RFC 2253 subject identity translation to `X-Remote-User`/`X-Remote-Group` Authenticating-Proxy headers with Bearer-token fallback, and upstream mTLS client certificate management (static or FreeIPA service-keytab enrolled with unattended renewal).

## Requirements

### Requirement: Opt-in downstream client certificate verification
A virtual host MAY enable `verify_client_tls: true` by declaring `ssl_client_certificate` (absolute path of a trusted CA bundle on the proxy host). The role MUST fail-closed before writing configuration if the file is missing, stage it into the proxy certificate directory under a vhost-scoped filename, and render `ssl_client_certificate`, `ssl_verify_client` (default `optional`), and `ssl_verify_depth` (default `2`) for that vhost only.

#### Scenario: Client CA bundle is staged and rendered for an opting-in vhost
- **WHEN** a vhost declares `verify_client_tls: true` and a valid `ssl_client_certificate` path
- **THEN** the CA bundle is staged into `/etc/nginx/certs/<vhost>-client-ca.crt` and the vhost server config carries `ssl_client_certificate`, `ssl_verify_client optional`, and `ssl_verify_depth 2`

#### Scenario: Missing client CA bundle fails converge early
- **WHEN** a vhost declares `verify_client_tls: true` and `ssl_client_certificate` does not exist on the proxy host
- **THEN** the converge fails before modifying NGINX configuration and names the missing path

### Requirement: Singular downstream client CA rendering
When a virtual host enables `verify_client_tls` while the proxy certificate mount also contains a global client CA, the rendered server configuration SHALL contain exactly one `ssl_client_certificate` directive for that vhost, referencing the vhost-scoped staged bundle. The authenticating-proxy vhost SHALL retain `ssl_verify_client optional`; the global fallback MUST NOT add a second directive or override the vhost's verification mode.

#### Scenario: Opt-in vhost with a pre-existing global client CA
- **WHEN** a vhost declares `verify_client_tls: true` and its staged client CA bundle exists while `/etc/nginx/certs/ca.crt` also exists
- **THEN** the vhost server configuration contains one `ssl_client_certificate` directive pointing to `<vhost>-client-ca.crt` and no duplicate client-CA directive

#### Scenario: Authentication-enabled vhost retains optional client verification
- **WHEN** the same vhost also enables `authenticating_proxy_headers: true`
- **THEN** its rendered configuration retains `ssl_verify_client optional` and the edge can return the specified `401`/`403` responses

### Requirement: Immediate-issuer CN pinning and Authenticating-Proxy header translation
When `authenticating_proxy_headers: true` is enabled on a vhost, the proxy MUST verify that `$ssl_client_verify` equals `SUCCESS` and (when `expected_client_issuer_cn` is set) that the client certificate's immediate issuer DN (`$ssl_client_i_dn`) carries `CN=<expected_client_issuer_cn>`. Only then SHALL the proxy extract RFC 2253 Subject `CN` into `X-Remote-User` and `O` into `X-Remote-Group` and clear any client-sent `Authorization` header.

#### Scenario: Client cert from expected FreeIPA sub-CA translates to X-Remote headers
- **WHEN** a client presents a valid fullchain certificate issued by `CN=kubeclusteradm` with Subject `CN=kubeclusteradm,O=system:masters`
- **THEN** the proxied upstream request carries `X-Remote-User: kubeclusteradm` and `X-Remote-Group: system:masters` regardless of RDN order

#### Scenario: Client cert issued by sibling or root CA is rejected
- **WHEN** a client presents a certificate that chains to `/etc/ipa/ca.crt` but whose immediate issuer CN is not `expected_client_issuer_cn`
- **THEN** the proxy rejects the request with HTTP `403` and forwards nothing upstream

### Requirement: Bearer-token passthrough and anti-spoofing edge gate
On a vhost with `authenticating_proxy_headers: true`, when no client certificate is presented (`$ssl_client_verify` equals `NONE`) and an `Authorization: Bearer <token>` header is present, the proxy SHALL strip `X-Remote-User`, `X-Remote-Group`, and `X-Remote-Extra-*` headers and forward `Authorization` upstream. Requests carrying neither a valid client certificate nor a Bearer token MUST be rejected at NGINX with HTTP `401`, and failed TLS client certs MUST return HTTP `403`.

#### Scenario: ServiceAccount Bearer token passes through with spoofed X-Remote stripped
- **WHEN** a client sends no client certificate, `Authorization: Bearer <jwt>`, and a spoofed `X-Remote-User: admin` header
- **THEN** the proxy strips `X-Remote-User` and `X-Remote-Group` and forwards `Authorization: Bearer <jwt>` to the upstream

#### Scenario: Unauthenticated request is blocked at the proxy edge
- **WHEN** a client sends neither a client certificate nor an `Authorization: Bearer` header
- **THEN** NGINX responds with HTTP `401` without forwarding the request upstream

### Requirement: Upstream mTLS client certificate and FreeIPA service-keytab lifecycle
A virtual host MAY authenticate upstream with a client certificate either from static host paths (`proxy_ssl_certificate` and `proxy_ssl_certificate_key`) or via `ipa_upstream_client_cert` (`ca`, `principal`, `profile_id`). With `ipa_upstream_client_cert`, the role SHALL export a non-rotating service keytab (`0600`) from FreeIPA, enroll a local keypair and certificate, stage them into the proxy certificate directory, and maintain a systemd renewal timer that reloads `nginx-proxy` upon renewal.

#### Scenario: Automated FreeIPA service-keytab enrollment and unattended renewal setup
- **WHEN** a vhost declares `ipa_upstream_client_cert` with `ca: kubernetes-front-proxy-ca`, `principal: HTTPS/platform.osgiliath.net`, and `profile_id: caIPAserviceCert`
- **THEN** the service keytab is installed `0600` on the proxy host, the certificate (`CN=platform.osgiliath.net`) is enrolled and staged for `proxy_ssl_certificate`, and `reverse-proxy-cert-renew.timer` is enabled and active

### Requirement: Optional FreeIPA frontend certificate for non-ACME deployments
When `gen_certs` is `false` and `ipa_frontend_cert: true` is declared on a vhost, the role SHALL enroll and install a FreeIPA-issued fullchain TLS serving certificate and key at `<certs_path>/<vhost>.{crt,key}` so `nginx-proxy` activates HTTPS `:443` without ACME calls.

#### Scenario: Non-ACME vhost serves HTTPS on port 443 with FreeIPA frontend cert
- **WHEN** a vhost sets `gen_certs: false` and `ipa_frontend_cert: true` in a Molecule or private-network environment
- **THEN** `<certs_path>/<vhost>.crt` and `<certs_path>/<vhost>.key` are installed and `nginx-proxy` serves TLS on `:443` for that vhost
