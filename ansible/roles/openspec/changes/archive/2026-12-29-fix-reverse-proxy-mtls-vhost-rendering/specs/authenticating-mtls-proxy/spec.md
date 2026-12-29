# Spec Delta

## ADDED Requirements

### Requirement: Singular downstream client CA rendering
When a virtual host enables `verify_client_tls` while the proxy certificate mount also contains a global client CA, the rendered server configuration SHALL contain exactly one `ssl_client_certificate` directive for that vhost, referencing the vhost-scoped staged bundle. The authenticating-proxy vhost SHALL retain `ssl_verify_client optional`; the global fallback MUST NOT add a second directive or override the vhost's verification mode.

#### Scenario: Opt-in vhost with a pre-existing global client CA
- **WHEN** a vhost declares `verify_client_tls: true` and its staged client CA bundle exists while `/etc/nginx/certs/ca.crt` also exists
- **THEN** the vhost server configuration contains one `ssl_client_certificate` directive pointing to `<vhost>-client-ca.crt` and no duplicate client-CA directive

#### Scenario: Authentication-enabled vhost retains optional client verification
- **WHEN** the same vhost also enables `authenticating_proxy_headers: true`
- **THEN** its rendered configuration retains `ssl_verify_client optional` and the edge can return the specified `401`/`403` responses
