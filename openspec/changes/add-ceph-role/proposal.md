# Proposal

## Why

The platform has no way to provision shared storage for its VM estates. Every role that needs a mountpoint today depends on external infrastructure. A `tcharl.ceph` role would let a developer bring up a self-contained Ceph cluster — with S3 (RADOS Gateway) and NFS (NFS-Ganesha) mountpoints — from a single role instantiation, using the same molecule-driven workflow as every other role in `ansible/roles/`.

## What Changes

- New Ansible role `roles/tcharl.ceph/`, instantiated from `role-templates/vm` via `create_role.py`, following sibling-role conventions (`galaxy.yml`, `requirements-standalone.yml`, molecule scenarios `default`/`kvm`/`parallels`, `AGENTS.md`, `README.md`).
- The role deploys a containerized Ceph cluster (Quay Reef images) by wrapping **ceph-ansible `stable-9.0`** obtained as a git checkout on `ANSIBLE_ROLES_PATH` (`ceph_origin: repository`, `ceph_repository: community`).
- OSD storage is created by the existing `tcharl.ansible_volumes` role: raw logical volumes declared through `lvm_groups` are translated into ceph-ansible's `lvm_volumes` (`data`/`data_vg`) contract, with an explicit-list escape hatch.
- S3 exposure via ceph-rgw on the gateway group, including role-managed S3 user creation (`radosgw-admin user create`) since ceph-ansible does not do this.
- NFS exposure via ceph-nfs (NFS-Ganesha) on the gateway group, using ceph-ansible's built-in FSAL-Ceph and FSAL-RGW exports (pseudo paths `/cephfile`, `/cephobject`).
- Molecule topology: 2 storage instances (mons/mgrs/osds) + 1 gateway instance (rgws/nfss/mdss), shrunken replica settings for small clusters, and verifier scenarios that prove health, S3 PUT/GET, and both NFS mounts.
- No changes to existing roles; `tcharl.ansible_volumes` is consumed as-is via its documented `lvm_groups` interface.

## Capabilities

### New Capabilities

- `ceph-storage-provisioning`: The platform can provision a Ceph cluster from a role instantiation and expose working S3 and NFS mountpoints, with OSDs backed by `tcharl.ansible_volumes`-managed logical volumes, verifiable through molecule.

### Modified Capabilities

(none — no existing capability's requirements change; `tcharl.ansible_volumes` is consumed through its existing interface)

## Impact

- **New code**: `ansible/roles/tcharl.ceph/**` (role defaults, tasks, molecule scenarios, molecule Vagrantfiles, verifier, CI/tox config per template).
- **Dependencies**: new external git dependency `ceph/ceph-ansible` (branch `stable-9.0`) declared in the role's `requirements-standalone.yml`/molecule prep; container images `quay.io/ceph/daemon` pulled at converge time (network required during molecule converge).
- **Resource footprint**: molecule adds 3 Fedora VMs per converge (2 storage, 1 gateway) with extra OSD disks — noticeably heavier than existing single-box role tests.
- **Known platform caveats** (documented, not blocking): ceph-ansible is in maintenance mode upstream (cephadm is the official installer); ceph-ansible officially supports Ubuntu/CentOS-family, not Fedora, so molecule boxes carry a supported override; OSDs-on-LVM-in-one-VG is a dev/test topology, not production Ceph practice.
