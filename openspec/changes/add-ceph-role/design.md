# Design

## Context

The platform's roles are self-contained Ansible roles generated from `role-templates/vm` and tested with molecule + Vagrant on local hypervisors (VirtualBox/KVM/Parallels). Storage needs are currently external. Upstream Ceph provides two installers: cephadm (official, supports Reef 19.2/Reef 18.2) and ceph-ansible (maintenance mode, last active branch `stable-9.0` targeting Reef). There is no Galaxy collection of ceph-ansible; it ships as a Git repository of roles (`ceph-defaults`, `ceph-facts`, `ceph-handler`, `ceph-config`, `ceph-mon`, `ceph-mgr`, `ceph-osd`, `ceph-mds`, `ceph-rgw`, `ceph-nfs`, `ceph-client`, …) plus `site.yml.sample`. Verified contracts of `stable-9.0`:

- `ceph-osd` consumes `lvm_volumes: [{data, data_vg, wal?, db?, crush_device_class?}]` with `osd_auto_discovery: false`, `dmcrypt: false`, `devices: []`.
- `ceph-nfs` creates **two built-in exports** (no operator-defined export list): FSAL-Ceph at `ceph_nfs_ceph_pseudo_path` (default `/cephfile`, requires a MDS) and FSAL-RGW at `ceph_nfs_rgw_pseudo_path` (default `/cephobject`).
- `ceph-rgw` does not create S3 users; user creation must happen after the gateway is up.
- `ceph-defaults` leaves `containerized_deployment`, `ceph_origin`, `ceph_repository`, `fsid` unset/commented; several daemon roles default their docker image tag to `latest` unless pinned.
- `site.yml.sample` gates on an explicit `yes_i_know: true` acknowledgement of maintenance mode and imports, per daemon host group: `ceph-defaults` → `ceph-facts` → `ceph-handler` → `ceph-config` → daemon role.

`tcharl.ansible_volumes` manages LVM via `lvm_groups` → `lvnames` entries (`vgname`, `lvname`, `size`, `filesystem`, `mntp`, `mount`); a raw block LV is declared by omitting `filesystem`/`mntp`.

## Goals / Non-Goals

**Goals:**
- One role instantiation → cluster with quorum, OSDs up/in, S3 endpoint with usable keys, NFSv4 mounts at both pseudo paths.
- Operator declares OSD disks only once (in `lvm_groups`); the role derives the ceph-ansible `lvm_volumes` mapping.
- Deterministic, pinned deployment (release + image tags) suitable for molecule idempotence runs.

**Non-Goals:**
- Production-grade Ceph (network-separated cluster/public nets, dedicated WAL/DB devices, crush placement tuning, erasure coding).
- RBD block-image provisioning beyond what `ceph-client` offers, dashboards, RBAC, multi-cluster federation.
- Changes to `tcharl.ansible_volumes` or any existing role.

## Decisions

### D1: Wrap ceph-ansible roles from a git checkout (not cephadm, not vendoring)
`tasks/main.yml` imports the ceph-ansible roles in the `site.yml.sample` order; the checkout lands on `ANSIBLE_ROLES_PATH` via molecule prep (`vagrant role install`-style step and `requirements-standalone.yml`: `src: https://github.com/ceph/ceph-ansible`, `version: stable-9.0`, `type: git`). `group_vars` equivalents become role vars rendered from our `defaults/main.yml`.
- *Why not cephadm CLI orchestration from our tasks?* Re-implementing what ceph-ansible's 60+ roles already encode (facts, handlers, config generation, container launch) as ad-hoc `command:` tasks would be a bigger, more fragile surface than pinning a git ref.
- *Why not vendor the roles into the repo?* ~10 MB of upstream code in git, no license/ownership problem but a maintenance trap; a pinned SCM dependency is reviewable and reproducible. The platform already fetches Vagrant boxes and container images at converge time, so a network-backed dependency is consistent with the existing model.
- *Why not cephadm (the officially supported path)?* Rejected with operator awareness: cephadm from Ansible means shell-heavy orchestration, its own bootstrap/SSH-key model awkward inside molecule, and no declarative variable surface. The maintenance-mode risk is accepted (see Risks) and gated by `yes_i_know: true` in our `group_vars/all` equivalent.

### D2: Containerized deployment (`containerized_deployment: true`)
All Ceph daemons run as `quay.io/ceph/daemon:<pin>` containers. Avoids Fedora↔Ceph packaging problems entirely (the biggest platform-fit risk), matches ceph-ansible's recommended mode, and makes version pinning a single variable (`ceph_docker_image_tag`, set per-daemon too: `ceph_mon_container_image_tag` et al. via role vars). Bare-metal (`ceph_origin: distro`) is left as an operator option but not the default and not tested.

### D3: Topology — dedicated gateway host; two storage nodes
Molecule inventory: `ceph-storage-{1,2}` (groups `mons`, `mgrs`, `osds`, `mdss`) + `ceph-gateway-1` (groups `rgws`, `nfss`, and a `client` for verification helpers). Role ships group variables (`ceph_monitor_groups`, `ceph_mgr_groups`, `ceph_osd_groups`, `ceph_mds_groups`, `ceph_rgw_groups`, `ceph_nfs_groups`, `ceph_client_groups`) so real inventories can co-locate or split as desired.
- *Why not mon+osd+rgw+nfss co-located on both nodes?* Fewer VMs (cheaper test loop) but RGW/Ganesha daemons starve bluestore on small boxes and a single host failure takes both data and gateway; the platform's molecule matrices tolerate 3 boxes and the user accepted the footprint.
- Two storage nodes give `osd_pool_default_size=2` / `min_size=1` a meaningful setup and let the verifier prove quorum behavior; single-node Ceph would be a toy.

### D4: OSDs from `lvm_groups` via role-generated `lvm_volumes`
`defaults/main.yml` exposes `ceph_osd_lvm_volumes_source: lvm_groups`. When set, a `set_fact`/template step in `tasks/main.yml` maps, on each OSD host, every raw (filesystem-less) LV of `lvm_groups` on that host into `{data: <lvname>, data_vg: <vgname>}` entries and passes them to `ceph-osd`. `ceph_devices` stays `[]`, `osd_auto_discovery: false`. Operators can instead set `ceph_osd_lvm_volumes` (verbatim ceph-ansible format) to bypass the mapping.
- *Why not just pass `devices: ["/dev/vdb"]` to ceph-osd and skip `tcharl.ansible_volumes`?* The requirement is explicit volumes-role integration; letting two subsystems own the same disks (Vagrant provisioning disk vs. Ceph's own LVM handling) creates ambiguity for partitioning/idempotence.
- OSD LVs must be declared without `filesystem`/`mntp` in `lvm_groups`; the role validates that entries it maps are raw LVs and fails with a clear message if a mapped LV declares a filesystem.

### D5: S3 users created by the role after RGW is up
`ceph_s3_users: []` default; a post-RGW task runs `radosgw-admin user create` (idempotent: check `user list` first) for each entry and registers the keys as role facts for verifier consumption. ceph-ansible provides no hook for this; `ceph-client`-style `keyrings` variables don't cover S3.

### D6: NFS via the two built-in exports, no custom export list
Use `ceph_nfs_enable_service: true`, `ceph_nfs_dynamic_exports` default, `ceph_nfs_ceph_pseudo_path: /cephfile` and `ceph_nfs_rgw_pseudo_path: /cephobject` (overridable), `copy_admin_key: true`, `rgw_client_name: client.rgw.<gateway>` as shipped by the role defaults. Custom multi-export trees are a non-goal (D Non-Goals).

### D7: Version/release pinning
`ceph_release: reef`, `ceph_origin: repository`, `ceph_repository: community`, `ceph_docker_image: quay.io/ceph/daemon`, `ceph_docker_image_tag: v19.2.0` (exact tag verified reachable at implementation time), and the per-daemon tag vars set from one role variable so nothing floats to `latest`. `fsid`: generated once (`generate_fsid`-style uuid, stored as a role var with operator override). TLS: `generate_certificate: true` for the dashboard; S3/NFS endpoints stay plaintext on the private network (documented).

### D8: Molecule specifics
Boxes stay Fedora (`fedora-cloud-44-virtualbox` default, parallels `bento/fedora-43`, KVM image per convention) because platform conventions require them; since Ceph's containers carry the userspace, host-distro mismatch only affects podman/systemd prerequisites (supported on Fedora 44). `TESTBOX` env override ships in the README as the escape hatch. Inventory vars pin `ansible_python_interpreter`, podman as container engine (`container_binary: podman` where needed), and a secondary Vagrant disk per storage node passed to `lvm_groups` (NVMe/VirtIO disk naming per hypervisor documented as an open question). Verifier: Python test suite (Testinfra + boto3 or `aws` CLI) asserting (1) `ceph -s` quorum + OSD up/in with a bounded-health-wait, (2) SigV4 PUT/GET round-trip with generated creds, (3) NFSv4 mount + write/read on both pseudo paths from the gateway and from a client-side check.

## Risks / Trade-offs

- **ceph-ansible is maintenance-mode upstream** (explicit `yes_i_know` gate) → Pin `stable-9.0` git SHA (not branch name) in requirements; document cephadm as the strategic path in `AGENTS.md`; keep our task surface thin (imports + vars) so migration cost stays contained.
- **Fedora hosts are not an upstream-supported ceph-ansible target** → containerized mode isolates userspace; if a host-package gap appears, the documented `TESTBOX` override to a supported box is the unblock, and role defaults keep `container_binary: podman` (native on Fedora).
- **`osd_pool_default_size=2` doesn't shrink pools ceph-ansible pre-creates** → verifier treats `HEALTH_WARN` (degraded PGs) as acceptable during warm-up; pool `size`/`min_size`/`pg_num` explicitly overridden in role vars for `.rgw`, `.cephfs` data/metadata pools; final acceptance is functional (S3/NFS round-trips), not `HEALTH_OK` alone.
- **Reef is EOL upstream** → accepted for test/dev scope; pinning makes drift visible; upgrade to Squid is a tracked follow-up, not a hidden debt.
- **OSD LVs share one VG/disk (bluestore on LV in one VG)** → acceptable dev/test topology; documented loudly in README as not-production, with `crush_device_class` support for future multi-disk layouts.
- **Molecule cost (3 VMs + images)** → keep a `converge-monorepo`-compatible fast path, document `parallel` provisioning, and allow a single-node "smoke" override (`OSD_COUNT=1`, gateway co-located on storage-1) for quick iterations without changing the default topology.
- **Disk device naming differs per hypervisor (vdb vs sdb)** → role derives device names from facts rather than hardcoding; verify per-scenario in implementation (see Open Questions).

## Migration Plan

Purely additive: create role from template → implement → molecule verify → land in `roles/`. Rollback = delete `ansible/roles/tcharl.ceph/`; no existing role or spec is modified, and the git checkout lands in the molecule/ephemeral roles dir, not the repo.

## Open Questions

- Exact Vagrant secondary-disk device naming per hypervisor (VirtualBox vs Parallels vs libvirt) for the OSD disk — resolve during scenario bring-up; device discovery via facts should make this a variable, not a code change.
- Whether `cephclient`-based verifier tests need the gateway in the `clients` group for keyring distribution, or a client-only container suffices — implementation detail, no contract impact.
