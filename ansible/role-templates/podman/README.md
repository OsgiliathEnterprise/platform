# {{ namespace }}.{{ name }}

{{ description }}

## Usage

Add the role to a playbook:

```yaml
- hosts: all
  roles:
    - {{ namespace }}.{{ name }}
```

Or install from Galaxy:

```bash
ansible-galaxy role install {{ namespace }}.{{ name }}
```

## Testing

Tests run through molecule + tox on the single `default` scenario (podman driver, privileged systemd container):

```bash
# Full cycle
uv tool run --python 3.13 --with tox tox -e destroy
uv tool run --python 3.13 --with tox tox -e converge
uv tool run --python 3.13 --with tox tox -e verify
```

On GitHub Actions the CI installs podman and runs `tox -e test-exec` with `CI=true`.

## Lint

```bash
uv tool run --python 3.13 --with tox tox -e lint
```
