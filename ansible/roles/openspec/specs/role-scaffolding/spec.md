# role-scaffolding Specification

## Purpose
Defines how new Ansible roles are created in this monorepo: a deterministic, self-verifying pipeline that instantiates a role from `role-templates`, completes its placeholders, and delivers it lint-clean, git-initialized, and smoke-tested.

## Requirements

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

### Requirement: Platform hostname validity (vm variant)
For the vm variant, the effective platform name — an explicit `--platform-name` value or the derived default `<name>.osgiliath.test` — SHALL be a valid vagrant hostname: letters, numbers, hyphens and dots only, not starting with a hyphen or dot. The derived default MUST replace underscores in the role name with hyphens before appending the domain suffix. An effective platform name that violates the rule MUST stop the process before any file is written, naming the invalid value. This requirement applies to the vm variant only; the podman variant's container names tolerate underscores and are unaffected.

#### Scenario: Default derivation sanitizes underscores
- **WHEN** a vm role named `my_role` is instantiated without an explicit platform name
- **THEN** the platform name rendered into every scenario's `molecule.yml` is `my-role.osgiliath.test`

#### Scenario: Explicit invalid platform name rejected
- **WHEN** `--platform-name` contains a character outside letters, numbers, hyphens and dots (e.g. an underscore) or starts with a hyphen or dot
- **THEN** the process stops before writing any file and reports the invalid value

#### Scenario: Explicit valid platform name accepted
- **WHEN** `--platform-name` is provided and satisfies the hostname rule
- **THEN** it is used verbatim in every scenario's `molecule.yml`

### Requirement: Minimal-scaffold convergence (vm variant)
A vm role instantiated with only the required inputs — no groups, no prepare content — SHALL pass molecule's prerun inventory check and complete create→converge without any manual edit of generated files. Concretely: when no groups are provided, scenario `molecule.yml` files MUST NOT contain an empty `groups:` list (the key is omitted entirely); the scaffold MUST NOT ship a playbook file that parses to a null YAML document (a comment-only or otherwise task-less `prepare.yml`). A prepare playbook SHALL be emitted only on explicit request, and when emitted it SHALL be a valid no-op play that users can extend.

#### Scenario: No groups given
- **WHEN** a vm role is instantiated without `--groups`
- **THEN** no scenario `molecule.yml` contains a `groups:` key, molecule's prerun inventory check passes, and the platform lands in the default group

#### Scenario: Groups provided
- **WHEN** a vm role is instantiated with `--groups foo,bar`
- **THEN** every scenario `molecule.yml` lists exactly those groups for the platform

#### Scenario: No prepare content requested
- **WHEN** a vm role is instantiated without requesting a prepare playbook
- **THEN** no `prepare.yml` exists in any scenario directory and molecule's prepare phase is skipped cleanly during converge

#### Scenario: Prepare playbook requested
- **WHEN** a vm role is instantiated with the prepare-playbook option enabled
- **THEN** each scenario contains a `prepare.yml` that parses as a valid play (no null document) and molecule's prepare phase completes without error
