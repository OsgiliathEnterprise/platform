# Tasks

## 1. Scaffold, dependencies, and `ceph-ansible` plugin wiring

- [x] 1.1 Generate `ansible/roles/tcharl.ceph/` with `uv run --with jinja2 create_role.py --template vm --name ceph --namespace tcharl --description "Deploys a Ceph cluster exposing S3 (RGW) and NFS (Ganesha) mountpoints" --platform-name ceph.osgiliath.test --groups ceph --prepare` and verify the tree matches the vm template output
- [x] 1.2 Declare dependencies across `requirements-standalone.yml` (`ceph/ceph-ansible` pinned SHA + `tcharl.ansible_volumes`, `tcharl.ansible_securehost`, `tcharl.ansible_nameserver`, plus dev/molecule roles `tcharl.freeipa_server`, `tcharl.nfs_client`), `requirements-monorepo.yml` (`ceph/ceph-ansible` pinned SHA), `requirements-collections.yml` (`community.general`, `ansible.posix`, `community.crypto`, `freeipa.ansible_freeipa`, `openstack.config_template`, `ansible.utils`), and `pyproject.toml`/`requirements-dev.txt` (`boto3` for S3 verification, compatible `ansible-core`); verify `uv tool run --python 3.13 --with tox tox -e pipdep` and `tox -e dependency` exit 0
- [x] 1.3 Wire `ANSIBLE_ROLES_PATH`, `ANSIBLE_LIBRARY`, `ANSIBLE_MODULE_UTILS`, `ANSIBLE_FILTER_PLUGINS`, and `ANSIBLE_ACTION_PLUGINS` in `tox.ini` and `molecule/{default,kvm,parallels}/molecule.yml` so `ceph-ansible`'s roles, custom modules (`radosgw_user`, `ceph_pool`, `ceph_crush_rule`, `ceph_key`), and filters (`ips_in_ranges`) resolve automatically; verify `ansible-doc -t module radosgw_user` succeeds under the tox environment

## 2. 3-VM Molecule topology, IdM preparation, and `tcharl.ansible_volumes` OSD disks

- [ ] 2.1 Configure `molecule/{default,kvm,parallels}/molecule.yml` for the 3-VM ceiling: `idm.osgiliath.test` (`ipaservers`), `ceph-node-1.osgiliath.test` (`ceph`, `mons`, `mgrs`, `osds`, `mdss`, `rgws`, `nfss` + secondary OSD disk), and `ceph-node-2.osgiliath.test` (`ceph`, `mons`, `osds`, `ceph_nfs_consumers` + secondary OSD disk), with memory tuned for small laptops; verify `molecule syntax` passes on all three scenarios
- [x] 2.2 Implement `molecule/{default,kvm,parallels}/prepare.yml` to provision FreeIPA + DNS on `idm.osgiliath.test` (`tcharl.freeipa_server`, `tcharl.ansible_nameserver`) and enroll `ceph-node-1` and `ceph-node-2` via `tcharl.ansible_securehost` + `tcharl.ansible_nameserver`, and wire `tasks/requirements.yml` to run `tcharl.ansible_securehost` + `tcharl.ansible_nameserver` when `standalone_role | bool` and `tcharl.ansible_volumes` on `osds` when `manage_lvm | default(false) | bool`; verify `prepare` brings up FreeIPA and forward/reverse DNS for both Ceph nodes
- [x] 2.3 Define Molecule `converge.yml` DSL variables (`lvm_groups` with raw `ceph_osd: true` LVs on `ceph-node-{1,2}`, `ceph_s3_users`, and `ceph_exports` covering S3 bucket, S3 subbucket, CephFS NFS export, and RGW NFS export) and implement the `lvm_groups` → `lvm_volumes` + `crush_rules` translation and raw-LV assertion in `tasks/`; verify `tcharl.ansible_volumes` creates the raw OSD LVs on both nodes and rejects filesystem-bearing `ceph_osd: true` LVs, and document the `lvm_groups` OSD mapping in `README.md`

## 3. Cluster core (`mon`, `mgr`, `osd`, `mds`) via `ceph-ansible`

- [ ] 3.1 Populate `defaults/main.yml` and `vars/main.yml` with pinned `quay.io/ceph/ceph:v19.2.0` container defaults (`containerized_deployment: true`, `container_binary: podman`, `yes_i_know: true`, `dashboard_enabled: false`, deterministic `fsid` override support, small-cluster pool defaults `osd_pool_default_size: 2` / `min_size: 1`, bounded memory limits, and IdM variables `company_domain`, `company_realm_password`, `idm_group`); verify no daemon image tag resolves to `latest` and document core variables in `README.md`
- [x] 3.2 Implement phased cluster tasks (`tasks/bootstrap.yml`, `tasks/mons.yml`, `tasks/mgrs.yml`, `tasks/osds.yml`, `tasks/mdss.yml`) reusing `ceph-defaults`, `ceph-facts`, `ceph-validate`, `ceph-infra` (firewalld), `ceph-handler`, `ceph-container-engine`, `ceph-container-common`, `ceph-config`, `ceph-mon`, `ceph-mgr`, `ceph-osd`, and `ceph-mds` while preserving `run_once` group batching, plusTestinfra health/OSD assertions in `molecule/*/tests/test_default.py`; verify `converge-monorepo` brings both mons into quorum, mgr/mds active, and both OSDs `up`/`in`

## 4. IdM-governed S3 (`ceph-rgw`, FreeIPA CA TLS, `radosgw_user`, `ceph_exports` buckets & subbuckets)

- [ ] 4.1 Implement `tasks/idm-rgw-certificate.yml` (FreeIPA `HTTP/<gateway>` service principal, dedicated lightweight issuing CA + ACL, `ipacert` CSR enrollment gated by `x509_certificate_info`, combined PEM passed to `ceph-rgw`'s `radosgw_frontend_ssl_certificate` / `radosgw_frontend_ssl_certificate_data` + optional `ceph_rgw_ldap_enabled` override) and `tasks/rgws.yml` importing `ceph-rgw`; verify RGW listens over HTTPS with a certificate chaining to the FreeIPA CA
- [ ] 4.2 Implement `tasks/exports-s3.yml` creating `ceph_s3_users` via `ceph-ansible`'s `radosgw_user` module and provisioning `ceph_exports` (`type: s3`) standalone buckets and subbucket prefixes (`parent_bucket` + `prefix` + optional prefix policy), add Testinfra HTTPS SigV4 PUT/GET round-trip tests (validating TLS against `/etc/ipa/ca.crt`) in `molecule/*/tests/test_default.py`, and document `ceph_s3_users` and S3 `ceph_exports` in `README.md`; verify `verify-monorepo` passes S3 bucket and subbucket tests

## 5. IdM-governed NFS (`ceph-nfs`, Kerberos keytab, dynamic exports, `tcharl.nfs_client` consumption)

- [ ] 5.1 Implement `tasks/idm-nfs-kerberos.yml` (`nfs/<gateway>` principal via `ipaservice`, `/etc/krb5.keytab` enrollment, `idmap_conf_overrides` domain, and `/etc/krb5.conf` + `/etc/krb5.keytab` container mounts via `ceph_nfs_docker_extra_env`), `tasks/exports-nfs.yml` (pre-creating CephFS export directories, templating `/etc/ganesha/export.d/<export_name>.conf` + `INDEX.conf` for `backend: cephfs` and `backend: rgw` with `krb5p` or `insecure: true` `sys`), and `tasks/nfss.yml` importing `ceph-nfs` with `ceph_nfs_dynamic_exports: true`; verify `ceph-nfs` starts cleanly and exports the declared pseudo-paths
- [ ] 5.2 Add a `tcharl.nfs_client` play on `ceph-node-2.osgiliath.test` in `converge.yml` mounting the gateway's `ceph_exports` NFS pseudo-paths, add Testinfra remote-mount read/write persistence assertions on `ceph-node-2` in `molecule/*/tests/test_default.py`, and document NFS `ceph_exports` + `tcharl.nfs_client` integration in `README.md` and `AGENTS.md`; verify `verify-monorepo` passes all NFS mount and I/O tests

## 6. End-to-end integration, lint, and idempotence

- [x] 6.1 Run `uv tool run --python 3.13 --with tox tox -e lint` and resolve all `yamllint`, `flake8`, and `ansible-lint` findings across `ansible/roles/tcharl.ceph/`
- [ ] 6.2 Run the full Molecule lifecycle on the host hypervisor (`destroy` → `converge-monorepo` → `idempotence-monorepo` → `verify-monorepo` on `--scenario-name=parallels` on macOS) and verify all stages exit 0 within the 3-VM ceiling

## Workflow follow-up

- Run `/update-platform-docs` so `tcharl.ceph` and its variables appear in the auto-generated platform documentation catalogs.
- Archive `add-ceph-role` after review requirements are satisfied.
