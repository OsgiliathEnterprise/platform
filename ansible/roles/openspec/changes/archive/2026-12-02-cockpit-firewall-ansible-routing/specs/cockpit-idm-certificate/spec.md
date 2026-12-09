# Spec Delta

## MODIFIED Requirements

### Requirement: Cockpit endpoint configuration
The role MUST install the Cockpit package, enable and start `cockpit.socket`, configure the WebSocket origins for the public endpoint hostname (so browsers behind the reverse proxy are accepted), and ensure that firewalld is installed and active on the host with the Cockpit TCP port enabled in the configured firewalld zone (default: `public`).

#### Scenario: Socket listening after converge
- **WHEN** the role has converged a Cockpit host
- **THEN** `cockpit.socket` is enabled, started, and the Cockpit TCP port accepts connections locally

#### Scenario: Firewall state after converge
- **WHEN** the role has converged a Cockpit host, including one on which firewalld was not previously installed or active
- **THEN** firewalld is installed, enabled, and active on the host, and the Cockpit TCP port is enabled in the configured zone
