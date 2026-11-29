## Why

The platform documentation (`src/site/asciidoc`) has drifted from the codebase: the "reference" section is actually a user guide with mixed how-to and explanation content, personal details are embedded in examples, there is no architecture section, no diagrams, and contributor docs are thin. There is currently no repeatable way to keep documentation in sync — every update is ad-hoc. An opencode skill encoding the target doc structure, source-of-truth mappings, and an update protocol makes "update the docs based on this change" a single invocation for both humans and agents.

## What Changes

- Add a new opencode skill `update-platform-docs` under `.opencode/skills/update-platform-docs/`:
  - `SKILL.md` — the update protocol: diff-driven mode (primary), full-audit mode, first-run migration detection, quality gates
  - `references/doc-tree.md` — target documentation tree (4 sections × Diataxis quadrants) and per-quadrant writing rules, including variable-depth policy per quadrant
  - `references/sources-of-truth.md` — reverse-lookup table mapping changed code paths to affected doc pages and auto-generated blocks
  - `references/structurizr.md` — C4 conventions (context + container levels only), DSL location, SVG compilation workflow via structurizr-cli
  - `scripts/scan-sources.sh` — extract mechanical facts from the codebase: role catalog (`roles/*/galaxy.yml` + README first lines), per-role variable tables (`defaults/main.yml`), playbook list, directory tree
  - `scripts/render-diagrams.sh` — compile `src/site/diagrams/workspace.dsl` to SVGs in `src/site/resources/diagrams/` via structurizr-cli
- The skill encodes the auto-generated block convention: mechanical facts live inside `// BEGIN AUTO-GENERATED: <name>` / `// END AUTO-GENERATED` markers; only marked blocks are regenerated mechanically, surrounding hand-written prose is rewritten only when its source of truth changed
- Quality gates on every run: `./mvnw site` must pass (validates asciidoc syntax and image references), auto-block markers stay intact, no personal details (usernames, absolute home paths) introduced

## Capabilities

### New Capabilities

- `documentation-maintenance`: requirements for the documentation update skill — invocation modes (diff-driven, full-audit), drift classification from changed paths, auto-generated block regeneration rules, Diataxis quadrant compliance per page, variable-depth policy per quadrant, C4 diagram sync protocol, and quality gates.

### Modified Capabilities

(none)

## Impact

- `.opencode/skills/update-platform-docs/` — new skill files (SKILL.md, references/, scripts/)
- No application code changes; no documentation content changes in this change (the one-off migration is a separate change: `restructure-platform-docs`)
- Tooling dependency: structurizr-cli (requires Java) for SVG rendering; asciidoctor build via existing `./mvnw site` pipeline
