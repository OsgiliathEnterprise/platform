# Spec Delta

## Purpose

Provisions a Ceph storage cluster from a single role instantiation and exposes it as working S3 and NFS mountpoints, with OSDs backed by logical volumes managed through the platform's existing volume-role interface.

## ADDED Requirements

### Requirement: Role instantiation conforms to platform conventions
The `tcharl.ceph` role SHALL be instantiated from `role-templates/vm` via `create_role.py` and carry the platform's standard role scaffolding (`galaxy.yml`, `requirements-standalone.yml`, molecule scenarios `default`/`kvm`/`parallels`, `AGENTS.md`, `README.md`).

#### Scenario: Role scaffolded from template
- **WHEN** the role is created with `create_role.py --template vm --name ceph`
- **THEN** the generated tree under `ansible/roles/tcharl.ceph/` matches the vm template's structure with platform-name, group, and box variables rendered

### Requirement: Cluster provisioning from a single role play
Applying the role to hosts assigned to its storage and gateway groups SHALL produce a reachable Ceph cluster whose monitors are in quorum and whose OSDs are `up` and `in`.

#### Scenario: Converged cluster reports health
- **WHEN** the role has converged on a molecule topology of two storage instances and one gateway instance
- **THEN** `ceph -s` reports monitor quorum and all expected OSDs up/in, and no daemon is in a crash-loop

#### Scenario: Ceph version and images are pinned
- **WHEN** the role converges without the operator overriding version variables
- **THEN** the deployed Ceph release and container image tags equal the role's declared pins (no floating `latest` image)

### Requirement: OSDs are backed by volume-role logical volumes
OSDs SHALL be created from raw logical volumes declared through `tcharl.ansible_volumes`' `lvm_groups` interface, and the role SHALL translate those declarations into the ceph-ansible `lvm_volumes` contract (`data`/`data_vg`) without requiring the operator to repeat volume group or logical volume names.

#### Scenario: Declared volumes become OSDs
- **WHEN** the operator declares one VG with one raw OSD LV per storage host via `lvm_groups`
- **THEN** each storage host creates its OSD on the corresponding logical volume and no filesystem is created on it

#### Scenario: Explicit volume list overrides the mapping
- **WHEN** the operator sets the explicit OSD-volume variable instead of relying on `lvm_groups`
- **THEN** the role passes that list verbatim to ceph-ansible and does not generate entries from `lvm_groups`

### Requirement: S3 endpoint is exposed with usable credentials
The role SHALL deploy the RADOS Gateway on gateway-group hosts and create configured S3 users, so that a client can authenticate and store and retrieve objects.

#### Scenario: Object round-trip via S3 API
- **WHEN** a client signs an S3 PUT followed by a GET using credentials of a role-configured user
- **THEN** the PUT succeeds and the GET returns the stored object bytes

#### Scenario: No S3 users configured
- **WHEN** the operator leaves the S3-user list empty
- **THEN** the gateway still serves the S3 endpoint and the role creates no users

### Requirement: NFS endpoints are exposed for file and object access
The role SHALL deploy NFS-Ganesha on gateway-group hosts exporting at least the CephFS-backed pseudo path and the RGW-backed pseudo path, mountable by an NFSv4 client.

#### Scenario: Both pseudo paths mount and write
- **WHEN** an NFS client mounts the CephFS-backed and the RGW-backed pseudo paths exported by the gateway
- **THEN** both mounts succeed and a file can be written and read back on each

### Requirement: Small-cluster topology support
The role SHALL default to a topology and data-placement settings that function with two storage nodes, including shrunken pool replica sizes and placement-group sizes, while remaining overridable by the operator.

#### Scenario: Two-node cluster reaches health
- **WHEN** the role converges with defaults on two storage hosts
- **THEN** pools are created with the role's small-cluster replica and pg settings and the cluster reaches a tolerable health state without manual pool edits

### Requirement: Molecule scenarios prove the contract
The role SHALL provide molecule scenarios for the platform's hypervisors whose verification includes cluster health, S3 object round-trip, and NFS mounts, and converge/idempotence runs SHALL pass.

#### Scenario: Verification suite passes
- **WHEN** `tox -e converge-monorepo` and `tox -e idempotence-monorepo` run for the role
- **THEN** convergence completes, the idempotence check reports no changes on replay, and the verifier asserts quorum, OSD up/in, S3 round-trip, and both NFS mounts
