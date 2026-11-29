# Proposal: ansible-platform-agent

## Why

The Hermes-AI agent library contains no Ansible-specific agent. Agents working on this monorepo currently rely on ad-hoc pickup of `roles/AGENTS.md` and per-role AGENTS.md files; the closest existing agents (`platform-engineering`, `infrastructure`, `linux-systems`, `kubernetes-infra`) are generic and encode none of this repo's conventions: the destroy → converge → verify molecule/tox cycle, scenario selection by host OS (macOS→parallels, Linux→kvm, Windows→default), the native-over-shell rule with its documented exceptions, idempotency gates, the no-dead-code rule, and cross-role changes routed through openspec on the target role. This session proved the dual-harness portability mechanism (`opencode.yaml` + `sync_opencode.py`) works for one agent; the missing piece is an Ansible-dedicated agent built portable from day one.

## What Changes

- New `agents/ansible-platform-agent/` in the Hermes-AI library with full structure per `validate_architecture.py`:
  - `system_prompt.md` — identity, capabilities, and the monorepo conventions as prompt content (workflow commands, scenario-by-host-OS table, native-over-shell rule + exception list, idempotency rules, no-dead-code rule, cross-role openspec routing). Conventions stay sourced from this repo's AGENTS.md files; the prompt encodes them, it does not fork them.
  - `tools/` — toolset referencing **only already-installed skills** (no new skills; the skill list is closed at 11): idempotence (`kubernetes-idempotent-reconcile-loop`), quality gates (`fitness-functions`), agent-facing docs (`agent-ai-docs-standard`), decision capture (`architectural-decision-records`, `trade-off-analysis-framework`), vault hygiene (`secret-scanning-prevention`).
  - `asserts/validation_rules.json` (≥6 rules) and `instructions/` files.
- Portable from day one: `opencode.yaml` frontmatter file; materialized into this project via the existing `sync_opencode.py` → `.opencode/agents/ansible-platform-agent.md` (generated, marked do-not-edit).
- Hermes-AI `agents-manifest.json` updated (`total_agents`, `total_skills`).

## Capabilities

### New Capabilities

- `ansible-platform-agent`: behavior of the dedicated Ansible monorepo agent — convention encoding, workflow execution rules (scenario selection by host OS), and the dual-harness portability contract (Hermes structure + opencode materialization).

### Modified Capabilities

(none — no existing specs in this project)

## Impact

- **Hermes-AI repo** (`~/Code/Sources/Hermes-AI`): one new agent directory, one manifest entry. No changes to existing agents; the `platform-engineering-agent` portability pattern is reused as-is.
- **This repo**: one generated file `.opencode/agents/ansible-platform-agent.md`. No role, task, inventory, or playbook changes.
- **Skills**: none added (user constraint — list closed at 11 installed skills).
