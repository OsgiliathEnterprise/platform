# Proposal

## Why

The platform has no replicated shared-storage backend for its VM and Kubernetes estates: roles that need shared storage today rely on single-node exports or external infrastructure. A `tcharl.ceph` role lets operators provision an IdM-governed, containerized Ceph cluster pooling logical volumes declared across multiple hosts via `tcharl.ansible_volumes` into resilient S3 buckets/subbuckets (RADOS Gateway over FreeIPA-issued HTTPS) and dedicated NFSv4 exports (NFS-Ganesha with FreeIPA Kerberos and `tcharl.nfs_client` automount compatibility), verified end-to-end in Molecule within a 3-VM budget.

## What Changes

- Complete the `ansible/roles/tcharl.ceph/` role (scaffolded from `role-templates/vm`), wrapping pinned upstream **ceph-ansible `stable-9.0`** (`3e582329b0433c8a91b3f69c7709714c7e5824a2`) and its bundled Ansible modules/plugins (`radosgw_user`, `ceph_pool`, `ceph_crush_rule`, `ceph_key`, `ips_in_ranges`) plus `openstack.config_template`.
- Pool raw logical volumes across storage hosts via `tcharl.ansible_volumes` (`lvm_groups[].lvmetanames[]` marked `ceph_osd: true`, optional `ceph_class`) and translate them into `ceph-osd`'s `lvm_volumes` (`data`, `data_vg`, `crush_device_class`) and `crush_rules` contracts.
- Introduce a cluster-level, host-decorrelated `ceph_exports` DSL alongside `ceph_s3_users`:
  - `type: s3`: creates RGW users via `ceph-ansible`'s `radosgw_user` module and provisions S3 buckets and subbucket prefixes (with optional bucket/subbucket scoping and storage class).
  - `type: nfs`: creates dedicated NFS-Ganesha dynamic export blocks (`/etc/ganesha/export.d/<export_name>.conf` via `ceph_nfs_dynamic_exports: true`) backed by either CephFS (`backend: cephfs`, pre-creating the backing directory) or an RGW bucket (`backend: rgw`) at operator-chosen `pseudo_path`s.
- Enforce mandatory FreeIPA/IdM governance across the role by bridging with existing platform roles:
  - Host enrollment and forward/reverse DNS via `tcharl.ansible_securehost` and `tcharl.ansible_nameserver`.
  - FreeIPA lightweight-CA TLS certificate issuance (`HTTP/<gateway_fqdn>`) wired into `ceph-rgw`'s native `radosgw_frontend_ssl_certificate` / `radosgw_frontend_ssl_certificate_data` (and optional FreeIPA LDAP S3 authentication via `ceph_conf_overrides`).
  - FreeIPA `nfs/<gateway_fqdn>` service principal + `/etc/krb5.keytab` (mirroring `tcharl.nfs_server`), `idmap_conf_overrides` (`Domain: {{ company_domain }}`), container krb5 bind-mounts via `ceph_nfs_docker_extra_env`, and per-export `krb5,krb5i,krb5p` security (with `insecure: true` fallback to `sys`) consumable unmodified by `tcharl.nfs_client`.
- Define a 3-VM Molecule topology across `default`, `kvm`, and `parallels` (`idm.osgiliath.test`, `ceph-node-1.osgiliath.test`, `ceph-node-2.osgiliath.test`) with secondary OSD disks, testing cluster quorum/OSDs, IdM-trusted HTTPS S3 bucket + subbucket round-trips, and `tcharl.nfs_client` NFSv4 mounts from `ceph-node-2`.

## Capabilities

### New Capabilities

- `ceph-storage-provisioning`: Provisions an IdM-governed Ceph cluster pooling `tcharl.ansible_volumes` logical volumes across hosts and exposing `ceph_exports`-declared S3 buckets/subbuckets over HTTPS and dedicated Kerberized NFSv4 exports consumable by `tcharl.nfs_client`.

### Modified Capabilities

(none — `tcharl.ansible_volumes`, `tcharl.ansible_securehost`, `tcharl.ansible_nameserver`, `tcharl.nfs_server`, and `tcharl.nfs_client` are consumed through their existing interfaces)

## Impact

- **Code**: `ansible/roles/tcharl.ceph/**` (`defaults/`, `vars/`, `tasks/`, `templates/`, `handlers/`, `requirements-*.yml`, `tox.ini`, `molecule/{default,kvm,parallels}/`, `README.md`, `AGENTS.md`).
- **Dependencies**:
  - External Git role repo `ceph/ceph-ansible` (`3e582329b0433c8a91b3f69c7709714c7e5824a2`) providing roles, `library/`, `module_utils/`, and `plugins/`.
  - Collections: `community.general`, `ansible.posix`, `community.crypto`, `freeipa.ansible_freeipa`, `openstack.config_template`, `ansible.utils`.
  - Sibling roles: `tcharl.ansible_volumes`, `tcharl.ansible_securehost`, `tcharl.ansible_nameserver`, plus `tcharl.freeipa_server` and `tcharl.nfs_client` in Molecule scenarios.
  - Container image `quay.io/ceph/ceph:v19.2.0` pulled at converge time.
- **Resource footprint**: Strictly bounded to **3 Molecule VMs** (`idm`, `ceph-node-1`, `ceph-node-2`), with OSDs on `ceph-node-{1,2}`, gateway (`rgws`, `nfss`, `mdss`, `mgrs`) on `ceph-node-1`, and remote NFS/S3 client verification from `ceph-node-2`.
