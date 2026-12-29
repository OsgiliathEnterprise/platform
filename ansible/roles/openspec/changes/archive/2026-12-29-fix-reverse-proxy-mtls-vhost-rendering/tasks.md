# Tasks

## 1. Client CA and generated-configuration rendering

- [x] 1.1 Update `roles/tcharl.reverse_proxy/files/nginx.tmpl` so a role-staged `<vhost>-client-ca.crt` suppresses the upstream global `ca.crt` fallback for that vhost while preserving the fallback for other vhosts; verify a rendered opt-in vhost has exactly one `ssl_client_certificate` directive and retains `ssl_verify_client optional`.
- [x] 1.2 Add an always-managed `00-hash.conf` fragment to the proxy `conf.d` directory with `variables_hash_bucket_size 256`, remove the later hash directive from `nginx.tmpl`, and verify the complete multi-authentication-vhost configuration passes `nginx -t` without a restart loop.
- [x] 1.3 Add Molecule fixtures and testinfra assertions for a pre-existing global CA, long authentication variable names, multiple authentication-enabled vhosts, and coexistence with existing endpoints; verify singular CA rendering, unchanged non-mTLS fallback, successful `nginx -t`, and a running container after reload, then update the role README and pass role lint.

## 2. Role integration verification

- [x] 2.1 Align Parallels/default Molecule dependency settings with the existing KVM controls, then run the host-OS-matched cycle on `roles/tcharl.reverse_proxy` (`destroy -> converge-monorepo -> verify-monorepo` with `--scenario-name=parallels`) and verify all tests and endpoint checks pass.
- [x] 2.2 Run `idempotence-monorepo` with `--scenario-name=parallels`, verify a second converge reports no drift, and tear the scenario down with `destroy` after verification.

## Workflow follow-up

- Archive the change after the Molecule and lint checks are green.
- Resume the separate `expose-platform-apiserver-vhost` production rollout only after the role change is verified; do not remove legacy `:6443` forwarding before the public endpoint checks pass.
