# {{ namespace }}.{{ name }} - Agent Instructions

## Inheritance

See [`../AGENTS.md`](../AGENTS.md) for shared monorepo rules and conventions.

## Role Purpose

TODO: describe what this role does.

## Dependencies

- **requirements.yml** - Role dependencies (galaxy roles).
- **requirements-collections.yml** - Collection dependencies.

## Molecule Topology

Single `default` scenario using the podman driver: a privileged container running `/sbin/init` with systemd, built from `molecule/common/Dockerfile.j2`.

## Execution

```bash
# Full cycle (single default scenario)
uv tool run --python 3.13 --with tox tox -e destroy
uv tool run --python 3.13 --with tox tox -e converge
# Can login to the container and inspect state here
uv tool run --python 3.13 --with tox tox -e verify
```

## Key Files

- `molecule/common/Dockerfile.j2` - Container image builder (systemd init)
- `molecule/default/converge.yml` - Main convergence playbook
- `molecule/default/tests/` - Testinfra verification tests
