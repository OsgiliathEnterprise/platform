# Spec Delta

## ADDED Requirements

### Requirement: Two-tier upstream chain verification depth
When a virtual host enables `verify_upstream_tls`, the rendered location configuration SHALL set `proxy_ssl_verify_depth` to `virtual_host.proxy_ssl_verify_depth` (default `2`), so backend leaf certificates signed by a FreeIPA lightweight sub-CA validate against the realm root CA bundle (`/etc/ipa/ca.crt`).

#### Scenario: Backend leaf + intermediate sub-CA validates against realm root
- **WHEN** `verify_upstream_tls` is enabled with `proxy_ssl_trusted_certificate: /etc/ipa/ca.crt` and the backend presents a leaf certificate plus its FreeIPA sub-CA intermediate
- **THEN** the rendered location carries `proxy_ssl_verify_depth 2;` and NGINX accepts the two-tier chain

### Requirement: Per-vhost streaming limits and safe referer rendering
The location template SHALL render an empty suffix (never an Ansible omit placeholder) when `referer_suffix` is omitted on a hostname upstream, and SHALL allow each virtual host to override `client_max_body_size` (default `200M`), `proxy_read_timeout` (default `900`), and `proxy_send_timeout` (default `100`).

#### Scenario: Hostname upstream without referer_suffix renders cleanly
- **WHEN** a virtual host declares a hostname `upstream` and omits `referer_suffix`
- **THEN** the rendered `Referer` header contains no `__omit_place_holder__` text

#### Scenario: Streaming virtual host overrides body size and timeouts
- **WHEN** a virtual host sets `client_max_body_size: 0`, `proxy_read_timeout: 3600`, and `proxy_send_timeout: 3600`
- **THEN** the rendered location carries `client_max_body_size 0;`, `proxy_read_timeout 3600;`, and `proxy_send_timeout 3600;`
