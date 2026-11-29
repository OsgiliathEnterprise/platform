## 1. Skill scaffolding

- [x] 1.1 Create `.opencode/skills/update-platform-docs/` with `SKILL.md` frontmatter (name: `update-platform-docs`, description covering "update platform documentation based on a change") and verify the skill is listed by opencode in this repo
- [x] 1.2 Create empty `references/` and `scripts/` directories and verify the layout matches design D1

## 2. Reference files

- [x] 2.1 Write `references/doc-tree.md`: target tree (index, user/, admin/, architecture/, contributor/, diagrams/), per-quadrant writing rules, variable-depth policy table — verify each of the 4 sections contains at least one page per relevant quadrant and no page is assigned to two quadrants
- [x] 2.2 Write `references/sources-of-truth.md`: reverse-lookup table (path pattern → doc targets + auto-block names) covering `roles/*/defaults/*`, `roles/<new>/`, `osgiliath-*.yml`, `inventories/*`, `.github/workflows/*`, `packer/`, `kubernetes/` — verify every directory under `ansible/roles/tcharl.*` and every top-level playbook has at least one mapping row
- [x] 2.3 Write `references/structurizr.md`: C4 conventions (context + container levels only, no component level), DSL location (`src/site/diagrams/workspace.dsl`), SVG output location (`src/site/resources/diagrams/`), compile command via structurizr-cli — verify the compile command syntax against structurizr-cli documentation

## 3. Scripts

- [x] 3.1 Write `scripts/scan-sources.sh`: emit role catalog (from `roles/*/galaxy.yml` + README first lines), per-role variable tables (from `defaults/main.yml`), playbook list, and directory tree — run it and verify output matches a manual spot-check of at least 3 roles
- [x] 3.2 Write `scripts/render-diagrams.sh`: detect structurizr-cli + Java availability with clear install instructions when missing, export SVGs from the DSL to `src/site/resources/diagrams/`, exit gracefully (report-only) when no DSL exists yet — verify by running against a temporary sample workspace.dsl in /tmp and confirming SVG output, then removing the temp file
- [x] 3.3 Make both scripts executable (`chmod +x`) and verify they run from any working directory using repo-root-relative resolution

## 4. SKILL.md protocol

- [x] 4.1 Write the input-normalization section (git range / PR ref / natural language → changed-path list) per design D3 — verify by classifying a sample natural-language input ("I added role tcharl.foo") against a scratch repo state and confirming it resolves to `roles/tcharl.foo/`
- [x] 4.2 Write the classify→plan→apply→gate protocol: classification via `sources-of-truth.md`, auto-block regeneration vs prose-rewrite rules (report-only when uncertain), first-run migration detection per design D6 — verify by running a dry-run (report-only) of diff-driven mode on a recent git range and confirming the reported targets match manual expectation
- [x] 4.3 Write the quality-gate section: `./mvnw site` must pass, marker balance check, personal-detail scan (usernames, `/Users/<name>` paths), link/anchor sanity — verify each gate command runs standalone against the current doc tree

## 5. End-to-end verification

- [x] 5.1 Run a full dry-run audit (scan all sources, report drift, no edits) and verify the report lists at least the known stale items (missing architecture section, personal details in `reference/toc.adoc`)
- [x] 5.2 Confirm `./mvnw site` still passes with the skill added (no doc content changed by this change) — verify exit code 0
