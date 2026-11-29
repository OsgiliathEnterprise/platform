# Design: role templates (vm + podman) with parameterized instantiation

## Context

See proposal.md for motivation. Current state that shapes the approach:

- 26 roles under `ansible/roles/` split into two delivery families: **vm** (vagrant driver; scenarios `default`=virtualbox, `kvm`=libvirt, `parallels`; 21 roles) and **podman** (single privileged systemd scenario + `common/Dockerfile.j2`; 5 roles).
- Each role is a nested git repo tracked as a gitlink in the outer `platform-2020` repo; `ansible/` itself is not a separate repo. Templates must therefore be plain files in the outer repo, not a nested repo.
- Molecule scenario files already use `${VAR:-default}` env-var expansion at runtime (`TESTBOX`, `TESTBOX_URL`, `REQUIREMENTS_PATH`, `DEPENDENCY_ENABLED`) — any template-variable syntax must not collide with it.
- `molecule/common/Dockerfile.j2` (podman family) is itself a Jinja2 template consumed by molecule at container-build time (`{{ item.image }}`, `{{ item.command }}`).
- Every role's dev toolchain already runs through `uv` (`uv tool run --python 3.13 ...`), so a uv-run Python script introduces no new host dependency.

## Goals / Non-Goals

**Goals:**
- Two complete, lint-clean template variants capturing the current delivery pattern (scaffolding + molecule scenarios + CI).
- One parameterized instantiation script producing `roles/<namespace>.<name>/` from either variant.
- Canonical task-file convention (`prerequisites.yml`, `requirements.yml`, `asserts.yml`) fixed at the source for all future roles.

**Non-Goals:**
- Retrofitting or fixing drift in the 26 existing roles (out of scope; template only governs new roles).
- Modeling multi-host topologies: templates ship a single primary platform per scenario; role-specific extra platforms/groups are added by hand after instantiation.
- Standardizing molecule versions across families (vm stays on `>=24,<25`, podman on `>=25,<26` — see D6).

## Decisions

### D1: Location and layout

Templates live at `ansible/role-templates/{vm,podman}/`; the script is colocated at `ansible/role-templates/create_role.py`.

Rationale: roles are nested git repos (gitlinks), so a template directory must be plain files in the outer repo to avoid accidental embedded-repo semantics. Colocating the script with what it renders keeps the whole mechanism discoverable in one place. A top-level `platform-2020/role-templates/` was rejected — the templates are ansible-specific and belong next to `roles/`.

### D2: Placeholder syntax — Jinja2, not `$`-syntax or sed markers

Instantiation-time variables use `{{ var }}`; rendering uses `jinja2.Environment(undefined=StrictUndefined)`. Molecule runtime knobs keep `${VAR:-default}` verbatim.

Rationale: molecule already owns the `$` namespace at runtime; introducing `${TEMPLATE_VAR}` would be ambiguous (shell, molecule, and template all expand `$`). `__PLACEHOLDER__`-style sed markers were rejected as fragile for structured values (platform lists) and invisible in diffs. Jinja2 is available via `uv run --with jinja2`, matching the existing toolchain.

**Critical detail:** files that are themselves molecule-consumed Jinja templates — specifically `molecule/common/Dockerfile.j2` — must be **copied verbatim, not rendered**, or their runtime `{{ item.* }}` expressions would be destroyed (or fail under StrictUndefined). Rule: any file ending in `.j2` under `molecule/` is copied as-is; everything else is rendered.

### D3: Script language and runner — Python via uv

`create_role.py` runs as `uv run --with jinja2 create_role.py ...`. Pure bash+sed was rejected (structured platform data, validation-before-write, and StrictUndefined semantics are awkward in shell). A Makefile wrapper is not needed; the script's own `--help` documents usage.

### D4: Variable model — flat CLI flags with per-template defaults

Common variables (both templates): `--namespace` (default `tcharl`), `--name` (**required**), `--description`, `--author` (default `Charlie Mordant <cmordant1@gmail.com>`), `--version` (default `0.1.0`), `--repository` (default `https://github.com/OsgiliathEnterprise/<name>`), `--tags` (comma-separated).

vm-specific: `--default-box`/`--default-box-url`, `--kvm-box`/`--kvm-box-url`, `--parallels-box` — defaults matching current delivery (`fedora-cloud-44-virtualbox`, `fedora-cloud-44-libvirt`, `bento/fedora-43` with their Fedora 44 cloud URLs); `--platform-name` (default `<name>.osgiliath.test`) and `--groups` (comma-separated, default empty).

podman-specific: `--image` (default `fedora:44`), `--command` (default `/sbin/init`), `--network` (optional; omitted from molecule.yml when unset — routing's `host` networking is role-specific), `--volumes` (default `/lib/modules:/lib/modules:ro`).

Validation happens before any file is written: unknown template choice or missing `--name` → non-zero exit, nothing created. Target directory exists → refuse without `--force`.

### D5: Canonical task-file order and names

`tasks/main.yml` imports in this order: `prerequisites.yml` → `requirements.yml` → role-specific tasks → `asserts.yml`.

Rationale: host-level prerequisites (packages, pip modules, kernel modules, sysctl) must exist before dependent roles run — imported roles execute their full task tree and may themselves install packages or need kernel features. `asserts.yml` validates final state last. Names are standardized on the **plural** forms (`prerequisites.yml`, `asserts.yml`) even though existing roles use singular; new roles follow the template, existing roles are not retrofitted in this change.

### D6: Per-family molecule pins preserved as-is

vm keeps `molecule>=24,<25` + `molecule-plugins[vagrant]` + `python-vagrant`; podman keeps `molecule>=25,<26` + `molecule-plugins[podman]==25.8.12`. These reflect what is proven working in each family today; standardizing both on 25.x (vagrant-plugin compatibility unverified) is a separate future change.

### D7: Python range standardized to `>=3.13,<3.14`

Both templates use `requires-python = ">=3.13,<3.14"`, matching current delivery (`basepython = python3.13` in tox, `setup-python 3.13` in CI). The routing role's wider `>=3.11,<3.14` range is not carried forward.

### D8: AGENTS.md generated with the correct role name

The template's `AGENTS.md` carries `# {{ namespace }}.{{ name }} - Agent Instructions`, an inheritance pointer to `../AGENTS.md`, a variant-appropriate execution section (vm: host-OS→scenario mapping; podman: single default scenario), and a key-files section — fixing the copy-paste drift (wrong role titles) at the source for new roles.

### D9: Canonical file inventory

Shared by both variants (rendered unless noted): `.gitignore`, `.yamllint`, `.ansible-lint`, `AGENTS.md` [D8], `LICENSE.md`, `README.md`, `galaxy.yml`, `pyproject.toml`, `requirements-collections.yml`, `requirements-uv.txt`, `tox.ini`, `.github/release-drafter.yml`, `.github/workflows/{molecule,release-drafter,release-galaxy}.yml`, `defaults/main.yml` (empty stub), `handlers/main.yml` (empty stub), `meta/main.yml` (galaxy_meta stub), `tasks/{main,prerequisites,requirements,asserts}.yml` [D5], `vars/main.yml` (empty stub).

vm-only: `molecule/{default,kvm,parallels}/{ansible.cfg,converge.yml,molecule.yml,prepare.yml,tests/{conftest.py,test_default.py}}`, `requirements-standalone.yml`, `requirements-monorepo.yml`.

podman-only: `molecule/common/Dockerfile.j2` (copied verbatim [D2]), `molecule/default/{ansible.cfg,converge.yml,molecule.yml,tests/{conftest.py,test_default.py}}`, `requirements.yml`.

Converge stubs apply the role under test (`roles: - role: {{ namespace }}.{{ name }}`); test stubs contain one trivially-passing testinfra placeholder so `molecule verify` has a target.

## Risks / Trade-offs

- [Templates drift from live roles over time] → Templates are a snapshot of the convention, not a live sync. Mitigation: template README documents which live roles were used as reference and how to refresh; refreshing is a future change, not an automated check in this one.
- [`StrictUndefined` breaks on files with stray `{{ }}`] → Any file containing literal Jinja-like content that is *not* a template variable must escape it (`{{ "{{" }}`). Mitigation: the lint-clean acceptance test (spec R6) catches unresolved/undefined placeholders in scratch instantiations of both variants.
- [Multi-host topologies not modeled] → Single-platform stubs only; developers add platforms post-instantiation. Accepted trade-off: modeling arbitrary topologies would make the script's variable surface unbounded.
- [`uv run --with jinja2` fetches on first use] → uv caches packages; consistent with existing `uv tool run` usage in every role's CI and docs.

## Migration Plan

Purely additive: new directory + one script, no changes to existing roles or CI. Rollback = delete `ansible/role-templates/`. No data migration.

## Open Questions

None blocking. Standardizing molecule versions across families (D6) is deliberately deferred as a separate change once vagrant-plugin compatibility on 25.x is verified.
