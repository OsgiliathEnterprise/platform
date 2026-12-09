# cockpit-idm-certificate Specification

## Purpose

Defines how `tcharl.fedora_cockpit` obtains, installs, and renews Cockpit's TLS certificate from FreeIPA so the endpoint is verifiable by clients and by the reverse proxy, instead of serving a self-signed certificate.

## Requirements

### Requirement: IdM-issued Cockpit certificate
The role MUST replace Cockpit's self-signed TLS certificate with one issued by the configured FreeIPA CA. The issued certificate MUST carry DNS subject alternative names for both the enrolled machine hostname and the public endpoint hostname, and MUST be installed as a single PEM file under `/etc/cockpit/ws-certs.d/` named so that it sorts after any pre-existing `.cert` files (server certificate first, then the issuing CA chain, then the private key). The TLS private key MUST be generated on the Cockpit host and MUST NOT leave it.

#### Scenario: First converge issues and installs the certificate
- **WHEN** the role converges a Cockpit host that has no IdM-issued certificate installed
- **THEN** a certificate is requested from the FreeIPA CA for both DNS names and assembled into `/etc/cockpit/ws-certs.d/` such that cockpit-ws serves it

#### Scenario: Certificate presents both endpoint names
- **WHEN** a client inspects the served certificate
- **THEN** its subject alternative names include both the enrolled machine hostname and the public endpoint hostname, and its issuer is the configured FreeIPA CA

#### Scenario: Re-converge does not re-issue a healthy certificate
- **WHEN** the installed certificate chains to the expected CA and remains valid past the renewal threshold
- **THEN** a re-converge requests no new certificate and reports no change for the enrollment tasks

### Requirement: Unattended certificate renewal
The role MUST provision an unattended renewal mechanism that runs periodically on the Cockpit host, checks whether the installed certificate will expire within a configurable threshold, and — only when it will — requests a replacement from the FreeIPA CA reusing the existing private key, rebuilds the installed certificate file, and restarts the Cockpit socket. The mechanism MUST authenticate to FreeIPA with the service principal's machine credential and MUST NOT require an administrator password at runtime.

#### Scenario: Certificate within the renewal threshold
- **WHEN** the periodic check runs and the installed certificate has less validity remaining than the configured threshold
- **THEN** a replacement certificate is requested with the same key and both DNS names, the installed file is rebuilt, and the Cockpit socket is restarted

#### Scenario: Certificate healthy at check time
- **WHEN** the periodic check runs and the installed certificate remains valid past the renewal threshold
- **THEN** no certificate request is made and no service is restarted

### Requirement: Service keytab for renewal
The role MUST install a keytab for the Cockpit service principal on the Cockpit host so the renewal mechanism can authenticate. The keytab MUST be exported from the IPA master without rotating the stored key, MUST be owned by root with mode 0600, and re-exporting it while the KDB entry is unchanged MUST NOT invalidate the installed copy.

#### Scenario: Keytab installed on first converge
- **WHEN** the role converges a Cockpit host that has no service keytab installed
- **THEN** the keytab for the enrolled hostname's HTTPS service principal exists on the host, owned by root with mode 0600

#### Scenario: Re-converge does not re-export an existing keytab
- **WHEN** the service keytab already exists on the host
- **THEN** no export from the IPA master occurs and no change is reported

### Requirement: CA ACL membership for renewal
The role MUST ensure the Cockpit service principal is granted certificate-request access on the issuing CA's ACL, so that the unattended renewal (which authenticates as the service, not as an administrator) is accepted by the CA. Membership MUST be checked before adding, and the add MUST be a no-op when the grant already exists.

#### Scenario: Grant missing
- **WHEN** the service principal is not yet a member of the issuing CA's ACL
- **THEN** it is added and a change is reported

#### Scenario: Grant present
- **WHEN** the service principal is already a member of the issuing CA's ACL
- **THEN** no add command runs and no change is reported

### Requirement: Cockpit endpoint configuration
The role MUST install the Cockpit package, enable and start `cockpit.socket`, configure the WebSocket origins for the public endpoint hostname (so browsers behind the reverse proxy are accepted), and ensure that firewalld is installed and active on the host with the Cockpit TCP port enabled in the configured firewalld zone (default: `public`).

#### Scenario: Socket listening after converge
- **WHEN** the role has converged a Cockpit host
- **THEN** `cockpit.socket` is enabled, started, and the Cockpit TCP port accepts connections locally

#### Scenario: Firewall state after converge
- **WHEN** the role has converged a Cockpit host, including one on which firewalld was not previously installed or active
- **THEN** firewalld is installed, enabled, and active on the host, and the Cockpit TCP port is enabled in the configured zone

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
