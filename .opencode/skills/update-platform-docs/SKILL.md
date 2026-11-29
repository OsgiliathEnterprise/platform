---
name: update-platform-docs
description: Update platform documentation (src/site/asciidoc) based on a change. Diff-driven mode maps changed code paths to affected doc pages; full-audit mode scans all sources of truth and fixes drift. Regenerates auto-generated fact blocks, enforces Diataxis quadrant compliance, syncs C4 diagrams via Structurizr DSL, and gates every run with ./mvnw site. Use when the user wants to update, refresh, or audit platform docs after a change.
compatibility: Requires Java (structurizr-cli for diagram rendering) and Maven (./mvnw site quality gate).
---

# Update Platform Docs

Keep `src/site/asciidoc` in sync with the codebase. All conventions live in data files under `references/`; this file is protocol only.

## References

- `references/doc-tree.md` — target documentation tree, per-quadrant writing rules, variable-depth policy
- `references/sources-of-truth.md` — reverse-lookup table: changed path pattern → affected doc pages + auto-generated blocks
- `references/structurizr.md` — C4 conventions (context + container levels only), DSL location, SVG compilation workflow

## Scripts

- `scripts/scan-sources.sh` — extract mechanical facts from the codebase (role catalog, per-role variable tables, playbook list, directory tree)
- `scripts/render-diagrams.sh` — compile `src/site/diagrams/workspace.dsl` to SVGs in `src/site/resources/diagrams/` via structurizr-cli

## Modes

1. **Diff-driven** (primary): accept a change description (git range, PR reference, or natural language), normalize it to changed paths, classify affected doc targets, update only those.
2. **Full-audit**: scan all sources of truth, compare against current documentation, report every stale section, fix each one.
3. **First-run migration**: if the current doc tree does not match `references/doc-tree.md`, switch to the migration protocol instead of diff-driven updates.

## Input normalization (task 4.1)

Normalize any invocation to a **list of changed paths** (repo-root-relative, with status A/M/D). One code path for all input styles (design D3):

| Input style | Normalization command | Notes |
|---|---|---|
| Git range (`main..HEAD`, `HEAD~5..HEAD`, two SHAs) | `git diff --name-status <range>` | Parse status column: A=added, M=modified, D=deleted (R100=rename → treat as delete+add) |
| PR reference (`#123` or URL) | `gh pr view <num> --json files` | Use the PR's changed file list; fall back to `git diff --name-status <base>...<head>` if `gh` is unavailable |
| Natural language ("I added role tcharl.foo") | Resolve by inspecting the repo, see below | Never guess — confirm with the user when resolution is ambiguous |

**Natural-language resolution procedure:**
1. Extract candidate entities (role names like `tcharl.<x>`, playbook names, directory names).
2. Check existence: does `ansible/roles/tcharl.<x>/` exist? If yes → changed paths = every file under that directory (status A if the description says "added", M otherwise). Read its `galaxy.yml` to confirm identity (name/version/description match what the user said).
3. Playbooks: does `ansible/<name>.yml` exist? Same treatment.
4. No match found → ask the user which paths changed; do not fabricate a path list.

Output of this step is always the same shape: `<status> <path>` lines, ready for classification.

## Classify → plan → apply → gate (task 4.2)

**0. First-run migration detection (design D6).** Before anything else, compare the actual top-level directories under `src/site/asciidoc/` against the target tree in `references/doc-tree.md`. If they do not match (e.g. legacy `reference/` layout instead of `user/`, `admin/`, `architecture/`, `contributor/`), switch to the **migration protocol** and skip steps 1–3:
- Build the new tree per `doc-tree.md`; create section `toc.adoc` files.
- Classify every existing page by content into exactly one quadrant (naming convention in `doc-tree.md`) and move it; update cross-references.
- Scrub personal details (usernames, absolute home paths) from migrated pages.
- Scaffold auto-generated blocks (`role-catalog`, per-role `variables:*`, `playbook-catalog`) using `scan-sources.sh` output.
- Present the full migration plan for approval before applying; then run all quality gates.

**1. Classify.** Match each normalized path against `references/sources-of-truth.md`: most specific pattern wins, a path matching several rows contributes the union of targets, unmatched paths are reported (never silently dropped). Result: a set of doc targets — pages and auto-block IDs.

**2. Plan.** For every target produce one action:
- `regenerate-block <block-id> in <page>` — source data changed for an auto-generated block;
- `rewrite-prose <page>` — only when the mapped source change clearly alters claims on that page;
- `scaffold-page <page>` — new role directory or missing target page;
- `delete-page <page>` — removed role (only if the page holds no hand-written prose; otherwise report);
- `report-only <page> — reason` — uncertain cases. **Never silently rewrite prose** (design D2): when in doubt, report instead of editing.

Present the plan before applying. In dry-run mode stop after presenting it.

**3. Apply.** Execute the approved plan:
- Regenerate blocks by running `scripts/scan-sources.sh`, then replacing content strictly between the matching `// BEGIN AUTO-GENERATED: <block-id>` … `// END AUTO-GENERATED` markers; never modify markers or surrounding prose.
- Rewrite prose only for planned pages, following the quadrant writing rules in `doc-tree.md`.
- New role → scaffold page (description from `galaxy.yml`, empty variable block), add catalog entry, and **add a row to `references/sources-of-truth.md`** (keep the table current).
- Removed role → delete page + catalog entry + sources-of-truth row.
- DSL changed (`src/site/diagrams/workspace.dsl`) → run `scripts/render-diagrams.sh`; update diagram narratives only if diagram content changed.

**4. Gate.** Run all quality gates below; every gate must pass before reporting completion. On failure: fix and re-run the failed gate, then report what was fixed.

## Quality gates (task 4.3)

Run in order; each is standalone-verifiable against the current doc tree.

1. **Site build** — `./mvnw site` exits 0 (validates asciidoc syntax, image references, full site assembly). Run once at the end of the run, not per page.
2. **Marker balance** — for every touched page, `BEGIN` and `END` auto-generated markers are equal in count and properly ordered (no nesting):
   ```bash
   f=<page>; b=$(grep -c '// BEGIN AUTO-GENERATED:' "$f"); e=$(grep -c '// END AUTO-GENERATED' "$f"); [ "$b" -eq "$e" ] || echo "UNBALANCED: $f ($b begin / $e end)"
   ```
3. **Personal-detail scan** — no usernames or absolute home paths in touched pages (known offender patterns; extend as new ones are found):
   ```bash
   grep -nE '/Users/[A-Za-z0-9_-]+|charliemordant' <touched pages> && echo "PERSONAL DETAILS FOUND" || true
   ```
4. **Link/anchor sanity** — every `xref:`/`link:` target in touched pages resolves to an existing `.adoc` file (relative to the page); missing targets are reported:
   ```bash
   grep -oE '(xref|link):[^ ]+\.adoc' <touched pages> | sed -E 's/^(xref|link)://' | while read -r t; do [ -f "$(dirname <page>)/$t" ] || echo "BROKEN LINK: $t"; done
   ```

A run is complete only when all four gates pass and the final report lists: pages updated, blocks regenerated, items reported-only (with reasons), and gate results.
