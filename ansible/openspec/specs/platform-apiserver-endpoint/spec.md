# platform-apiserver-endpoint Specification

## Purpose

Defines the production inventory, reverse-proxy endpoint contract, host-forwarding retirement, and Diataxis documentation requirements for exposing the Kubernetes API server at `https://platform.osgiliath.net` over standard HTTPS port `443`.

## Requirements

### Requirement: Single consumer endpoint identity shared by master and proxy
The `configure-vms` inventory SHALL define `[kube_endpoint:children]` grouping `kube_master` and `reverse_proxy`, and SHALL declare `kube_public_hostname: platform.osgiliath.net` and `kube_public_tls_externally_managed: true` once in `group_vars/kube_endpoint/vars.yml` without referencing internal machine hostnames in endpoint variables.

#### Scenario: Master and reverse proxy share one logical endpoint name
- **WHEN** `ansible-inventory -i inventories/configure-vms/hosts --host master` and `--host rpi3` are evaluated
- **THEN** both hosts resolve `kube_public_hostname` to `platform.osgiliath.net` and `kube_public_tls_externally_managed` to `true`

### Requirement: Kubernetes API exposed on reverse_proxy port 443 without host port-forwarding
The `reverse_proxy` group configuration SHALL declare no `forwarding-to-kubernetes` (`6443 -> 443`) `port_forward_rules` entry and SHALL expose `{{ kube_public_hostname }}` on `:443` with ACME frontend TLS, verified upstream TLS against `/etc/ipa/ca.crt` (`upstream_hostname: "{{ kube_public_hostname }}"`), and `HTTPS/{{ kube_public_hostname }}` front-proxy client authentication.

#### Scenario: Kubernetes API uses the reverse-proxy HTTPS endpoint without legacy forwarding
- **WHEN** the `configure-vms` inventory is evaluated and the Kubernetes endpoint is converged
- **THEN** `platform.osgiliath.net` is served on `:443` and no traffic uses the legacy `6443` forward

### Requirement: Kubernetes API client identity translation and streaming
The Kubernetes vhost SHALL validate client `kubeclusteradm` mTLS and translate its identity to `X-Remote-*` with Bearer-token fallback. It SHALL support WebSocket/SPDY upgrades with `proxy_streaming` enabled explicitly or through the role default, rendering HTTP/1.1 `Upgrade $http_upgrade` and `Connection $proxy_connection` headers.

#### Scenario: Kubernetes vhost renders the streaming contract
- **WHEN** the Kubernetes vhost declaration is rendered with streaming enabled
- **THEN** its location contains HTTP/1.1 and the upgrade headers without referencing `$connection_upgrade`

#### Scenario: Authenticated kubectl and streaming subresources work over https://platform.osgiliath.net
- **WHEN** a client executes `kubectl get nodes`, `kubectl logs`, or `kubectl exec` using `/home/kubecreds/platform.osgiliath.net.kubeconfig`
- **THEN** the connection succeeds over `:443` with a publicly trusted Let's Encrypt server certificate and no traffic uses port `6443`

#### Scenario: Unauthenticated probe to https://platform.osgiliath.net is rejected at proxy edge
- **WHEN** an external client sends an unauthenticated request to `https://platform.osgiliath.net/version`
- **THEN** `nginx-proxy` returns HTTP `401` without forwarding the request to `kube-apiserver`

#### Scenario: Sibling endpoints idm and cockpit remain healthy
- **WHEN** `osgiliath-configure.yml` converges `kube_master`, `reverse_proxy`, and `cockpit`
- **THEN** `https://idm.osgiliath.net`, `https://infra.osgiliath.net`, and `https://platform.osgiliath.net` all serve verified HTTPS responses simultaneously

### Requirement: User-journey documentation reflects reverse-proxy Kubernetes access
Platform documentation under `src/site/asciidoc/user/` SHALL document accessing Kubernetes via `https://platform.<domain>` and the generated `<public_hostname>.kubeconfig` (replacing `:6443` host port-forwarding), contain zero personal details or local home paths, and pass `./mvnw site`.

#### Scenario: Documentation builds cleanly with sanitized placeholders
- **WHEN** `/update-platform-docs` and `./mvnw site` run after the documentation updates
- **THEN** auto-generated markers are balanced, no personal details exist under `src/site/asciidoc/`, all cross-references resolve, and `./mvnw site` exits `0`
