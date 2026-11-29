# Role templates

Canonical scaffolding for new Ansible roles in this monorepo, in two delivery variants:

| Variant | Directory | Molecule driver | Scenarios | GitHub CI test job |
|---------|-----------|-----------------|-----------|--------------------|
| VM tests | `vm/` | vagrant | `default` (virtualbox), `kvm` (libvirt), `parallels` | none (requirements + lint only) |
| Podman executor | `podman/` | podman | `default` (privileged systemd container, `/sbin/init`) | yes (`CI=true sudo tox -e test-exec`) |

Both variants carry the full delivery scaffolding: `pyproject.toml` (uv + hatchling), `tox.ini`, requirements files, lint configs (`.yamllint`, `.ansible-lint`), GitHub workflows (molecule CI, release-drafter, release-galaxy), `galaxy.yml`, and role content dirs.

## Instantiating a new role

```bash
cd ansible/role-templates
uv run --with jinja2 create_role.py --template vm --name my_role [options]
uv run --with jinja2 create_role.py --template podman --name my_role [options]
```

Creates `roles/<namespace>.<name>/`. The script validates all inputs before writing anything, and refuses to overwrite an existing target directory without `--force`.

## Variables

Common (both variants):

| Flag | Default |
|------|---------|
| `--template` | required: `vm` or `podman` |
| `--name` | required; must match `^[a-z][a-z0-9_]*$` |
| `--namespace` | `tcharl` |
| `--description` | `TODO: describe the role` |
| `--author` | `Charlie Mordant <cmordant1@gmail.com>` (must be `Name <email>`) |
| `--version` | `0.1.0` |
| `--repository-org` | `OsgiliathEnterprise` (repository URL is derived: `https://github.com/<org>/<name>`) |
| `--tags` | `linux`; comma-separated galaxy tags (must include at least one tag from the ansible-lint required list) |

vm-specific:

| Flag | Default |
|------|---------|
| `--platform-name` | `<name>.osgiliath.test`; underscores in the derived default are sanitized to hyphens (vagrant rejects underscored hostnames). Any effective value must match letters/numbers/hyphens/dots and not start with a hyphen or dot — validated before any file is written |
| `--groups` | empty; comma-separated ansible groups for the platform. When empty, no `groups:` key is emitted in `molecule.yml` (molecule then defaults the platform to `ungrouped`) |
| `--cpus` / `--memory` | `2` / `2048` |
| `--default-box` / `--default-box-url` | `fedora-cloud-44-virtualbox` + Fedora 44 cloud URL (virtualbox scenario) |
| `--kvm-box` / `--kvm-box-url` | `fedora-cloud-44-libvirt` + Fedora 44 cloud URL (kvm scenario) |
| `--parallels-box` | `bento/fedora-43` (parallels scenario) |
| `--prepare` | off; when set, emits a valid no-op `prepare.yml` into each scenario as a starting point for pre-converge tasks. Without it no `prepare.yml` is shipped and molecule skips the prepare phase |

podman-specific:

| Flag | Default |
|------|---------|
| `--image` | `fedora:44` |
| `--command` | `/sbin/init` |
| `--network` | empty (molecule default); set e.g. `host` when the scenario needs host networking |
| `--volumes` | `/lib/modules:/lib/modules:ro`; comma-separated `src:dst[:mode]` entries |

## Conventions baked into the templates

- Task order in `tasks/main.yml`: `prerequisites.yml` (packages/pip/kernel modules/sysctl) → `requirements.yml` (dependent roles via `import_role`) → role-specific tasks → `asserts.yml` (state validation, runs last).
- Molecule runtime knobs stay as `${VAR:-default}` env-var expansion (`TESTBOX`, `TESTBOX_URL`, `REQUIREMENTS_PATH`, `DEPENDENCY_ENABLED`). Template variables use Jinja2 `{{ var }}` only — the two syntaxes never collide.
- Renderer policy: files under `tasks/` (Ansible's own Jinja2) and `.j2` molecule templates are copied verbatim; GitHub Actions `${{ ... }}` spans are protected from rendering and restored verbatim; every other file is rendered with `StrictUndefined`, so an undefined template variable fails the run before any file is written.
- `molecule/common/Dockerfile.j2` (podman variant) is a molecule-consumed Jinja template and is copied verbatim, never rendered.
- Templates model a single primary platform per scenario; multi-host topologies are added by hand after instantiation.

## Refreshing templates from live roles

Templates are a snapshot of the delivery convention, not a live sync. Reference roles: `tcharl.nfs_server` / `tcharl.ansible_orchestration` (vm), `tcharl.ansible_routing` / `tcharl.ansible_localuser` (podman). When the convention changes, update the templates in an openspec change and re-run the scratch acceptance check: instantiate both variants with defaults into throwaway role dirs, run `yamllint`, `flake8 --exclude=.poetry,.tox` and `ansible-lint` against each, then delete the scratch dirs.
