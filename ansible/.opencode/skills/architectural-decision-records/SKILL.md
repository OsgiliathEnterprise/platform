---
name: architectural-decision-records
description: "Write and maintain Architectural Decision Records (ADRs) — lightweight documentation of why significant architectural choices were made, their trade-offs, and their lifecycle status."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [adr, architectural-decision-records, documentation, decision-making, software-architecture, knowledge-management]
    related_skills: [three-layer-production-ai, trade-off-analysis-framework]
---

# Architectural Decision Records (ADRs)

## Overview

In software architecture, decisions are inevitable and often irreversible. Without documentation of *why* a decision was made, future teams either reinvent the same debates or make changes that undo carefully considered trade-offs. Architectural Decision Records (ADRs) solve this problem by creating a lightweight, structured record of each significant architectural choice.

## When to Use

- Making a decision that affects multiple components or services
- Choosing between competing architectural approaches
- Documenting a decision with long-lasting consequences
- Decisions that could be questioned or revisited in the future
- Onboarding new team members who need context on past choices

**Rule of thumb**: If someone will ask "why did we do it this way?" in six months, write an ADR.

## ADR Structure

A well-structured ADR contains four sections:

### 1. Title
A concise, descriptive title that summarizes the decision.

### 2. Context
The situation that led to this decision. Include:
- The problem or opportunity being addressed
- Relevant constraints (technical, business, organizational)
- Alternatives that were considered

### 3. Decision
The actual decision, stated clearly and explicitly. Avoid ambiguity.

### 4. Consequences
The implications of the decision, both positive and negative:
- What improves as a result?
- What degrades or becomes more difficult?
- What new dependencies or risks are introduced?
- What assumptions are being made?

## ADR Lifecycle

ADRs are living documents that evolve through these statuses:

| Status | Meaning |
|--------|---------|
| **Proposed** | The decision is being discussed |
| **Accepted** | The decision has been made and is in effect |
| **Superseded** | A newer decision replaces this one |
| **Deprecated** | The decision is being phased out |
| **Rejected** | The decision was considered but not adopted |

## Writing an ADR — Step by Step

### Step 1: Determine if an ADR is Needed

Ask: "Will this decision affect future work or be questioned later?" If yes, proceed.

### Step 2: Draft the ADR

Use this template:

```markdown
# ADR-NNN: [Title of Decision]

**Status:** Proposed
**Date:** YYYY-MM-DD
**Deciders:** [Who is involved]
**Consulted:** [Stakeholders consulted]
**Informed:** [Stakeholders kept informed]

## Context

[Describe the situation, constraints, and alternatives considered]

## Decision

[State the decision clearly and explicitly]

## Consequences

### Positive
- [What improves]

### Negative
- [What becomes harder]

### Assumptions
- [What we're assuming to be true]
```

### Step 3: Review and Approve

Share the ADR with stakeholders. Collect feedback. Update as needed. Change status to "Accepted" when approved.

### Step 4: Store with the Codebase

Place ADRs in a dedicated `docs/adr/` or `adr/` directory in the repository. Number them sequentially.

## Practical Example

```markdown
# ADR-001: Use PostgreSQL as Primary Database

**Status:** Accepted
**Date:** 2026-06-23
**Deciders:** Engineering team, product owner

## Context

The application requires a relational database for transactional data with strong consistency guarantees. The team has experience with PostgreSQL and MySQL. We evaluated both options along with MongoDB for flexibility.

The system will handle approximately 10,000 transactions per minute at peak load. Data integrity is critical — financial transactions must never be lost or duplicated.

## Decision

We will use PostgreSQL 16 as the primary database for all transactional data.

## Consequences

### Positive
- Strong ACID compliance ensures data integrity for financial transactions
- Team has existing PostgreSQL expertise, reducing onboarding time
- JSONB support provides flexibility for semi-structured data
- Active development community and long-term support track record

### Negative
- Horizontal scaling requires additional complexity (read replicas, sharding)
- Schema migrations require careful planning during peak hours
- Operational overhead of managing PostgreSQL instances

### Assumptions
- Transaction volume will not exceed 50,000 TPM within the next 18 months
- The team will maintain PostgreSQL expertise through training
```

## Tips for Effective ADRs

- **Keep them concise**: An ADR should be readable in 2–3 minutes
- **Focus on rationale, not implementation details**: The "why" matters more than the "how"
- **Be honest about trade-offs**: Documenting negative consequences builds trust and enables future re-evaluation
- **Reference related ADRs**: Decisions often build on or conflict with previous ones
- **Review periodically**: Revisit ADRs when the context changes significantly
- **Store them with the codebase**: ADRs should be discoverable alongside the architecture they describe

## Building ADR Culture

Writing ADRs is straightforward; building an ADR culture is harder:

1. **Involve stakeholders in the decision-making process**, not just the documentation
2. **Treat ADRs as living documents** — update their status when circumstances change
3. **Create superseding ADRs** rather than editing old ones
4. **Reference ADRs in discussions** — link to the relevant ADR when a related decision comes up
5. **Make them searchable** — use consistent naming and numbering conventions

## Common Pitfalls

- **Too detailed**: Turning an ADR into a design document dilutes its purpose
- **Too vague**: "We chose X because it's better" doesn't explain the trade-offs
- **Never revisited**: ADRs should be living documents, not museum pieces
- **Written in isolation**: Involve the stakeholders who will be affected by the decision

## Troubleshooting

- **Team resists writing ADRs**: Start with just the most critical decisions; show value by referencing ADRs during onboarding
- **ADRs become stale**: Schedule quarterly ADR reviews; update status to "Superseded" when context changes
- **Too many ADRs**: Not every decision needs one — focus on decisions with lasting consequences
- **ADRs ignored in practice**: Reference ADRs in code reviews and architecture discussions; make them part of the team's workflow

## References

- Michael Nygard's original ADR format (adr-tools)
- "Fundamentals of Software Architecture" by Mark Richards and Neal Ford
- "Head First Software Architecture" by Neal Ford, Raju Gandhi, Mark Richards
