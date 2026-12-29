# Cockpit Endpoint Specification

## Purpose

Exposes Cockpit to clients through the platform reverse proxy: the role provisions the cockpit host (IdM-issued served certificate, unattended renewal) and contributes its public vhost to the proxy's nginx-proxy instance, coexisting with all other endpoints that proxy serves.

## Requirements

### Requirement: Proxy-side cockpit vhost is additive
When the role configures its cockpit endpoint on the reverse-proxy host, it SHALL contribute its vhost entries to the caller-provided (inventory) `virtual_hosts` set rather than replacing it, so the effective set passed to `tcharl.reverse_proxy` is the union of both. The nginx-proxy container configuration derived from that set — per-vhost volume mounts and environment (`DEFAULT_HOST`, `DHPARAM_GENERATION`) — MUST therefore keep covering every caller-provided vhost after the role's converge.

#### Scenario: Foreign vhost survives the cockpit converge
- **WHEN** the role converges on the proxy host and the inventory also declares a foreign vhost declaring a custom volume mount and `default_host: true`
- **THEN** the nginx-proxy container is running with the foreign vhost's volume mount still attached
- **AND** the nginx-proxy `DEFAULT_HOST` environment value still matches the foreign vhost
- **AND** the cockpit vhost files (`<name>` and `<name>_location`) are rendered alongside the foreign vhost's

#### Scenario: Cockpit endpoint still works next to other vhosts
- **WHEN** the role converges with both a foreign vhost and the cockpit vhost configured
- **THEN** requests to the cockpit public hostname reach the cockpit upstream over the verified TLS contract (upstream trust bundle staged, SNI set to the public hostname)

### Requirement: Role-owned vhost wins on name collision
When the caller-provided `virtual_hosts` contains an entry whose `name` matches a role-managed cockpit vhost, the effective set SHALL contain exactly one entry for that name and it SHALL be the role's entry, so the cockpit endpoint definition cannot be shadowed by a stale manual entry.

#### Scenario: Stale manual entry is superseded
- **WHEN** the inventory declares a vhost named like `cockpit_public_hostname` with an outdated upstream definition and the role contributes its own entry for the same name
- **THEN** only the role's entry is passed downstream (the rendered vhost location reflects the role's upstream contract, not the manual definition)

### Requirement: Cockpit vhost can opt into being the proxy default host
The role SHALL expose `cockpit_proxy_vhost_default_host` (default `false`). When true, the role's contract entry SHALL carry `default_host: true` so the nginx-proxy container keeps `DEFAULT_HOST=<cockpit_public_hostname>` across recreations. Caller entries merge before role entries, so a caller-declared default host takes precedence regardless of this flag.

#### Scenario: Default-host opt-in preserved across container recreation
- **WHEN** the proxy deployment sets `cockpit_proxy_vhost_default_host: true`, no caller entry declares `default_host`, and the nginx-proxy container is created
- **THEN** the container environment carries `DEFAULT_HOST` equal to `cockpit_public_hostname`

#### Scenario: Flag unset leaves the entry without a default host
- **WHEN** `cockpit_proxy_vhost_default_host` is false or undefined, no caller entry declares `default_host`, and the nginx-proxy container is created
- **THEN** the container environment carries no `DEFAULT_HOST` derived from the cockpit entry

### Requirement: Cockpit vhost carries websocket-capable proxy settings
The role's contract entry SHALL declare `additional_nginx_headers` with the websocket upgrade pair (`proxy_http_version 1.1`, `Upgrade`/`Connection`), `proxy_buffering off`, and `gzip off`, so the Cockpit web console works end to end through the proxy. They live on the contract entry because the location template injects headers only from that key.

#### Scenario: Rendered location supports websockets
- **WHEN** the role renders the cockpit vhost location on the proxy host
- **THEN** the file contains `proxy_set_header Upgrade $http_upgrade`, `proxy_set_header Connection "upgrade"`, `proxy_http_version 1.1`, and `proxy_buffering off`

### Requirement: Cockpit vhost can opt into acme-managed browser certificate
The role SHALL expose `cockpit_proxy_vhost_gen_certs` (default `false`). When true, the contract entry's `gen_certs` SHALL be overridden to `true`, so the deployment's acme companion keeps managing the cockpit vhost's browser-facing certificate (`LETSENCRYPT_HOST` on its socat container). When false, the entry keeps `gen_certs: false` unchanged (standalone parity).

#### Scenario: Opt-in restores acme management
- **WHEN** a deployment sets `cockpit_proxy_vhost_gen_certs: true` and the role converges on the proxy host
- **THEN** the effective entry carries `gen_certs: true` and the vhost's socat container environment carries `LETSENCRYPT_HOST` equal to `cockpit_public_hostname`

#### Scenario: Default keeps the entry at gen_certs false
- **WHEN** `cockpit_proxy_vhost_gen_certs` is false or undefined
- **THEN** the effective entry is byte-identical to the contract defaults, `gen_certs` included

#### Scenario: Caller default host outranks the opt-in
- **WHEN** `cockpit_proxy_vhost_default_host: true` and a caller-provided entry also declares `default_host: true`
- **THEN** the container's `DEFAULT_HOST` matches the caller entry's name

### Requirement: Proxy face runs only on the proxy host and never alone strips state
The role's proxy face SHALL be a no-op on hosts that are not members of the reverse-proxy group, and SHALL not alter proxy state when it no-ops. When the caller provides no `virtual_hosts` at all, the effective set SHALL be exactly the role's `cockpit_proxy_virtual_hosts` entries (existing standalone behavior preserved).

#### Scenario: Cockpit host converges without touching proxy state
- **WHEN** the role converges on a cockpit host that is not a member of the reverse-proxy group
- **THEN** no vhost files are written and no nginx-proxy container task executes on that host

#### Scenario: Standalone use is unchanged
- **WHEN** the role converges on the proxy host with no caller-provided `virtual_hosts`
- **THEN** the effective vhost set equals `cockpit_proxy_virtual_hosts` and the endpoint behaves as before this change
