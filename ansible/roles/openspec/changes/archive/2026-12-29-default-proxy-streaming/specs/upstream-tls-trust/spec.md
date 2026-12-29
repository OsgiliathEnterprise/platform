# Spec Delta

## MODIFIED Requirements

### Requirement: Default behavior unchanged
Vhosts that do not enable upstream verification MUST NOT render upstream verification directives or trigger upstream CA staging. Their rendered location MAY include the default streaming headers and buffering behavior defined by `proxy-streaming`; upstream TLS verification and CA-staging behavior remain unchanged.

#### Scenario: Existing vhost without the new options
- **WHEN** a vhost declaration contains none of the new upstream verification options and omits `proxy_streaming`
- **THEN** no upstream verification directives or CA staging are rendered, and the location contains the default streaming behavior required by `proxy-streaming`
