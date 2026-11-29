## Why

The `tcharl.ansible_localuser` role currently uses Poetry for Python dependency management, which is slow and adds unnecessary complexity. Migrating to `uv` (Astral's fast Python package manager) will significantly speed up dependency resolution, simplify the toolchain, and align with modern Python ecosystem best practices.

## What Changes

- Replace Poetry (`pyproject.toml` with `[tool.poetry]` config, `poetry.lock`) with `uv` (PEP 621 `[project]` + `[dependency-groups]`, `uv.lock`, hatchling build backend)
- Add `requirements-uv.txt` (containing `uv`) to replace `requirements-poetry.txt` as tox bootstrap
- Update `tox.ini` to use `uv lock`, `uv export`, `uv build` instead of Poetry commands
- Pin `basepython = python3.13` in tox to prevent Python interpreter mismatch
- Update GitHub Actions workflows to use `uv tool run` for all Python tooling (requirements, lint, test jobs)
- Regenerate `requirements.txt`, `requirements-dev.txt`, and `uv.lock`

## Capabilities

### New Capabilities
- `uv-dependency-management`: Use `uv` as the primary Python package manager for the ansible_localuser role, replacing Poetry for all dependency operations (lock, export, build) and CI/CD workflows.

### Modified Capabilities

## Impact

- **Files affected**: `ansible/roles/tcharl.ansible_localuser/pyproject.toml`, `poetry.lock` (replaced by `uv.lock`), `tox.ini`, `requirements-poetry.txt` (replaced by `requirements-uv.txt`), `requirements.txt`, `requirements-dev.txt`, `.github/workflows/molecule.yml`, `.github/workflows/release-galaxy.yml`
- **Dependencies**: Poetry removed, `uv` added
- **CI/CD**: All three GitHub Actions workflows (requirements, lint, test) updated to use `uv tool run`. No Travis CI (localuser uses podman, not KVM).
- **No breaking changes to role functionality**: The Ansible role behavior remains unchanged; only the development tooling is affected
