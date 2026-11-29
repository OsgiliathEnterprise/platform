# Structurizr / C4 conventions and compile workflow

Data file for the `update-platform-docs` skill. Defines where the DSL lives, which C4 levels are allowed, how SVGs are compiled, and verified CLI facts (checked against structurizr-cli v2025.11.09 release + docs.structurizr.com on 2026-09-18).

## Locations

| Artifact | Path |
|---|---|
| DSL workspace (committed source of truth) | `src/site/diagrams/workspace.dsl` |
| Rendered SVGs (committed, reviewable diffs) | `src/site/resources/diagrams/structurizr-<ViewName>.svg` |
| Compile script | `.opencode/skills/update-platform-docs/scripts/render-diagrams.sh` |

The asciidoctor maven plugin already copies `src/site/resources` into the site output, so committed SVGs need no build change. Doc pages embed them with relative `image::` references (exact relative path verified against a built site).

## C4 levels — allowed set

- **Level 1: System Context** — one view (`SystemContext`). The platform as a single system; people and external systems around it.
- **Level 2: Container** — one view (`Containers`). Major building blocks inside the platform (e.g. Ansible control plane, FreeIPA/Keycloak IAM, Kubernetes orchestration, DNS, reverse proxy).
- **No component level (L3), no code level.** Diagrams stay at container granularity; internal structure is documented in `architecture/building-blocks/*.adoc` prose instead.

View naming: PascalCase view names become the SVG filename suffix (`structurizr-SystemContext.svg`, `structurizr-Containers.svg`). Keep exactly one view per C4 level so filenames are stable across re-renders.

## Compile command (verified)

The standard CLI release has **no direct `svg`/`png` export format** — verified: `export --format svg` fails with "unknown export format: svg", and the official docs state PNG/SVG export is only available from source builds or the preview .war. The supported local pipeline is DOT + Graphviz:

```bash
# 1. Export each view as a Graphviz DOT file (one per view, named structurizr-<ViewName>.dot)
structurizr-cli export --format dot --output <tmp-dir> --workspace src/site/diagrams/workspace.dsl

# 2. Convert each .dot to SVG with graphviz
for f in <tmp-dir>/*.dot; do dot -Tsvg "$f" -o "src/site/resources/diagrams/$(basename "${f%.dot}").svg"; done
```

`render-diagrams.sh` wraps exactly this (temp dir for intermediates, only SVGs land in `resources/diagrams/`). Dependencies: `structurizr-cli`, `java`, graphviz `dot`. The script detects each and prints install instructions; it exits cleanly (report-only) when the DSL does not exist yet.

### CLI installation (verified against GitHub releases)

Latest release asset is a zip containing `lib/*.jar` + a `structurizr.sh` wrapper (runs `java -cp ... com.structurizr.cli.StructurizrCliApplication`):

```bash
curl -sL https://github.com/structurizr/cli/releases/latest/download/structurizr-cli.zip -o /tmp/structurizr-cli.zip
unzip /tmp/structurizr-cli.zip -d ~/.local/share/structurizr-cli
ln -sf ~/.local/share/structurizr-cli/structurizr.sh ~/.local/bin/structurizr-cli   # ensure ~/.local/bin is on PATH
brew install graphviz    # for the dot -> svg step (if missing)
```

Or point `STRUCTURIZR_CLI` at any existing CLI executable.

## DSL syntax notes (verified by test render)

- `systemContext <element-ref> "<view-name>" "<description>" { ... }` — the **first argument is a reference to an existing softwareSystem element**, not the view name. Using a non-existent system name fails parsing ("The software system X does not exist").
- Views need explicit content: `include *` plus `autoLayout`.
- Minimal working example (rendered successfully):

```dsl
workspace "platform" "Osgiliath platform workspace" {
    model {
        admin = person "Administrator" "Platform administrator and consumer"
        server = softwareSystem "Osgiliath Server" "Single-server information system platform"
        admin -> server "Consumes services via playbooks"
    }
    views {
        systemContext server "SystemContext" "All elements in context" {
            include *
            autoLayout
        }
    }
}
```

## Sync protocol (diagram drift)

1. `src/site/diagrams/workspace.dsl` changed → run `render-diagrams.sh`; committed SVGs update as reviewable diffs.
2. Diagram content changed (elements/relationships added or removed) → also update the narrative in `architecture/overview.adoc` / `containers.adoc` to match; report-only if the mapping is unclear.
3. Never hand-edit files under `src/site/resources/diagrams/` — they are build outputs of the DSL.
