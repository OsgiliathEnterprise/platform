# Tasks

## 1. Template, tests, and documentation

- [x] 1.1 Change the `templates/vhost_location.j2` streaming fallback from `false` to `true` and verify a vhost that omits `proxy_streaming` renders `Upgrade $http_upgrade`, `Connection $proxy_connection`, and both buffering-off directives, while `proxy_streaming: false` renders none of them.
- [x] 1.2 Update the Molecule fixtures and testinfra assertions to cover default-enabled, explicit-enabled, and explicit-disabled vhosts and verify all three rendered configurations.
- [x] 1.3 Update the upstream-TLS fixtures/assertions to verify that a vhost without upstream verification still receives no verification directives or CA staging while retaining the default streaming behavior; verify the relevant Molecule tests pass.
- [x] 1.4 Update `roles/tcharl.reverse_proxy/README.md` with the breaking default and explicit `false` override, and verify the documented example matches the rendered configuration.

## 2. Integration verification

- [x] 2.1 Run yamllint/ansible-lint and the full host-OS-matched Molecule cycle (`destroy` → `converge-monorepo` → `verify-monorepo` → `idempotence-monorepo` → `destroy` on `parallels`); verify all checks pass and the steady-state reconverge has zero drift.

## Workflow follow-up

- Archive the change after review and the Molecule verification cycle are green.
