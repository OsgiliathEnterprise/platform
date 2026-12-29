# AGENTS.md

## Documentation

Platform documentation uses distributed Antora fragments:

* `docs/` — the root `platform` aggregate and end-to-end user story.
* `ansible/roles/tcharl.*/docs/` — the documentation owned by each first-party role repository.
* `docs/modules/ROOT/pages/toc.adoc` — the master table of contents.
* `docs/modules/ROOT/pages/how/how-to/setup-dev-environment-contributor.adoc` — the contributor entry point.

Build the complete site, including all checked-out role fragments and the Lunr search index, with:

```bash
npm ci
npm run docs:build
```

The generated site is written to `build/site`. Use `npm run docs:clean` to remove previous build output.

## Antora authoring rules

Every component follows the same layout under `docs/modules/ROOT/`:

* `antora.yml` declares the component descriptor and `modules/ROOT/nav.adoc` navigation.
* `pages/index.adoc` and `pages/toc.adoc` are the **only** files directly under `pages/`.
* Every other page belongs under `pages/{why,what,how}/{explanation,tutorial,how-to,reference}/` with a meaningful filename.
* Each page belongs to exactly one Diataxis quadrant, encoded by its parent directory. Split mixed-quadrant content and cross-link with Antora `xref:` targets.
* Tutorials are end-to-end, sequential learning walkthroughs. How-to guides solve one task and use **Prerequisites → numbered Steps → Verification**. Explanation pages cover rationale, architecture, trade-offs, and topology. Reference pages contain neutral facts, catalogs, and variable tables.
* When audiences diverge, create dedicated `-user`, `-admin`, `-architect`, or `-contributor` pages and place shared mechanics in `partials/`, included with Antora `partial$` directives.
* Every role fragment includes a reusable `partials/pitch.adoc`, an architecture illustration, and a `how/reference/role-variables.adoc` reference page.
* Auto-generated facts appear only between `// BEGIN AUTO-GENERATED: <name>` and `// END AUTO-GENERATED` markers in reference pages. Never hand-edit content inside those markers.
* Architecture models live in `docs/diagrams/workspace.dsl` at context and container levels only. Compiled SVGs live in `docs/modules/ROOT/images/diagrams/`.
* Never include personal usernames, personal email addresses, SSH public keys, vault secrets, or local absolute home paths. Use neutral placeholders such as `<your-user>`, `<local-user>`, `<ipa-user>`, and `~/.ssh/id_osgiliath`.

## Systematic documentation updates

Whenever you add, modify, or remove a role, playbook, inventory group, or user-facing capability:

1. Update the platform topology and role-value map in `docs/modules/ROOT/pages/what/explanation/reference-topology-and-roles.adoc`.
2. Keep the ordered user story in `docs/modules/ROOT/pages/index.adoc` and `toc.adoc` aligned with actual playbook execution order.
3. Update or add the relevant persona-specific tutorial and how-to guides in the owning role fragment.
4. Register every new first-party role fragment in `antora-playbook.yml` and link it from the platform aggregate.
5. Update each section's Antora navigation and table of contents so every page is reachable.

## Verification gates

After any significant documentation, role, playbook, variable, or repository-structure change, run `/update-platform-docs` (skill: `.opencode/skills/update-platform-docs`). It regenerates auto-generated blocks, synchronizes C4 diagrams when required, and applies the distributed-fragment quality gates.

Before finishing a documentation change, verify:

1. `npm run docs:build` exits 0 and generates `build/site/search-index.js`.
2. Every `pages/` root contains only `index.adoc` and `toc.adoc`; every non-root page matches the required intent and Diataxis path.
3. Every `// BEGIN AUTO-GENERATED:` marker has a matching `// END AUTO-GENERATED` with no nesting.
4. Personal-detail scans find no personal usernames, personal emails, or `/Users/<name>` paths in documentation.
5. Every first-party `ansible/roles/tcharl.*` role except `tcharl.test_role` is registered under `content.sources` in `antora-playbook.yml`.
