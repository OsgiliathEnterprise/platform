# AGENTS.md

## Documentation

All platform documentation lives under `src/site/asciidoc`, organized into four audience sections, each structured using the **Diataxis** framework:

* `user/` — end-user journey (tutorials, task-oriented how-to guides, and topology/role-value explanations).
* `admin/` — operator/administration guides (security, identity management, VM/cluster operations, and role variable reference).
* `architecture/` — building blocks, repository layout, C4 diagrams (`src/site/diagrams/workspace.dsl`), and auto-generated catalogs.
* `contributor/` — contributor entry point: see `src/site/asciidoc/contributor/toc.adoc` and `src/site/asciidoc/contributor/reference-best-practices.adoc`.

Each section has a `toc.adoc` grouped by Diataxis quadrant; the site landing page is `src/site/asciidoc/index.adoc`. The Maven site (`./mvnw site`) builds HTML from these pages; the navigation menu lives in `src/site/site.xml`.

## Diataxis authoring rules

Every page belongs to **exactly one** Diataxis quadrant, encoded in its filename prefix. If content serves two quadrants, split it and cross-link with `<<file.adoc#main-title,Link text>>`.

* **`tutorial-*.adoc` (Tutorials — learning-oriented):** End-to-end, hands-on walkthroughs along the user journey with sequential, verifiable steps. Assume minimal prior knowledge, show a concrete example topology, and link out to `explanation-*` or `howto-*` pages instead of digressing into theory.
* **`howto-*.adoc` (How-to guides — task-oriented):** Focused recipes for a specific goal (e.g. authenticating/`su`/`sudo` with FreeIPA, configuring an NFS mountpoint, exposing a service via the reverse proxy). Always follow the structure: **Prerequisites → numbered Steps → Verification**.
* **`explanation-*.adoc` (Explanation — understanding-oriented):** Context, architecture rationale, trade-offs, reference topology/inventory examples, and the **added value of each role on each specific machine/group**.
* **`reference-*.adoc` (Reference — information-oriented):** Accurate, neutral facts, catalogs, and variable tables. Auto-generated blocks live only in reference pages.

## Systematic user-journey documentation updates

Whenever you add, modify, or remove a role, playbook, inventory group, or user-facing capability, systematically update the documentation as part of the same change:

1. **Topology, role added value & capability index (`user/explanation-topology-and-roles.adoc`):** Update the example inventory (`provision-vms` / `configure-vms`), the per-machine role table (or optional roles table), and the "What does what — Quick capability index" whenever a role is added to, moved between, or removed from a host group, clearly stating what it does and the concrete added value it brings to that machine.
2. **End-to-end user journey tutorials (`user/tutorial-first-deployment.adoc`, `user/tutorial-deploy-kubernetes-workload.adoc`):** Keep both tutorials aligned with the consumption path (infrastructure deployment: clone → provision → configure → FreeIPA auth → NFS mountpoints → `kubectl` → reverse proxy; workload deployment: mesh-enabled namespace → `cert-manager` TLS → storage → Istio routing → reverse proxy).
3. **User how-to guides (`user/howto-*.adoc`):** Add a new `howto-*.adoc` (or update an existing one) whenever a change introduces or alters a user workflow (e.g. LVM volumes/thin pools, `firewalld` routing/port forwarding, FreeIPA authentication/`su`/`sudo`, NFS/storage mountpoints, `cert-manager` certificates, Istio service mesh, reverse-proxy vhosts, cluster access).
4. **TOC completeness:** Every new or renamed `.adoc` page MUST be linked from its section's `toc.adoc` under the matching Diataxis quadrant heading (`Tutorials`, `How-to guides`, `Explanation`, `Reference`).
5. **Sanitization (no personal details):** Never include personal usernames, personal email addresses, SSH public keys, vault secrets, or local absolute home paths (such as `/Users/<name>`) in documentation. Use neutral placeholders (`<your-user>`, `<local-user>`, `<ipa-user>`, `~/.ssh/id_osgiliath`).
6. **Consumer appeal & SEO hygiene:** Write welcoming, scannable, copy-pasteable documentation — never walls of text. Every user-facing page should include AsciiDoc `:description:` (140–160 chars) and `:keywords:` attributes right after `[[main-title]]`, open with a clear `[.lead]` value-focused summary, use structured tables/admonitions (`TIP`/`NOTE`/`IMPORTANT`), and use `.hero-banner` / `.card-grid` + `.doc-card` (styled in `src/site/resources/css/site.css`) on landing and hub pages.

## Keeping documentation current & verification gates

After any significant change to roles, playbooks, variables, or repository structure, run `/update-platform-docs` (skill: `.opencode/skills/update-platform-docs`). It regenerates the auto-generated blocks (role catalog, repo layout, per-role variable tables) between their `// BEGIN/END AUTO-GENERATED` markers and re-renders C4 diagrams via `render-diagrams.sh`. Never hand-edit content inside those markers.

Before finishing any documentation change, verify:

1. **Auto-generated marker balance:** Every `// BEGIN AUTO-GENERATED:` has a matching `// END AUTO-GENERATED` with no nesting.
2. **Personal-detail scan:** No personal usernames or `/Users/...` paths appear in `src/site/asciidoc/`.
3. **Link & TOC sanity:** Every `<<...adoc#main-title,...>>` cross-reference resolves to an existing file, and every page under `src/site/asciidoc/<section>/` is listed in `<section>/toc.adoc`.
4. **Site build:** `./mvnw site` exits 0 (when Java/Maven is available in the environment).
