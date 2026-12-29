# upstream-tls-trust Specification

## Purpose

Defines how the reverse proxy verifies upstream (backend) TLS certificates per virtual host, so frontends can trust internal backends — such as a FreeIPA-issued Cockpit endpoint — instead of accepting whatever certificate the backend presents.

## Requirements

### Requirement: Opt-in upstream certificate verification
A virtual host MAY enable verification of its upstream's TLS certificate. When enabled on a vhost whose protocol is `https`, the proxy MUST validate the upstream certificate chain against the configured trusted CA bundle before accepting a proxied connection, and a request to a backend that fails validation MUST NOT be served (the client receives an upstream error, not the backend content).

#### Scenario: Backend presents a certificate signed by the trusted CA
- **WHEN** a vhost has upstream verification enabled and its backend presents a certificate chaining to the configured CA bundle
- **THEN** requests through the vhost are proxied successfully

#### Scenario: Backend presents an untrusted certificate
- **WHEN** a vhost has upstream verification enabled and its backend presents a certificate that does not chain to the configured CA bundle
- **THEN** requests through the vhost fail with an upstream error and no backend content is returned

### Requirement: Trusted CA distribution into the proxy
When a vhost enables upstream verification, the role MUST make the configured CA bundle — referenced by an absolute path on the proxy host — available to the proxy process at a stable path inside the nginx-proxy container, under the container's existing certificate mount. The copy MUST be refreshed when the source file content changes and reported unchanged when it already matches.

#### Scenario: First converge with verification enabled
- **WHEN** a vhost enables upstream verification and its CA bundle has not yet been staged
- **THEN** the bundle is copied into the proxy container's certificate mount and the rendered vhost configuration references it by its in-container path

#### Scenario: Re-converge with an unchanged CA bundle
- **WHEN** the source CA bundle content is unchanged since the previous converge
- **THEN** no change is reported for the staging step

### Requirement: Upstream identity naming
For a vhost whose upstream address is an IP (the group-machine redirect case), the role MUST present and verify the configured `upstream_hostname` as the TLS server name of the upstream connection. The IP address used for routing MUST NOT be used as the server name, since it cannot match a backend certificate subject alternative name.

#### Scenario: Redirect vhost with verification enabled
- **WHEN** a redirect vhost enables upstream verification and declares an `upstream_hostname`
- **THEN** the proxy connects to the backend IP while sending and verifying the declared hostname as the TLS server name

### Requirement: Verification contract validation
When a vhost enables upstream verification, the role MUST fail the converge with a message naming the missing element if any part of the verification contract is incomplete: the vhost protocol is not `https`, the configured CA bundle path does not exist on the proxy host, or — for a redirect vhost — no `upstream_hostname` is declared.

#### Scenario: Verification enabled without an upstream hostname
- **WHEN** a redirect vhost enables upstream verification but declares no `upstream_hostname`
- **THEN** the converge fails and names `upstream_hostname` as missing

#### Scenario: Verification enabled with a missing CA bundle
- **WHEN** a vhost enables upstream verification and its CA bundle path does not exist on the proxy host
- **THEN** the converge fails and names the missing CA bundle path

### Requirement: Default behavior unchanged
Vhosts that do not enable upstream verification MUST NOT render upstream verification directives or trigger upstream CA staging. Their rendered location MAY include the default streaming headers and buffering behavior defined by `proxy-streaming`; upstream TLS verification and CA-staging behavior remain unchanged.

#### Scenario: Existing vhost without the new options
- **WHEN** a vhost declaration contains none of the new upstream verification options and omits `proxy_streaming`
- **THEN** no upstream verification directives or CA staging are rendered, and the location contains the default streaming behavior required by `proxy-streaming`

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
