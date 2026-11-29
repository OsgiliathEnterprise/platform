# Design: ansible-platform-agent

## Context

See proposal.md for motivation. Current state that shapes the approach:

- The Hermes-AI library (`~/Code/Sources/Hermes-AI/agents/`) holds 34 agents in a fixed structure enforced by `validate_architecture.py` / `validate_agents.py`: `system_prompt.md`, `tools/tools.json` + per-tool JSONs, `asserts/validation_rules.json` (≥6 rules), `instructions/` files, all consistent with `agents-manifest.json`.
- This session established the dual-harness portability pattern on `platform-engineering-agent`: an `opencode.yaml` frontmatter file in the agent dir + a generic `sync_opencode.py <project>` materializer that writes `<project>/.opencode/agents/<name>.md` (frontmatter + prompt body, marked do-not-edit).
- This project already has 11 installed skills under `.opencode/skills/` and one materialized agent (`platform-engineering-agent.md`). The skill list is closed.
- Monorepo conventions live in `roles/AGENTS.md` (shared rules) and per-role AGENTS.md files (purpose, dependencies, L3 task graphs, known issues). They are the source of truth for how agents must operate here.

## Goals / Non-Goals

**Goals:**
- A dedicated Ansible monorepo agent in the library that encodes this repo's operating rules as prompt content.
- Portable to both harnesses from day one (Hermes structure + opencode materialization), reusing the proven mechanism — no new tooling.
- Toolset limited to already-installed skills; zero new skill directories.

**Non-Goals:**
- No changes to existing agents or to the Hermes pipeline scripts (`build_daily_agents.py`, validators).
- No role, task, inventory, or playbook changes in this repo.
- No CI/watchdog auto-sync between library and project (manual re-run of `sync_opencode.py`).
- No verbatim copy of AGENTS.md content into the prompt (see D2).

## Decisions

### D1: Agent lives in the Hermes-AI library, materialized here — not project-local

The agent definition is created in `~/Code/Sources/Hermes-AI/agents/ansible-platform-agent/` and materialized into this project via `sync_opencode.py`.

- **Why**: single source of truth; consistent with the `platform-engineering-agent` pattern established this session; reusable by any other project sharing these conventions.
- **Alternative considered**: hand-written project-local `.opencode/agents/ansible-platform-agent.md`. Rejected: forks prompt content, loses Hermes-harness portability, duplicates what the library already manages.

### D2: Prompt encodes conventions as summary + pointer, not verbatim copy

`system_prompt.md` contains: identity/scope; the standard workflow (destroy → `converge-monorepo` → `verify-monorepo`, `-monorepo` suffixes); the host-OS→scenario table with the "never attempt another OS's scenario" rule; the native-over-shell rule with its exception list (`openssl verify` chain validation, `kubeadm reset`, `kinit`, `kubectl config set-credentials`, `ipactl restart`); idempotency rules (no blanket `changed_when` suppression outside strictly read-only commands); the no-dead-code rule; cross-role changes via openspec on the target role. It also instructs the agent to **read `roles/AGENTS.md` and the target role's AGENTS.md at task start** — those files remain the source of truth.

- **Why**: a verbatim embed drifts silently when conventions change; summary + pointer keeps one source of truth while still giving the agent its operating rules up front.
- **Alternative considered**: full copy of `roles/AGENTS.md` into the prompt. Rejected: guaranteed drift, doubled maintenance.

### D3: Toolset = six installed skills, no new ones

| Tool | Skill (installed) | Role in workflow |
|---|---|---|
| idempotence design rules | `kubernetes-idempotent-reconcile-loop` | Existence-check-before-create / verify-config-matches checklist for task design |
| quality gates | `fitness-functions` | Molecule scenarios + `idempotence-monorepo` + lint as fitness functions |
| agent-facing docs standard | `agent-ai-docs-standard` | Per-role AGENTS.md hygiene (machine-readable facts, no inferred flags/ports) |
| decision capture | `architectural-decision-records` | Record platform choices (e.g. dual-CA design) with rationale |
| decision rationale | `trade-off-analysis-framework` | Structured forces/trade-offs before architectural changes |
| vault hygiene | `secret-scanning-prevention` | ansible-vault workflow, `.vault_pass.txt` handling, pre-commit scanning |

- **Why**: these six map 1:1 onto the repo's stated rules (idempotency, testability, docs-as-code, decision capture, secrets). Observability/paved-road skills stay with `platform-engineering-agent` — different concern (operating vs. building the platform).
- **Alternative considered**: include all 11 installed skills. Rejected: dilutes auto-invocation matching; an agent whose toolset is "everything" encodes no judgment.

### D4: Portable from day one via existing mechanism

`opencode.yaml` ships in the new agent dir (`description`, `mode: subagent`); materialization uses the existing `sync_opencode.py` — no new script, no format change. The description is tuned for auto-invocation on Ansible monorepo work (role changes, molecule/tox cycles, inventory/group_vars edits).

- **Why**: reuses proven machinery; opt-in per agent keeps other agents untouched.
- **Alternative considered**: extend `sync_opencode.py` with new flags/behavior. Rejected: unnecessary for one agent.

### D5: validation_rules.json mirrors the repo's gates as assertions

Six rules encoding machine-checkable versions of AGENTS.md rules: (1) scenario matches host OS; (2) `-monorepo` suffix on converge/verify envs; (3) native module used where one exists, shell only with an exception comment from the documented list; (4) no blanket `changed_when` suppression outside strictly read-only commands; (5) every task file referenced by include/import and every registered variable consumed; (6) cross-role edits made via openspec change on the target role.

- **Why**: the library's validator requires ≥6 rules; mirroring the repo's own gates makes the agent self-consistent with what it is told to enforce.

### D6: Manifest updated by hand for this change

`agents-manifest.json` gains one entry (`ansible-platform-agent`, `skill_count: 6`) and totals are recomputed. The daily pipeline regenerates manifests on its own runs; a manual edit keeps local validation green without running the full pipeline.

## Risks / Trade-offs

- [Prompt drifts from AGENTS.md when conventions change] → Mitigation: prompt carries summary + explicit "read roles/AGENTS.md and the role's AGENTS.md first" instruction; `instructions/usage_guide.md` documents re-syncing the agent when conventions change.
- [Two-repo change (Hermes-AI + this repo)] → Mitigation: tasks label each step with its target repo; rollback is delete-agent-dir + revert-manifest-entry + delete-generated-file.
- [`sync_opencode.py` is new and untested at scale] → Already exercised on `platform-engineering-agent` this session (generated file verified, idempotent re-run); the same code path runs for this agent.
- [Agent auto-invocation may fire on non-Ansible work in other projects] → Mitigation: description scoped to Ansible monorepo signals; `mode: subagent` means it is never the default primary agent.

## Migration Plan

Purely additive — no migration. Rollback: remove `agents/ansible-platform-agent/`, revert the manifest entry, delete `.opencode/agents/ansible-platform-agent.md`.

## Open Questions

- Should a CI job re-materialize agents on library changes? Deferrable — manual sync is sufficient until more than two projects consume the library. Does not affect specs or task breakdown.
