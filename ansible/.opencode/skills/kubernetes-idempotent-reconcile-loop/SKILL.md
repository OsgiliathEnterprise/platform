---
name: kubernetes-idempotent-reconcile-loop
description: "Make a Go Operator's Reconcile function idempotent — existence checks before every create, verify child config matches (not just exists), reconcile the whole state per pass, and return the correct Result so repeated invocations never duplicate children or crash."
triggers:
  - "idempotent reconcile"
  - "reconcile loop duplicates children"
  - "operator requeue loop / infinite requeue"
  - "check-then-create kubernetes operator"
  - "Reconcile return value RequeueAfter"
category: kubernetes
version: 1.0.0
author: Hermes Agent
license: MIT
metadata:
  hermes:
    tags: [kubernetes, operator-sdk, reconcile-loop, idempotency, go, controller-runtime]
    related_skills: [kubernetes-operator-pattern, agent-sandbox]
---

# Idempotent Reconcile Loop (Go Operator)

> Triggered when writing or debugging the `Reconcile` function of a Go Operator — especially when children get duplicated, config goes stale after spec changes, or the controller spins in a tight requeue loop.

## Overview

Kubernetes invokes `Reconcile` **many times** over a resource's lifetime (creation, every spec change, child changes, deletion) — sometimes for reasons you didn't trigger. The function must be **idempotent**: repeated calls on unchanged state produce the same effect, never duplicate children or crash.

The four rules that make it idempotent:
1. **Existence check before every create** — reconcile runs for many reasons beyond initial CR creation; blind creates duplicate children.
2. **Verify configuration matches, not just existence** — spec changes trigger reconciles where children exist but are stale; compare child config against the parent's current spec and update when they diverge.
3. **Reconcile the whole state per pass** — a single reconcile may carry multiple simultaneous changes; don't assume only one field changed.
4. **Update Status even on no-op passes** — status fields (e.g. deployed image versions) should reflect reality regardless of whether children were touched.

## When to Use
- Writing the `Reconcile` body for a new Go Operator (Operator SDK / controller-runtime).
- Debugging duplicate child resources, stale config after spec edits, or infinite tight requeue loops.
- Reviewing an existing reconciler for idempotency before production.

## Procedure

### 1. Fetch the primary resource (SDK-generated pattern)
```go
instance := &examplev1.VisitorsApp{}
err := r.client.Get(context.TODO(), request.NamespacedName, instance)
if err != nil {
    if errors.IsNotFound(err) { return reconcile.Result{}, nil }  // deleted: nothing to do
    return reconcile.Result{}, err                                 // read error: requeue
}
```
The instance is used for both reading `Spec` (desired config) and writing `Status`.

### 2. Create children only if missing — check-then-create, never blind create
```go
found := &appsv1.Deployment{}
findMe := types.NamespacedName{Name: "myDeployment", Namespace: instance.Namespace}
err := r.client.Get(context.TODO(), findMe, found)
if err != nil && errors.IsNotFound(err) {
    // build the Deployment (labels, image, env from spec/secret refs), set owner ref, then:
    err = r.client.Create(context.TODO(), dep)
    if err != nil { return reconcile.Result{}, err }
}
```

### 3. Persist status updates even when no children changed
```go
instance.Status.BackendImage = "example"
err := r.client.Status().Update(context.TODO(), instance)
```

### 4. Choose the right return value

| Return | Meaning |
|---|---|
| `reconcile.Result{}, nil` | Done, no requeue |
| `reconcile.Result{}, err` | Failed — Kubernetes requeues automatically |
| `reconcile.Result{Requeue: true}, nil` | No error but run again immediately (serial multi-step work) |
| `reconcile.Result{RequeueAfter: 5 * time.Second}, nil` | Wait N seconds, then reconcile again (e.g. give a database time to start before starting the backend that depends on it) |

## Idempotency Checklist
- [ ] Existence check before **every** create (not just the first).
- [ ] Child names are deterministic — derived from the CR name, never random/UUID.
- [ ] Config compared against current spec; children updated when they diverge (not only created if absent).
- [ ] Whole state reconciled per pass (multiple fields may change at once).
- [ ] Status written on no-op passes too.
- [ ] `Requeue: true` is gated on an observable state change, never unconditional.

## Examples

**Stale-config fix — update the child when spec diverges:**
```go
if found.Spec.Template.Spec.Containers[0].Image != instance.Spec.BackendImage {
    found.Spec.Template.Spec.Containers[0].Image = instance.Spec.BackendImage
    if err := r.client.Update(context.TODO(), found); err != nil {
        return reconcile.Result{}, err
    }
}
```

**Gated requeue — avoid the infinite loop:**
```go
if !isReady(found) {
    // only requeue while there is still progress to make; stop once ready
    return reconcile.Result{RequeueAfter: 5 * time.Second}, nil
}
return reconcile.Result{}, nil
```

## Troubleshooting / Common Failures

| Symptom | Cause | Fix |
|---|---|---|
| Duplicate child resources appearing | Missing existence check, or non-deterministic child names | Add the `Get`-before-`Create`; derive child names from the CR name (see owner-refs/finalizers note) |
| Children exist but config is stale after a spec edit | Only checking existence, not configuration | Compare child fields against current spec and `Update` on divergence |
| Infinite tight requeue loop | Returning `Requeue: true` unconditionally with no progress condition | Gate the requeue on an observable state change; use `RequeueAfter` for timed waits |
| Status never reflects reality on no-op passes | Skipping `Status().Update` when nothing changed | Always persist status, even when children were untouched |

## Verification
```bash
kubectl apply -f deploy/crds/*_cr.yaml        # first reconcile creates children
kubectl get visitorsapp example-visitorsapp -o yaml   # status populated (backendImage set)
kubectl scale deployment <child> --replicas=0        # watch: operator recreates/heals, no duplicates
kubectl get all | grep <prefix>               # exactly one of each child type
```

## Related notes
- Wire controller watches for primary and child resources.
- Manage child resource lifecycle (owner refs + finalizers).
- Cluster impact guidelines for Go operators.
- K8s control-plane reconciliation loop (conceptual background).
