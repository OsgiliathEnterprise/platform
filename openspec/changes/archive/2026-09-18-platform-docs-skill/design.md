## Context

See proposal.md for motivation. Current state that shapes this design:

- Docs live in `src/site/asciidoc`, built by asciidoctor-maven-plugin (`./mvnw site`), resources served from `src/site/resources`, published to gh-pages on push to master (`.github/workflows/documentation.yml`). PRs already run the build as a check.
- All 25 `tcharl.*` roles except `tcharl.test_role` are **git submodules** (as are `roles/oss/*` and `packer/bento`) — verified via `git ls-files -s` during implementation. Parent-repo diffs show role changes as single gitlink entries, never file paths inside a role; content drill-down requires `git -C <role> diff <old-pin>..<new-pin>`. This is encoded in `references/sources-of-truth.md`.
- The skill runs inside opencode sessions in this repo; it has shell access and file tools, but no persistent state of its own — everything it needs must live in the repo.
- structurizr-cli renders C4 diagrams to SVG locally (no SaaS), requires Java.

## Goals / Non-Goals

**Goals:**
- Make "update docs based on change X" a single skill invocation with deterministic classification and minimal, reviewable diffs
- Keep hand-written prose stable across runs (only facts regenerate mechanically)
- Reuse the existing maven site pipeline as the validation gate — no new build machinery
- Encode all conventions (doc tree, quadrant rules, path mappings, C4 levels) as data files so they evolve without touching the protocol

**Non-Goals:**
- No CI job or scheduled automation in this change — updates are on-demand, triggered by a human or agent (per project decision). A future deterministic drift-check job could reuse `scan-sources.sh` but is out of scope.
- No documentation content migration — that is the separate change `restructure-platform-docs`, which exercises the skill's first-run protocol.
- No C4 component level, no diagram formats other than SVG.

## Decisions

### D1: Skill layout — SKILL.md + references/ + scripts/

```
.opencode/skills/update-platform-docs/
├── SKILL.md              # protocol only: modes, classify→plan→apply→gate, gates
├── references/
│   ├── doc-tree.md       # target tree + per-quadrant writing rules + variable policy
│   ├── sources-of-truth.md  # path-pattern → doc-target reverse lookup table
│   └── structurizr.md    # C4 conventions (L1+L2), DSL location, compile command
└── scripts/
    ├── scan-sources.sh   # extract facts: role catalog, defaults vars, playbooks, dir tree
    └── render-diagrams.sh  # structurizr-cli export → src/site/resources/diagrams/
```

Rationale: SKILL.md stays small (protocol only) and loads fast; references are consulted per-run as needed. Conventions live in data files (`sources-of-truth.md` table, `doc-tree.md`) so adding a new role domain or doc section is an edit to one reference file, not the protocol.
Alternative considered: everything inline in SKILL.md — rejected because the path-mapping table grows with every new role and would bloat every invocation.

### D2: Update strategy — marked auto-blocks for facts, diff-driven rewrites for prose

Mechanical facts (role catalog, variable tables, repo layout) live inside `// BEGIN AUTO-GENERATED: <name>` … `// END AUTO-GENERATED` markers and are regenerated from source data on every relevant run. Prose pages are touched only when the classified change maps to them; uncertain cases are reported, not silently rewritten.

Rationale: full regeneration loses voice and produces huge diffs; pure review reports require a second pass to fix anything. The hybrid keeps diffs minimal and reviewable while guaranteeing facts never go stale.
Alternatives considered: (a) regenerate whole pages — rejected (prose loss); (b) report-only drift detection — rejected (no self-healing).

### D3: Input normalization — any change description becomes a set of changed paths

The skill accepts a git range, PR ref, or natural-language description and normalizes it to a list of changed/added/removed file paths before classification. Natural language ("I added role X") is resolved by inspecting the repo (does `roles/tcharl.X/` exist? what does its galaxy.yml say?).

Rationale: one code path for all invocation styles; agents and humans can use whichever is convenient.

### D4: Structurizr — committed DSL + committed SVGs, rendered via structurizr-cli

DSL at `src/site/diagrams/workspace.dsl`; SVGs committed under `src/site/resources/diagrams/` (the asciidoctor plugin already copies `src/site/resources` into the site output). Verified against structurizr-cli v2025.11.09: the standard release has no direct svg/png export format, so `render-diagrams.sh` runs `structurizr-cli export --format dot` and converts each per-view `.dot` file to SVG with graphviz (`dot -Tsvg`). C4 levels: context + containers only.

Rationale: committed SVGs make architecture changes visible as reviewable diffs and keep reading docs free of tooling dependencies; the resources dir is already wired in pom.xml so no build change is needed.
Alternatives considered: (a) render at maven build time — rejected (adds Java+CLI to every contributor's doc build, hides diagram diffs); (b) Structurizr SaaS — rejected (network/account dependency for a private repo).

### D5: Quality gate — `./mvnw site` as the authoritative check

Every run ends with `./mvnw site`; failure means fix-and-retry before reporting completion. Plus cheap local checks: marker balance, personal-detail scan (usernames, `/Users/<name>` paths), link/anchor sanity on touched pages.

Rationale: it is the exact pipeline CI runs and that publishes to gh-pages — passing locally means the published site will build.
Alternative considered: standalone `a2x` syntax check — faster but doesn't validate image references or full site assembly; kept as a fast pre-check only, not the gate.

### D6: First-run migration detection

If the current doc tree does not match the target layout in `references/doc-tree.md`, the skill switches to the migration protocol (build new tree, migrate content per quadrant, scrub personal details, scaffold auto-blocks) instead of diff-driven updates. This makes the one-off restructure (`restructure-platform-docs`) executable through the same skill without a separate tool.

## Risks / Trade-offs

- [structurizr-cli not installed on a contributor's machine] → `render-diagrams.sh` detects missing CLI/Java and prints install instructions; committed SVGs mean docs remain readable without rendering.
- [`./mvnw site` is slow (~1 min) or flaky (maven downloads)] → run the gate once at end of run, not per-page; CI re-runs it on every PR as backstop.
- [Prose-drift judgment is fuzzy — agent may over- or under-rewrite] → prose edits restricted to pages whose mapped source changed; when uncertain, report the discrepancy instead of editing (never silent rewrites).
- [Marker convention collides with hand-edits] → distinctive marker syntax plus a balance check in every gate run; unbalanced markers fail the run.
- [Reverse-lookup table goes stale as roles are added/removed] → `scan-sources.sh` output is compared against the table each audit run; unmapped new role directories are reported for table update.

## Migration Plan

Purely additive: creates `.opencode/skills/update-platform-docs/` only. No application code, build, or doc content changes. Rollback = delete the skill directory. The skill is inert until invoked.

## Open Questions

None blocking — the one-off content migration is tracked as change `restructure-platform-docs`.
