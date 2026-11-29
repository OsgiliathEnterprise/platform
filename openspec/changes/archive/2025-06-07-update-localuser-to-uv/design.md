## Context

The `tcharl.ansible_localuser` Ansible role currently uses Poetry for Python dependency management with `[tool.poetry]` in `pyproject.toml`, `poetry.lock`, and `tox.ini` invoking `poetry install`, `poetry lock`, and `poetry export`. CI is entirely on GitHub Actions with three jobs: requirements, lint, and test (podman driver).

The role uses podman for molecule tests, so CI runs fully on GitHub Actions. There is no Travis CI (KVM tests require VT-x runners which Travis provides but are not needed here).

## Goals / Non-Goals

**Goals:**
- Replace Poetry with `uv` for dependency management, locking, exporting, and building
- Update all GitHub Actions workflows to use `uv tool run` for Python tooling
- Maintain identical dependency sets (no version changes to role dependencies)
- Ensure tox-based test workflow functional with podman driver
- Pin `basepython = python3.13` in tox to prevent interpreter mismatch

**Non-Goals:**
- Changing the Ansible role's functionality or behavior
- Migrating other roles in the platform
- Upgrading Python version requirements
- Changing molecule driver (podman stays)

## Decisions

1. **PEP 621 with hatchling build backend**: Convert `pyproject.toml` from `[tool.poetry]` to standard `[project]` metadata, `[dependency-groups]` for dev dependencies, and `hatchling` as build backend with `[tool.hatch.build.targets]` for role content inclusion.

2. **`requirements-uv.txt` replaces `requirements-poetry.txt`**: Contains just `uv`. Used as bootstrap dependency in tox `deps` instead of the Poetry bootstrap file.

3. **Command mapping**:
   - `poetry lock` → `uv lock`
   - `poetry export -f requirements.txt --without-hashes -o requirements.txt` → `uv export --format requirements.txt --no-dev --no-hashes --output-file requirements.txt`
   - `poetry export -f requirements.txt --with dev --without-hashes -o requirements-dev.txt` → `uv export --format requirements.txt --all-groups --no-hashes --output-file requirements-dev.txt`
   - `poetry build` → `uv build`
   - `poetry install --no-root` → removed (not needed in this workflow)

4. **GitHub Actions CI uses `uv tool run`**:
   - `uv tool run --python 3.13 --from ansible-core ansible-galaxy ...` for galaxy operations (ansible-galaxy is provided by ansible-core, not the ansible meta-package)
   - `uv tool run --python 3.13 --with tox tox -e lint` for linting
   - `uv tool run --python 3.13 --with tox tox -e test-exec` for podman tests
   - CI continues to provision Python 3.13 via `actions/setup-python`; `uv` is not responsible for installing Python

5. **Pin `basepython = python3.13` in `[testenv]`**: Without this, tox with uv-backed envs may select Python 3.14 which is incompatible with the resolved ansible-core version.

6. **Keep CI job structure unchanged**: Same jobs, same responsibilities. Only the Python tooling bootstrap and command invocation style changes.

## Risks / Trade-offs

[Risk] `uv` lock file format differs from Poetry's → Mitigation: Full lock file replacement, no incremental migration needed.

[Risk] CI test job uses `sudo tox -e test-exec` which may interact with `uv` → Mitigation: Use `sudo uv tool run --python 3.13 --with tox tox -e test-exec` to preserve sudo context.

[Risk] Podman in CI may have permission issues with uv-managed envs → Mitigation: Keep `sudo` for tox execution in test job as it currently works.

[Risk] `ansible-lint` version pin with platform marker needs care → Mitigation: Keep same marker syntax `ansible-lint==26.4.0 ; platform_system != 'Windows'`.

## Migration Plan

1. Update `pyproject.toml` to PEP 621 with `[project]`, `[dependency-groups]`, hatchling backend
2. Add `requirements-uv.txt` with `uv`
3. Add `basepython = python3.13` to `[testenv]` in tox.ini
4. Replace Poetry commands in tox.ini with `uv` equivalents
5. Generate `uv.lock`, `requirements.txt`, `requirements-dev.txt`
6. Update `.github/workflows/molecule.yml` (requirements, lint, test jobs)
7. Update `.github/workflows/release-galaxy.yml`
8. Remove `poetry.lock` and `requirements-poetry.txt`
9. Verify locally with `tox -e pipdep,package` and `tox -e test-exec`

Rollback: Revert to previous commit if any test environment fails.
