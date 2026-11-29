# Tasks

## 1. Scaffold and dependency wiring

- [x] 1.1 Generate `ansible/roles/tcharl.ceph/` with `uv run --with jinja2 create_role.py --template vm --name ceph --namespace tcharl --description "Deploys a Ceph cluster exposing S3 (RGW) and NFS (Ganesha) mountpoints" --platform-name ceph.osgiliath.test --groups ceph --prepare` and verify the tree matches the vm template output (galaxy.yml, defaults, tasks, molecule scenarios default/kvm/parallels, tox/CI files, AGENTS.md, README.md)
- [ ] 1.2 Add the ceph-ansible git dependency (`src: https://github.com/ceph/ceph-ansible`, `version: stable-9.0`, `type: git`) to `requirements-standalone.yml` following the `tcharl.nfs_server` convention, and verify with `ansible-galaxy install -r requirements-standalone.yml -p <scratch dir>` that a checkout containing `roles/ceph-defaults` lands
- [ ] 1.3 Wire molecule prep so the ephemeral roles dir holds the ceph-ansible checkout and `ANSIBLE_ROLES_PATH` includes it; verify a `molecule converge` attempt fails on a *missing variable*, not on `the role 'ceph-defaults' was not found`

## 2. Molecule topology

- [ ] 2.1 Edit the three-scenario Vagrantfiles + `molecule.yml` to the design's topology — `ceph-storage-{1,2}` (mons/mgrs/osds/mdss groups) and `ceph-gateway-1` (rgws/nfss/clients groups) — with a secondary OSD disk per storage instance and per-hypervisor device naming derived from facts (resolve design Open Question 1 here); verify `vagrant status` in the ephemeral dir lists the three instances and the molecule inventory groups match the design
- [ ] 2.2 Declare `lvm_groups` in the storage group_vars (one VG per storage host over the secondary disk, one raw OSD LV without `filesystem`/`mntp`) and enable `manage_lvm: true`; verify a converge run on storage-1 reports `tcharl.ansible_volumes` creating the VG and LV with no filesystem task executed

## 3. Cluster core (mon/mgr) and import layer

- [ ] 3.1 Implement `defaults/main.yml` per design D7: `yes_i_know: true`, `containerized_deployment: true`, `ceph_origin: repository`, `ceph_repository: community`, `ceph_release: reef`, pinned `ceph_docker_image`/`ceph_docker_image_tag` plus per-daemon tag vars, fsid (generated default, operator override), derived `public_network`/`cluster_network`, `generate_certificate: true`, small-cluster pool defaults (`osd_pool_default_size: 2`, `osd_pool_default_min_size: 1`, reduced `pg_num` overrides for pre-created pools); verify with `ansible-playbook --syntax-check` plus a grep proving no image tag resolves to `latest`, and document every new variable in the README variable table
- [ ] 3.2 Implement `tasks/main.yml` importing ceph-ansible roles in `site.yml.sample` order (ceph-defaults → ceph-facts → ceph-handler → ceph-config → ceph-mon → ceph-mgr, daemon imports gated on group membership via `ceph_monitor_groups`/`ceph_mgr_groups`-style variables); verify `molecule converge` brings mons to quorum (`ceph quorum_status` reports both mons, `ceph -s` shows mgr active) on the 3-VM topology
- [ ] 3.3 Add the molecule verifier health test (`ceph -s` quorum + mgr active with a bounded wait loop tolerating HEALTH_WARN during warm-up); verify `molecule verify` passes this test on the converged instance

## 4. OSD storage via the volumes role

- [ ] 4.1 Implement the `lvm_groups` → ceph-ansible `lvm_volumes` translation in `tasks/main.yml` (`ceph_osd_lvm_volumes_source: lvm_groups`): map each raw LV on the host to `{data, data_vg}`, fail with a clear message if a mapped LV declares a filesystem, and support the verbatim `ceph_osd_lvm_volumes` override (design D4) with `osd_auto_discovery: false`, `devices: []`, `dmcrypt: false`; verify convergence creates one OSD per declared LV on the logical volume (`ceph osd tree` shows the OSD, `ceph-volume lvm list` shows the LV) and document both variables in the README
- [ ] 4.2 Add verifier assertions that all expected OSDs are `up` and `in` and that OSD LVs carry no filesystem; verify `molecule verify` passes and `molecule idempotence` on the full stack reports no changed tasks for storage hosts

## 5. S3 (RADOS Gateway)

- [ ] 5.1 Add the RGW daemon import (ceph-defaults/facts/handler/config → ceph-rgw) gated on `ceph_rgw_groups`, and the role-managed S3 user creation post-task per design D5 (idempotent `radosgw-admin user create` over `ceph_s3_users: []`, keys registered as facts, no-op when the list is empty); verify a converge with one configured user creates it (`radosgw-admin user ls` contains it, re-running creates no duplicate) and document the S3 variable set and credential retrieval in the README
- [ ] 5.2 Add the S3 verifier test: SigV4-signed PUT then GET round-trip against the gateway endpoint using the created user's keys, asserting byte equality; verify `molecule verify` passes it on the converged topology

## 6. NFS (NFS-Ganesha)

- [ ] 6.1 Add the NFS daemon import (ceph-defaults/facts/handler/config → ceph-nfs) gated on `ceph_nfs_groups`, with defaults `ceph_nfs_enable_service: true`, `ceph_nfs_ceph_pseudo_path: /cephfile`, `ceph_nfs_rgw_pseudo_path: /cephobject`, `copy_admin_key: true`, and the MDS co-located on storage (design D6); verify converge starts ganesha (`systemctl status nfs-ganesha` / `rpcinfo` shows the service) and document the two pseudo paths and mount commands in the README
- [ ] 6.2 Add NFS verifier tests mounting both pseudo paths via NFSv4 from the gateway host and writing/reading a file on each; verify `molecule verify` passes them

## 7. Integration and role documentation

- [ ] 7.1 Run the full role loop on macOS — `uv tool run --python 3.13 --with tox tox -e converge-monorepo -- --scenario-name=parallels`, then `idempotence-monorepo`, then `verify-monorepo` — and resolve any failures; verify all three exit 0 with the complete verifier suite (health, OSDs, S3 round-trip, both NFS mounts) passing
- [ ] 7.2 Finalize `README.md` (quick start for the 3-node topology, S3 + NFS usage examples, TESTBOX override, pinned-version policy) and `AGENTS.md` (role purpose, ceph-ansible maintenance-mode caveat + cephadm strategic note, dev/test topology warning) and verify a reader can run the documented converge/verify commands exactly as written

## Workflow follow-up

- Archive the change after the project's review requirements are satisfied.
- Run `/update-platform-docs` so the new role appears in the platform documentation catalogs.
