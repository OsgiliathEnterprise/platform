---
name: sre-error-budget-management
description: "Define and manage SLIs, SLOs, SLAs, and error budgets for service reliability. Covers burn rate alerting, golden signals, incident lifecycle, toil reduction, and reliability patterns."
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [sre, reliability, error-budget, sla-slo-sli, incident-management, observability, golden-signals, toil-reduction]
    related_skills: [microservice-resilience, opentelemetry-deployment]
---

# SRE Error Budget Management

## Overview

**Site Reliability Engineering (SRE)** applies software engineering principles to operations. The core SRE framework revolves around three concepts:

| Concept | Full Name | Definition | Audience |
|---------|-----------|------------|----------|
| **SLI** | Service Level Indicator | A measurable metric of service behavior (e.g., latency p99, availability %) | Internal |
| **SLO** | Service Level Objective | A target value or range for an SLI (e.g., "99.9% availability over 30 days") | Internal |
| **SLA** | Service Level Agreement | A contractual commitment with consequences for breach | External |

**Key principle**: SLAs should be more conservative than SLOs. Your SLO is what you aim for; your SLA is what you guarantee.

## When to Use

- Defining reliability targets for a new or existing service
- Setting up monitoring and alerting for production systems
- Managing incident response and postmortem processes
- Balancing feature development with reliability work
- Designing capacity planning and deployment strategies
- Implementing error budget policies

## Step-by-Step Process

### Step 1: Define Your SLI
Choose a measurable metric that reflects user-facing service quality:
- **Availability**: Success rate of HTTP requests
- **Latency**: Response time percentiles (p50, p95, p99)
- **Throughput**: Requests per second capacity
- **Correctness**: Rate of correct responses

### Step 2: Set Your SLO
Define a target for your SLI with a time window:
```yaml
# Example SLO definition
sli: http_request_success_rate
window: rolling_28_days
target: "99.9%"
# This means: allow 0.1% failure rate over any 28-day period
```

### Step 3: Calculate Your Error Budget
```
Error Budget = 1 - SLO Target
```

| SLO | Error Budget | Downtime Allowed (per month) |
|-----|-------------|------------------------------|
| 99.9% | 0.1% | ~43 minutes |
| 99.95% | 0.05% | ~22 minutes |
| 99.99% | 0.01% | ~4.3 minutes |
| 99.999% | 0.001% | ~26 seconds |

### Step 4: Configure Multi-Window Burn Rate Alerts
Google SRE recommends alerting on error budget consumption rate:

| Window | Burn Rate | Alert Threshold |
|--------|-----------|-----------------|
| 1 hour | 14.4× | Budget depleted in ~2.7 days |
| 6 hours | 6× | Budget depleted in ~4.8 days |
| 1 day | 3× | Budget depleted in ~9.3 days |
| 1 week | 1.4× | Budget depleted in ~21 days |

**Action**: When error budget is consumed too quickly, halt deployments and focus on reliability. When budget is healthy, teams can push new features.

### Step 5: Monitor the Golden Signals
| Signal | Metric | Example |
|--------|--------|---------|
| **Latency** | Response time distribution | p50, p95, p99 |
| **Traffic** | Request rate | requests/sec |
| **Errors** | Failure rate | 5xx responses |
| **Saturation** | Resource utilization | CPU, memory, disk |

### Step 6: Manage Toil
**Rule**: SRE teams should spend at most **50%** of their time on operations (toil), and **50%** on engineering (automation, reliability improvements).

| Toil Example | Automation Strategy |
|-------------|---------------------|
| Manual deployment | CI/CD pipelines |
| Password resets | Self-service portals |
| Server provisioning | Infrastructure as Code |
| Log triage | Automated alerting + runbooks |

## Reliability Patterns

### Circuit Breaker
Prevents cascading failures by stopping requests to unhealthy downstream services:
- **Closed**: requests pass through normally
- **Open**: requests fail fast without hitting the service
- **Half-Open**: test requests to check recovery

### Bulkhead Isolation
Partition resources so failure in one partition doesn't affect others. Isolate user-facing, admin, and batch workloads into separate resource pools.

### Rate Limiting and Backpressure
- **Token bucket**: Allow bursts up to a limit, then throttle
- **Leaky bucket**: Smooth out request rates
- **Queue-based**: Buffer requests when downstream is slow

## Incident Lifecycle

```
Detection → Triage → Response → Recovery → Postmortem → Follow-up
```

**Key principles**:
- **Blameless postmortems**: Focus on system failures, not individual mistakes
- **Runbooks**: Documented procedures for common incidents
- **On-call rotation**: Shared responsibility, not a single hero
- **Severity levels**: SEV-1 (critical) through SEV-4 (minor)

## Deployment Strategies

| Strategy | Downtime | Risk | Complexity |
|----------|----------|------|------------|
| Rolling update | None | Medium | Low |
| Blue-green | None | Low | Medium |
| Canary | None | Low | High |
| Feature flags | None | Lowest | Medium |

## Troubleshooting

| Problem | Solution |
|---------|----------|
| Alerts fire too frequently | Review burn rate windows; adjust thresholds; add runbooks |
| Error budget exhausted too quickly | Temporarily freeze feature deployments; focus on reliability |
| SLO too aggressive for current system | Start with current performance data; improve incrementally |
| Teams ignore error budget policy | Tie error budget to deployment gates in CI/CD |
| SLA breaches occurring | Ensure SLA is more conservative than SLO; add buffer |

## References

- Google SRE Book: https://sre.google/sre-book/table-of-contents/
- Google SRE Workbook: https://sre.google/sre-workbook/
- DORA Metrics: https://cloud.google.com/blog/products/devops-sre/accelerate-dora-kpis
