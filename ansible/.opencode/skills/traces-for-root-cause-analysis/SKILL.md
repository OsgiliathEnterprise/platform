---
name: traces-for-root-cause-analysis
description: "Diagnose performance regressions and incidents by comparing incident-window traces against a healthy baseline — rank spans by latency/error delta, drill into individual traces, correlate by host/version/dependency, and trace the fan-out to the leaf."
version: 1.0.0
author: Hermes Agent
license: MIT
category: observability
triggers:
  - performance regression (slowness / elevated errors) with no obvious cause in logs or dashboards
  - incident root-cause analysis using distributed traces
  - comparing a degraded time window against a healthy baseline
  - localizing which span, host, cluster, or deployment version caused a regression
metadata:
  hermes:
    tags: [distributed-tracing, root-cause-analysis, incident-response, baseline-comparison, regression, observability]
    related_skills: [distributed-tracing-fundamentals, distributed-tracing-instrumentation, opentelemetry-setup]
---

# Use Traces for Incident Root-Cause Analysis (Baseline Comparison)

## Overview

When performance regresses (slowness, elevated errors), compare traces captured *during* the incident against a *baseline* from when the system was healthy. The diff — which spans got slower, which started erroring, which hosts/clusters are affected — narrows the root cause far faster than logs and dashboards alone. Aggregate statistics answer **what**; individual traces answer **why**.

## When to Use

- A user-facing operation degraded (p99 up, errors up) and you need a fast, evidence-backed root cause
- You have a trace store with aggregate statistics (per-span latency percentiles, error rates, host/version breakdowns)
- Logs and dashboards alone are too noisy or uncorrelated to localize the fault

## Input parameters

- `incident_window`: time range of the regression (e.g. `14:00–15:30 UTC`)
- `baseline_window`: a prior healthy window of comparable traffic (same day earlier, or previous business day)
- `entry_service` / `endpoint`: the user-facing operation that is degraded (e.g. `POST /orders`)
- `backend`: trace store with aggregate statistics

## Steps

1. **Pin the symptom in traces.** Filter traces for `entry_service`+`endpoint` in the incident window. Confirm the user-visible degradation is actually visible (p99 up, error span count up) — don't chase symptoms you can't see in trace data.
2. **Pull aggregate statistics per span for both windows.** For every distinct span name: mean/p95/p99 duration and error rate in the incident window *and* the baseline window.
3. **Compute the delta per span.** Rank spans by `incident_p99 − baseline_p99` (and error-rate delta). The span(s) whose latency/error profile changed the most are your prime suspects. A span that was fast in baseline and slow in incident — while its siblings are unchanged — is the regression site.
4. **Drill into individual incident traces of the suspect span.** Open a few slow incident traces; read the suspect span's attributes/events: which host, which downstream, which error message. Aggregate answers *what*; individual traces answer *why*.
5. **Correlate with dimensions.** Break the suspect span's incident data down by host, region, service version, and downstream dependency. Concentration (all slow traces hit hosts in one cluster, or only a new deployment version) identifies the scope — e.g. an overloaded primary database found by comparing incident requests to an earlier baseline.
6. **Trace the fan-out.** If the slow span calls downstream services, repeat the comparison one level down until you reach a leaf (a DB, a cache, a third-party API) whose behavior changed. Stop when the degraded span is one you (or an owner) can act on.
7. **Record the root-cause chain.** Write down: user-visible symptom → degraded entry span → root-cause span → dimension concentration (host/cluster/version/dependency). This chain is the evidence for the fix and the postmortem.

## Error handling and edge cases

- **Baseline mismatch**: baseline traffic mix differs from the incident (e.g. a different campaign running). Compare like-with-like: filter both windows to the same endpoint/user segment, or normalize by span counts.
- **Clock skew**: spans on different hosts can be out of order or negative-duration. Filter out spans with `end < start` before computing deltas.
- **Sampling hides the signal**: if the regression is rare (a specific customer segment), fixed-rate sampling may contain zero affected traces. Use tail/biased sampling on the failure condition if available, or raise the sample rate for the incident window.
- **Correlated-but-not-causal changes**: many spans slow down together (a network blip). Look for the *first* span in the causal chain to degrade (earliest start-time shift) rather than the loudest one.

## Verification

1. The root-cause span's delta is large relative to its siblings' deltas (the change is localized, not uniform).
2. Individual incident traces of that span show a concrete, consistent explanation (same error string, same host set).
3. Mitigating the root-cause span (rollback, reschedule, vendor fix) measurably returns that span's p99 to baseline — confirmed by a post-fix comparison window.

## Troubleshooting

- **No span stands out** → the fault is likely below your instrumentation granularity; add finer spans on the suspect path and re-compare.
- **Deltas are uniform across all spans** → you're looking at a correlated symptom (network, shared dependency); find the *earliest* degrading span in the causal chain instead of the largest delta.
- **Zero affected traces in the incident window** → sampling is hiding a rare regression; enable tail/biased sampling on the failure condition or raise the rate for that window.

## References

- [Distributed Tracing in Practice (ebook) — Introduction: What Is Distributed Tracing?](https://www.oreilly.com/library/view/distributed-tracing-in/9781492095631/)
- Related KB notes: `howto-read-simple-distributed-trace`, `explanation-distributed-tracing-three-pain-points`
