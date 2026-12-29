# Design

## Context

See `proposal.md` — Why. The location template currently gates streaming with `virtual_host.proxy_streaming | default(false)`. The existing `nginx.tmpl` defines `$proxy_connection`; no `$connection_upgrade` variable exists. The existing `upstream-tls-trust` specification also requires byte-identical output for vhosts without upstream verification, so the global default must be accompanied by an explicit compatibility requirement update.

## Goals / Non-Goals

**Goals:**
- Make omitted `proxy_streaming` values enable the existing upgrade headers and buffering behavior.
- Preserve an explicit per-vhost `false` override.
- Keep upstream TLS verification and CA staging independent of streaming.
- Verify default, explicit-enabled, and explicit-disabled rendered configurations.

**Non-Goals:**
- No `$connection_upgrade` variable or new NGINX map.
- No change to upstream TLS verification or CA-staging behavior.
- No inventory changes in this target-role change.

## Decisions

### D1 — Change the template fallback to `true`
Change only the fallback in `templates/vhost_location.j2` from `false` to `true`. Jinja's `default` filter preserves an explicitly supplied `false`, so existing per-vhost overrides continue to work. A separate global default variable was rejected as unnecessary API surface for a single template fallback.

### D2 — Reuse `$proxy_connection`
Keep the existing `Upgrade $http_upgrade` and `Connection $proxy_connection` directives and the map in `files/nginx.tmpl`. Introducing `$connection_upgrade` would produce an undefined NGINX variable and is not a viable alternative.

### D3 — Update tests and compatibility documentation together
Add or adjust Molecule fixtures so one vhost omits `proxy_streaming`, one enables it explicitly, and one sets it to `false`. Update assertions that currently expect no buffering directives on a default vhost, and document the breaking default in the role README. Revise the `upstream-tls-trust` delta so it preserves TLS behavior without claiming byte-identical rendered output.

## Risks / Trade-offs

- **[Global default changes existing vhosts]** → Audit production inventory and set `proxy_streaming: false` on vhosts that require the previous buffering behavior; include this in migration notes.
- **[Duplicate upgrade directives]** → Check vhosts with custom `additional_nginx_headers`; avoid duplicate `Upgrade`/`Connection` entries during implementation and verify rendered configuration.
- **[Existing tests encode the old default]** → Update fixtures and assertions alongside the template change, then run the full Molecule verification cycle.

## Migration Plan

1. Inventory all vhosts and identify any that must retain non-streaming behavior; add explicit `proxy_streaming: false` overrides where needed.
2. Apply the template default, fixture, test, and README updates.
3. Run lint and the host-OS-matched Molecule cycle, verifying default and opt-out output and upstream TLS behavior.
4. Roll back by restoring the template fallback to `false` or by applying explicit `false` overrides to affected vhosts.
