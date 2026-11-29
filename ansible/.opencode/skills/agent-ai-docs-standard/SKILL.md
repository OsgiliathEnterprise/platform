---
name: agent-ai-docs-standard
description: "Write documentation.ai.md — a per-release machine-readable operational doc for AI agents that install and call your product."
version: 1.0.0
author: Hermes Agent
license: MIT
category: developer-tools-practices
triggers:
  - building developer tools whose users' coding agents install, configure, and call the product
  - deciding how to document a product for AI-agent consumers versus human readers
  - composing machine-readable docs (documentation.ai.md) with llms.txt and AGENTS.md
  - reducing agent failures (invented flags, wrong ports, near-miss endpoints) when agents read human-oriented docs
metadata:
  hermes:
    tags: [agent-ai-docs, documentation.ai.md, llms.txt, agents-md, developer-tools, documentation, machine-readable, open-standard]
    related_skills: [map-http-api-to-mcp-tool-schemas, agent-as-directory-pattern]
---

# Agent AI Docs Standard (`documentation.ai.md`)

## Overview

Coding agents increasingly perform the install and wiring of developer tools rather than a human reading docs in a browser. When human-oriented documentation is fed to an agent, it fails in a repeatable way: it **invents a config flag that does not exist**, reaches for the **wrong port**, or calls an **almost-right endpoint**. The root cause is not model quality — it is that the docs were written to *persuade* a human, so the agent must reconstruct facts from prose scattered across paragraphs.

**A fact an agent has to infer is a fact you failed to state.**

The fix is a second document for a different reader: `documentation.ai.md`, shipped per release alongside the human docs. It is not a terser translation — it is a different document held to a stricter standard of precision. This skill defines the format (the open **AI Docs Standard**, CC BY 4.0) and how it composes with `llms.txt` and `AGENTS.md`.

## When to Use

- You build developer tools / APIs and your users' agents already read your docs.
- You need a machine-readable operational doc that lets an agent install, configure, and call your product from *that file alone*.
- You are choosing how `documentation.ai.md` relates to `llms.txt` and `AGENTS.md`.

## Steps

### 1. Decide the two readers, write the two documents

Keep the human doc (persuasive, onboarding) and add `documentation.ai.md` (precise, self-sufficient). Requirements for the agent doc:

- **English, dense, self-sufficient** — an agent that read *only* this file can install, configure, and call the product.
- **No marketing language** — state facts, not value props.
- **Absolute honesty about status** — if a feature is early or unaudited, the file says so. An agent recommending an unstable feature on the strength of oversold docs is a real failure mode.

### 2. Use the fixed section order

The agent doc has these sections, in this order:

| # | Section | What goes in it |
|---|---|---|
| 1 | One-line identity | What the product is, in one line |
| 2 | Install / run | **Exact** commands, **exact** image names and ports |
| 3 | Configuration | **Every** env var / key, with its **default** |
| 4 | API quickstart | A **real** request/response, not pseudocode |
| 5 | Admin surface | How the first credential is obtained, common operations |
| 6 | Architecture facts | Facts that affect integration (auth model, state, limits) |
| 7 | Links | Canonical URLs |

Precision beats persuasion: exact commands, exact ports, every env var with its default, and a genuine (not pseudocode) API example.

### 3. Compose with llms.txt and AGENTS.md

The three are complementary, not competing:

| Artifact | Scope | Role |
|---|---|---|
| `llms.txt` | Site-level | Index of content across the site (a directory of links) |
| `documentation.ai.md` | Per-product, per-release | **Operational** doc — complete, not an index (closer in spirit to `llms-full.txt`) |
| `AGENTS.md` | Repository root | "README for agents" — how to work *inside a repo* (build/test/conventions) |

Rule of thumb: `AGENTS.md` tells an agent how to work inside a repo; `documentation.ai.md` tells it how to *install and call a product* from outside. `llms.txt` is the site index; the two compose cleanly.

### 4. Ship it per release

Regenerate `documentation.ai.md` with each release so image names, ports, env vars, and defaults stay current. Stale operational facts are exactly what makes agents reach for the wrong port.

## Pitfalls

- **Treating it as a terse rewrite of human docs.** It is a different document for a different reader; marketing and narrative prose must go.
- **Pseudocode in the API section.** Agents call what they are shown; a real request/response with real values is required.
- **Omitting defaults.** Every env var / key needs its default; "unspecified" forces the agent to guess.
- **Overselling maturity.** Honesty about early/unaudited features is a functional requirement, not a style choice.
- **Confusing the three artifacts.** A site index (`llms.txt`) is not an operational doc, and a repo-internal guide (`AGENTS.md`) is not a per-product install/call doc.

## Verification

- An agent that read *only* `documentation.ai.md` can install, configure, and call the product without inventing flags, ports, or endpoints.
- Every env var / key is listed with its default; the API section is a real request/response.
- The fixed section order is present and in order.
- Status is stated honestly (early/unaudited features are labeled as such).
- `llms.txt` (index) and `AGENTS.md` (in-repo) are present and consistent with the operational doc.

## References

- AI Docs Standard repository: https://github.com/iwasoftcom/ai-docs-standard
- AI Docs Standard write-up: https://iwasoft.com/blog/ai-docs-standard
- llms.txt specification: https://llmstxt.org/
- AGENTS.md (open format for guiding coding agents): https://agents.md/
- Linux Foundation — Agentic AI Foundation formation (AGENTS.md, MCP, goose)
