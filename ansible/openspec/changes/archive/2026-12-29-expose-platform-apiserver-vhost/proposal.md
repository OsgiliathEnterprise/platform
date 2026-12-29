# Proposal

## Why

The production `configure-vms` inventory currently exposes `kube-apiserver` via a host-level `firewalld` L4 DNAT port-forward (`forwarding-to-kubernetes`, `rpi3:6443 -> master.internal.osgiliath.net:443`), which requires opening non-standard port `6443` on both `rpi3` and the WAN router, forces external clients to distribute internal CA trust anchors, and bypasses the platform reverse proxy (`nginx-proxy` on `:443`). With `platform.osgiliath.net` registered as a public CNAME to the WAN IP and the underlying PKI/mTLS translation capabilities in `tcharl.ansible_orchestration` and `tcharl.reverse_proxy`, the Kubernetes API can now be served cleanly over standard HTTPS at `https://platform.osgiliath.net` alongside `idm.osgiliath.net` and `infra.osgiliath.net`.

## What Changes

- **Shared Consumer Endpoint Identity (`[kube_endpoint]`)**: Add `[kube_endpoint:children]` (`kube_master` + `reverse_proxy`) in `inventories/configure-vms/hosts` and `inventories/configure-vms/group_vars/kube_endpoint/vars.yml` declaring `kube_public_hostname: platform.osgiliath.net` and `kube_public_tls_externally_managed: true` — mirroring `[cockpit_endpoint]` with zero internal machine hostnames leaked across group vars.
- **Reverse-Proxy Kubernetes API Vhost & DNAT Retirement**: Remove `port_forward_rules` (`forwarding-to-kubernetes` on port `6443`) from `inventories/configure-vms/group_vars/reverse_proxy/vars.yml` and add the `{{ kube_public_hostname }}` (`platform.osgiliath.net`) Authenticating-Proxy mTLS `virtual_hosts` entry (ACME frontend TLS, verified upstream TLS against `/etc/ipa/ca.crt` with `upstream_hostname: platform.osgiliath.net`, client CA #2 `kubeclusteradm` mTLS -> `X-Remote-User`/`X-Remote-Group` + Bearer fallback, `HTTPS/platform.osgiliath.net` `kubernetes-front-proxy-ca` upstream client cert, and HTTP/1.1 WebSocket/SPDY streaming through the role-default `proxy_streaming` contract (`Upgrade $http_upgrade` and `Connection $proxy_connection`). Use vhost-specific upstream CA filenames for both Kubernetes and Cockpit so neither trust bundle becomes the global client-CA fallback.
- **Controlled Rollout & Perimeter Cleanup**: Define non-destructive production converge steps (`kube_master` fullchain/CA #3 upgrade -> `reverse_proxy` + `fedora_cockpit` coexistence converge -> one-time `firewall-cmd` cleanup of the legacy `6443` rich rule on `rpi3` and WAN router `:6443` removal).
- **Diataxis User Journey Documentation**: Update `src/site/asciidoc/user/` topology explanation, first-deployment tutorial, and cluster-access/reverse-proxy how-to guides to reflect `https://platform.<domain>` access and `/home/kubecreds/<public_hostname>.kubeconfig`, and refresh auto-generated documentation catalogs.

## Capabilities

### New Capabilities
- `platform-apiserver-endpoint`: Production inventory, coexistence, rollout, and documentation contract for exposing `kube-apiserver` at `https://platform.osgiliath.net` through `tcharl.reverse_proxy` without host-level `:6443` port forwarding or cross-role coupling.

### Modified Capabilities
_(none — existing root specs `ansible-platform-agent` and `role-templates` are unchanged)_

## Impact

- **Inventory**: `inventories/configure-vms/hosts`, `inventories/configure-vms/group_vars/kube_endpoint/vars.yml` (new), `inventories/configure-vms/group_vars/reverse_proxy/vars.yml`, and `inventories/configure-vms/group_vars/cockpit_endpoint/vars.yml` (upstream CA filename override).
- **Playbooks & untouched roles**: `osgiliath-configure.yml`, `tcharl.ansible_routing`, and `tcharl.fedora_cockpit` require **zero modifications**.
- **Documentation**: `../src/site/asciidoc/user/explanation-topology-and-roles.adoc`, `../src/site/asciidoc/user/tutorial-first-deployment.adoc`, `../src/site/asciidoc/user/howto-*.adoc`, and auto-generated reference blocks via `/update-platform-docs`.
- **Prerequisites**: Depends on `tcharl.ansible_orchestration` change `complete-front-proxy-ca-and-public-endpoint`, `roles` change `reverse-proxy-mtls-identity-translation`, and the archived `roles` change `default-proxy-streaming` (`2026-12-29-default-proxy-streaming`) for default streaming behavior.
