# Design

## Context

See proposal.md for motivation. Mechanics that shape the approach:

- **Cockpit certificate loading is file-based.** cockpit-ws reads every `/etc/cockpit/ws-certs.d/*.cert` and serves the alphabetically-last one; each `.cert` is a single PEM holding the server certificate (optionally followed by the CA chain) and, last, the private key. The package ships `0-self-signed.cert`; writing `50-ansible-idm.cert` shadows it without touching package files.
- **The proxy performs the upstream handshake.** For the group-machine redirect vhost the nginx upstream is a socat container IP; socat forwards bytes transparently, so nginx's TLS peer is the Cockpit host. Change A (`reverse-proxy-upstream-tls-trust`) lets this vhost verify that handshake against a local CA bundle and present an explicit `proxy_ssl_name` — so the served certificate must carry the public hostname as a DNS SAN.
- **The proxy host is itself a FreeIPA client** (prepare enrolls it via `tcharl.ansible_securehost`), so the realm root PEM already exists locally at `/etc/ipa/ca.crt` (installed by ipa-client). The anchor `tcharl.ansible_securehost` drops into ca-trust (`/etc/pki/ca-trust/source/anchors/ipa-ca.pem`) is PKCS#7, which nginx's OpenSSL cannot load (`nginx -t` emerg), so the vhost references `/etc/ipa/ca.crt` instead. No cross-host CA distribution is needed.
- **The role's molecule scenario has never converged** (no prior molecule cache): prepare enrolls both client VMs, and `tcharl.ansible_securehost` starts firewalld on them through `tcharl.ansible_routing`. The bento/fedora-43 box ships with firewalld active and SSH allowed (established by the green history of scenarios that run the same prepare path), so opening ports after the fact is safe.

## Goals / Non-Goals

**Goals:**
- Replace the self-signed Cockpit certificate with a FreeIPA-issued one covering both endpoint names, verifiable by the proxy and by direct clients.
- Unattended renewal: a weekly timer renews inside a configurable expiry threshold using only the machine credential.
- Idempotent enrollment: healthy certificates are never re-requested on re-converge.

**Non-Goals:**
- The frontend nginx certificate (443) for `cockpit.osgiliath.test` and any public DNS A record — out of scope; the scenario exercises the proxy over loopback HTTP.
- Managing firewalld when it is not active (no install/start of firewalld by this role).
- Certificate revocation handling and CA-side policy changes beyond the single ACL grant.

## Decisions

**D1 — Shadow, don't replace.** Install `50-ansible-idm.cert` (leaf + issuing CA intermediate + key) into `/etc/cockpit/ws-certs.d/`. Alphabetical precedence over `0-self-signed.cert` makes it active; removing the file restores the self-signed fallback. The private key is generated on the Cockpit host (`community.crypto.openssl_privatekey`) and never leaves it; only the CSR goes to the CA.

**D2 — Two service principals, dual SANs.** FreeIPA validates a certificate request's DNS SANs against directory entries, so both `HTTPS/<enrolled-hostname>` (the enrolled machine) and `HTTPS/<public-hostname>` (`skip_host_check: true` — not a machine in the realm) are created before the request. The CSR carries `CN=<enrolled-hostname>` plus both DNS SANs and the serverAuth EKU, built with `community.crypto.openssl_csr` (idempotent by construction; no shell needed).

**D3 — Request from the Cockpit host as admin.** `freeipa.ansible_freeipa.ipacert` runs on the Cockpit host with `ipaadmin_password`, `csr_file`, `ca: <realm CA>`, leaf-only output (`chain: false`). The leaf is issued by the dedicated CA, so the combined file must carry that CA's certificate as the intermediate (the realm root alone would not chain): it is exported from IdM with the provisioning admin ticket via `ipa ca-show --certificate-out` (PEM; shell exception — no module exports a CA's own certificate), shuttled with slurp + `copy: content:` and persisted at `/etc/cockpit/ipa-ca.crt`. The combined file is assembled locally from leaf + intermediate + key, so it never depends on parsing issuance output. Assembly runs on every converge (self-healing; the copy is idempotent).

**D4 — Enrollment gate = issuer + remaining validity.** Before requesting, the role inspects the existing leaf with `community.crypto.x509_certificate_info` (`valid_at` at the renewal threshold). A request happens only when no leaf exists, or its issuer CN is not the configured CA, or it expires within the threshold. Steady-state re-converge therefore requests nothing and reports no change.

**D5 — Non-rotating keytab export from the IPA master, generate-once.** A principal created by `ipaservice` carries no KDB key, and `ktadd -norandkey` on a keyless principal is a silent no-op (rc=0, nothing written) while plain `ktadd` generates a NEW key on every run (kvno increments — both VM-verified). The role therefore probes the KDB (`kadmin.local getprinc` prints a `Key: vno N` line per stored key; keyless principals show only the policy `MKey:` line) and branches: first export = plain `ktadd` (generates kvno 1), recovery re-export = `ktadd -norandkey` (retrieves the stored key verbatim, kvno unchanged). Shell exception for both: `community.general.ipa_getkeytab` cannot do a non-rotating export — its only non-rotating mode, `retrieve_mode`, is rejected by FreeIPA's search-only ACI on `krbPrincipalKey`, VM-verified in `tcharl.ansible_orchestration`; its default mode rotates the key. The chain is existence-gated on the installed keytab and staged under `/tmp` on idm, shipped with `slurp` + `copy: content:` (shuttled bytes), locked 0600 root. Re-exporting after a loss writes the same stored key — self-healing without invalidation.

**D6 — Renewal = gate + weekly timer.** A templated script (`cockpit-cert-renew.sh`) extracts the first certificate block of the installed file, checks it with `openssl x509 -checkend <threshold>`, and exits 0 when healthy. Otherwise it mints a ticket from the service keytab into a unit-scoped ccache (`kinit -kt` — shell exception: ticket acquisition has no native equivalent here, matching the monorepo convention), rebuilds the CSR from the same key with the same SANs/EKU, requests a new leaf via `ipa cert-request`, rebuilds the combined file (new leaf + the locally persisted issuing CA certificate + same key) and restarts `cockpit.socket`. A weekly systemd timer (`RandomizedDelaySec`, `Persistent`) runs it; no admin password is stored or used at runtime.

**D7 — Dedicated issuing CA + ACL, check-then-add.** The realm's default CA is named `ipa` (subject `CN=Certificate Authority,O=<REALM>`), so its name appears in no issued leaf's issuer DN; the role therefore creates a dedicated lightweight CA named after the realm (`ipa ca-add <name> --subject "CN=<name>,O=<REALM>"` — the subject CN lands in every leaf's issuer, which D4's gate and the asserts match), a CA ACL for it (`caacl-add <name>-acl --servicecat=all` — authorizes the HTTPS service principal's unattended renewal; no user access is granted), links the `caIPAserviceCert` profile to it, and adds the CA as an ACL member. Every add is check-then-add against `caacl-show --all` (the adds are not idempotent, rc=1 "already a member"). The delegated idm session consumes a scratch admin ticket via `KRB5CCNAME`, mirroring `tcharl.ansible_orchestration`'s CA-provisioning pattern.

**D8 — Endpoint configuration in the role.** The molecule stand-in tasks move into the role: package install (via `role_prerequisite_packages`), `cockpit.socket` enable/start, WebSocket origins rendered from a template (`[WebService] Origins = https://<public> wss://<public>` + `ProtocolHeader`), and — when firewalld is active — 9090/tcp opened in the default zone with `ansible.posix.firewalld`. The full `tcharl.ansible_routing` role is deliberately not imported: its prerequisites (IP forwarding, conntrack tuning) target forwarding hosts, not a plain service endpoint.

## Open questions (verified at converge)

- **Resolved (VM):** the realm's default CA is named `ipa` with subject `CN=Certificate Authority,O=<REALM>` — hence D7's dedicated CA; the gate matches the CA name as a substring of the issuer DN.
- Issued validity of a service certificate request (the gate threshold is 14 days; any validity above that passes — short validity only matters if below threshold).
- **Resolved (VM):** the server's built-in ACL (`hosts_services_caIPAserviceCert`, service category all) covers only the default CA flow; for the dedicated CA the role provisions its own ACL with `--servicecat=all` and links the profile, so no per-service grant is needed.
- `ipa cert-request` output shape in the renewal script (JSON vs PEM stdout) — pinned against the installed FreeIPA CLI at first run.
