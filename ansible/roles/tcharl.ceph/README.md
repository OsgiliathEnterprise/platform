# tcharl.ceph

Deploys a Ceph cluster exposing S3 (RGW) and NFS (Ganesha) mountpoints

## Usage

Add the role to a playbook:

```yaml
- hosts: all
  roles:
    - tcharl.ceph
```

Or install from Galaxy:

```bash
ansible-galaxy role install tcharl.ceph
```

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
