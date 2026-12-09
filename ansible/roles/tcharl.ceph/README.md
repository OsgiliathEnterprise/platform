# tcharl.ceph

Deploys a Ceph cluster exposing S3 (RGW) and NFS (Ganesha) mountpoints

## Usage

This role is under development. The default entry point currently prepares
dependencies and OSD declarations; it does not deploy the Ceph daemons.
The experimental group-scoped daemon phases are shown in
`molecule/common/converge.yml`.
For the pinned upstream repository, Ansible Galaxy installs `ceph-mds` at
the `ceph-ansible` role root and the remaining roles under its nested
`ceph-ansible/roles` directory.

To run the preparation entry point:

```yaml
- hosts: all
  roles:
    - tcharl.ceph
```

Or install from Galaxy:

```bash
ansible-galaxy role install tcharl.ceph
```

### OSD logical volumes

On hosts in the `osds` inventory group, set `manage_lvm: true` and declare
raw logical volumes in `lvm_groups`. For example:

```yaml
manage_lvm: true
lvm_groups:
  - vgname: ceph_osds
    disks: [/dev/sdb]
    create: true
    lvmetanames:
      - lvname: osd_data
        size: 8G
        create: true
        ceph_osd: true
        ceph_class: hdd
```

Only select dedicated, expendable disks. Entries marked `ceph_osd: true`
must not define a filesystem, mountpoint, mount, or thin-pool metadata.
They are translated to upstream `lvm_volumes` entries; `ceph_class` is
optional. `lvnames` entries are also accepted, and an explicitly supplied
`ceph_osd_lvm_volumes` list overrides the derived list. Classes from all OSD
hosts produce cluster-wide rules named `ceph-<class>` unless `crush_rules` is
explicitly supplied. Translate all OSD hosts before collecting these rules.

### Cluster defaults

The container image defaults to `quay.io/ceph/ceph:v19.2.0`. Override
`ceph_image_registry`, `ceph_image_name`, and `ceph_image_tag` together when
using another verified image; do not use `latest`. Deployment uses Podman and
disables the dashboard. CephX keys use the `aes` format because the pinned
Ceph 19.2.0 image cannot decode ceph-ansible's `aes256k` format.
`ceph_public_network` defaults to the host's default
IPv4 subnet in CIDR prefix notation; set it explicitly when Ceph uses another
network. `ceph_fsid`
optionally fixes the cluster UUID;
otherwise upstream generates it and recovers it from an existing cluster.
An override that differs from the discovered cluster UUID fails before daemon
configuration rather than silently switching cluster identities.
The RGW address defaults to the host's default IPv4 address; set
`ceph_rgw_address` for another address, or configure the upstream
`radosgw_address`, `radosgw_address_block`, or `radosgw_interface` options.

The small-cluster defaults are `osd_pool_default_size: 2`,
`osd_pool_default_min_size: 1`, and `osd_pool_default_pg_num: 8`.
`ceph_osd_memory_target` defaults to 1 GiB and `ceph_rgw_memory_limit` to
`1024m`; `ceph_osd_memory_limit` defaults to `1536m`. Supply additional or overriding Ceph configuration sections through
`ceph_extra_conf_overrides`. Two monitors require both nodes for quorum; use
at least three monitors for production.

FreeIPA integration uses `company_domain`, `idm_group`, and the operator's
`company_realm_password`. Supply the password securely rather than committing
it to inventory.

The experimental `rgws.yml` phase enrolls an `HTTP/<gateway>` principal and
an HTTPS certificate from a dedicated FreeIPA lightweight CA. It listens on
`ceph_rgw_https_port` (default `8443`); clients must trust the FreeIPA CA
bundle and use the gateway's inventory FQDN. The issuing CA name defaults to
`ceph-<company-domain-with-hyphens>` and can be changed with `ceph_idm_ca_name`.
`ceph_certificate_renewal_days` controls when the certificate is renewed
(default 30 days). S3 user and bucket provisioning is not implemented yet.

## Testing

Tests run through molecule + tox. Pick the scenario matching the host OS:

| Host OS | Scenario (`--scenario-name`) | Provider |
|---------|------------------------------|----------|
| macOS | `parallels` | parallels |
| Linux | `kvm` | libvirt |
| Windows / portable | `default` | virtualbox |

```bash
# Full cycle (monorepo)
uv tool run --python 3.13 --with tox tox -e destroy -- --scenario-name=parallels
uv tool run --python 3.13 --with tox tox -e converge-monorepo -- --scenario-name=parallels
uv tool run --python 3.13 --with tox tox -e verify-monorepo -- --scenario-name=parallels
```

## Lint

```bash
uv tool run --python 3.13 --with tox tox -e lint
```
