# Design

## Context

See `proposal.md` for motivation. Upstream `ceph/ceph-ansible` (`stable-9.0`, pinned at `3e582329b0433c8a91b3f69c7709714c7e5824a2`) is a repository of roles (`ceph-defaults`, `ceph-facts`, `ceph-validate`, `ceph-infra`, `ceph-handler`, `ceph-container-engine`, `ceph-container-common`, `ceph-config`, `ceph-mon`, `ceph-mgr`, `ceph-osd`, `ceph-mds`, `ceph-rgw`, `ceph-nfs`, `ceph-client`) plus custom modules in `library/` (`radosgw_user`, `ceph_pool`, `ceph_crush_rule`, `ceph_key`, `ceph_key_info`, `ceph_config`, `ceph_fs`, `ceph_volume`), `module_utils/`, and `plugins/` (`ips_in_ranges` filter, `config_template` usage). Key upstream contracts verified against `stable-9.0`:

- `ansible.cfg` in `ceph-ansible` mounts `./roles`, `./library`, `./module_utils`, `./plugins/filter`, and `./plugins/actions`, and `ceph-nfs`/`ceph-config` require the `openstack.config_template` collection.
- `ceph-osd` consumes `lvm_volumes: [{data, data_vg, wal?, db?, crush_device_class?}]` alongside `crush_rule_config: true` and `crush_rules: [{name, root, type, class, default}]`.
- `ceph-rgw` writes `radosgw_frontend_ssl_certificate_data` to `radosgw_frontend_ssl_certificate` (`roles/ceph-rgw/tasks/common.yml`), supports `rgw_create_pools` with `rule_name`, and ships `radosgw_user` (`library/radosgw_user.py`), which executes `radosgw-admin` inside the Ceph container via `CEPH_CONTAINER_IMAGE` and `CEPH_CONTAINER_BINARY`.
- `ceph-nfs` renders `/etc/ganesha/ganesha.conf` with `%include /etc/ganesha/export.d/INDEX.conf` when `ceph_nfs_dynamic_exports: true`, merges `idmap_conf_overrides` into `/etc/ganesha/idmap.conf`, and injects `ceph_nfs_docker_extra_env` into the `podman run` invocation of `ceph-nfs@.service`. Note `ceph-nfs/defaults/main.yml` defaults `ceph_docker_image: "ceph/daemon"` and `ceph_docker_image_tag: latest`, which must be overridden explicitly.
- Several `ceph-ansible` roles (`ceph-mon`, `ceph-rgw`, `ceph-nfs`, `ceph-facts`) contain `run_once: true` tasks; wrapping a daemon role with `import_role` + `when: <group> in group_names` in an `all`-hosts play causes `run_once` to evaluate on `ansible_play_batch[0]` and skip key registration when `batch[0]` is not in `<group>`.

Platform context:
- `tcharl.ansible_volumes` creates VGs and LVs from `lvm_groups[].lvmetanames[]` (`vgname`, `disks`, `lvname`, `size`, `create: true`; omitting `filesystem`/`mntp` leaves a raw block LV).
- Every platform service is governed by FreeIPA (`idm_group: ipaservers`, `company_domain`, `company_realm_password`): host join + DNS via `tcharl.ansible_securehost` and `tcharl.ansible_nameserver`, lightweight-CA service certs via the `tcharl.fedora_cockpit` pattern (`freeipa.ansible_freeipa.ipaservice` + `ipacert`), Kerberized NFS principals/keytabs via `tcharl.nfs_server`, and FreeIPA automount maps (`ipaautomountmap`/`ipaautomountkey` + `autofs`) via `tcharl.nfs_client`.

## Goals / Non-Goals

**Goals:**
- Maximum unmodified reuse of `ceph-ansible` roles, modules, templates, and firewall logic, plus `tcharl.ansible_volumes` for OSD LV creation.
- Mandatory FreeIPA/IdM integration (DNS, host enrollment, IdM-signed RGW HTTPS, Kerberized NFS-Ganesha + `tcharl.nfs_client` interoperability) with no dead "non-IdM" branches.
- Host-decorrelated `ceph_exports` DSL supporting S3 buckets, S3 subbuckets (prefixes + optional scoped bucket/user policies), and dedicated NFSv4 exports (`FSAL_CEPH` or `FSAL_RGW`), with optional `ceph_class` / `storage_class` tiering.
- 3-VM maximum Molecule topology across `parallels`, `kvm`, and `default`.

**Non-Goals:**
- Multi-site RGW federation, erasure-coded pools, RBD mirroring, or Prometheus/Grafana monitoring stack (`dashboard_enabled: false` by default).
- Non-IdM standalone operation (IdM is a hard platform invariant for this role).
- Modifying `tcharl.ansible_volumes`, `tcharl.ansible_securehost`, `tcharl.ansible_nameserver`, `tcharl.nfs_server`, or `tcharl.nfs_client`.

## Decisions

### D1: Reuse `ceph-ansible` roles, library modules, and plugins directly via Ansible search paths
`requirements-standalone.yml` and `requirements-monorepo.yml` install `ceph/ceph-ansible` (pinned commit `3e582329b0433c8a91b3f69c7709714c7e5824a2`) into the galaxy roles directory (`ceph-ansible/`). `tox.ini` and `molecule/*/molecule.yml` append `ceph-ansible/roles` to `ANSIBLE_ROLES_PATH`, `ceph-ansible/library` to `ANSIBLE_LIBRARY`, `ceph-ansible/module_utils` to `ANSIBLE_MODULE_UTILS`, `ceph-ansible/plugins/filter` to `ANSIBLE_FILTER_PLUGINS`, and `ceph-ansible/plugins/actions` to `ANSIBLE_ACTION_PLUGINS`, and `requirements-collections.yml` includes `openstack.config_template`.
- *Why not vendor or rewrite tasks in shell/cephadm?* Reusing `ceph-ansible`'s own `radosgw_user`, `ceph_pool`, `ceph_crush_rule`, `ceph_key`, `ceph-infra` firewall tasks, and `ganesha.conf.j2` avoids duplicating upstream container/keyring/systemd logic while keeping the Git pin reproducible.

### D2: Phased execution matching `site-container.yml.sample` to preserve `run_once` semantics
`tcharl.ceph` exposes clean task entrypoints (`tasks/bootstrap.yml`, `tasks/mons.yml`, `tasks/mgrs.yml`, `tasks/osds.yml`, `tasks/mdss.yml`, `tasks/rgws.yml`, `tasks/nfss.yml`, `tasks/exports.yml`) orchestrated in order, and playbooks (`converge.yml` / platform playbooks) target the respective Ceph daemon groups per phase (or invoke `tcharl.ceph` with `tasks_from:` per daemon group, with `tasks/main.yml` providing the full single-host/co-located flow when `ansible_play_hosts` matches).
- *Why not `import_role: ceph-rgw` with `when: rgws in group_names` inside a single `hosts: all` play?* In Ansible's linear strategy, `run_once: true` inside `ceph-rgw/tasks/common.yml` and `ceph-nfs/tasks/create_rgw_nfs_user.yml` evaluates `when:` only on `ansible_play_batch[0]`. Group-scoped plays (or `ceph-node-1` ordered first when co-located) guarantee `ansible_play_batch[0]` belongs to the active daemon group.

### D3: Containerized deployment on `quay.io/ceph/ceph:v19.2.0` with Podman
`containerized_deployment: true`, `container_binary: podman`, `ceph_origin: repository`, `ceph_repository: community`, `ceph_stable_release: squid` (or `reef` matching image pin; `v19.2.0` / `v18.2.4` verified at implementation so `ceph_release_num` and container CLI match), `ceph_docker_registry: quay.io`, `ceph_docker_image: ceph/ceph`, `ceph_docker_image_tag: v19.2.0` set in role vars so `ceph-nfs`'s role-default `ceph/daemon:latest` is overridden everywhere. `dashboard_enabled: false` avoids requiring a `monitoring` group and Grafana/Prometheus containers on 2–3 GB VMs.

### D4: 3-VM Molecule topology (`idm` + `ceph-node-1` + `ceph-node-2`)
To stay strictly within **3 VMs** while proving FreeIPA governance, 2-node OSD replication, RGW S3 HTTPS, and remote `tcharl.nfs_client` mounts:
1. `idm.osgiliath.test` (`ipaservers`): FreeIPA server + Bind DNS (`tcharl.freeipa_server` + `tcharl.ansible_nameserver`).
2. `ceph-node-1.osgiliath.test` (`ceph`, `mons`, `mgrs`, `osds`, `mdss`, `rgws`, `nfss`): storage node 1 + gateway daemons, with secondary disk (`/dev/sdb` on Parallels/VirtualBox, `/dev/vdb` on KVM).
3. `ceph-node-2.osgiliath.test` (`ceph`, `mons`, `osds`, `ceph_nfs_consumers`): storage node 2 + remote NFS/S3 client verifier, with secondary disk.
Small-cluster pool defaults (`osd_pool_default_size: 2`, `osd_pool_default_min_size: 1`, `osd_pool_default_pg_num: 8`) let 2 OSD hosts reach `active+clean` PGs without manual pool edits.

### D5: `tcharl.ansible_volumes` → `ceph-osd` translation + optional `ceph_class`
Storage hosts run `tcharl.ansible_volumes` (`tasks/requirements.yml` when `osd_group_name in group_names` and `manage_lvm | default(false) | bool`) over `lvm_groups`. `tcharl.ceph` inspects `lvm_groups[].lvmetanames[]` (and `lvnames[]` if present) for entries with `ceph_osd | default(false) | bool`:
- Asserts each `ceph_osd: true` entry defines no `filesystem` (other than `'None'`) and no `mntp`, failing fast with a descriptive assertion message otherwise.
- Synthesizes `lvm_volumes: [{data: lvname, data_vg: vgname, crush_device_class: ceph_class | omit}]` (unless `ceph_osd_lvm_volumes` is explicitly set by the operator).
- When any `ceph_osd: true` entry sets `ceph_class`, enables `crush_rule_config: true` and populates `crush_rules` for `ceph-osd`'s `ceph_crush_rule` module.

### D6: Decorrelated `ceph_exports` DSL for S3 buckets/subbuckets and dedicated NFS exports
Operators declare `ceph_s3_users` and `ceph_exports` at cluster scope without referencing hosts or LVs:
- **S3 users (`ceph_s3_users`)**: Created idempotently via `ceph-ansible`'s `radosgw_user` module (`uid`, `display_name`, `email?`, `access_key?`, `secret_key?`); resulting credentials are stored in a host fact dictionary `ceph_s3_user_credentials[uid]` (`no_log: "{{ secure_logs }}"`).
- **S3 exports (`type: s3`)**:
  - Standalone bucket (`export_name`, `s3_user`, optional `storage_class`): creates bucket `export_name` owned by `s3_user` via SigV4 S3 API (`boto3` / `amazon.aws` or Python `botocore` against the IdM-trusted RGW HTTPS endpoint), applying `LocationConstraint` (`default:<storage_class>`) if `storage_class` is set.
  - Subbucket (`export_name`, `parent_bucket`, `prefix`, `s3_user`, optional `scoped_Bucket_policy`): ensures `parent_bucket` exists, creates the normalized `<prefix>/` folder marker object idempotently (`head_object` check before `put_object`), and optionally attaches an S3 bucket policy granting `s3_user` prefix-scoped access (`arn:aws:s3:::<parent_bucket>/<prefix>/*`).
- **NFS exports (`type: nfs`)**:
  - Enables `ceph_nfs_dynamic_exports: true` in `ceph-nfs` so `/etc/ganesha/ganesha.conf` includes `/etc/ganesha/export.d/INDEX.conf`.
  - For `backend: cephfs` (default): mounts CephFS ephemerally on `mons[0]`/`mdss[0]` (or uses `ceph fs subvolume` / admin mount) to ensure the export directory `/exports/<export_name>` exists (and sets `ceph.dir.layout.pool` xattr if `storage_class` is specified), then renders `/etc/ganesha/export.d/<export_name>.conf` with a unique deterministic `Export_Id`, `Path = "/exports/<export_name>"`, `Pseudo = "{{ item.pseudo_path | default('/' ~ item.export_name) }}"`, `FSAL { Name = CEPH; User_Id = "admin"; }`, and `SecType = "{{ 'sys' if (item.insecure | default(false) | bool) else 'krb5,krb5i,krb5p' }}"`.
  - For `backend: rgw`: ensures the backing `s3_bucket` exists and renders `/etc/ganesha/export.d/<export_name>.conf` with `Path = "/{{ item.s3_bucket | default(item.export_name) }}"`, `Pseudo`, and `FSAL { Name = RGW; User_Id = ...; Access_Key_Id = ...; Secret_Access_Key = ...; }`.
  - Renders `/etc/ganesha/export.d/INDEX.conf` with `%include` lines for all managed export files and notifies `Restart ceph nfss` when any export file changes.

### D7: Mandatory IdM governance (`securehost`, `nameserver`, RGW TLS, Ganesha `krb5p`, `nfs_client`)
1. **Enrollment & DNS**: When `standalone_role | bool`, `tasks/requirements.yml` runs `tcharl.ansible_securehost` and `tcharl.ansible_nameserver` on Ceph hosts; in Molecule (`standalone_role: false`), `prepare.yml` enrolls `idm`, `ceph-node-1`, and `ceph-node-2` (matching `tcharl.fedora_cockpit/molecule/*/prepare.yml`).
2. **RGW HTTPS Certificate from FreeIPA CA**: Before `ceph-rgw` runs on `rgws`, `tasks/idm-rgw-certificate.yml` follows the `tcharl.fedora_cockpit/tasks/idm-certificate.yml` pattern: creates principal `HTTP/<gateway_fqdn>` via `freeipa.ansible_freeipa.ipaservice`, ensures the dedicated lightweight issuing CA (`{{ ceph_idm_ca_name }}`, default `ceph-{{ company_domain | replace('.', '-') }}`) and CA ACL exist on `groups[idm_group][0]` using `community.general.krb_ticket`, requests a leaf certificate via `freeipa.ansible_freeipa.ipacert` gated by `community.crypto.x509_certificate_info` validity/issuer check, and passes the combined `leaf + intermediate + key` PEM into `ceph-rgw` via `radosgw_frontend_ssl_certificate: /etc/ceph/rgw-tls.pem`, `radosgw_frontend_ssl_certificate_data`, and `radosgw_frontend_options: "ssl_port={{ ceph_rgw_https_port }} ssl_certificate=/etc/ceph/rgw-tls.pem"`. Optional `ceph_rgw_ldap_enabled: false` wires FreeIPA LDAPS S3 authentication in `ceph_conf_overrides`.
3. **Kerberized NFS-Ganesha & `tcharl.nfs_client` compatibility**: Before `ceph-nfs` runs on `nfss`, `tasks/idm-nfs-kerberos.yml` mirrors `tcharl.nfs_server/tasks/nfs-server.yml`: creates `nfs/<gateway_fqdn>` via `freeipa.ansible_freeipa.ipaservice`, fetches `/etc/krb5.keytab` via `ipa-getkeytab` when missing/stale, sets `idmap_conf_overrides: { General: { Domain: "{{ company_domain }}" } }`, and sets `ceph_nfs_docker_extra_env: "-v /etc/krb5.conf:/etc/krb5.conf:ro -v /etc/krb5.keytab:/etc/krb5.keytab:ro"` so containerized `ganesha.nfsd` validates `krb5p` tickets and maps realm UIDs/GIDs. `tcharl.nfs_client` can then mount any `ceph_exports` `type: nfs` pseudo-path via FreeIPA automount maps (`sec=krb5p` by default, or `insecure: true` for `sys`).

## Risks / Trade-offs

- **3-VM memory pressure (`idm` + 2 Ceph nodes)** → Tune VM memory (`idm`: 2560 MB, `ceph-node-1`: 3072 MB, `ceph-node-2`: 2048 MB), set `dashboard_enabled: false`, cap `osd_memory_target: 1073741824` (1 GiB) and `ceph_rgw_docker_memory_limit: 1024m` in role defaults so all daemons fit comfortably on developer laptops.
- **2-monitor Ceph quorum requires both storage nodes online** → Acceptable and expected under the 3-VM ceiling (`idm` + 2 Ceph hosts); documented in `README.md` that production deployments use 3 monitors.
- **`ceph-ansible` maintenance mode & Ansible minor-version check** → `ceph-validate/tasks/check_system.yml` asserts `ansible_version.minor in [15..19]`; `pyproject.toml` pins a matching `ansible-core` in the role's uv/tox environment, and `yes_i_know: true` acknowledges maintenance mode.
- **Containerized Ganesha Kerberos + rpcbind/gssproxy requirements** → Bind-mounting `/etc/krb5.conf` and `/etc/krb5.keytab` into `ceph-nfs` and ensuring `rpcbind`/`nfs-utils` prerequisites on gateway hosts enables `FSAL_CEPH` + `krb5p`; Molecule verifies real `tcharl.nfs_client` mounts from `ceph-node-2` for both secure (`krb5p`) and `insecure: true` exports.
- **Hypervisor disk naming (`sdb` vs `vdb`)** → Molecule `prepare.yml` / host_vars discover or set the per-scenario secondary disk (`/dev/sdb` on Parallels/VirtualBox, `/dev/vdb` on KVM) cleanly in scenario inventory vars.

## Migration Plan

Additive role implementation under `ansible/roles/tcharl.ceph/`:
1. Wire dependencies, collections, and `ceph-ansible` plugin paths in `tox.ini` and `molecule/*/molecule.yml`.
2. Bring up the 3-VM Molecule topology (`idm`, `ceph-node-1`, `ceph-node-2`) with IdM enrollment and secondary disks.
3. Implement OSD LV translation, cluster core (`mon`/`mgr`/`osd`/`mds`), IdM RGW TLS + `ceph_exports` S3 buckets/subbuckets, and IdM Ganesha Kerberos + `ceph_exports` NFS dynamic exports.
4. Verify converge, idempotence, and Testinfra suite on the host hypervisor (`parallels` on macOS), then update platform docs via `/update-platform-docs`.
Rollback is removing or reverting `ansible/roles/tcharl.ceph/`; no sibling role is modified.
