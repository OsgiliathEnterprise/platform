# Design

## Context

See `proposal.md` — Why. Current production topology in `inventories/configure-vms/`:

- `master` (`master.internal.osgiliath.net`, `[kube_master]`) runs `kube-apiserver` on `orchestration_kube_port: 443`.
- `rpi3` (`rpi3.internal.osgiliath.net`, `[reverse_proxy]`, `[ipaclients]`, `[cockpit_endpoint]`) runs `nginx-proxy` + `letsencrypt-companion`, serving `idm.osgiliath.net` (from `group_vars/reverse_proxy/vars.yml`) and `infra.osgiliath.net` (owned by `tcharl.fedora_cockpit` via `group_vars/cockpit_endpoint/vars.yml`, which also sets `DEFAULT_HOST=infra.osgiliath.net`).
- `group_vars/reverse_proxy/vars.yml` currently sets `port_forward_rules` (`forwarding-to-kubernetes`, `6443 -> master:443`) with `masquerade: true` on firewalld zone `public` (`nics: [end0]`).
- Public DNS already carries `platform.osgiliath.net` as a CNAME to the WAN IP, whose router forwards `:80` and `:443` to `rpi3`.
- `tcharl.ansible_routing`, `tcharl.fedora_cockpit`, and `osgiliath-configure.yml` are intentionally kept unchanged.
- The archived roles change `default-proxy-streaming` (`2026-12-29-default-proxy-streaming`) supplies the `tcharl.reverse_proxy` default `proxy_streaming: true` contract; this change consumes that contract without further role edits.

## Goals / Non-Goals

**Goals:**
- Single DRY consumer declaration of `platform.osgiliath.net` shared across `kube_master` and `reverse_proxy` (`[kube_endpoint]`), leaking zero internal hostnames (`master.internal...` or `rpi3.internal...`).
- Non-destructive production rollout (`reset_kube: false`) with explicit verification of `idm`, `infra` (Cockpit), and `platform` (Kubernetes API) coexistence before closing `:6443`.
- Complete Diataxis documentation alignment per root `AGENTS.md`.

**Non-Goals:**
- No edits to `tcharl.ansible_routing`, `tcharl.fedora_cockpit`, `osgiliath-configure.yml`, or further edits to `tcharl.reverse_proxy`; its streaming default is a prerequisite.
- No removal of `masquerade: true` on `rpi3`'s `public` zone (kept so Docker bridge egress NAT across firewalld reloads on Fedora stays intact).

## Decisions

### D1 — `[kube_endpoint:children]` group mirroring `[cockpit_endpoint:children]`
`inventories/configure-vms/hosts` adds:
```ini
[kube_endpoint:children]
kube_master
reverse_proxy
```
and `inventories/configure-vms/group_vars/kube_endpoint/vars.yml` sets:
```yaml
kube_public_hostname: platform.osgiliath.net
kube_public_tls_externally_managed: true
```
Both `master` (running `tcharl.ansible_orchestration`) and `rpi3` (running `tcharl.reverse_proxy`) inherit the exact same logical hostname without duplicating strings or coupling `kube_master` to `rpi3`.

### D2 — Declarative vhost entry in `group_vars/reverse_proxy/vars.yml`
Declaring `{{ kube_public_hostname }}` in `group_vars/reverse_proxy/vars.yml` `virtual_hosts:` alongside `idm.osgiliath.net` ensures:
1. `osgiliath-configure.yml` requires zero play reordering (`configure kubernetes` provisions `HTTP/platform.osgiliath.net` + `HTTPS/platform.osgiliath.net` + CA #3 on `idm`/`master`; `configure reverse prereq` runs `tcharl.reverse_proxy` on `rpi3` to export the `HTTPS/platform.osgiliath.net` keytab, enroll the front-proxy client cert, and start the vhost; the final `tcharl.fedora_cockpit` play reads inventory `virtual_hosts`, merges `infra.osgiliath.net`, and preserves all three endpoints, reinforced by `vhosts.meta.d`).
2. `osgiliath-configure-proxy-cockpit.yml` likewise sees both `idm.osgiliath.net` and `platform.osgiliath.net` in `group_vars/reverse_proxy/vars.yml`.

The vhost uses the group redirect to `kube_master` (upstream port defaults to `443`) and the following contract:
```yaml
- name: "{{ kube_public_hostname }}"
  redirect_on_group_machine_ip: kube_master
  proto: https
  gen_certs: true
  verify_upstream_tls: true
  proxy_ssl_trusted_certificate: /etc/ipa/ca.crt
  proxy_ssl_trusted_certificate_name: "{{ kube_public_hostname }}-upstream-ca.crt"
  upstream_hostname: "{{ kube_public_hostname }}"
  verify_client_tls: true
  ssl_client_certificate: /etc/ipa/ca.crt
  expected_client_issuer_cn: kubeclusteradm
  authenticating_proxy_headers: true
  ipa_upstream_client_cert:
    ca: kubernetes-front-proxy-ca
    principal: "HTTPS/{{ kube_public_hostname }}"
    profile_id: caIPAserviceCert
  client_max_body_size: 0
  proxy_read_timeout: 3600
  proxy_send_timeout: 3600
  proxy_streaming: true
  additional_nginx_headers:
    - "proxy_http_version 1.1"
```
`upstream_hostname` preserves the public SAN/SNI name while the redirect uses the master's address. The vhost-specific upstream CA filename prevents the trust bundle from being staged as the upstream template's generic `ca.crt` client-CA fallback, which would otherwise require client certificates on sibling vhosts. The explicit `proxy_streaming: true` makes this vhost's contract clear; the archived role change supplies the same behavior by default for other vhosts.

Cockpit needs the same isolation because its role-default vhost also stages `/etc/ipa/ca.crt`. The inventory overrides `cockpit_proxy_virtual_hosts` in `group_vars/cockpit_endpoint/vars.yml` with the existing contract plus `proxy_ssl_trusted_certificate_name: "{{ cockpit_public_hostname }}-upstream-ca.crt"`; no role file is edited. After reconvergence, remove the stale generic `ca.crt` only when no rendered vhost references it, regenerate the docker-gen configuration, validate NGINX, and reload.

### D3 — Two-phase cutover before flushing legacy `:6443` DNAT on `rpi3`
Because `tcharl.ansible_routing` is additive by contract ("if nothing is asked, nothing happens"), deleting `port_forward_rules` from `group_vars/reverse_proxy/vars.yml` stops asserting `6443 -> master:443` without auto-removing the already-persisted permanent rich rule on `rpi3`. This actually makes cutover **zero-downtime**:
1. Converge `kube_master` and `reverse_proxy` + `cockpit` first, and verify `kubectl --kubeconfig /home/kubecreds/platform.osgiliath.net.kubeconfig get nodes` + `exec` over `:443`.
2. Remove the legacy permanent rich rule on `rpi3` (`firewall-cmd --zone=public --remove-rich-rule='...' --permanent && firewall-cmd --reload`), verify `nc -zv <rpi3> 6443` refuses/drops, and remove any WAN `:6443` port-forward rule on the internet router.

## Risks / Trade-offs

- [ACME HTTP-01 challenge fails if `platform.osgiliath.net` CNAME has not propagated or port 80 is blocked on WAN] → Pre-flight rollout check verifies external DNS resolution of `platform.osgiliath.net` and `http://platform.osgiliath.net/.well-known/acme-challenge/` reachability before converging `rpi3`.
- [Existing laptop `~/.kube/config` still holds the old single-leaf `kubeadm.crt` and `:6443` URL] → Copy `/home/kubecreds/platform.osgiliath.net.kubeconfig` from `master` to replace the legacy `:6443` context on operator workstations.

## Migration Plan

1. Confirm the role changes `complete-front-proxy-ca-and-public-endpoint`, `reverse-proxy-mtls-identity-translation`, and archived `default-proxy-streaming` are applied and Molecule-verified; audit other reverse-proxy vhosts and set `proxy_streaming: false` where the previous buffering behavior is required.
2. Apply inventory edits; converge `kube_master` (`--limit kube_master`), then `reverse_proxy,cockpit` (`osgiliath-configure-proxy-cockpit.yml`). After the proxy converge, remove the stale generic `ca.crt` only if no rendered vhost references it, regenerate docker-gen, run `nginx -t`, and reload before endpoint verification.
3. Verify `idm.osgiliath.net`, `infra.osgiliath.net`, and `platform.osgiliath.net` (`401` unauthenticated, `200` with `platform.osgiliath.net.kubeconfig`, `kubectl exec`).
4. Flush the legacy `:6443` rich rule on `rpi3` and remove the WAN router `:6443` forward.
5. Rollback: restore `port_forward_rules` in `group_vars/reverse_proxy/vars.yml` and re-converge `rpi3` (`tcharl.ansible_routing`).
