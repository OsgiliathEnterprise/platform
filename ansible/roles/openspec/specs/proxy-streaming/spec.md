# proxy-streaming Specification

## Purpose

Defines default HTTP upgrade and streaming behavior for reverse-proxy virtual hosts, including buffering behavior and an explicit per-vhost opt-out.

## Requirements

### Requirement: Default streaming upgrade headers
When `virtual_host.proxy_streaming` is omitted, the rendered location SHALL include `Upgrade $http_upgrade` and `Connection $proxy_connection` headers.

#### Scenario: Vhost omits the streaming option
- **WHEN** a vhost declaration omits `proxy_streaming`
- **THEN** its rendered location contains both upgrade headers and does not reference `$connection_upgrade`

### Requirement: Default streaming buffering behavior
When streaming is enabled by default or explicitly, the rendered location SHALL disable proxy request and response buffering.

#### Scenario: Vhost uses the default streaming behavior
- **WHEN** a vhost declaration omits `proxy_streaming`
- **THEN** its rendered location contains `proxy_buffering off;` and `proxy_request_buffering off;`

### Requirement: Explicit streaming opt-out
An explicit `proxy_streaming: false` SHALL disable the upgrade headers and buffering directives for that vhost.

#### Scenario: Vhost explicitly disables streaming
- **WHEN** a vhost declares `proxy_streaming: false`
- **THEN** its rendered location contains neither the upgrade headers nor the buffering directives
