## 1. Convert pyproject.toml to PEP 621 with hatchling

- [x] 1.1 Replace `[tool.poetry]` metadata with `[project]` section (name, version, description, authors as list dict, license = "Apache-2.0", requires-python = ">3.13,<3.14", readme, classifiers)
- [x] 1.2 Replace `[tool.poetry.dependencies]` with `[project.dependencies]` (ansible, jmespath, netaddr)
- [x] 1.3 Replace `[tool.poetry.group.dev.dependencies]` with `[dependency-groups]` dev (flake8, yamllint, tox, pytest-testinfra, python-vagrant, molecule, molecule-plugins[vagrant], ansible-lint with platform marker)
- [x] 1.4 Add `[tool.uv]` section with `default-groups = "all"`
- [x] 1.5 Add `[build-system]` with hatchling backend and `[tool.hatch.build.targets]` for role content inclusion (defaults, files, handlers, meta, tasks, templates, vars)
- [x] 1.6 Remove `[tool.poetry.requires-plugins]` and poetry-specific package/include fields

## 2. Update tox.ini

- [x] 2.1 Add `basepython = python3.13` under `[testenv]`
- [x] 2.2 Update `testenv:pipdep` to use `-r requirements-uv.txt` as deps and `uv lock` + `uv export` commands
- [x] 2.3 Update `testenv:package` to use `-r requirements-uv.txt` as deps and `uv build` command

## 3. Create bootstrap and lock files

- [x] 3.1 Create `requirements-uv.txt` containing `uv`
- [x] 3.2 Remove `requirements-poetry.txt`
- [x] 3.3 Run `uv lock` to generate `uv.lock`
- [x] 3.4 Remove `poetry.lock`
- [x] 3.5 Generate `requirements.txt` with `uv export --format requirements.txt --no-dev --no-hashes --output-file requirements.txt`
- [x] 3.6 Generate `requirements-dev.txt` with `uv export --format requirements.txt --all-groups --no-hashes --output-file requirements-dev.txt`

## 4. Update GitHub Actions - molecule.yml (requirements job)

- [x] 4.1 Add `actions/setup-python` with Python 3.13
- [x] 4.2 Add `uv` installation step via `python -m pip install --upgrade uv`
- [x] 4.3 Replace `ansible-galaxy role install` with `uv tool run --python 3.13 --from ansible-core ansible-galaxy role install`
- [x] 4.4 Replace `ansible-galaxy collection install` with `uv tool run --python 3.13 --from ansible-core ansible-galaxy collection install`

## 5. Update GitHub Actions - molecule.yml (lint job)

- [x] 5.1 Add `actions/setup-python` with Python 3.13
- [x] 5.2 Replace apt/pip install steps with `uv` installation via `python -m pip install --upgrade uv`
- [x] 5.3 Replace direct `tox -e lint` with `uv tool run --python 3.13 --with tox tox -e lint`

## 6. Update GitHub Actions - molecule.yml (test job)

- [x] 6.1 Add `actions/setup-python` with Python 3.13
- [x] 6.2 Replace apt/pip install steps with `uv` installation via `python -m pip install --upgrade uv`
- [x] 6.3 Replace direct `tox -e test-exec` with `uv tool run --python 3.13 --with tox tox -e test-exec`

## 7. Update GitHub Actions - release-galaxy.yml

- [x] 7.1 Add `actions/setup-python` with Python 3.13
- [x] 7.2 Replace pip install steps with `uv` installation via `python -m pip install --upgrade uv`
- [x] 7.3 Replace `ansible-galaxy role import` with `uv tool run --python 3.13 --from ansible-core ansible-galaxy role import`

## 8. Update Travis CI - .travis.yml

- [x] 8.1 Replace `pip install wheel pyopenssl tox ansible` with `pip install uv`
- [x] 8.2 Replace `ansible-galaxy role install` with `uv tool run --python 3.13 --from ansible-core ansible-galaxy role install`
- [x] 8.3 Replace `ansible-galaxy collection install` with `uv tool run --python 3.13 --from ansible-core ansible-galaxy collection install`
- [x] 8.4 Replace `tox -e test-exec` with `uv tool run --python 3.13 --with tox tox -e test-exec`

## 9. Clean up and verify

- [x] 9.1 Verify `.gitignore` still covers `.poetry` (keep for safety)
- [x] 9.2 Add `dist/` to `.gitignore`
- [x] 9.3 Run `tox -e pipdep,package` locally to verify lock/export/build
- [x] 9.4 Run `tox -e lint` locally to verify linting works
