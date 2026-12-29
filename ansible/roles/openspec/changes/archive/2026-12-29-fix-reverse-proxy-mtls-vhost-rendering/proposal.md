# Proposal

## Why

A production mutual-TLS Kubernetes vhost exposed a role/template interaction: the role's vhost fragment and the upstream NGINX template can both emit `ssl_client_certificate`, causing a duplicate-directive restart loop. The generated authentication variables also exceed the current hash-bucket capacity. The existing contract requires per-vhost client mTLS but does not define coexistence with the image's global client-CA fallback or validate the combined multi-vhost configuration.

## What Changes

- Render exactly one downstream client-CA directive for each vhost opting into `verify_client_tls`, using its staged vhost-scoped CA bundle; preserve the authenticating-proxy `ssl_verify_client optional` behavior and do not add a conflicting global fallback for that vhost.
- Keep vhosts that do not opt into client mTLS unchanged, while ensuring the combined configuration with multiple virtual hosts and authentication maps has sufficient NGINX variable-hash capacity.
- Validate the complete rendered configuration with `nginx -t` before reload and keep `nginx-proxy` running when the configuration is valid.
- Add regression coverage for a pre-existing global `ca.crt`, an opting-in mTLS vhost, and multiple authentication-enabled vhosts, including coexistence with existing endpoints.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `authenticating-mtls-proxy`: Define singular, vhost-scoped downstream client-CA rendering when the upstream template also supports a global client CA.
- `proxy-state-lifecycle`: Require the combined multi-vhost configuration to pass `nginx -t` and reload gracefully without a restart-loop, including sufficient variable-hash capacity.

## Impact

- `roles/tcharl.reverse_proxy/`: NGINX templates, virtual-host rendering/staging as needed, Molecule fixtures/tests, and role documentation.
- No sibling-role or production-inventory edit is included in this target-role change; the existing `expose-platform-apiserver-vhost` rollout remains separate and resumes only after this change is verified.
