# Proposal

## Why

The Kubernetes API needs WebSocket/SPDY streaming through the reverse proxy, but streaming is currently opt-in per virtual host and the requested `$connection_upgrade` variable does not exist in this role. The role already provides the correct `$proxy_connection` map; making streaming the default gives every vhost consistent upgrade support while retaining an explicit opt-out.

## What Changes

- **BREAKING:** Change the location-template default for `virtual_host.proxy_streaming` from `false` to `true`. An explicit `proxy_streaming: false` on a vhost MUST disable streaming behavior.
- When streaming is enabled, render `Upgrade $http_upgrade`, `Connection $proxy_connection`, and disable proxy request/response buffering. Do not introduce or reference `$connection_upgrade`.
- Preserve upstream TLS verification behavior independently: vhosts without `verify_upstream_tls` still receive no upstream verification directives or CA staging.
- Update Molecule fixtures, tests, and role documentation to cover the new default and explicit override.

## Capabilities

### New Capabilities
- `proxy-streaming`: Default-enabled HTTP upgrade/streaming headers and buffering behavior, with per-vhost override.

### Modified Capabilities
- `upstream-tls-trust`: Revise the “Default behavior unchanged” requirement so the new streaming default does not alter upstream TLS verification or CA-staging behavior.

## Impact

- `roles/tcharl.reverse_proxy/templates/vhost_location.j2`
- Reverse-proxy Molecule scenarios and testinfra assertions
- `roles/tcharl.reverse_proxy/README.md`
- Existing vhosts that omit `proxy_streaming` will render streaming headers and disable buffering unless they explicitly set `proxy_streaming: false`.
