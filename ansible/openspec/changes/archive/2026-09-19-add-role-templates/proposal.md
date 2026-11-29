# Add role templates (vm + podman) with parameterized instantiation

## Why

The monorepo delivers 26 roles in two established patterns — VM-based molecule tests (vagrant driver: `default`/virtualbox, `kvm`, `parallels` scenarios) and a podman container executor (single privileged systemd scenario) — but there is no canonical template. Every new role is copy-pasted from an existing one, which has already produced drift: AGENTS.md files carrying another role's title, dead tox sections absent from `env_list`, inconsistent task-file naming (`prereq.yml` vs `prerequisites.yml`, `assert.yml` vs `asserts.yml`), and mismatched molecule pins. A dedicated template folder with a parameterized instantiation script makes the delivery pattern reproducible and fixes drift at the source for all future roles.

## What Changes

- Add `ansible/role-templates/` containing two instantiated template variants:
  - `vm/` — molecule scenarios `default` (virtualbox), `kvm` (libvirt), `parallels`; vagrant driver; per-scenario box defaults (`fedora-cloud-44-virtualbox`, `fedora-cloud-44-libvirt`, `bento/fedora-43`); `requirements-standalone.yml` + `requirements-monorepo.yml`; tox `-monorepo` env variants; GitHub CI = requirements+lint jobs only (no VMs on runners).
  - `podman/` — single `default` scenario with podman driver (privileged, `/sbin/init`, `systemd: True`) plus `molecule/common/Dockerfile.j2`; single `requirements.yml`; `USER=root` in the common tox setenv; GitHub CI adds a podman test job (`CI=true sudo tox -e test-exec`).
- Both variants carry the full delivery scaffolding: `pyproject.toml` (uv project, hatchling build, dev group with linters), `tox.ini` (pipdep/dependency/lint/create/converge/test-exec/verify/idempotence/destroy/package), requirements files (`requirements-collections.yml`, `requirements-uv.txt`), lint configs (`.yamllint`, `.ansible-lint`), GitHub workflows (`molecule.yml`, `release-drafter.yml`, `release-galaxy.yml`) + `.github/release-drafter.yml`, `galaxy.yml`, `README.md`, `LICENSE.md`, `AGENTS.md` stub, and role content dirs (`defaults/`, `handlers/`, `meta/`, `tasks/`, `vars/`).
- Canonical task-file convention in both templates: `tasks/main.yml` imports `prerequisites.yml` (packages/pip/kernel modules/sysctl), then `requirements.yml` (dependent roles via `import_role`), role-specific tasks, and finally `asserts.yml` (state validation via `ansible.builtin.assert`).
- Add an instantiation script (`create_role.py`, run via `uv`) that takes a template choice (`vm|podman`) plus variables — common: namespace, name, description, author, version, repository, tags; vm: per-scenario box/box_url/platforms/groups/cpus/memory; podman: image/command/network/volumes — and renders the chosen template into `roles/<namespace>.<name>/`.
- Template parameterization uses Jinja2 `{{ var }}` placeholders only. Molecule scenario files keep their existing `${VAR:-default}` runtime env-var knobs (`TESTBOX`, `TESTBOX_URL`, `REQUIREMENTS_PATH`, `DEPENDENCY_ENABLED`) verbatim — no `$`-prefixed template variables, so the two syntaxes never collide.

## Capabilities

### New Capabilities
- `role-templates`: canonical role scaffolding templates (vm + podman variants) and the parameterized instantiation script that renders a new role from them.

### Modified Capabilities
(none — no existing spec's requirements change; fixing drift in the 26 existing roles is out of scope for this change)

## Impact

- New: `ansible/role-templates/vm/**`, `ansible/role-templates/podman/**` (template files), `ansible/role-templates/create_role.py` (instantiation script).
- No changes to existing roles.
- Tooling: uses `uv` + `jinja2` (both already part of every role's dev toolchain); no new host dependencies.
