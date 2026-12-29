# role-templates Specification

## Purpose

Defines the canonical role scaffolding templates (vm and podman variants) under `ansible/role-templates/` and the parameterized instantiation script that renders a new, lint-clean Ansible role from them.

## Requirements

### Requirement: Template directory layout and scenario sets

The repository SHALL contain two complete template variants at `ansible/role-templates/vm/` and `ansible/role-templates/podman/`. The vm variant SHALL define molecule scenarios `default` (vagrant driver, virtualbox provider), `kvm` (libvirt provider) and `parallels` (parallels provider), each with its own `molecule.yml`, `converge.yml`, `prepare.yml`, `ansible.cfg` and a `tests/` directory. The podman variant SHALL define a single molecule scenario `default` using the podman driver (privileged container, `/sbin/init` command, `systemd: True`) plus a shared `molecule/common/Dockerfile.j2`.

#### Scenario: vm template scenario inventory

- **WHEN** the files under `ansible/role-templates/vm/molecule/` are listed
- **THEN** scenarios `default`, `kvm` and `parallels` each contain `molecule.yml`, `converge.yml`, `prepare.yml`, `ansible.cfg` and a `tests/` directory, with providers virtualbox, libvirt and parallels respectively

#### Scenario: podman template scenario inventory

- **WHEN** the files under `ansible/role-templates/podman/molecule/` are listed
- **THEN** scenario `default` contains `molecule.yml`, `converge.yml`, `ansible.cfg` and a `tests/` directory, its `molecule.yml` declares driver podman with privileged `/sbin/init` systemd platform options, and `common/Dockerfile.j2` exists

### Requirement: Delivery scaffolding completeness

Each template variant SHALL include the full delivery scaffolding: `pyproject.toml` (uv project metadata, hatchling build backend, dev dependency group containing flake8, yamllint, tox, pytest-testinfra and ansible-lint), `tox.ini` with environments pipdep, dependency, lint, create, converge, test-exec, verify, idempotence, destroy and package, requirements files (`requirements-collections.yml`, `requirements-uv.txt`), lint configs (`.yamllint`, `.ansible-lint`), `.gitignore`, GitHub workflows (`molecule.yml`, `release-drafter.yml`, `release-galaxy.yml`) plus `.github/release-drafter.yml`, `galaxy.yml`, `README.md`, `LICENSE.md`, an `AGENTS.md` stub, and role content directories (`defaults/`, `handlers/`, `meta/`, `tasks/`, `vars/`). The vm variant SHALL additionally provide `requirements-standalone.yml` and `requirements-monorepo.yml` plus `-monorepo` tox environment variants, SHALL configure `tox.ini` to resolve `MOLECULE_DOMAIN` via `<role_slug>-<short-hash>.test` with `.molecule-domain.<scenario>` pointer lifecycle management and `pass_env = MOLECULE_DOMAIN`, and SHALL ignore `.molecule-domain.*` in `.gitignore`; the podman variant SHALL use a single `requirements.yml`, set `USER=root` in its common tox setenv, and pin molecule with the podman plugin.

#### Scenario: vm scaffolding inventory

- **WHEN** the files under `ansible/role-templates/vm/` are listed
- **THEN** all shared scaffolding files exist, plus `requirements-standalone.yml`, `requirements-monorepo.yml`, and `tox.ini` whose `env_list` includes create-monorepo, converge-monorepo, test-exec-monorepo, verify-monorepo and idempotence-monorepo

#### Scenario: podman scaffolding inventory

- **WHEN** the files under `ansible/role-templates/podman/` are listed
- **THEN** all shared scaffolding files exist, plus a single `requirements.yml`, no `-monorepo` tox environments in `env_list`, and a GitHub CI workflow that installs podman and runs `tox -e test-exec` with `CI=true`

#### Scenario: vm scaffolding includes parallel-safe domain resolution and pointer gitignore

- **WHEN** the vm template is instantiated with default variables
- **THEN** its `tox.ini` declares `pass_env = MOLECULE_DOMAIN` and resolves `<role_slug>-<short-hash>.test` with `.molecule-domain.<scenario>` pointer lifecycle, its `.gitignore` contains `.molecule-domain.*`, and its `default`/`kvm`/`parallels` `molecule.yml` files use `${MOLECULE_DOMAIN:-<role_slug>.test}` in platform names

### Requirement: Canonical task-file convention

Both template variants SHALL ship a `tasks/main.yml` that imports, in order: `prerequisites.yml` (host packages, pip modules, kernel modules or sysctl settings), `requirements.yml` (dependent roles via `import_role`), role-specific tasks, and finally `asserts.yml` (state validation using `ansible.builtin.assert`). Every task file under `tasks/` SHALL be referenced by `main.yml`; no orphaned task files SHALL exist in the templates.

#### Scenario: main.yml import order

- **WHEN** `tasks/main.yml` of either template is inspected
- **THEN** it imports `prerequisites.yml` before `requirements.yml`, and `asserts.yml` after role-specific tasks, with each imported file present under `tasks/`

#### Scenario: No orphaned task files

- **WHEN** every file in a template's `tasks/` directory is checked against `main.yml`
- **THEN** each file is referenced by an `import_tasks` or `include_tasks`, and no unreferenced task file exists

### Requirement: Instantiation script behavior

A script at `ansible/role-templates/create_role.py` SHALL accept a template choice (`vm` or `podman`) and variables — common: namespace, name (required), description, author, version, repository URL, tags; vm: per-scenario box, box_url, role slug (defaulting to a lowercase RFC 1123 slug derived from name), platform host prefix / names, groups, cpus and memory; podman: image, command, network mode and volumes — with sensible defaults matching current delivery. It SHALL render the chosen template into `roles/<namespace>.<name>/`, substituting every placeholder. Before writing any file it SHALL validate that all required variables are present, that the role slug matches `^[a-z][a-z0-9]*$`, and that the target directory does not exist (refusing to overwrite without an explicit force flag), exiting non-zero with a clear error message on failure.

#### Scenario: Valid instantiation renders a complete role

- **WHEN** the script is run with `--template vm --namespace tcharl --name example_role` and defaults for all other variables
- **THEN** `roles/tcharl.example_role/` is created containing the full rendered scaffolding, and no file in the output contains an unresolved template placeholder

#### Scenario: Missing required variable fails before writing

- **WHEN** the script is run without a role name (or with an unknown template choice)
- **THEN** it exits non-zero with an error naming the missing or invalid input, and creates no files under `roles/`

#### Scenario: Existing target directory is refused

- **WHEN** the script targets a role directory that already exists and no force flag is given
- **THEN** it exits non-zero without modifying the existing directory

#### Scenario: Valid vm instantiation renders parameterized platform domain

- **WHEN** `create_role.py` is run with `--template vm --namespace tcharl --name example_role`
- **THEN** `roles/tcharl.example_role/` is created with platform names of the form `<host>.${MOLECULE_DOMAIN:-<role_slug>.test}` and zero literal `osgiliath.test` references

### Requirement: Placeholder safety

Template files SHALL use Jinja2 `{{ var }}` syntax exclusively for instantiation-time variables, rendered with strict undefined handling so any missing variable fails loudly. Molecule scenario files SHALL retain their `${VAR:-default}` runtime environment-variable knobs (`TESTBOX`, `TESTBOX_URL`, `REQUIREMENTS_PATH`, `DEPENDENCY_ENABLED`, `MOLECULE_DOMAIN`) verbatim in the rendered output; no template variable name SHALL collide with a molecule runtime knob, and no `$`-prefixed template syntax SHALL be introduced.

#### Scenario: Runtime env-var knobs survive rendering

- **WHEN** either template is instantiated with default variables
- **THEN** the rendered `molecule.yml` files still contain `${TESTBOX:-...}`, `${REQUIREMENTS_PATH:-...}` and `${DEPENDENCY_ENABLED:-True}` expressions unchanged, while all `{{ }}` placeholders are resolved

#### Scenario: Unknown variable fails loudly

- **WHEN** a template references a variable that is not provided and has no default
- **THEN** the script exits non-zero naming the undefined variable instead of emitting an empty or literal placeholder

#### Scenario: MOLECULE_DOMAIN runtime knob survives rendering

- **WHEN** the vm template is instantiated with default variables
- **THEN** the rendered `molecule.yml` files retain `${MOLECULE_DOMAIN:-<role_slug>.test}` alongside `${TESTBOX:-...}`, `${REQUIREMENTS_PATH:-...}`, and `${DEPENDENCY_ENABLED:-True}` unchanged, while all `{{ }}` placeholders are resolved

### Requirement: Lint-clean rendered output

The rendered output of each template, instantiated with its default variables into a scratch directory, SHALL pass `yamllint`, `flake8` (for Python files) and `ansible-lint` using the template's own lint configurations, so that newly created roles start green.

#### Scenario: Scratch instantiation passes lint

- **WHEN** each template is instantiated with defaults into a temporary location and the three linters are run against it
- **THEN** all three report no errors for the rendered role
