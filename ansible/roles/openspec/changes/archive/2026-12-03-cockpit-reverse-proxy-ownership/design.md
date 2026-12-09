# Design

## Context

The cockpit endpoint contract already spans two roles on the host side: `tasks/cockpit.yml` includes `tcharl.ansible_routing` for the firewalld face (shipped by the firewall change). This design adds the proxy face in the same shape.

Current-state facts that constrain the approach:

- `tcharl.reverse_proxy` self-gates its vhost tasks on `reverse_proxy_group in group_names` (default `"reverse_proxy"`), so including it from a play targeting the proxy group works and no-ops anywhere else.
- Its vhost field contract (`tasks/virtual-host.yml`): `nic_name` is optional — absent, it falls back to the upstream machine's `default_ipv4`; `verify_upstream_tls` triggers fail-closed asserts *before* any file is written (proto must be `https`, trust bundle declared and present on the proxy host, `upstream_hostname` required for redirect upstreams); the trust bundle is staged into the nginx-proxy certs mount with `remote_src`.
- Role defaults materialize only when the role is included: a play that includes `tcharl.reverse_proxy` directly cannot see `tcharl.fedora_cockpit`'s variables, so the vhost spec must sit inside an include chain through fedora_cockpit.
- Observed on live molecule VMs (parallels): both cockpit and proxy hosts carry two up NICs; `default_ipv4` is non-deterministic on the cockpit host while reachability holds over either network — per-scenario NIC pinning is about determinism, not reachability.
- All three scenario `prepare.yml`s are byte-identical: each enrolls the proxy host in IdM (installs `/etc/ipa/ca.crt`) and provisions the reverse-proxy stack via `import_role tcharl.reverse_proxy tasks_from: requirements.yml`. The lifted TLS contract is therefore satisfiable in every scenario.

## Goals / Non-Goals

**Goals:**
- The role owns the complete public endpoint contract: IdM certificate + renewal (existing), firewall (existing), and now the proxy vhost.
- One endpoint semantics across all three molecule scenarios.
- One entry point for both host types: `tasks/main.yml` splits by host type at a single top-level gate, and each side lives in its own task file, so "what does this role do on a given host" is answerable from the file layout.

**Non-Goals:**
- No changes to `tcharl.reverse_proxy` — no generalization, no new fields, hence no cross-role openspec change.
- No changes to any `molecule/*/prepare.yml` (IdM enrollment + proxy-stack provisioning stay environment prep).
- No testinfra test changes; the existing parallels proxy tests already cover the endpoint end-to-end.
- No resurrecting `cockpit_tcp_port`; 9090 stays a commented literal.

## Decisions

**D1 — Include topology: plain `include_role` in both plays, host-type split inside the role.**
Both molecule plays apply the role through a plain `include_role tcharl.fedora_cockpit` (play 1 `hosts: cockpit`, play 2 `hosts: reverse_proxy`). `tasks/main.yml` becomes a two-import dispatcher:

- `import_tasks: cockpit-host.yml` — the current main.yml content verbatim — gated on `inventory_hostname in groups[cockpit_proxy_upstream_group] | default([])`.
- `import_tasks: reverse-proxy.yml` — unguarded; its inner `include_role tcharl.reverse_proxy` self-gates on `reverse_proxy_group in group_names`, so it no-ops off the proxy host. The include itself mirrors the pattern `cockpit.yml` uses for `tcharl.ansible_routing`.

The gate reuses `cockpit_proxy_upstream_group` rather than adding a new knob: in this role's topology the redirect target *is* the cockpit host by construction (it must serve cockpit-ws with the IdM certificate), so "run cockpit-side tasks on the machine the proxy redirects to" is semantically exact.

Rejected alternatives:
- *Meta dependency* (`meta/main.yml: dependencies:`): runs on the including host, where reverse_proxy's group gate makes it a no-op; the proxy host never receives the role. Cross-host is impossible with meta deps.
- *`tasks_from` side door*: play 2 includes `tcharl.fedora_cockpit tasks_from: reverse-proxy.yml`. Works, but gives play 2 a special form and leaves `reverse-proxy.yml` referenced only from outside the role; the dispatcher keeps both plays uniform and every task file an ordinary import.
- *Direct `include_role tcharl.reverse_proxy` in play 2*: impossible while the spec stays in the role — role defaults materialize only when the including role is included, so the vhost spec would have to be inlined back into the play.

**D2 — Var split: contract in defaults, topology in molecule.**
New defaults: `cockpit_proxy_virtual_hosts` (the full vhost entry minus `nic_name`, with the explanatory comments), `cockpit_proxy_upstream_group: cockpit` (mirrors `cockpit_idm_group`; target of `redirect_on_group_machine_ip`, and — per D1 — the cockpit-host discriminator for the dispatcher gate), and `cockpit_proxy_upstream_nic: ""`. The task file merges `nic_name` into each entry only when the var is non-empty (`map('combine', ...)` with a conditional dict); empty falls through to reverse_proxy's `default_ipv4` fallback. Molecule provides the endpoint identity (`cockpit_public_hostname`, consumer-provided on both sides of the proxy — the role default is intentionally empty) and the per-scenario NIC pin (`cockpit_proxy_upstream_nic`; parallels `enp0s5`, default/kvm `ens5`) in the proxy play, because the vhost spec references the public hostname for `name` and `upstream_hostname`.

Conditional-key Omit markers inside defaults were rejected: Ansible's `omit` sentinel is reliable for module arguments, not for nested plain data that later flows into role vars — the merge keeps the data clean and puts the conditional at the wiring site where it belongs.

**D3 — TLS trust values are literals in defaults.**
`verify_upstream_tls: true`, `proxy_ssl_trusted_certificate: /etc/ipa/ca.crt`, `upstream_hostname: "{{ cockpit_public_hostname }}"`. The PKCS#7 ca-trust anchor that `tcharl.ansible_securehost` drops is unusable by nginx's OpenSSL (nginx -t emerg) — the why-comment from the old parallels play moves next to these values in defaults. `upstream_hostname` equals the public hostname because the upstream TLS peer is reached through a transparent socat forwarder, whose container IP can never match a certificate SAN.

**D4 — Port 9090 stays a commented literal.**
It is the same constant firewalld's distro-provided `cockpit` service pins; a variable would create two spellings of one fact. `gen_certs: false` is likewise a literal: the IdM-issued certificate is the endpoint's only certificate.

**D5 — Unify all three scenarios on the full TLS-verified contract.**
default/kvm converge plays gain parallels' vhost semantics through the role, not by copying spec text. Scenario deltas shrink to what prepare already pins: NIC names and the enrolled hostname (parallels only).

**D6 — Drop the dead `preferred_nic` from all three proxy plays.**
It is consumed only by `tcharl.ansible_routing`'s port-forward path (`zone.port_forward_rules`), which the proxy call never populates; in the proxy play it is unused in that include chain. (Same-named vars in prepare.yml belong to securehost/nameserver and stay.)

**D7 — `standalone_role: false` hardcoded in the task file.**
Cockpit always consumes reverse_proxy as a dependency; its stack provisioning is environment prep (the final play of every scenario's prepare). A default would invite standalone usage this role does not support.

## Risks / Trade-offs

- [Lifting default/kvm to verified upstream TLS could fail if their proxy hosts lack the realm root] → all three prepares enroll the proxy in IdM identically (verified byte-identical), so `/etc/ipa/ca.crt` exists in every scenario; the fail-closed assert at converge is the tripwire if that ever drifts.
- [NIC pinning remains molecule knowledge] → accepted: topology is environment, not role contract; the empty default keeps real-world usage portable via `default_ipv4`.
- [One Jinja merge line in the task file] → cheaper than Omit-marker fragility or duplicating the spec per scenario; the merge is local and commented.

## Migration Plan

Single-role change with no state migration: add defaults + task files, split `tasks/main.yml`, rewrite the three proxy plays, extend `requirements-standalone.yml`. Rollback = revert the commit. Gate: full molecule cycle on the host-OS-matched scenario (macOS → `parallels`): destroy → converge-monorepo → verify-monorepo → reconverge for idempotence.
