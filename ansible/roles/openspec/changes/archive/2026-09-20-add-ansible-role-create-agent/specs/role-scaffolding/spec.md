# role-scaffolding

## Purpose

Defines how new Ansible roles are created in this monorepo: a deterministic, self-verifying pipeline that instantiates a role from `role-templates`, completes its placeholders, and delivers it lint-clean, git-initialized, and smoke-tested.

## ADDED Requirements

### Requirement: Input contract
The scaffolding process SHALL require three inputs — role name, variant (`vm` or `podman`), and description — before any file is written. The name MUST match `^[a-z][a-z0-9_]*$`. If a required input is missing or invalid, the process MUST stop immediately with a message naming exactly what is missing, and MUST NOT substitute defaults for required inputs.

#### Scenario: Valid inputs
- **WHEN** name, variant, and description are all provided and valid
- **THEN** the pipeline proceeds to instantiation

#### Scenario: Invalid name
- **WHEN** the name contains uppercase letters or starts with a digit
- **THEN** the process stops before writing any file and reports the invalid name

#### Scenario: Missing required input
- **WHEN** description is not provided
- **THEN** the process stops before writing any file and names `description` as missing

### Requirement: Non-destructive instantiation
The process SHALL instantiate the role from `role-templates/<variant>` into `roles/<namespace>.<name>` (default namespace `tcharl`) using `create_role.py`. If the target directory already exists, the process MUST refuse to proceed and MUST NOT overwrite or modify it.

#### Scenario: Fresh target
- **WHEN** `roles/tcharl.<name>` does not exist
- **THEN** the role is created with all template files rendered for the chosen variant

#### Scenario: Existing target
- **WHEN** `roles/tcharl.<name>` already exists
- **THEN** the process refuses to proceed, leaves the existing directory untouched, and reports the conflict

### Requirement: Placeholder completion
The process SHALL replace the `AGENTS.md` Role Purpose placeholder in the new role with a purpose statement derived from the provided description. Any other remaining TODO markers MUST be reported in the final output without inventing content that was not provided.

#### Scenario: Description fills Role Purpose
- **WHEN** instantiation completes and a description was provided
- **THEN** `AGENTS.md` contains the purpose statement and no TODO on the Role Purpose line

#### Scenario: Leftover placeholders are reported
- **WHEN** other TODO markers remain in the new role after completion
- **THEN** each is listed in the final report; none are silently filled with invented content

### Requirement: Lint gate before commit
The process SHALL run dependency locking (`tox -e pipdep`) and then linting (`tox -e lint`: yamllint, flake8, ansible-lint) against the new role. The initial git commit MUST NOT be created until lint passes clean. Generated lockfile artifacts (`uv.lock`, `requirements.txt`, `requirements-dev.txt`) MUST be included in the initial commit.

#### Scenario: Lint passes
- **WHEN** pipdep and lint both complete without findings
- **THEN** the process proceeds to git initialization

#### Scenario: Lint fails
- **WHEN** any linter reports findings
- **THEN** the findings are fixed and lint re-run; no commit is created while lint is failing

### Requirement: Per-role git repository
The process SHALL initialize the new role directory as its own git repository with an initial scaffold commit whose message references the template variant used.

#### Scenario: Initial commit exists
- **WHEN** the lint gate has passed
- **THEN** `git log` in the role dir shows exactly one commit, and `uv.lock` and `requirements*.txt` are tracked in it

### Requirement: Host-OS scenario selection
For the vm variant, the process SHALL select the molecule scenario from the host operating system — macOS→`parallels`, Linux→`kvm`, Windows→`default` — and MUST NOT run a scenario whose provider is unavailable on that host. The podman variant SHALL use its single `default` scenario without `-monorepo` environment suffixes.

#### Scenario: macOS host with vm variant
- **WHEN** the host OS is macOS and the variant is `vm`
- **THEN** all molecule commands run with `--scenario-name=parallels` and `-monorepo` suffixed environments

#### Scenario: Podman variant
- **WHEN** the variant is `podman`
- **THEN** molecule commands use unsuffixed environments (`converge`, `verify`) and no scenario flag

### Requirement: First-converge smoke test with bounded retry
The process SHALL run destroy → converge → verify against the new role, writing output to `converge.log` and `verify.log` inside the role directory. These log files MUST be gitignored (the template `.gitignore` does not cover them). On failure the process MAY retry once after a destroy; if the retry also fails it MUST stop — no further retries — and report log excerpts in its output.

#### Scenario: Clean scaffold converges
- **WHEN** the first converge cycle completes without errors
- **THEN** the final report includes pass status, the initial commit hash, and the log file locations

#### Scenario: Converge fails twice
- **WHEN** both the initial attempt and the post-destroy retry fail
- **THEN** the process stops without further retries and reports which phase failed with log excerpts for diagnosis

### Requirement: Write scope
The process MUST only create or modify files inside `roles/<namespace>.<name>/` (including its `.gitignore` and git metadata). No file outside that directory SHALL be created or modified.

#### Scenario: No out-of-scope writes
- **WHEN** the pipeline completes successfully
- **THEN** no file outside `roles/<namespace>.<name>/` was created or modified
