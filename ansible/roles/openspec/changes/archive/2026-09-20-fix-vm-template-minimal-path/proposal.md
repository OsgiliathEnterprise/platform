# Proposal — fix-vm-template-minimal-path

## Why

A `vm`-variant role instantiated with only the required inputs (name, variant, description) cannot complete its first-converge smoke test: three latent defects in `role-templates/vm/` and `create_role.py` each break a different phase of the molecule pipeline. This was proven end-to-end during acceptance of the scaffolding agent (`add-ansible-role-create-agent`, task 2.1): the scratch role only converged after manually editing generated files, which violates the spec's "Clean scaffold converges" scenario.

The three defects:

1. **Empty `groups:` list** — with no `--groups` input, every vm scenario's `molecule.yml` renders `groups: []`. Molecule 24.12's inventory builder only adds hosts inside per-group loops, so an empty list yields zero inventory hosts and molecule aborts at prerun (`CRITICAL ... Instances missing`).
2. **Comment-only `prepare.yml`** — the template ships a placeholder `prepare.yml` containing only a comment line. That parses to a null YAML document; `ansible-playbook` exits 4 ("Empty playbook") and molecule's prepare phase fails. Molecule treats prepare as optional and skips it cleanly when the file is absent.
3. **Underscore in default platform name** — the derived default platform name is `<name>.osgiliath.test`, and role names legitimately contain underscores (`^[a-z][a-z0-9_]*$`). Vagrant rejects hostnames with underscores ("should only contain letters, numbers, hyphens or dots"), so `create` fails for any underscored role name.

## What Changes

- **vm template scenario files** (`role-templates/vm/molecule/{default,kvm,parallels}/molecule.yml`): emit the `groups:` key only when groups were provided; omit it entirely otherwise (molecule then defaults the platform to `ungrouped`).
- **vm template prepare placeholder**: stop shipping a comment-only `prepare.yml`. The file is emitted only on explicit request (`create_role.py --prepare`) as a valid no-op play that users can extend. The generated `AGENTS.md` Key Files entry for `prepare.yml` becomes conditional on its emission.
- **`create_role.py` platform-name handling (vm variant)**: the derived default replaces underscores with hyphens (`my_role` → `my-role.osgiliath.test`), and any effective platform name is validated against vagrant's hostname rules before files are written; an invalid explicit `--platform-name` stops the process with a message naming the value.
- **Podman variant: unchanged** — verified not affected (no `groups:` key, no prepare file, podman container names tolerate underscores).

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

- `role-scaffolding`: adds platform-hostname validity to the input contract for the vm variant and requires that a minimal vm scaffold (required inputs only) passes molecule's prerun inventory check and completes create→converge without manual edits.

## Impact

- `role-templates/vm/molecule/{default,kvm,parallels}/molecule.yml` — conditional `groups:` key.
- `role-templates/vm/molecule/*/prepare.yml` — placeholder removed; emission becomes opt-in via a new `create_role.py --prepare` flag (no-op play content).
- `role-templates/vm/AGENTS.md` — Key Files line for `prepare.yml` conditional on prepare emission.
- `role-templates/create_role.py` — platform-name sanitization + validation; new `--prepare` flag and `has_prepare` render context variable.
- `role-templates/README.md` — variable reference updated for the changed defaults (`platform_name`, `groups`, `--prepare`).
- No impact on existing roles (they are already-instantiated directories, not re-rendered) or on the podman variant.
