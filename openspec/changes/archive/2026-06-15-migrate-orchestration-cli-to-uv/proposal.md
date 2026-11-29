## Why

The `tcharl.ansible_orchestration_cli` Ansible role currently uses Poetry for Python dependency management. Replacing with `uv` provides faster dependency resolution, a single unified tool, and consistency with other roles in the platform that have already migrated.

## What Changes

- Convert `pyproject.toml` from `[tool.poetry]` to PEP 621 `[project]` metadata with hatchling build backend
- Update `tox.ini` to use `uv` commands for locking, exporting, and building
- Generate `uv.lock`, replace `poetry.lock`
- Replace `requirements-poetry.txt` with `requirements-uv.txt`
- Update GitHub Actions `molecule.yml` (requirements, lint jobs) to use `uv tool run`
- Update GitHub Actions `release-galaxy.yml` to use `uv` for ansible-galaxy operations
- Update Travis CI `.travis.yml` to use `uv` for Python tooling
- Pin `basepython = python3.13` in tox

## Capabilities

### Modified Capabilities
- `uv-dependency-management`: Extend uv dependency management requirements to cover the `tcharl.ansible_orchestration_cli` role, including Python 3.13 pinning, KVM-based Travis CI migration, and release-galaxy workflow updates.

### New Capabilities

## Impact

- `ansible/roles/tcharl.ansible_orchestration_cli/pyproject.toml` — Poetry config replaced with PEP 621
- `ansible/roles/tcharl.ansible_orchestration_cli/tox.ini` — Poetry commands replaced with uv commands
- `ansible/roles/tcharl.ansible_orchestration_cli/poetry.lock` — removed, replaced by `uv.lock`
- `ansible/roles/tcharl.ansible_orchestration_cli/requirements-poetry.txt` — removed, replaced by `requirements-uv.txt`
- `ansible/roles/tcharl.ansible_orchestration_cli/.github/workflows/molecule.yml` — CI uses uv tool run
- `ansible/roles/tcharl.ansible_orchestration_cli/.github/workflows/release-galaxy.yml` — CI uses uv tool run
- `ansible/roles/tcharl.ansible_orchestration_cli/.travis.yml` — install and script steps use uv
