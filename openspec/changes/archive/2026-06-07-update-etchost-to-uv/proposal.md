## What

Migrate the `tcharl.etchost_append` Ansible role from Poetry to `uv` for Python dependency management, updating `pyproject.toml`, `tox.ini`, lock files, bootstrap files, GitHub Actions workflows, and Travis CI configuration.

## Why

The role currently uses Poetry (`poetry.lock`, `pyproject.toml` with `[tool.poetry]`, `tox.ini` with poetry commands, `requirements-poetry.txt` bootstrap file). Replacing with `uv` provides faster dependency resolution, a single unified tool, and consistency with other roles in the platform that have already migrated.

## Scope

**In scope:**
- Convert `pyproject.toml` to PEP 621 with hatchling build backend
- Update `tox.ini` to use `uv` commands for locking, exporting, and building
- Generate `uv.lock`, replace `poetry.lock`
- Replace `requirements-poetry.txt` with `requirements-uv.txt`
- Update GitHub Actions `molecule.yml` (requirements + lint jobs) to use `uv tool run`
- Update GitHub Actions `release-galaxy.yml` to use `uv` for ansible-galaxy operations
- Update Travis CI `.travis.yml` to use `uv` instead of pip for Python tooling
- Pin `basepython = python3.13` in tox

**Out of scope:**
- Changing the role's Ansible functionality
- Migrating the molecule driver (vagrant/libvirt stays)
- Changing Python version requirements
- Modifying `release-drafter.yml`
