# Tasks

## 1. Role wiring and endpoint configuration

- [x] 1.1 Extend `defaults/main.yml` with the role's variables (public hostname, IdM group, enrolled hostname, CA name defaulting to the upper-cased realm, TLS material paths, keytab path, issuing CA certificate path, renewal threshold) and add `cockpit` + `python3-cryptography` to `role_prerequisite_packages`, and verify the defaults render on a host without any molecule-provided variables (lint + converge).
- [x] 1.2 Move the endpoint configuration from the molecule stand-in into the role: package install via prerequisites, `cockpit.socket` enable/start, WebSocket origins as `templates/cockpit.conf.j2` rendered by `template:` (byte-identical to the previous inline content), and a conditional `ansible.posix.firewalld` 9090/tcp task gated on firewalld being active — verify the socket is listening after converge and the firewall task reports ok (not skipped-by-failure) when firewalld runs.
- [x] 1.3 Wire `tasks/main.yml` (prerequisites → requirements → cockpit → idm-certificate → certificate-renewal → asserts), add the `Restart Cockpit socket` handler, extend `requirements-collections.yml` with `freeipa.ansible_freeipa` and `community.crypto`, and verify the lint gate is green.

## 2. Certificate enrollment

- [x] 2.1 Create both service principals (`HTTPS/<enrolled-hostname>` bound to the host; `HTTPS/<public-hostname>` with `skip_host_check`) delegated to the IdM server, and verify `ipa service-find` on the server lists both after converge and re-converge reports no change.
- [x] 2.2 Generate the private key and dual-SAN CSR on the Cockpit host (`community.crypto.openssl_privatekey` + `community.crypto.openssl_csr`, serverAuth EKU), request the leaf through `freeipa.ansible_freeipa.ipacert` (admin auth, configured CA, leaf-only output) gated by D4's issuer+validity check, and export the dedicated CA's certificate from IdM (`ipa ca-show --certificate-out`, persisted at `/etc/cockpit/ipa-ca.crt`) and assemble `/etc/cockpit/ws-certs.d/50-ansible-idm.cert` (leaf + issuing CA intermediate + key) via slurp+copy — verify the served certificate (`openssl s_client` on 9090) chains to the FreeIPA CA and carries both DNS SANs.
- [x] 2.3 Verify enrollment idempotence: a re-converge with a healthy certificate requests no new certificate (no `ipacert` change reported, serial number unchanged) and reports all-changed=0 for the role.

## 3. Unattended renewal

- [x] 3.1 Export the service keytab from the IPA master (KDB probe + `kadmin.local ktadd`, plain for first-time key generation / `-norandkey` for verbatim re-export, shell exception documented per D5), existence-gated on the installed keytab, shipped root-only 0600 — verify the keytab authenticates (`kinit -kt` succeeds) and re-converge performs no export.
- [x] 3.2 Provision the issuing CA and its ACL on idm (dedicated lightweight CA named after the realm, ACL with `--servicecat=all`, profile link, CA membership — all check-then-add via `caacl-show --all`, scratch admin ticket, D7) — verify each add runs once and is a no-op on re-converge.
- [x] 3.3 Install the renewal script + service/timer units (weekly, randomized delay, persistent; unit-scoped ccache; same key; restart `cockpit.socket` after a successful renewal) and start the timer — verify the timer is active, the script exits 0 with "nothing to do" when run manually against a healthy certificate, and its gate logic rejects a certificate inside the threshold (test with a short-lived throwaway certificate on a scratch path).

## 4. Scenario wiring and verification

- [x] 4.1 Update `molecule/parallels/converge.yml`: drop the stand-in tasks, pass the realm variables to the role, and add `verify_upstream_tls: true`, `proxy_ssl_trusted_certificate: /etc/ipa/ca.crt` (realm root PEM; the ca-trust anchor is PKCS#7, unloadable by nginx), and `upstream_hostname: cockpit.osgiliath.test` to the Cockpit vhost; extend `tests/test_default.py` with certificate-issuer/SAN, keytab, renewal-timer, and renewal-horizon checks — verify the extended suite passes.
- [x] 4.2 Run the lint gate (`tox -e lint`) in `tcharl.fedora_cockpit` and verify it is green.
- [x] 4.3 Run the full molecule cycle on `parallels`: `destroy` → `converge-monorepo` → `verify-monorepo`, then a reconverge for idempotence — verify tests are green and the re-converge reports all-changed=0.
- [x] 4.4 Confirm the `reverse-proxy-upstream-tls-trust` end-to-end outcomes on this scenario: the verifying vhost serves Cockpit (200 through nginx's upstream verification), and an ad-hoc vhost pointed at the same backend with an untrusted CA bundle fails with an upstream error — record both as evidence for archiving that change.

## Workflow follow-up

- The renewal script's live issuance path (an actually-expiring certificate) is exercised by the gate-rejection test in 3.3 plus the initial `ipacert` issuance; a full expiry-driven renewal cycle remains an operator runbook item, not a scenario assertion.
