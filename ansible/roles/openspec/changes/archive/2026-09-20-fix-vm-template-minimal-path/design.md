# Design — fix-vm-template-minimal-path

## Context

See proposal.md for motivation and root causes (all three defects were reproduced end-to-end during acceptance of the scaffolding agent). Constraints that shape the approach:

- `create_role.py` renders every non-`.j2`, non-`tasks/` template file through Jinja2 with `StrictUndefined`; files are written unconditionally — there is currently no mechanism to skip a file.
- Molecule 24.12 (pinned in the template's `requirements-collections.yml`) builds its inventory by iterating groups: hosts are added only inside per-group loops, so an empty `groups:` list yields zero hosts and `_verify_inventory()` aborts at prerun. When the `groups` key is absent entirely, molecule defaults the platform to `["ungrouped"]`.
- Molecule treats prepare as optional: when a scenario has no `prepare.yml`, the phase is skipped cleanly (verified in molecule's `ansible_playbooks.py`). A comment-only file parses to a null YAML document and `ansible-playbook` exits 4.
- Vagrant validates hostnames at create time: letters, numbers, hyphens or dots only; must not start with a hyphen or dot. Role names (`^[a-z][a-z0-9_]*$`) legitimately contain underscores, so the derived default `<name>.osgiliath.test` is invalid for any underscored name.
- The podman variant is verified unaffected: its `molecule.yml` has no `groups:` key, it ships no `prepare.yml`, and podman container names tolerate underscores.

## Goals / Non-Goals

**Goals:**
- A minimal vm scaffold (required inputs only) passes prerun → create → converge with zero manual edits.
- All validation happens before any file is written (existing invariant of `create_role.py`).
- Behavior for roles that *do* provide groups or want a prepare playbook is unchanged in shape — same files, same content as today when those inputs are given.

**Non-Goals:**
- No changes to the podman variant.
- No re-rendering or migration of already-instantiated roles (they are plain directories; nothing re-renders them).
- No new molecule scenarios or provider support.

## Decisions

### D1 — Omit `groups:` entirely when empty (rather than emit a default group)

The three vm scenario templates render `groups: {{ groups | tojson }}` unconditionally. Replace with a Jinja conditional so the key is emitted only when non-empty:

```jinja
{% if groups %}    groups: {{ groups | tojson }}
{% endif %}
```

(`create_role.py`'s environment uses `trim_blocks`/`lstrip_blocks`, so the tag lines consume themselves cleanly.)

- **Why not** emit a default group (e.g. `ungrouped` explicitly): molecule already defaults absent keys to `["ungrouped"]`; emitting it explicitly adds nothing and would mislead readers into thinking a group was chosen.
- **Why not** fix this in `create_role.py` alone: there is no "default group" input concept; omission is the correct semantics, and the podman template already omits the key — this aligns both variants.

### D2 — Stop shipping the comment-only `prepare.yml`; emit a valid no-op play only on request

- Delete the static placeholder (`# Prepare phase for {{ namespace }}.{{ name }}: ...`) from all three vm scenario directories.
- Add a `--prepare` flag to `create_role.py`. When set, each scenario gets a `prepare.yml` containing a valid no-op play:

  ```yaml
  ---
  - name: Prepare
    hosts: all
    tasks: []
  ```

  (a zero-task play is valid YAML and runs as `ok=0`; users extend it with real pre-converge tasks). When unset, no file is written — molecule skips the prepare phase.
- **Mechanism**: `render()` currently writes every template file unconditionally. Introduce a small set of conditional files: keep the placeholder out of the template tree and generate the no-op play from `create_role.py` when `--prepare` is given (no new template machinery — one hardcoded content string, written per scenario dir).
- **AGENTS.md**: the generated Key Files line for `molecule/<scenario>/prepare.yml` becomes conditional on prepare emission via a `has_prepare` context variable and a Jinja `{% if %}` around that bullet.
- **Alternatives considered**: (a) always ship a no-op play — rejected: every scaffold would pay a pointless SSH round-trip in the prepare phase, and a task-less playbook is dead weight against the monorepo's "no dead code" practice; (b) keep the placeholder but make it valid YAML with a TODO comment inside a real play — rejected: same dead-weight problem, plus a `TODO` inside a committed file contradicts the agent spec's "leftover placeholders are reported" behavior.

### D3 — Sanitize the derived default platform name; validate any effective value (vm variant only)

In `create_role.py`, for the vm variant:

1. Derived default becomes `f"{args.name.replace('_', '-')}.osgiliath.test"` — underscores map to hyphens, which vagrant accepts and ansible inventory hostnames tolerate.
2. The *effective* platform name (explicit or derived) is validated against `^[A-Za-z0-9][A-Za-z0-9.-]*$` (vagrant's rule: letters/numbers/hyphens/dots, no leading hyphen/dot). Failure stops the process before any file is written, naming the invalid value — consistent with the existing fail-fast validation block.
3. Podman variant untouched: its platform name feeds a podman container name, where underscores are legal; sanitizing there would only surprise users who pass `--platform-name` deliberately.

- **Why sanitize rather than reject underscored role names**: underscores are valid galaxy role names and the input contract (`^[a-z][a-z0-9_]*$`) is unchanged; rejecting whole roles over a hostname detail would be disproportionate.
- **Why validate explicit values too**: today an invalid `--platform-name` fails late (at vagrant create, minutes into converge) with a cryptic message; fail-fast matches the script's existing invariant.

### D4 — Scope: vm template + `create_role.py` only

The podman variant is verified unaffected (see Context). No changes to molecule version pins, tox environments, or scenario selection logic.

## Risks / Trade-offs

- [Hyphenated platform names differ from what a user might expect (`my_role` → `my-role.osgiliath.test`)] → Documented in the README variable reference and surfaced by the script's existing "Created …" output; users who want an exact FQDN pass `--platform-name` explicitly.
- [Existing scratch/roles created before this fix keep their underscored platform names] → Out of scope (Non-Goals); they are already-instantiated directories and nothing re-renders them. Any such role that needs to converge on vagrant must rename its platform manually — noted in the change report, not automated.
- [`tasks: []` no-op play is unusual-looking] → It is valid ansible-playbook input (verified semantics: zero-task play executes as `ok=0`); the file's header comment explains it is a starting point for pre-converge tasks.
- [Conditional AGENTS.md bullet could drift from actual emission] → The same `has_prepare` context variable drives both the file write and the doc line, so they cannot diverge.

## Migration Plan

No migration: templates affect only future instantiations; `create_role.py` changes are backward-compatible for all existing flag combinations (default platform name changes only for underscored names, which previously produced broken scaffolds). Rollback = revert the template files and script; no state to undo.

## Open Questions

None — all three root causes were reproduced with exact failure modes before this design was written.
