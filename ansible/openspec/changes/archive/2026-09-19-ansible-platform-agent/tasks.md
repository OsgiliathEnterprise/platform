# Tasks: ansible-platform-agent

Target repos: **Hermes-AI** = `~/Code/Sources/Hermes-AI` (agent definition), **this repo** = `platform-2020/ansible` (materialization). Specs define behavior; design D1–D6 define approach.

## 1. Agent skeleton (Hermes-AI)

- [x] 1.1 Create `agents/ansible-platform-agent/` with subdirs `tools/`, `asserts/`, `instructions/` and the three README files (`tools/README.md`, `asserts/README.md`, `instructions/README.md`) — verify: all eight required-file paths exist (system_prompt.md, tools/tools.json, asserts/validation_rules.json, instructions/usage_guide.md, instructions/quick_reference.md + 3 READMEs)
- [x] 1.2 Write `system_prompt.md` per design D2: identity/scope; standard workflow (destroy → converge-monorepo → verify-monorepo with `-monorepo` suffixes); host-OS→scenario table incl. "never attempt another OS's scenario"; native-over-shell rule + documented exception list; idempotency rules (no blanket `changed_when` suppression outside strictly read-only commands); no-dead-code rule; cross-role changes via openspec on the target role; instruction to read `roles/AGENTS.md` and the target role's AGENTS.md at task start — verify: file ≥500 bytes, references `ansible-platform-agent`, contains all six convention blocks

## 2. Toolset (Hermes-AI)

- [x] 2.1 Write `tools/tools.json` with exactly six entries per design D3 (`kubernetes-idempotent-reconcile-loop`, `fitness-functions`, `agent-ai-docs-standard`, `architectural-decision-records`, `trade-off-analysis-framework`, `secret-scanning-prevention`), each with name/skill_path/type/description/input_schema/output_schema/error_handling — verify: valid JSON, no duplicate tool names
- [x] 2.2 Write one `tools/<name>.json` per entry with matching `name` and all schema keys; every `skill_path` resolves to an installed skill in this repo's `.opencode/skills/` — verify: each tool file name matches its tools.json entry, all six skill directories exist under `ansible/.opencode/skills/`, no new skill directory created

## 3. Assertions (Hermes-AI)

- [x] 3.1 Write `asserts/validation_rules.json` with the six rules from design D5 (scenario matches host OS; `-monorepo` suffix on converge/verify envs; native module preferred with exception comment for shell; no blanket `changed_when` suppression outside read-only commands; every task file referenced + registered variables consumed; cross-role edits via openspec) — verify: valid JSON list of length ≥6, each rule names a checkable gate

## 4. Instructions (Hermes-AI)

- [x] 4.1 Write `instructions/usage_guide.md` and `instructions/quick_reference.md`: when to invoke the agent, workflow cheat-sheet, and the re-sync procedure for when AGENTS.md conventions change — verify: both files exist and document the re-sync step

## 5. Portability + manifest (Hermes-AI)

- [x] 5.1 Add `opencode.yaml` with description scoped to Ansible monorepo signals (role changes, molecule/tox cycles, inventory/group_vars edits) and `mode: subagent` — verify: file parses as YAML containing `description` and `mode` keys
- [x] 5.2 Update `agents-manifest.json`: add entry `{name: ansible-platform-agent, category: infrastructure, skill_count: 6}` and recompute `total_agents` (34→35) and `total_skills` (+6) — verify: manifest totals equal computed values across all agent directories

## 6. Library-side validation (Hermes-AI)

- [x] 6.1 Run structural validation against the new agent dir replicating `validate_architecture.py` checks (required files, tools.json ↔ tool-file consistency + schema keys, ≥6 validation rules, prompt size/name reference, manifest consistency) — verify: zero errors and zero warnings for `ansible-platform-agent`

## 7. Materialization into this repo

- [x] 7.1 Run `python3 ~/Code/Sources/Hermes-AI/agents/sync_opencode.py <this-repo>` twice — verify: `.opencode/agents/ansible-platform-agent.md` exists with valid YAML frontmatter (description, mode) + full prompt body + generated-file marker; second run overwrites with identical content
- [x] 7.2 Cross-check the materialized agent's "Skills Available" section against this repo's installed skills — verify: every listed skill resolves to an existing directory under `.opencode/skills/`
