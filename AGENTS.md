# AGENTS.md

## Documentation

All platform documentation lives under `src/site/asciidoc`, organized into four Diataxis sections:

* `user/` — end-user guides (tutorials and how-to).
* `admin/` — operator/administration guides.
* `architecture/` — building blocks, repository layout, C4 diagrams (`src/site/diagrams/workspace.dsl`) and auto-generated catalogs.
* `contributor/` — contributor entry point: see `src/site/asciidoc/contributor/toc.adoc`.

Each section has a `toc.adoc`; the site landing page is `src/site/asciidoc/index.adoc`. The Maven site (`./mvnw site`) builds HTML from these pages; navigation menu lives in `src/site/site.xml`.

## Keeping documentation current

After any significant change to roles, playbooks, variables or repository structure, run `/update-platform-docs` (skill: `.opencode/skills/update-platform-docs`). It regenerates the auto-generated blocks (role catalog, repo layout, per-role variable tables) between their `// BEGIN/END AUTO-GENERATED` markers and re-renders C4 diagrams via `render-diagrams.sh`. Never hand-edit content inside those markers.
