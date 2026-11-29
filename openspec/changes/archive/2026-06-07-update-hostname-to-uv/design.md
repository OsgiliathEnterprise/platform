## Context

The `tcharl.ansible_hostname` role currently uses Poetry for Python dependency management with `[tool.poetry]` in `pyproject.toml`, `poetry.lock`, and `tox.ini` invoking `poetry install`, `poetry lock`, and `poetry export`. CI is on GitHub Actions with three jobs in `molecule.yml`: requirements, lint, and test (podman driver). The `galaxy.yml` workflow uses `robertdebock/galaxy-action` (containerized, unchanged). The `requirements2png.yml` workflow is unrelated to Python tooling.

The role uses podman for molecule tests. There is no Travis CI.

## Goals / Non-Goals

**Goals:**
- Replace Poetry with `uv` for dependency management, locking, exporting, and building
- Update `molecule.yml` GitHub Actions workflow to use `uv tool run` for Python tooling
- Maintain identical dependency sets (no version changes to role dependencies)
- Ensure tox-based test workflow functional with podman driver
- Pin `basepython = python3.13` in tox to prevent interpreter mismatch

**Non-Goals:**
- Changing the Ansible role's functionality or behavior
- Migrating other roles in the platform
- Upgrading Python version requirements
- Changing molecule driver (podman stays)
- Modifying `galaxy.yml` (containerized action) or `requirements2png.yml`

## Decisions

1. **PEP 621 with hatchling build backend**: Convert `pyproject.toml` from `[tool.poetry]` to standard `[project]` metadata, `[dependency-groups]` for dev dependencies, and `hatchling` as build backend with `[tool.hatch.build.targets]` for role content inclusion (defaults, handlers, meta, tasks, vars).

2. **`requirements-uv.txt` replaces `requirements-poetry.txt`**: Contains just `uv`. Used as bootstrap dependency in tox `deps`.

3. **Command mapping**:
   - `poetry lock` → `uv lock`
   - `poetry export -f requirements.txt --without-hashes -o requirements.txt` → `uv export --format requirements.txt --no-dev --no-hashes --output-file requirements.txt`
   - `poetry export -f requirements.txt --with dev --without-hashes -o requirements-dev.txt` → `uv export --format requirements.txt --all-groups --no-hashes --output-file requirements-dev.txt`
   - `poetry build` → `uv build`
   - `poetry install --no-root` → removed (not needed)

4. **GitHub Actions CI uses `uv tool run`**:
   - `uv tool run --python 3.13 --from ansible-core ansible-galaxy ...` for galaxy operations
   - `uv tool run --python 3.13 --with tox tox -e lint` for linting
   - `sudo uv tool run --python 3.13 --with tox tox -e test-exec` for podman tests (sudo needed for podman)
   - CI continues to provision Python 3.13 via `actions/setup-python`

5. **Pin `basepython = python3.13` in `[testenv]`**: Prevents tox from selecting Python 3.14 which is incompatible with the resolved ansible-core version.

6. **Keep test job's `Show Podman info` step**: Useful diagnostic, no conflict with uv.

7. **Install uv with `sudo pip install uv` in test job**: Ensures uv is available system-wide for the subsequent `sudo uv tool run` command.

## Risks / Trade-offs

[Risk] `uv` lock file format differs from Poetry's → Mitigation: Full lock file replacement.

[Risk] CI test job uses `sudo tox -e test-exec` which may interact with `uv` → Mitigation: Use `sudo pip install uv` to ensure uv is available system-wide.

[Risk] `ansible-lint` version pin with platform marker needs care → Mitigation: Keep same marker syntax `ansible-lint==26.4.0 ; platform_system != 'Windows'`.

## Migration Plan

1. Update `pyproject.toml` to PEP 621 with `[project]`, `[dependency-groups]`, hatchling backend
2. Add `requirements-uv.txt` with `uv`
3. Add `basepython = python3.13` to `[testenv]` in tox.ini
4. Replace Poetry commands in tox.ini with `uv` equivalents
5. Generate `uv.lock`, `requirements.txt`, `requirements-dev.txt`
6. Update `.github/workflows/molecule.yml` (requirements, lint, test jobs)
7. Remove `poetry.lock` and `requirements-poetry.txt`
8. Verify locally with `tox -e pipdep,package` and `tox -e test-exec`

Rollback: Revert to previous commit if any test environment fails.
