---
name: fitness-functions
description: "Implement automated fitness functions for architectural governance — structural tests, performance checks, and CI/CD integration to verify architectural quality attributes."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [fitness-functions, architectural-governance, evolutionary-architecture, ci-cd, automated-testing, quality-attributes]
    related_skills: [architectural-decision-records, three-layer-production-ai]
---

# Fitness Functions for Architectural Governance

## Overview

Fitness functions are automated checks that verify whether a system's architecture meets defined quality goals. They serve as guardrails that allow architecture to evolve continuously while preventing undesirable degradation.

**Key concept**: Rather than relying on subjective architectural reviews or up-front design documents, fitness functions provide measurable, automated verification.

## When to Use

- Setting up architectural guardrails in a CI/CD pipeline
- Preventing architectural drift in evolving codebases
- Verifying module boundaries and dependency rules
- Measuring code quality attributes (modularity, cohesion, coupling)
- Establishing automated architectural governance

## Prerequisites

- CI/CD pipeline (GitHub Actions, GitLab CI, Jenkins, etc.)
- Language-specific dependency analysis tools
- Access to code repository

## Workflow

### Step 1: Define Quality Goals

Identify the architectural quality attributes to protect:
- **Modularity**: Modules can change independently
- **Cohesion**: Related code stays together
- **Separation of concerns**: Cross-cutting concerns are isolated
- **Performance**: Response time and throughput targets
- **Security**: Authentication, authorization, encryption

### Step 2: The Fitness Function Testing Pyramid

Organize tests by cost and scope:

```
┌─────────────────────┐
│  Operational Tests  │  ← E2E behavior under load (few, expensive)
├─────────────────────┤
│   Security Tests    │  ← Auth, authz, encryption validation
├─────────────────────┤
│  Performance Tests  │  ← Response time, throughput, resource usage
├─────────────────────┤
│  Structural Tests   │  ← Code structure, dependencies (many, fast)
└─────────────────────┘
```

### Step 3: Implement Structural Tests

**Java/Kotlin (ArchUnit)**:
```java
@Test
void noDomainDependenciesOnInfrastructure() {
    JavaClasses importedClasses = new ClassFileImporter()
        .importPackages("com.myapp.domain");

    importedClasses().that()
        .resideInAPackage("..domain..")
        .should().onlyDependOnPackagesThat().resideInAPackage(
            "com.myapp.domain..",
            "java..",
            "javax.."
        );
}
```

**Python (dependenpy)**:
```yaml
# dependenpy.yaml
dependency_rules:
  - forbid:
      - from: app.services
        to: app.controllers
    reason: "Services should not depend on controllers"
```

**JavaScript/TypeScript (Madge)**:
```bash
# Check for circular dependencies
npx madge --circular src/
```

### Step 4: Implement Performance Fitness Functions

```bash
# Response time check in CI
curl -o /dev/null -s -w "%{time_total}" https://api.example.com/health | \
  awk '{exit ($1 > 0.5) ? 1 : 0}'

# Resource usage check
docker stats --no-stream --format "{{.MemUsage}}" myapp | \
  awk '{split($1,a,"/"); exit (a[1]+0 > 512) ? 1 : 0}'
```

### Step 5: Integrate into CI/CD

```yaml
# GitHub Actions example
name: Architecture Fitness Functions
on: [pull_request]

jobs:
  structural-tests:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run ArchUnit tests
        run: mvn test -Dtest="*ArchTest*"
      - name: Check dependency rules
        run: npx madge --circular src/
      - name: Verify module boundaries
        run: dependabot-check --config dependabot.yml
```

## Common Fitness Function Patterns

| Pattern | Tool | What It Checks |
|---------|------|----------------|
| Dependency rules | ArchUnit, dependenpy | Module boundaries, layer violations |
| Circular dependencies | Madge, ArchUnit | Import cycles between packages |
| Code complexity | SonarQube, radon | Cyclomatic complexity thresholds |
| Test coverage | JaCoCo, coverage.py | Minimum coverage percentages |
| API contract | Pact, OpenAPI diff | Breaking changes in interfaces |
| Performance | k6, Gatling | Response time SLOs |

## Troubleshooting

### Fitness functions too slow in CI
- Run structural tests (fast) on every PR
- Run performance/operational tests (slow) on scheduled basis
- Cache test results to avoid re-running unchanged checks

### False positives
- Tune thresholds gradually rather than setting strict limits upfront
- Use warning mode before making checks blocking
- Document expected exceptions with allowlists

### Team resistance to fitness functions
- Start with non-blocking (informational) checks
- Show concrete examples of architectural drift that fitness functions caught
- Frame as "safety nets" not "policing"

### Fitness functions become stale
- Review fitness functions alongside ADRs during architecture reviews
- Update thresholds as the system scales
- Remove checks that no longer reflect quality goals

## References

- [Building Evolutionary Architectures (Ford, Parsons, Kua)](https://www.oreilly.com/library/view/building-evolutionary-architectures/9781491973902/)
- [ArchUnit Documentation](https://www.archunit.org/)
