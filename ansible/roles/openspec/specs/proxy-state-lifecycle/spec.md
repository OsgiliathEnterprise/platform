# proxy-state-lifecycle Specification

## Purpose

Guarantees churn-free idempotence, graceful configuration reloads, internal-only backend port exposure, and multi-play virtual-host state persistence for the containerized `nginx-proxy` stack.

## Requirements

### Requirement: Deterministic internal-only socat forwarder ports
For every non-container or group-redirect virtual host, the role SHALL assign a deterministic port derived from the virtual host identity, expose that port only on the internal Docker network (`exposed_ports`, with no host `0.0.0.0` `published_ports` binding), and report changes truthfully without `changed_when: false`.

#### Scenario: Re-converge does not recreate socat containers or bind host ports
- **WHEN** the role converges twice with an unchanged `virtual_hosts` list
- **THEN** each `socat` container keeps the same internal `VIRTUAL_PORT` and container ID across the second converge (`changed=0`)
- **THEN** `docker inspect` shows no host `PortBindings` on `0.0.0.0` for any `socat` container

### Requirement: Directory-mounted conf.d and graceful NGINX reload on drift
The role SHALL mount a host-managed `conf.d` directory at `/etc/nginx/conf.d` in `nginx-proxy` and SHALL validate (`nginx -t`) and reload (`nginx -s reload`) `nginx-proxy` via a handler whenever any managed `vhost.d/`, `conf.d/`, or staged certificate file changes.

#### Scenario: Updated vhost configuration reloads nginx-proxy without container restart
- **WHEN** a vhost's `additional_nginx_headers` or staged trust bundle changes on a re-converge
- **THEN** `nginx -t` succeeds and `nginx-proxy` reloads its configuration in-place while keeping the running container up

### Requirement: Authentication variable hash capacity
When multiple authentication-enabled virtual hosts generate long NGINX variable names, the rendered configuration SHALL provide sufficient `variables_hash_bucket_size` capacity and the complete multi-vhost configuration SHALL pass `nginx -t` before reload.

#### Scenario: Multiple authentication-enabled vhosts with long generated names
- **WHEN** several virtual hosts render authentication maps and long generated variable names alongside existing endpoints
- **THEN** the configuration has adequate hash-bucket capacity, `nginx -t` succeeds, and a valid reload does not leave `nginx-proxy` in a restart loop

### Requirement: On-disk multi-play virtual-host metadata persistence
The role SHALL persist each applied virtual host's container metadata (`name`, `volumes`, `gen_certs`, `default_host`) under `<nginx_proxy_path>/vhosts.meta.d/<name>.json`, derive `nginx-proxy`'s `volumes`, `DHPARAM_GENERATION`, and `DEFAULT_HOST` from the union of all persisted fragments with strict container comparisons, and remove a vhost's fragment, config files, and `socat` container when `state: absent` is specified.

#### Scenario: Sequential independent plays preserve earlier vhosts
- **WHEN** Play A configures `vhost-a` (with a custom volume mount) and Play B later runs `tcharl.reverse_proxy` passing only `vhost-b`
- **THEN** `nginx-proxy` retains `vhost-a`'s volume mount and serves both `vhost-a` and `vhost-b`

#### Scenario: Explicit vhost removal cleans persisted state and container mounts
- **WHEN** a vhost entry is converged with `state: absent`
- **THEN** its `vhosts.meta.d/<name>.json` fragment, `vhost.d/<name>*` files, and `socat` container are removed and `nginx-proxy` reconciles without its volume mount
