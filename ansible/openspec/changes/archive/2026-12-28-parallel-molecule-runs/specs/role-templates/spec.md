# role-templates Delta Specification

## MODIFIED Requirements

### Requirement: Delivery scaffolding completeness

Each template variant SHALL include the full delivery scaffolding: `pyproject.toml` (uv project metadata, hatchling build backend, dev dependency group containing flake8, yamllint, tox, pytest-testinfra and ansible-lint), `tox.ini` with environments pipdep, dependency, lint, create, converge, test-exec, verify, idempotence, destroy and package, requirements files (`requirements-collections.yml`, `requirements-uv.txt`), lint configs (`.yamllint`, `.ansible-lint`), `.gitignore`, GitHub workflows (`molecule.yml`, `release-drafter.yml`, `release-galaxy.yml`) plus `.github/release-drafter.yml`, `galaxy.yml`, `README.md`, `LICENSE.md`, an `AGENTS.md` stub, and role content directories (`defaults/`, `handlers/`, `meta/`, `tasks/`, `vars/`). The vm variant SHALL additionally provide `requirements-standalone.yml` and `requirements-monorepo.yml` plus `-monorepo` tox environment variants, SHALL configure `tox.ini` to resolve `MOLECULE_DOMAIN` via `<role_slug>-<short-hash>.test` with `.molecule-domain.<scenario>` pointer lifecycle management and `pass_env = MOLECULE_DOMAIN`, and SHALL ignore `.molecule-domain.*` in `.gitignore`; the podman variant SHALL use a single `requirements.yml`, set `USER=root` in its common tox setenv, and pin molecule with the podman plugin.

#### Scenario: vm scaffolding includes parallel-safe domain resolution and pointer gitignore

- **WHEN** the vm template is instantiated with default variables
- **THEN** its `tox.ini` declares `pass_env = MOLECULE_DOMAIN` and resolves `<role_slug>-<short-hash>.test` with `.molecule-domain.<scenario>` pointer lifecycle, its `.gitignore` contains `.molecule-domain.*`, and its `default`/`kvm`/`parallels` `molecule.yml` files use `${MOLECULE_DOMAIN:-<role_slug>.test}` in platform names

### Requirement: Instantiation script behavior

A script at `ansible/role-templates/create_role.py` SHALL accept a template choice (`vm` or `podman`) and variables — common: namespace, name (required), description, author, version, repository URL, tags; vm: per-scenario box, box_url, role slug (defaulting to a lowercase RFC 1123 slug derived from name), platform host prefix / names, groups, cpus and memory; podman: image, command, network mode and volumes — with sensible defaults matching current delivery. It SHALL render the chosen template into `roles/<namespace>.<name>/`, substituting every placeholder. Before writing any file it SHALL validate that all required variables are present, that the role slug matches `^[a-z][a-z0-9]*$`, and that the target directory does not exist (refusing to overwrite without an explicit force flag), exiting non-zero with a clear error message on failure.

#### Scenario: Valid vm instantiation renders parameterized platform domain

- **WHEN** `create_role.py` is run with `--template vm --namespace tcharl --name example_role`
- **THEN** `roles/tcharl.example_role/` is created with platform names of the form `<host>.${MOLECULE_DOMAIN:-<role_slug>.test}` and zero literal `osgiliath.test` references

### Requirement: Placeholder safety

Template files SHALL use Jinja2 `{{ var }}` syntax exclusively for instantiation-time variables, rendered with strict undefined handling so any missing variable fails loudly. Molecule scenario files SHALL retain their `${VAR:-default}` runtime environment-variable knobs (`TESTBOX`, `TESTBOX_URL`, `REQUIREMENTS_PATH`, `DEPENDENCY_ENABLED`, `MOLECULE_DOMAIN`) verbatim in the rendered output; no template variable name SHALL collide with a molecule runtime knob, and no `$`-prefixed template syntax SHALL be introduced.

#### Scenario: MOLECULE_DOMAIN runtime knob survives rendering

- **WHEN** the vm template is instantiated with default variables
- **THEN** the rendered `molecule.yml` files retain `${MOLECULE_DOMAIN:-<role_slug>.test}` alongside `${TESTBOX:-...}`, `${REQUIREMENTS_PATH:-...}`, and `${DEPENDENCY_ENABLED:-True}` unchanged, while all `{{ }}` placeholders are resolved
