# Design — ansible-role-create agent

## Context

See proposal.md for motivation. Current state that shapes this design:

- `ansible/role-templates/{vm,podman}` + `create_role.py` already do validated, non-destructive instantiation (StrictUndefined rendering, refuses existing targets). The agent orchestrates around it; it does not re-implement rendering.
- Every `tcharl.*` role is its own git repository (24/25 dirs have `.git`). A fresh scaffold has no `uv.lock` / `requirements-dev.txt`, but `[testenv:lint]` depends on the latter — so dependency locking must precede linting.
- Template tasks are no-op stubs, so a clean scaffold converges out of the box; a first-converge failure is an infrastructure signal (box/provider/dependency), not a role-logic bug.
- opencode subagents in this repo (`roles/.opencode/agents/molecule.md`, `idempotency-check.md`) use frontmatter with `description` / `mode: subagent` / `temperature` / `tools:` and cannot ask the user questions mid-run — inputs must arrive complete in the task prompt.
- The existing `molecule` agent owns full destroy→converge→verify cycles; this agent's converge is a smoke test only, then hands off.

## Goals / Non-Goals

**Goals:**

- One deterministic invocation: scaffold → finish placeholders → lint gate → git init/commit → first-converge smoke test → structured report
- Self-verifying output: the delivered role is lint-clean, committed as its own repo, and proven to converge on this host's scenario
- Conventions consistent with sibling agents (frontmatter shape, log-file convention, bounded-retry policy from `roles/AGENTS.md` rule 3)

**Non-Goals:**

- Implementing role logic — `tasks/` stays as template stubs; that is follow-up work in the new role's own openspec changes
- Full molecule test cycles or idempotence runs — hand off to the existing `molecule` agent
- Modifying templates, `create_role.py`, CI workflows, or any existing role

## Decisions

1. **Subagent + thin command wrapper** (not a pure command). The pipeline is long-running (VM boot 10–30 min) and multi-stage; running it as a subagent isolates that context from the main session. `roles/.opencode/commands/create-role.md` delegates to the agent so creation stays one slash-command away. *Alternative considered:* pure command in the main session — rejected because converge logs would pollute the primary conversation context.

2. **Fail-fast input contract, no mid-run questions.** Subagents cannot ask; required inputs (name, variant, description) are validated before any write, and a missing/invalid input produces a structured stop naming exactly what is missing. *Alternative considered:* defaulting `description` to the template TODO — rejected because it silently leaves placeholders, defeating the clean-scaffold goal.

3. **Pipeline order: pipdep → lint → git init+commit → converge smoke test.** The initial commit is a clean scaffold snapshot; if the smoke test fails, the user has a baseline to diff against and a repo to debug from. *Alternative considered:* committing after the smoke test — rejected because it would fold infrastructure state into the first commit and leave no baseline on failure.

4. **Bounded retry: destroy + one retry, then stop.** Matches `roles/AGENTS.md` rule 3 (destroy-and-retry-once). Since a subagent cannot escalate to the user, the second failure ends in a structured report with log excerpts instead of an interactive question.

5. **Converge framed as infrastructure smoke test.** Template tasks are no-op stubs, so pass proves box availability, provider health, and dependency resolution; the agent reports failures as infra gaps (missing box, provider not installed) rather than role bugs.

6. **Tool permissions: `bash` + `edit`, no `write`.** The agent only edits files that already exist after instantiation (`AGENTS.md` TODO line, `.gitignore` append) and runs commands; all file creation happens through `create_role.py` via bash. Minimal permission surface matches the sibling agents' style.

7. **Log convention: `converge.log` / `verify.log` in the role dir, gitignored.** Mirrors the `molecule` agent's convention. The template `.gitignore` covers `.tox`/`.poetry`/build artifacts but not log files, so the agent appends both names before running converge and includes the change in the initial commit.

## Risks / Trade-offs

- [Long-running subagent (VM boot 10–30 min)] → extended command timeouts + output redirected to log files; runs as a background task so the main session stays responsive
- [Box/provider missing on host (e.g., no `bento/fedora-43` in Parallels)] → smoke test fails at create stage; bounded retry then structured report telling the user which box to provision or which variant to pick instead
- [Agent drift when templates are refreshed] → the agent references `create_role.py` flags and tox env names rather than hardcoding file lists; the acceptance task re-runs end-to-end after any template change (mirrors the template README's scratch acceptance procedure)
- [Lint gate adds minutes to creation] → accepted: fixing a scaffold is cheapest at scaffold time, and converge dominates runtime anyway

## Migration Plan

Purely additive: two new files (`roles/.opencode/agents/ansible-role-create.md`, `roles/.opencode/commands/create-role.md`); no existing behavior changes. Rollback = delete both files. The acceptance run uses a scratch role dir that is deleted afterwards, leaving the monorepo untouched.
