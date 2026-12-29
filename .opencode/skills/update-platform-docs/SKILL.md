---
name: update-platform-docs
description: Update distributed Antora platform documentation (docs/ and ansible/roles/tcharl.*/docs/) based on a change. Diff-driven mode maps changed code paths and submodules to affected Antora fragments; full-audit mode scans all sources of truth and fixes drift. Regenerates auto-generated fact blocks, enforces the index.adoc/toc.adoc root rule and {why,what,how} × Diataxis hierarchy, syncs C4 diagrams via Structurizr DSL, and gates every run with npm run docs:build.
compatibility: Requires Node.js (npm run docs:build quality gate); Java + structurizr-cli + graphviz only when re-rendering docs/diagrams/workspace.dsl.
---

# Update Platform Docs (Antora Fragments)

Keep the `platform` aggregate (`docs/`) and all first-party role fragments (`ansible/roles/tcharl.*/docs/`) in sync with the codebase.

## References

- `references/doc-tree.md` — Antora fragment & aggregate directory tree, `{why,what,how} × {explanation,tutorial,how-to,reference}` rules, persona-page + `partials/` policy
- `references/sources-of-truth.md` — reverse-lookup table: changed path / submodule pattern → affected Antora fragment pages + auto-generated blocks
- `references/structurizr.md` — C4 conventions (context + container levels only), `docs/diagrams/workspace.dsl`, SVG compilation into `docs/modules/ROOT/images/diagrams/`

## Scripts

- `scripts/scan-sources.sh` — extract mechanical facts from the codebase (role catalog, per-role `defaults/main.yml` variable tables, playbook list, directory tree)
- `scripts/render-diagrams.sh` — compile `docs/diagrams/workspace.dsl` to SVGs in `docs/modules/ROOT/images/diagrams/` via `structurizr-cli` + `dot`

## Modes

1. **Diff-driven** (primary): accept a change description (git range, submodule diff, PR reference, or natural language), normalize to changed paths across `platform` and `ansible/roles/tcharl.*`, classify affected doc targets, and update only those.
2. **Full-audit**: scan all sources of truth, compare against `docs/` and `ansible/roles/tcharl.*/docs/`, report every stale section, and fix each one.

## Input Normalization

| Input style | Normalization command | Notes |
|---|---|---|
| Git range (`master..HEAD`, `HEAD~5..HEAD`) | `git diff --name-status <range>` (plus `git -C ansible/roles/tcharl.<x> diff <old>..<new>` for changed submodule pins) | Parse A/M/D status |
| PR reference (`#123` or URL) | `gh pr view <num> --json files` | Fall back to `git diff --name-status <base>...<head>` |
| Natural language ("I added role tcharl.foo") | Inspect `ansible/roles/tcharl.<x>/` and `ansible/<name>.yml` | Confirm with user when ambiguous |

## Classify → Plan → Apply → Gate

1. **Classify** against `references/sources-of-truth.md`:
   - Platform-wide changes map to `docs/modules/ROOT/pages/**`.
   - Role changes map to `ansible/roles/tcharl.<role>/docs/modules/ROOT/**` (and `role-catalog` in `docs/`).
2. **Plan** one action per target (`regenerate-block`, `rewrite-prose`, `scaffold-fragment`, `remove-fragment`, or `report-only`). Present the plan before applying.
3. **Apply**:
   - Regenerate auto-generated blocks strictly between `// BEGIN AUTO-GENERATED: <block-id>` and `// END AUTO-GENERATED` inside `reference/` pages (`docs/modules/ROOT/pages/what/reference/role-catalog.adoc`, `repository-layout.adoc`, `docs/modules/ROOT/pages/how/reference/playbooks-catalog.adoc`, and `ansible/roles/tcharl.<role>/docs/modules/ROOT/pages/how/reference/role-variables.adoc`).
   - Preserve the strict root rule (`pages/index.adoc` and `pages/toc.adoc` ONLY at `pages/` root) and `{why,what,how}/{explanation,tutorial,how-to,reference}/` paths.
   - Use dedicated persona pages (`-user.adoc`, `-admin.adoc`, `-architect.adoc`, `-contributor.adoc`) with shared `partials/` whenever targeting multiple populations.
   - If `docs/diagrams/workspace.dsl` changed, run `scripts/render-diagrams.sh`.
4. **Gate**: Run all five quality gates below.

## Quality Gates

1. **Antora site build** — `npm run docs:build` exits 0 (`failure_level: error` validates AsciiDoc syntax, cross-component `xref:`, `partial$` includes, images, and Lunr search index generation).
2. **Root-file & path compliance** — every `docs/modules/ROOT/pages/` contains strictly `index.adoc` and `toc.adoc` at root, and every subdocument matches `pages/(why|what|how)/(explanation|tutorial|how-to|reference)/*.adoc`.
3. **Marker balance** — every `// BEGIN AUTO-GENERATED:` has a matching `// END AUTO-GENERATED` with no nesting across `docs/` and `ansible/roles/tcharl.*/docs/`.
4. **Personal-detail scan** — zero personal usernames, personal emails, or `/Users/<name>` paths in `docs/` or `ansible/roles/tcharl.*/docs/`.
5. **Playbook coverage** — every first-party `ansible/roles/tcharl.*` role (excluding `tcharl.test_role`) is registered under `content.sources` in `antora-playbook.yml`.
