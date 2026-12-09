# Spec Delta

## Purpose

Provisions an IdM-governed Ceph storage cluster pooling logical volumes declared via `tcharl.ansible_volumes` across hosts and exposing host-decorrelated S3 buckets/subbuckets over HTTPS and dedicated Kerberized NFSv4 exports consumable by `tcharl.nfs_client`.

## ADDED Requirements

### Requirement: Role instantiation conforms to platform conventions
The `tcharl.ceph` role SHALL follow the platform's standard VM role layout (`galaxy.yml`, `requirements-standalone.yml`, `requirements-monorepo.yml`, `requirements-collections.yml`, Molecule scenarios `default`/`kvm`/`parallels`, `AGENTS.md`, `README.md`) and wire upstream `ceph-ansible` roles and plugins without vendoring them into git.

#### Scenario: Role structure and dependencies resolve
- **WHEN** `molecule dependency` runs for `tcharl.ceph`
- **THEN** `ceph-ansible` roles, modules, and required collections install cleanly without modifying tracked files

### Requirement: Cluster provisioning reaches quorum and active OSDs
Applying `tcharl.ceph` across storage and gateway groups SHALL deploy a containerized Ceph cluster with pinned container images whose monitors achieve quorum and whose OSDs report `up` and `in`.

#### Scenario: Converged cluster reports quorum and healthy OSDs
- **WHEN** `tcharl.ceph` converges on two storage nodes in Molecule
- **THEN** `ceph -s` reports monitor quorum, an active manager, and all declared OSDs `up` and `in`

#### Scenario: Ceph container images are deterministically pinned
- **WHEN** `tcharl.ceph` converges using default version variables
- **THEN** every running Ceph daemon container uses the role's pinned image tag and none uses `latest`

### Requirement: OSDs pool raw logical volumes from `tcharl.ansible_volumes`
`tcharl.ceph` SHALL invoke `tcharl.ansible_volumes` on OSD hosts when LVM management is enabled and translate `lvm_groups` logical volumes marked `ceph_osd: true` into `ceph-osd` `lvm_volumes` entries (with optional `ceph_class` CRUSH device class), failing fast if a marked LV declares a filesystem or mountpoint.

#### Scenario: Multi-host raw LVs join the Ceph cluster as OSDs
- **WHEN** two storage hosts each declare raw `ceph_osd: true` logical volumes in `lvm_groups`
- **THEN** `tcharl.ansible_volumes` creates the VGs and raw LVs and `tcharl.ceph` provisions one Ceph OSD per declared LV into the shared cluster

#### Scenario: Filesystem on an OSD LV is rejected
- **WHEN** an LV marked `ceph_osd: true` also specifies a `filesystem` or `mntp`
- **THEN** convergence fails during assertions with an explicit error before `ceph-osd` runs

#### Scenario: Explicit `ceph_osd_lvm_volumes` overrides automatic mapping
- **WHEN** the operator defines `ceph_osd_lvm_volumes` explicitly
- **THEN** `tcharl.ceph` passes that list verbatim to `ceph-osd` instead of deriving entries from `lvm_groups`

### Requirement: IdM governs host identity, RGW HTTPS, and NFS Kerberos
`tcharl.ceph` SHALL require FreeIPA/IdM governance: enrolling hosts and DNS via `tcharl.ansible_securehost` and `tcharl.ansible_nameserver`, issuing an IdM CA TLS certificate for the RADOS Gateway HTTPS endpoint, and provisioning an IdM `nfs/<gateway>` Kerberos principal, keytab, and NFSv4 ID-mapping domain for NFS-Ganesha.

#### Scenario: RGW serves HTTPS signed by the FreeIPA CA
- **WHEN** a client connects to the gateway's S3 HTTPS endpoint trusting the FreeIPA CA bundle
- **THEN** TLS handshake succeeds with a valid certificate matching the gateway FQDN

#### Scenario: NFS-Ganesha authenticates Kerberos clients in the IdM realm
- **WHEN** `tcharl.ceph` converges on an NFS gateway host
- **THEN** `/etc/krb5.keytab` contains a valid `nfs/<gateway>` principal, `/etc/ganesha/idmap.conf` sets the FreeIPA domain, and `ceph-nfs` serves NFSv4 with Kerberos security

### Requirement: Host-decorrelated S3 buckets and subbuckets via `ceph_exports`
`tcharl.ceph` SHALL create RGW users declared in `ceph_s3_users` and provision `type: s3` entries in `ceph_exports` as either standalone S3 buckets or subbucket prefixes under a `parent_bucket`, without requiring host or LV references in `ceph_exports`.

#### Scenario: S3 bucket and subbucket object round-trip over HTTPS
- **WHEN** `ceph_exports` declares a `type: s3` bucket and a `type: s3` subbucket (`parent_bucket` + `prefix`) and a client performs SigV4 PUT and GET over HTTPS
- **THEN** both the bucket and subbucket prefix exist and PUT/GET round-trips return identical bytes

### Requirement: Dedicated NFSv4 exports via `ceph_exports` consumable by `tcharl.nfs_client`
`tcharl.ceph` SHALL render a dedicated NFS-Ganesha dynamic export block for each `type: nfs` entry in `ceph_exports` (supporting `backend: cephfs` and `backend: rgw`, custom `pseudo_path`, and `krb5p` by default or `sys` when `insecure: true`) that `tcharl.nfs_client` can mount unmodified.

#### Scenario: Remote host mounts Ceph NFS export via `tcharl.nfs_client`
- **WHEN** `ceph_exports` declares `type: nfs` exports on the gateway and a second host applies `tcharl.nfs_client` targeting those `pseudo_path`s
- **THEN** FreeIPA automount maps mount the exports over NFSv4 and files written on the client persist in Ceph

### Requirement: 3-VM Molecule scenarios verify convergence and idempotence
`tcharl.ceph` SHALL provide Molecule scenarios (`parallels`, `kvm`, `default`) capped at 3 VMs (`idm`, `ceph-node-1`, `ceph-node-2`) whose convergence, idempotence, and Testinfra verification prove cluster health, IdM-trusted S3 HTTPS bucket/subbucket I/O, and remote `tcharl.nfs_client` mounts.

#### Scenario: Molecule converge, idempotence, and verify pass within 3 VMs
- **WHEN** `converge-monorepo`, `idempotence-monorepo`, and `verify-monorepo` run on the host OS scenario
- **THEN** at most 3 VMs are created, replay reports zero unexpected changes, and all cluster, S3 HTTPS, and NFSv4 verifier assertions pass
