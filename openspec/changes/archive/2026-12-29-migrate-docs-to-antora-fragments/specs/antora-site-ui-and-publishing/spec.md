# Spec Delta

## Purpose

Defines how the Osgiliath documentation site is aggregated from distributed Antora fragments, indexed for offline client-side search, styled for end-user readability and lifecycle navigation, validated on pull requests, and published to GitHub Pages without Maven.

## ADDED Requirements

### Requirement: Antora playbook aggregates platform and role fragments
The root documentation build SHALL aggregate the main `platform` component (`docs/`) and every first-party `tcharl.*` role fragment (`ansible/roles/tcharl.*/docs/`) into a single static HTML site, setting the `platform` component landing page as the site start page and failing the build on unresolved cross-references.

#### Scenario: Full site build succeeds offline from checked-out worktree
- **WHEN** the documentation build command runs in a repository checkout with initialized submodules
- **THEN** it exits with code 0 and emits HTML pages for the `platform` aggregate and every registered first-party role fragment

#### Scenario: Broken cross-reference fails the build
- **WHEN** any `.adoc` page contains an unresolved `xref:` target across or within fragments
- **THEN** the documentation build exits with a non-zero status and reports the broken reference

### Requirement: Embedded offline full-text search
The generated documentation site SHALL embed a client-side search index built at generation time covering page titles, headings, body prose, and role variable reference tables across the `platform` component and all aggregated role fragments, requiring no external search backend.

#### Scenario: Reader searches across fragments
- **WHEN** a reader enters a role capability or variable name in the site search bar on the static build output
- **THEN** matching results from both the `platform` aggregate and individual role fragments appear with direct links to the target sections

#### Scenario: Keyboard shortcut focuses search
- **WHEN** a reader presses `/` or `Cmd+K` (`Ctrl+K`) on any documentation page
- **THEN** keyboard focus moves to the header search input

### Requirement: Persistent user-story navigation across fragments
The site navigation sidebar SHALL keep the ordered platform deployment lifecycle (Prerequisites, Phase 1 Provisioning, Static DHCP Intermission, Phase 2 Configuration, and Day-2 Workloads) visible and navigable even when the reader views a page inside an individual role fragment, and role entry pages SHALL provide sequential previous/next links along that story.

#### Scenario: Lifecycle context remains visible inside a role fragment
- **WHEN** a reader navigates from the `platform` user story into the `fail2ban` fragment
- **THEN** the navigation sidebar still displays `fail2ban` in its ordered position before firewall/routing within the platform lifecycle while exposing `fail2ban`'s own `Why`, `What`, and `How` tree

#### Scenario: Sequential story progression between fragments
- **WHEN** a reader reaches the bottom of a role fragment's landing page that participates in the deployment story
- **THEN** links to the preceding and succeeding steps in the user story are displayed

### Requirement: End-user visual theme and reading ergonomics
The generated site SHALL render a responsive end-user theme providing light and dark color modes, a constrained reading column with a sticky on-this-page table of contents, Intent/Diataxis/Persona metadata badges on articles, tabbed code/configuration blocks, and one-click copy buttons on all code listings.

#### Scenario: Theme toggle persists reader preference
- **WHEN** a reader switches between light and dark mode in the site header and navigates to another fragment page
- **THEN** the selected color mode remains active without flashing or reverting

#### Scenario: Code listings provide copy interaction
- **WHEN** any page containing source or configuration code blocks is rendered
- **THEN** each code block exposes a copy control that copies the listing text to the clipboard

### Requirement: Automated PR validation and GitHub Pages publishing
Continuous integration SHALL initialize all git submodules, execute the Antora build with strict link validation on pull requests targeting the default branch, and publish the generated static site (including the search index) to GitHub Pages on pushes to the default branch without invoking Maven.

#### Scenario: Pull request validates documentation build
- **WHEN** a pull request targeting `master` modifies documentation or submodule pointers
- **THEN** the PR workflow checks out submodules and runs the Antora build check without publishing

#### Scenario: Default-branch push publishes static site
- **WHEN** commits are pushed to `master`
- **THEN** the publishing workflow builds the Antora site with all role fragments and deploys the static artifact to GitHub Pages
