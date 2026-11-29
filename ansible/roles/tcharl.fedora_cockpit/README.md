# tcharl.fedora_cockpit

Configure Fedora Cockpit to expose FreeIPA-protected https endpoint

## Usage

Add the role to a playbook:

```yaml
- hosts: all
  roles:
    - tcharl.fedora_cockpit
```

Or install from Galaxy:

```bash
ansible-galaxy role install tcharl.fedora_cockpit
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
