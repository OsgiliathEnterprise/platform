# Design

## Context

See `proposal.md` — Why. The mechanics that shape the fix:

- `tcharl.reverse_proxy/tasks/main.yml` gates its vhost work on `reverse_proxy_group in group_names` and loops over whichever `virtual_hosts` the caller supplies; `nginx-proxy.yml` computes the nginx-proxy container's `volumes` from the union of each vhost's `volumes` key and its `env.DEFAULT_HOST` / `DHPARAM_GENERATION` from the same list. `community.docker.docker_container` reconciles the container to that computed config — but empirically (molecule parallels, this module version) it recreates only on drift it *detects*: binds/env **added** to the parameters trigger recreation, binds/env **removed** from an already-running container go unnoticed (`changed: false` with a stripped list). A partial list therefore corrupts the container at *creation* time and survives later fixed converges as a sticky wrong state until the container is removed.
- `tcharl.fedora_cockpit/tasks/reverse-proxy.yml` currently overrides `virtual_hosts` outright via `include_role: ... vars: virtual_hosts:`. Playbook/`include_role` vars outrank inventory group_vars, so any inventory-declared sibling vhost (prod: `idm.osgiliath.net` with `volumes: ["/etc/ipa:/etc/ipa:ro"]`) is invisible to that run.
- Molecule's converge defines no inventory-level `virtual_hosts`, so the replacement has never been observable in CI.
- Monorepo rules (`roles/AGENTS.md`): native modules, no dead code, molecule cycle on the host-OS-matched scenario as the gate.

## Goals / Non-Goals

**Goals:**
- The role's proxy face adds its endpoint without stripping any caller-declared vhost's container contributions (specs `cockpit-endpoint`: additive merge, collision precedence, standalone parity).
- Regression coverable by molecule: a foreign vhost with custom `volumes` + `default_host` present in the converge.

**Non-Goals:**
- No change to `tcharl.reverse_proxy` (its derive-container-config-from-list behavior is legitimate; the bug is the partial list).
- No new role variables, no change to the cockpit-host certificate pipeline or renewal units.
- No `virtual_hosts` ordering guarantees beyond "role entries last".

## Decisions

### D1 — Compose in a `set_fact` before the include
`tasks/reverse-proxy.yml` computes the effective list in a pre-task and the include passes `virtual_hosts: "{{ cockpit_effective_virtual_hosts }}"`:

```yaml
- name: Reverse proxy | compose effective vhost set
  ansible.builtin.set_fact:
    cockpit_effective_virtual_hosts: >-
      {{ (virtual_hosts | default([])
          | rejectattr('name', 'in', cockpit_proxy_virtual_hosts | map(attribute='name') | list)
          | list)
         + (cockpit_proxy_virtual_hosts
            | map('combine', {'nic_name': cockpit_proxy_upstream_nic} if cockpit_proxy_upstream_nic else {})
            | list) }}
```

The composition cannot live inside the `include_role vars:` block: a var definition named `virtual_hosts` whose value references `virtual_hosts` is self-referential (Ansible resolves the fact value against the included-role scope, not the caller scope), so it would shadow itself instead of reading the inventory value. Alternative considered: rename the reverse_proxy input variable (e.g. `nginx_vhosts`) — rejected: breaking change to a second role's contract for a one-role bug.

### D2 — Role entry wins on name collision (caller entry dropped)
The caller's entry with a colliding `name` is rejected; the role's entry is appended last. Alternative (caller wins) rejected: a stale manual entry for the public hostname would silently override the role's verified-TLS upstream contract (exactly the pre-migration state of prod's `infra.osgiliath.net`), leaving a broken endpoint that *looks* managed. The role owns its endpoint definition; a collision means the manual entry is residue and should be deleted — a `debug` task names it when it happens. Every `virtual_hosts` entry already requires `name` (it is the vhost.d filename), so `rejectattr('name', ...)` needs no undefined guard.

### D3 — Keep the NIC-pin combine scoped to role entries only
The `nic_name` merge (from `cockpit_proxy_upstream_nic`) applies only to `cockpit_proxy_virtual_hosts`, never to caller entries — caller entries keep their own `nic_name` semantics. This is unchanged from today's behavior.

### D4 — Molecule fixture: inert foreign vhost, asserted via `docker_container` state
Each scenario's converge gains an inventory-level `virtual_hosts` group var on the proxy host with one foreign entry:

```yaml
virtual_hosts:
  - name: foreign.osgiliath.test
    upstream: "127.0.0.1:81"
    proto: http
    container: false
    default_host: true
    volumes:
      - "/etc/hosts:/mnt/foreign-cockpit-fixture:ro"
```

It is inert (no live upstream needed: socat dials lazily) but forces container-config corruption if a partial list ever reaches `nginx-proxy.yml` again — at container *creation* only: `docker_container` does not recreate a running container for removed binds/env (Context note), so the fixture's defect-detection is verified against a freshly-created container (`docker rm -f nginx-proxy` before the sanity converge), not against a sticky steady state. Testinfra additions (proxy host only): `docker inspect` shows the `/mnt/foreign-cockpit-fixture` mount and `DEFAULT_HOST=foreign.osgiliath.test` on the nginx-proxy container; `vhost.d/foreign.osgiliath.test*` and the cockpit vhost files coexist. Alternative considered: full second endpoint (another IPA host behind the proxy) — rejected as test-topology bloat that doesn't strengthen the invariant.

### D5 — Opt-in `default_host` on the role's contract entry
Production rpi3 runs the cockpit endpoint as the nginx-proxy default host (`DEFAULT_HOST=infra.osgiliath.net` today via the manual inventory entry). Once the collision rule supersedes that entry, only the role's entry can carry `default_host` — so the role gains `cockpit_proxy_vhost_default_host` (default `false`), combined into the contract entry with the same conditional-combine mechanism as the `nic_name` pin (D3). Opt-in rather than always-on: a cockpit endpoint is not a sensible catch-all by default (molecule's own `test_proxy_unknown_host_is_not_cockpit` asserts unmatched hosts must not leak to cockpit), and the default `false` preserves standalone parity. Caller precedence is structural, not coded: caller entries merge before role entries and `nginx-proxy.yml` picks the *first* `default_host` entry for the env. Verification: the Jinja sandbox playbook asserts both branches (flag true → entry carries `default_host: true`; false/undefined → key absent); the converge fixtures set the flag `true` so the combine branch executes in the molecule gate, while the existing `DEFAULT_HOST=foreign.osgiliath.test` test doubles as the caller-precedence guard.

### D6 — Websocket-capable proxy settings belong to the contract entry
The location template (`tcharl.reverse_proxy/templates/vhost_location.j2`) emits `additional_nginx_headers` verbatim and nothing else carries them; the role's contract entry never declared them, and molecule only ever asserted plain-HTTP forwarding plus the TLS lines, so the gap was invisible. Production's working manual entry is the evidence: Cockpit's web console needs `proxy_http_version 1.1` with the `Upgrade`/`Connection` pair (its `/cockpit/socket` is a websocket on the same endpoint) and `proxy_buffering off`/`gzip off` for the event stream — replacing the manual entry without them would break the console. Alternative considered: keep the headers on a caller-side inventory entry — impossible, the collision rule (D2) drops caller entries for the role-owned name; a caller overlay variable — rejected, the headers are endpoint-intrinsic, not environment-specific. Verification: `test_cockpit_location_carries_role_contract` (all three scenario mirrors) asserts the rendered location contains the upgrade pair, `proxy_http_version 1.1`, and `proxy_buffering off`.

### D7 — Opt-in `gen_certs` (acme-managed browser-facing certificate)
The contract entry hardcodes `gen_certs: false` (the IdM-issued cert is the *upstream* certificate; the browser-facing one is an environment concern) — but the collision rule (D2) removes the inventory's only lever over that key, and production's manual entry carried `gen_certs: True`. Through `tcharl.reverse_proxy` the key drives: `DHPARAM_GENERATION` on nginx-proxy (true if *any* vhost sets it — rpi3 already true via the idm entry), the `letsencrypt-companion` container (same any-gate), and per-vhost `LETSENCRYPT_HOST` on the vhost's socat container, which is how the companion discovers and manages the browser-facing cert. Without the flag, the cockpit vhost would silently drop out of acme management (`infra.osgiliath.net` down to the shared snakeoil once any cached cert expires). So the role gains `cockpit_proxy_vhost_gen_certs` (default `false`), a third conditional-combine on the contract entry overriding `gen_certs` to `true`; production sets it in `group_vars/cockpit_endpoint`. The true branch is deliberately NOT exercised in molecule: it starts the acme-companion and makes real ACME calls to Let's Encrypt from CI, replaced by sandbox assertions (flag true → entry carries `gen_certs: true`; false → entry stays byte-identical to the defaults, standalone parity).

## Risks / Trade-offs

- [A real user vhost intentionally shares the cockpit public hostname, expecting to win] → collision is logged by name via `debug`; the role-wins rule is the spec'd behavior and matches the endpoint contract ownership.
- [`docker_container` still recreates nginx-proxy on the first converge after upgrade (env/volumes now include the foreign/other entries)] → one-time restart per proxy host, same as any volume change; steady-state reconverge is change-free (idempotence env must stay green).
- [`rejectattr` fails on caller entries lacking `name`] → impossible under the `tcharl.reverse_proxy` contract (`name` keys the vhost.d file); no guard added, consistent with the proxy role's own templates.
- [Standalone consumers relying on today's wholesale override] → none exist: the only known consumers are `osgiliath-configure.yml` / `osgiliath-configure-thin.yml`, for which the override is the defect. Standalone parity is an explicit spec scenario.

## Migration Plan

1. Land the role change; CI gate = full molecule cycle (destroy → converge-monorepo → verify-monorepo on the host-OS-matched scenario, macOS→`parallels`) plus a reconverge for idempotence with the foreign vhost present.
2. Prod rollout (operator steps, tracked in `tasks.md` §Rollout): probe rpi3's `nginx/pki` state and idm `ipa ca-find` read-only; set `cockpit_public_hostname` / pin `cockpit_enrolled_hostname` in `configure-vms` inventory; converge the cockpit host first (`--limit cockpit`, check mode then real), then one full-list `reverse_proxy` run; smoke-test idm and infra endpoints.
3. Rollback: previous role tag + `git revert` of the inventory entry; on the cockpit host, removing `/etc/cockpit/ws-certs.d/50-ansible-idm.*` restores cockpit's self-signed fallback; nginx-proxy config is declarative from inventory.

## Open Questions

- ~~Browser-facing certificate for `infra.osgiliath.net`~~ — **resolved by the 4.1 probe** (see `tasks.md` 4.1 findings): `pki/` holds acme-managed `infra.osgiliath.net.{crt,key,chain.pem,dhparam.pem}`, so the replacement keeps acme management via the D7 opt-in (`cockpit_proxy_vhost_gen_certs: true` in `group_vars/cockpit_endpoint`). The dedicated issuing CA `INTERNAL.OSGILIATH.NET` is confirmed absent on idm (clean slate for the role's `tasks/idm-certificate.yml`).
