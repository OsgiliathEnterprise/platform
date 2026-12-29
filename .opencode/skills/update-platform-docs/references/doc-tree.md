# Target Antora documentation tree

Data file for the `update-platform-docs` skill. Both the root `platform` aggregate (`docs/`) and every first-party role repository (`ansible/roles/tcharl.<role>/docs/`) follow the **identical** Antora component and `{why, what, how} × Diataxis` directory grammar.

## Unified Component Layout (`docs/` and `ansible/roles/tcharl.<role>/docs/`)

```
<repo>/docs/
├── antora.yml                                    # Antora component descriptor (name, title, version: ~, nav)
└── modules/ROOT/
    ├── nav.adoc                                  # Antora navigation list
    ├── images/                                   # Architectural SVG illustrations (e.g. architecture.svg)
    ├── partials/
    │   ├── pitch.adoc                            # Reusable 1-2 sentence Why pitch & target host group
    │   └── <shared-topic>.adoc                   # Common prose/steps shared across persona-specific pages
    └── pages/
        ├── index.adoc                            # ONLY root file #1: Why / What (diagram) / How overview
        ├── toc.adoc                              # ONLY root file #2: Visual Table of Contents
        ├── why/
        │   ├── explanation/*.adoc
        │   ├── tutorial/*.adoc                   # (omit any unpopulated Diataxis subdirectory)
        │   ├── how-to/*.adoc
        │   └── reference/*.adoc
        ├── what/
        │   ├── explanation/*.adoc                # Illustrated architecture deep-dives
        │   ├── how-to/*.adoc
        │   └── reference/*.adoc                  # Platform catalogs (role-catalog, repo-layout, packer)
        └── how/
            ├── tutorial/*.adoc                   # End-to-end learning walkthroughs
            ├── how-to/*[-<persona>].adoc         # Focused task recipes (dedicated page per persona)
            └── reference/*.adoc                  # Auto-generated role-variables.adoc / playbooks-catalog.adoc
```

Platform C4 Structurizr DSL lives at `docs/diagrams/workspace.dsl` and compiles System Context and Container SVGs into `docs/modules/ROOT/images/diagrams/`.

## Structural & Authoring Rules

1. **Strict `pages/` root rule:** Only `index.adoc` and `toc.adoc` may exist directly inside `docs/modules/ROOT/pages/`.
2. **Two-axis subdocument path:** Every non-root page lives under `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/<meaningful-name>.adoc` and obeys the single Diataxis quadrant of its parent folder. Never create empty placeholder files or folders.
3. **Multi-persona separation + `partials/`:** When a capability targets multiple populations (`user`, `admin`, `architect`, `contributor`), create one page per persona (`-<persona>.adoc` or `:page-persona: <persona>`) and place shared text in `partials/` included via `include::partial$<name>.adoc[]`.
4. **Main Platform User-Story ordering:** `docs/modules/ROOT/pages/index.adoc` narrates the platform lifecycle in true playbook execution order (`osgiliath-provision.yml`: `volumes` → `localuser` → `fail2ban` before `routing` → `virtualization` & `_guest` → `containerization`; static DHCP intermission; `osgiliath-configure.yml`: `hostname`/`fail2ban`/`routing` → `freeipa_server`/`users` → `securehost`/`nameserver` → `nfs_server`/`nfs_client` → `orchestration`/`_cli` → `kube_certmanager`/`servicemesh` → `reverse_proxy`/`fedora_cockpit`; optional workloads), transcluding `include::<slug>:ROOT:partial$pitch.adoc[]` and linking via `xref:<slug>::index.adoc[]`.
5. **Auto-generated blocks (`reference/` pages only):**
   - `role-catalog` → `docs/modules/ROOT/pages/what/reference/role-catalog.adoc`
   - `repo-layout` → `docs/modules/ROOT/pages/what/reference/repository-layout.adoc`
   - `playbook-catalog` → `docs/modules/ROOT/pages/how/reference/playbooks-catalog.adoc`
   - `variables:tcharl.<role>` → `ansible/roles/tcharl.<role>/docs/modules/ROOT/pages/how/reference/role-variables.adoc`
