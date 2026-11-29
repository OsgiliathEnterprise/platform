# Spec Delta: ansible-platform-agent

## Purpose

Defines the behavior of a dedicated Ansible monorepo agent in the Hermes-AI library: its convention encoding, workflow execution rules, toolset constraints, and dual-harness (Hermes + opencode) portability contract.

## ADDED Requirements

### Requirement: Agent definition passes library structural validation

The `ansible-platform-agent` directory SHALL exist in the Hermes-AI agents library with complete structure: a `system_prompt.md` of at least 500 bytes that references the agent name, a `tools/tools.json` whose entries each have a matching per-tool JSON file (name-consistent, all schema keys present), an `asserts/validation_rules.json` containing at least six rules, and the required `instructions/` files.

#### Scenario: Structural validation passes

- **WHEN** the library's architecture validation is run against the agent directory
- **THEN** no missing-file, name-mismatch, or malformed-rule errors are reported for `ansible-platform-agent`

### Requirement: Prompt encodes monorepo conventions

The system prompt SHALL encode this monorepo's operating rules as prompt content: the standard workflow (destroy → converge-monorepo → verify-monorepo via tox), scenario selection by host OS (macOS→parallels, Linux→kvm, Windows→default, never attempting a scenario tied to another OS), the native-over-shell rule with its documented exception list, idempotency rules (no blanket `changed_when` suppression outside strictly read-only commands), the no-dead-code rule (every task file referenced, every registered variable consumed), and cross-role changes routed through openspec on the target role instead of direct edits.

#### Scenario: Workflow and scenario selection are encoded

- **WHEN** the prompt is inspected for operating rules
- **THEN** it contains the destroy → converge → verify cycle with `-monorepo` suffixes and the host-OS-to-scenario mapping, including the rule to never attempt a scenario tied to a different OS

#### Scenario: Cross-role change routing

- **WHEN** making the current role work requires amending another role
- **THEN** the prompt directs creating an openspec change on the target role rather than editing it directly

### Requirement: Toolset references only installed skills

Every tool entry's `skill_path` SHALL resolve to a skill present in this project's `.opencode/skills/`. The agent SHALL NOT introduce new skills; the installed skill list (11 skills) is closed.

#### Scenario: All skill paths resolve

- **WHEN** each `skill_path` in `tools/tools.json` is checked against the project's installed skills
- **THEN** every path resolves to an existing installed skill and no new skill directories are created by this change

### Requirement: Dual-harness portability contract

The agent directory SHALL contain an `opencode.yaml` frontmatter file (description, mode). Running the library's sync tool against a target project SHALL materialize `.opencode/agents/ansible-platform-agent.md` composed of that frontmatter plus the `system_prompt.md` body. Generated files SHALL be marked as generated/do-not-edit and SHALL be regenerable by re-running the sync without manual edits.

#### Scenario: Sync materializes a valid opencode agent file

- **WHEN** the sync tool is run against this project
- **THEN** `.opencode/agents/ansible-platform-agent.md` exists with valid YAML frontmatter (description, mode) followed by the full system prompt body, and carries a generated-file marker

#### Scenario: Regeneration is idempotent

- **WHEN** the sync tool is run twice against the same project
- **THEN** the second run overwrites the file with identical content and reports success for both runs

### Requirement: Manifest consistency

The library's `agents-manifest.json` SHALL list `ansible-platform-agent` with a `skill_count` equal to its `tools.json` entry count, and the manifest totals (`total_agents`, `total_skills`) SHALL match computed values across all agents.

#### Scenario: Validation reports no manifest mismatch

- **WHEN** architecture validation compares the manifest against agent directories
- **THEN** no missing-agent or skill_count-mismatch warnings are reported for `ansible-platform-agent`
