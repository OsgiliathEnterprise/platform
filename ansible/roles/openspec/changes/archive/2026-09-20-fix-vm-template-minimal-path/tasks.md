# Tasks — fix-vm-template-minimal-path

## 1. create_role.py changes

- [x] 1.1 Sanitize the derived default platform name (underscores → hyphens) and validate any effective vm platform name against `^[A-Za-z0-9][A-Za-z0-9.-]*$` before files are written, naming an invalid value in the error — verify: instantiating a scratch role named `my_role` renders `my-role.osgiliath.test` into every scenario's `molecule.yml`; passing `--platform-name bad_name` exits non-zero with a message naming the value and creates no target directory
- [x] 1.2 Add a `--prepare` flag that writes a valid no-op prepare play (`- name: Prepare / hosts: all / tasks: []`) into each vm scenario dir when set, adds a `has_prepare` render-context variable, and writes nothing when unset — verify: without the flag no `prepare.yml` exists in any instantiated scenario dir; with it, every scenario's `prepare.yml` parses as YAML containing one play (`python3 -c "import yaml; d=yaml.safe_load(open('molecule/parallels/prepare.yml')); assert isinstance(d, list) and len(d)==1"`)

## 2. vm template file changes

- [x] 2.1 Make the `groups:` key conditional in all three scenario files (`role-templates/vm/molecule/{default,kvm,parallels}/molecule.yml`) so it is emitted only when non-empty — verify: a fresh instantiation without `--groups` contains no `groups:` line in any `molecule.yml`; with `--groups foo,bar` each file lists exactly those groups
- [x] 2.2 Delete the comment-only `prepare.yml` placeholder from all three vm scenario template directories — verify: `find role-templates/vm -name prepare.yml` returns nothing and a fresh instantiation without `--prepare` ships no `prepare.yml`
- [x] 2.3 Make the generated `AGENTS.md` Key Files bullet for `molecule/<scenario>/prepare.yml` conditional on `has_prepare` — verify: rendered `AGENTS.md` contains that bullet only when instantiated with `--prepare`

## 3. Documentation

- [x] 3.1 Update `role-templates/README.md` variable reference to document the platform-name sanitization/validation, the omitted-when-empty `groups` semantics (molecule defaults to `ungrouped`), and the new `--prepare` flag — verify: README describes all three behaviors and a grep for stale wording (unconditional `platform_name`, always-present `prepare.yml`) finds no contradictions

## 4. End-to-end verification

- [x] 4.1 Instantiate a fresh vm scratch role with required inputs only and an underscored name (e.g. `scratch_minimal`), complete the AGENTS.md Role Purpose per the placeholder-completion requirement, pass pipdep + lint clean, git init/commit — then run destroy → converge-monorepo → verify-monorepo on the host-OS scenario with **no manual edits to generated files** and all three commands exit 0 (the prerun inventory check that previously failed must now pass)
- [x] 4.2 Podman regression: instantiate a fresh podman scratch role, run unsuffixed `tox -e converge` + `tox -e verify` on the `default` scenario — both exit 0, confirming the `create_role.py` changes did not break the unaffected variant
- [x] 4.3 Destroy all instances and delete every scratch directory created in this change; verify `ls roles/` shows no residue and `podman ps -a` / `prlctl list` are empty
