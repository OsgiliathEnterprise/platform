# Structurizr / C4 Conventions and Compile Workflow

Data file for the `update-platform-docs` skill. Defines where the platform C4 DSL lives, which C4 levels are allowed, and how SVGs are compiled into the `platform` Antora component.

## Locations

| Artifact | Path |
|---|---|
| DSL workspace (committed source of truth) | `docs/diagrams/workspace.dsl` |
| Rendered SVGs (committed Antora image assets) | `docs/modules/ROOT/images/diagrams/structurizr-<ViewName>.svg` |
| Compile script | `.opencode/skills/update-platform-docs/scripts/render-diagrams.sh` |

Antora automatically publishes `docs/modules/ROOT/images/**` under `platform/_images/**`; pages embed the diagrams via `image::diagrams/structurizr-SystemContext.svg[...]` and `image::diagrams/structurizr-Containers.svg[...]`.

## Allowed C4 Levels

- **Level 1: System Context (`SystemContext`)** — developer/operator workstation, internet, and Osgiliath Platform.
- **Level 2: Container (`Containers`)** — major platform containers (libvirt VMs, Kubernetes, FreeIPA, NFS, DNS, reverse proxy, storage volumes).
- **No component level (L3) in `workspace.dsl`:** Per-role internal architecture illustrations live inside each role fragment's own `ansible/roles/tcharl.<role>/docs/modules/ROOT/images/architecture.svg`.

## Compile Pipeline

`render-diagrams.sh` exports Graphviz `.dot` views via `structurizr-cli export --format dot` into a temporary directory and compiles each `.dot` to SVG via `dot -Tsvg` into `docs/modules/ROOT/images/diagrams/`. Never hand-edit the generated `structurizr-*.svg` files.
