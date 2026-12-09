# Spec Delta

## ADDED Requirements

### Requirement: Public endpoint exposure via reverse proxy
The role MUST configure the reverse-proxy virtual host that exposes the public endpoint hostname. The vhost MUST forward HTTPS traffic to the Cockpit TCP port of the first machine in the configured upstream group (default `cockpit`), MUST verify the upstream TLS certificate against the realm root CA installed at IdM enrollment, and MUST present the public hostname as the SNI/verification name. The role MUST NOT generate a proxy-side certificate for this endpoint.

#### Scenario: Proxy serves the public hostname
- **WHEN** the role has converged both the Cockpit host and the reverse-proxy host
- **THEN** an HTTPS request to the public hostname through the proxy returns the Cockpit endpoint with status 200, and the upstream connection is TLS-verified against the realm root

#### Scenario: Upstream verification matches the issued certificate
- **WHEN** the proxy establishes the upstream TLS connection for the public hostname
- **THEN** it presents the public hostname as the SNI/verification name, matching the IdM-issued certificate's subject alternative names rather than the transparent forwarder's container IP

#### Scenario: Broken upstream trust fails closed
- **WHEN** the vhost's upstream-TLS contract cannot be satisfied (for example the realm root bundle is missing on the proxy host)
- **THEN** converge fails during validation, before any virtual-host file is written

#### Scenario: Re-converge is idempotent
- **WHEN** the proxy endpoint has already converged and nothing changed
- **THEN** a re-converge of the reverse-proxy tasks reports no change
