## Context

The `tcharl.ansible_users` role uses Poetry for Python dependency management with `[tool.poetry]` in `pyproject.toml`, `poetry.lock`, and `tox.ini` invoking `poetry install`, `poetry lock`, and `poetry export`. CI consists of GitHub Actions with three jobs in `molecule.yml` (requirements, lint, test) plus a `release-galaxy.yml` workflow using pip for ansible-galaxy operations, and a Travis CI configuration using pip for tox and ansible with KVM-based molecule tests. The role uses the vagrant molecule driver, has KVM and parallels molecule scenarios, and has monorepo variants in tox.

## Goals / Non-Goals

**Goals:**
- Replace Poetry with `uv` for dependency management, locking, exporting, and building
- Update GitHub Actions workflows to use `uv tool run` for Python tooling
- Update Travis CI to use `uv tool run` for tox and ansible-galaxy
- Maintain identical dependency sets (no version changes to role dependencies)
- Ensure tox-based test workflow functional with vagrant and KVM drivers
- Pin `basepython = python3.13` in tox

**Non-Goals:**
- Changing the Ansible role's functionality or behavior
- Migrating other roles in the platform
- Modifying `release-drafter.yml`

## Decisions

1. **PEP 621 with hatchling build backend**: Convert `pyproject.toml` from `[tool.poetry]` to standard `[project]` metadata, `[dependency-groups]` for dev dependencies, and `hatchling` as build backend with `[tool.hatch.build.targets]` for role content inclusion (defaults, files, handlers, meta, tasks, templates, vars).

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
   - `uv tool run --python 3.13 --with tox tox -e test-exec` for test execution
   - `release-galaxy.yml` uses `uv tool run --python 3.13 --from ansible-core ansible-galaxy role import`
   - CI provisions Python 3.13 via `actions/setup-python`

5. **Travis CI uses `uv tool run`**:
   - Replace `pip install wheel pyopenssl tox ansible` with `pip install uv`
   - `uv tool run --python 3.13 --from ansible-core ansible-galaxy ...` for galaxy operations
   - `uv tool run --python 3.13 --with tox tox -e test-exec` for tox execution

6. **Pin `basepython = python3.13` in `[testenv]`**: Prevents tox from selecting Python 3.14 which is incompatible with the resolved ansible-core version.

## Risks / Trade-offs

[Risk] `uv` lock file format differs from Poetry's → Mitigation: Full lock file replacement.

[Risk] KVM container creation on Travis CI may behave differently → Mitigation: Only change Python tooling, keep molecule and KVM configuration unchanged.

[Risk] `ansible-lint` version pin with platform marker needs care → Mitigation: Keep same marker syntax `ansible-lint==26.4.0 ; platform_system != 'Windows'`.

## Migration Plan

1. Update `pyproject.toml` to PEP 621 with `[project]`, `[dependency-groups]`, hatchling backend
2. Add `requirements-uv.txt` with `uv`
3. Add `basepython = python3.13` to `[testenv]` in tox.ini
4. Replace Poetry commands in tox.ini with `uv` equivalents
5. Generate `uv.lock`, `requirements.txt`, `requirements-dev.txt`
6. Update `.github/workflows/molecule.yml` (requirements, lint, test jobs)
7. Update `.github/workflows/release-galaxy.yml` to use `uv`
8. Update `.travis.yml` to use `uv` for Python tooling
9. Remove `poetry.lock` and `requirements-poetry.txt`
10. Verify locally with `tox -e pipdep,package` and `tox -e lint`

Rollback: Revert to previous commit if any test environment fails.
