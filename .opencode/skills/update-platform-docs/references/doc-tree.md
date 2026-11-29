# Target documentation tree

Data file for the `update-platform-docs` skill. Defines where every doc page lives, which Diataxis quadrant it belongs to, and how deep pages may grow. The skill compares the actual tree under `src/site/asciidoc/` against this target; mismatches trigger first-run migration (design D6).

## Target tree

```
src/site/asciidoc/
├── index.adoc                  # site home: entry points per audience + reading paths
├── user/                       # SECTION 1 — end-user experience along the consumption path
│   ├── toc.adoc                # section index, ordered by quadrant (tutorials first)
│   └── *.adoc                  # tutorial-* and howto-* pages (see naming below)
├── admin/                      # SECTION 2 — configuration and administration
│   ├── toc.adoc
│   ├── *.adoc                  # howto-*.adoc admin tasks; about-*.adoc context as needed
│   ├── roles/
│   │   ├── toc.adoc            # AUTO block: role-catalog (regenerated from scan-sources.sh)
│   │   └── <role>.adoc         # hand-written description + AUTO block: variables:<role>
│   ├── playbooks.adoc          # AUTO block: playbook-catalog + hand-written descriptions
│   └── inventories.adoc        # inventory structure reference (hand-written)
├── architecture/               # SECTION 3 — repository architecture and building blocks
│   ├── toc.adoc                # section index
│   ├── overview.adoc           # explanation; embeds C4 system-context SVG
│   ├── containers.adoc         # explanation; embeds C4 container SVG
│   └── building-blocks/
│       └── *.adoc              # reference: one page per major building block (role group, playbook)
├── contributor/                # SECTION 4 — contributor documentation and best practices
│   ├── toc.adoc
│   ├── contributing.adoc       # how-to: clone → branch → test → PR
│   ├── testing.adoc            # how-to: run tests, build the site
│   └── best-practices.adoc     # explanation; AGENTS.md points to this section
```

SVG diagram assets (not asciidoc pages) live in `src/site/resources/diagrams/` as committed files named `structurizr-<ViewName>.svg`, rendered by `scripts/render-diagrams.sh` from `src/site/diagrams/workspace.dsl`. Pages embed them with relative `image::` references; verify the exact relative path against a built site (`./mvnw site`) since maven-asciidoc output layout determines it.

## Quadrant assignment — naming convention (mechanical)

Quadrant is encoded in the filename so classification and gate checks are deterministic:

| Prefix | Quadrant | Example |
|---|---|---|
| `tutorial-` | Tutorials (learning-oriented) | `user/tutorial-first-deployment.adoc` |
| `howto-` | How-to guides (task-oriented) | `admin/howto-add-a-role.adoc`, `contributor/contributing.adoc`* |
| `about-` | Explanation (orientation-oriented) | `architecture/overview.adoc`*, `user/about-consumption-path.adoc` |
| *(no prefix)* | Reference (information-oriented) | `admin/roles/tcharl.bind9.adoc`, `admin/playbooks.adoc` |

\* Legacy names without a prefix that are clearly how-to/explanation (e.g. `contributor/contributing.adoc`) keep their name; the quadrant is recorded in the page's frontmatter comment instead: `// quadrant: howto`. A page belongs to exactly one quadrant — never two. If content needs both, split it and cross-link.

## Per-quadrant writing rules

### Tutorials (`tutorial-*`)
- Learning-oriented: reader follows along to reach a goal; assumes minimal prior knowledge.
- Goal-driven opening ("In this tutorial you will deploy…"), sequential steps, every step must succeed — no dead ends.
- Imperative present tense. No "why" digressions (link to the relevant `about-*` page instead).
- One exercise per file, named by outcome (`tutorial-deploy-platform.adoc`).

### How-to guides (`howto-*`)
- Task-oriented: reader has a specific goal and wants a working solution.
- Title = imperative verb + object ("Add a new role", "Configure DNS for a service").
- Shape: prerequisites → numbered steps → verification step. Concise; no theory (link out).
- One task per file (`howto-add-a-role.adoc`).

### Reference (no prefix)
- Information-oriented: accurate, neutral, complete description of the system as it is.
- Factual statements and tables; no instructions (that is how-to), no persuasion.
- Auto-generated blocks live here only (see auto-block convention).
- One page per entity (`roles/<role>.adoc`); uniform depth regardless of role size.

### Explanation (`about-*`, plus `overview.adoc`/`containers.adoc`)
- Orientation-oriented: context, concepts, "why", trade-offs, architecture narrative.
- Prose-heavy; embeds C4 SVGs (context + container levels only — see `structurizr.md`).
- May link into other quadrants for details; never duplicates their content.

## Variable-depth policy

| Quadrant | Depth rule | Split trigger |
|---|---|---|
| Tutorials | One exercise per page; depth = length of the exercise path (typically 3–8 steps) | >10 steps or two distinct goals → split into sequential tutorials, cross-linked in order |
| How-to | One task per page: prerequisites + numbered solution + verification | Task needs >2 independent sub-decisions, or page >~150 lines → split by sub-task; parent entry links to parts |
| Reference | Uniform: one page per entity; tables complete, never truncated | Never split for brevity — reference is looked up, not read linearly. A 60-row variable table stays on its role page |
| Explanation | Depth = conceptual complexity; one concept per heading | Two independent concepts in one page → split. Architecture pages are fixed at context + container levels (no component level) |

## Section × quadrant coverage requirements

Each section must contain at least the required quadrants below (task 2.1 verification):

| Section | Required quadrants | Minimum pages |
|---|---|---|
| `user/` | tutorials, how-to | one `tutorial-*` (first deployment along the consumption path), one `howto-*` (consuming a service) |
| `admin/` | how-to, reference | one `howto-*` admin task; `roles/toc.adoc` + per-role pages; `playbooks.adoc`; `inventories.adoc` |
| `architecture/` | explanation, reference | `overview.adoc` (context SVG), `containers.adoc` (container SVG); ≥1 `building-blocks/*.adoc` |
| `contributor/` | how-to, explanation | `contributing.adoc`, `testing.adoc`; `best-practices.adoc` (target of AGENTS.md) |

## Auto-generated block convention

Mechanical facts are regenerated from source data on every relevant run; hand-written prose around them is never touched by regeneration. Markers (design D2):

```asciidoc
// BEGIN AUTO-GENERATED: <block-id> -- do not edit between markers
<content produced by scan-sources.sh / render-diagrams.sh>
// END AUTO-GENERATED
```

Rules:
- Block IDs: `role-catalog`, `variables:<role-name>` (e.g. `variables:tcharl.bind9`), `playbook-catalog`, `repo-layout`.
- Regeneration replaces content strictly between the matching markers; markers themselves are never modified or removed by the skill.
- Blocks may appear only in reference-quadrant pages (`admin/roles/*`, `admin/playbooks.adoc`, `architecture/toc.adoc`).
- Gate check: every `BEGIN` must have a matching `END` (balanced, non-nested); unbalanced markers fail the run.
