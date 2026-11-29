# Add ansible-role-create agent

## Why

Creating a new role in this monorepo is currently a manual, multi-step process: run `create_role.py` by hand, fill TODOs, lock dependencies (`pipdep` before `lint`, which a fresh scaffold lacks), git-init the role as its own repo, add log-file `.gitignore` entries, and smoke-test with a first molecule converge on the host-OS scenario. Each step must be re-derived from `roles/AGENTS.md` and the template README, so results are inconsistent — missing lockfiles, uncommitted scaffolds, wrong scenarios for the host OS. An `ansible-role-create` subagent encodes this pipeline deterministically so role creation is repeatable and self-verifying.

## What Changes

- Add a new opencode subagent at `roles/.opencode/agents/ansible-role-create.md`:
  - Instantiates roles from `role-templates/{vm,podman}` via `create_role.py` (never `--force`, refuses existing target dirs)
  - Fills remaining TODOs (`AGENTS.md` Role Purpose) from the provided description; reports any leftover markers
  - Enforces a mandatory gate: `tox -e pipdep` then `tox -e lint` (yamllint + flake8 + ansible-lint) before committing — `pipdep` first because a fresh scaffold has no `requirements-dev.txt`, which the `lint` env depends on
  - Git-inits each new role as its own repository with an initial scaffold commit including generated lockfile artifacts (`uv.lock`, `requirements*.txt`), matching the existing per-role-repo convention (24/25 roles)
  - Smoke-tests with a first molecule converge cycle using the host-OS scenario (macOS=`parallels`, Linux=`kvm`, Windows=`default`; podman variant = single `default` scenario, no `-monorepo` suffixes); on failure: destroy and retry once, then stop with log excerpts
  - Writes `converge.log`/`verify.log` into the role dir and ensures they are gitignored (template `.gitignore` does not cover them)
- Add a command wrapper at `roles/.opencode/commands/create-role.md` that delegates to the agent, so role creation is one slash-command from the main session

## Capabilities

### New Capabilities

- `role-scaffolding`: Requirements for creating new roles in this monorepo — input contract (name/variant/description required), instantiation from templates without overwriting, TODO completion, mandatory lint gate before commit, per-role git repository convention with committed lockfiles, host-OS scenario selection, first-converge smoke test and bounded failure policy.

### Modified Capabilities

(none)

## Impact

- New files: `roles/.opencode/agents/ansible-role-create.md`, `roles/.opencode/commands/create-role.md`
- No changes to existing roles, templates, or CI; the agent writes only inside a new `roles/<namespace>.<name>/` directory and runs git commands there
- Acceptance: end-to-end run of the agent against a scratch role (vm variant on this macOS host = `parallels` scenario), then delete the scratch dir — mirroring the template README's scratch acceptance procedure
