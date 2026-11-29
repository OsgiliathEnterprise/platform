## Why

The current documentation tree (`src/site/asciidoc`) does not fulfill the target structure: `reference/` is misnamed (it is actually the user guide), pages mix Diataxis quadrants, examples contain personal details (usernames, home-directory paths), there is no architecture section and no diagrams, contributor docs are thin, and there is no root `AGENTS.md`. A one-off migration is required to bring the documentation into the four-section Diataxis layout, introduce C4/Structurizr diagrams, scaffold auto-generated fact blocks, and create the root `AGENTS.md` pointer.

## What Changes

- **Restructure** `src/site/asciidoc` into the target tree: `index.adoc` landing page plus four sections — `user/` (end-user consumption path), `admin/` (configuration & administration), `architecture/` (repository & building blocks), `contributor/` (contributors & best practices)
- **Migrate** existing content per Diataxis quadrant: split mixed pages (e.g. `reference/toc.adoc` usage steps → tutorial/how-to, concepts list → explanation), preserving all information; scrub personal details to generic placeholders
- **Scaffold auto-generated blocks** (`// BEGIN/END AUTO-GENERATED`) for the role catalog, per-domain variable tables, and repository layout, populated from code sources via the `update-platform-docs` skill's scan script (change `platform-docs-skill` must be applied first)
- **Add C4 diagrams**: new `src/site/diagrams/workspace.dsl` with context-level and container-level views only; compiled SVGs committed under `src/site/resources/diagrams/` and referenced from `architecture/` pages
- **Update** `src/site/site.xml` menus to the four sections (replacing "Reference Documentation" / "Developer guide")
- **Create root `AGENTS.md`** pointing at the documentation tree, with the contributor guide as entry point and a reference to the `/update-platform-docs` skill for keeping docs current
- **Update links** in `CONTRIBUTING.md` and `README.md` that reference old doc URLs (e.g. `reference/toc.html`)
- **Remove** legacy pages fully migrated into the new tree

## Capabilities

### New Capabilities

- `platform-documentation`: requirements for the platform documentation structure — four-section Diataxis-compliant tree, lossless migration of existing content with personal details scrubbed, auto-generated blocks matching code sources, C4 context/container diagrams compiled to SVG, root AGENTS.md pointer, and a passing site build.

### Modified Capabilities

(none)

## Impact

- `src/site/asciidoc/**` — restructured; legacy `reference/` tree removed after migration
- `src/site/diagrams/workspace.dsl` — new Structurizr DSL (C4 context + container views)
- `src/site/resources/diagrams/*.svg` — new compiled diagrams
- `src/site/site.xml` — menu items replaced with the four sections
- `AGENTS.md` (repository root) — new file pointing at the documentation
- `CONTRIBUTING.md`, `README.md` — doc links updated to new URLs
- **BREAKING** for published-site consumers: gh-pages URLs change (`reference/toc.html` → `user/toc.html`, etc.); acceptable as this is an internal platform
