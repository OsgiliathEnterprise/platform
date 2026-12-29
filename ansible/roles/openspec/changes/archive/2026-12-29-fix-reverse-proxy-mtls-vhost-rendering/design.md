# Design

## Context

See `proposal.md` and the two delta specs for motivation and behavior contracts. The role writes a vhost fragment containing the opt-in client mTLS directives, while the upstream `nginx.tmpl` independently emits a global `ca.crt` client directive when that file exists. The production proxy also has authentication maps with long generated variable names; the current hash-bucket setting is insufficient for the combined configuration. The existing reload handler validates only a running container, so the fix must produce valid configuration rather than rely on a restart to repair it.

## Goals / Non-Goals

**Goals:**
- Make an opt-in client-mTLS vhost render one unambiguous client CA and preserve its requested verification mode.
- Make multiple authentication-enabled vhosts produce a configuration that passes `nginx -t` and reloads without a restart loop.
- Cover the production shape with Molecule fixtures and assertions, including a pre-existing global CA and coexistence with existing endpoints.

**Non-Goals:**
- No change to inventory, `tcharl.fedora_cockpit`, `tcharl.ansible_routing`, or the Kubernetes endpoint contract.
- No removal of a global CA or other pre-existing proxy state.
- No production legacy-port cleanup as part of this role change.

## Decisions

### D1 — Role-managed client CA takes precedence

Treat the presence of the role-staged `<vhost>-client-ca.crt` as the signal that `vhost.j2` owns downstream client verification. The upstream template MUST NOT emit its global `ca.crt` fallback for that vhost. Keep the existing vhost-scoped `ssl_client_certificate` and `ssl_verify_client optional` rendering, and leave the upstream global fallback unchanged for vhosts without the role-managed bundle.

Alternatives considered: deleting the global CA would affect unrelated vhosts and is rejected; renaming the staged bundle to the upstream template's `<vhost>.ca.crt` convention would change the established staging contract and still require resolving the duplicate fragment directive. Explicit precedence is the smaller compatibility-preserving change.

### D2 — Emit the variable-hash setting before authentication maps

Manage an always-present `00-hash.conf` fragment in the proxy `conf.d` directory and set `variables_hash_bucket_size` to a regression-tested value (`256` initially). The fragment MUST sort before `10-auth-proxy-*.conf`; otherwise NGINX parses the authentication maps before the later `default.conf` hash setting and retains the default bucket size. Remove the later `variables_hash_bucket_size` directive from `nginx.tmpl` so the setting is emitted exactly once. Keep authentication slugs stable because they are referenced by both map and location templates, and validate the complete generated configuration rather than individual fragments.

### D3 — Preserve the validation/reload gate

Retain the handler's `nginx -t` before `nginx -s reload` behavior. Regression tests MUST verify that the generated configuration is valid and that a valid reload leaves `nginx-proxy` running; they MUST NOT treat a restart as success.

## Risks / Trade-offs

- [Docker-gen regenerates configuration asynchronously] → Wait for stable generated output in Molecule and assert both `nginx -t` and container state after reload.
- [A global CA may be intentionally used by other vhosts] → Suppress the fallback only for the role-managed opt-in vhost and test that other vhosts retain their existing behavior.
- [A larger hash bucket does not prove every possible hostname is safe] → Exercise long names and multiple authentication maps in the regression fixture and document any remaining NGINX limit.

## Migration Plan

1. Apply the role change in the host-OS-matched Molecule scenario with a global `ca.crt` fixture and multiple authentication-enabled vhosts.
2. Run the full converge, verify, idempotence, and teardown cycle; inspect generated configuration and endpoint health.
3. After the role change is archived and verified, resume the separate production rollout and perform endpoint checks before retiring legacy forwarding.
