# Proposal

## Why

Cockpit on `fedora-cockpit.osgiliath.test` serves a self-signed TLS certificate that nothing in the platform verifies: the reverse proxy forwards to it over transparent TCP (socat), and every client accepts an unverifiable endpoint. The platform already runs a FreeIPA CA, so Cockpit's certificate should be issued by it — replacing the self-signed cert, giving `tcharl.reverse_proxy` a verifiable upstream (via its new per-vhost upstream TLS trust options), and providing unattended renewal so the endpoint keeps working past expiry without an operator.

## What Changes

- The role takes ownership of the Cockpit endpoint: installs the package, enables `cockpit.socket`, configures reverse-proxy-aware WebSocket origins (moved from molecule stand-in tasks into a template), and opens 9090/tcp in firewalld when firewalld is active.
- Enrolls a TLS certificate with FreeIPA: two service principals (`HTTPS/<enrolled-hostname>` and `HTTPS/<public-hostname>`), a CSR carrying both DNS SANs, issued by a dedicated lightweight FreeIPA CA named after the realm (created by this role); assembles `/etc/cockpit/ws-certs.d/50-ansible-idm.cert` (leaf + IPA CA chain + key) which shadows the self-signed cert for cockpit-ws.
- Provisions unattended renewal: exports the service principal's keytab from the IPA master with a non-rotating export, grants the service on the CA ACL, and installs a weekly systemd timer that renews when less than 14 days of validity remain — reusing the existing private key and authenticating with the machine credential only (no admin password at runtime).
- Enrollment is idempotent: while the issued certificate chains to the expected CA and stays valid past the renewal threshold, no new certificate is requested on re-converge.
- The molecule scenario wires the reverse proxy's Cockpit vhost to verify upstream TLS against the IPA CA anchor, exercising the `reverse-proxy-upstream-tls-trust` capability end-to-end (including its untrusted-certificate negative case).

## Impact

- Affected specs: `cockpit-idm-certificate` (new capability of `tcharl.fedora_cockpit`).
- Affected code: `tcharl.fedora_cockpit` — defaults, tasks (`main.yml`, `cockpit.yml`, `idm-certificate.yml`, new `certificate-renewal.yml`, `asserts.yml`, `requirements.yml`), templates, handlers, requirements files, molecule scenario (stand-in tasks removed, vhost verification enabled, tests extended).
- Depends on: the `reverse-proxy-upstream-tls-trust` change in `tcharl.reverse_proxy` (per-vhost `verify_upstream_tls`, `proxy_ssl_trusted_certificate`, `upstream_hostname`).
