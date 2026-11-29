# role-scaffolding — Delta (fix-vm-template-minimal-path)

## ADDED Requirements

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
