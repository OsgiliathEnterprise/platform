# Design

## Context

See `proposal.md` — Why. Current state (verified in code, not assumed):

- `roles/oss/tcharl.kubernetes/tasks/networking.yml` installs Calico in this order: `calico-system` namespace → `kubernetes_calico_crds_file` (`manifests/v3_projectcalico_org.yaml` — the native `projectcalico.org/v3` CRD set, including its `MutatingAdmissionPolicy` objects) → `kubernetes_calico_manifest_file` (`tigera-operator.yaml`) → `kubernetes_calico_configuration_file` (custom resources; the orchestration overrides this with its rendered `templates/calico_configuration.yml.j2`) → `calicoctl.yaml`. All via `kubernetes.core.k8s` with `server_side_apply`.
- Lines 12–50 of the same file hold a commented-out block (tempdir + `api-server-config.yml` copy + `tigera-operator` namespace + "Tweak calico operator api server port") from the retired aggregation-API-server mode; `files/api-server-config.yml` is referenced only by that block (repo-wide grep confirms).
- Upstream native-v3 requirements (https://docs.tigera.io/calico/latest/operations/native-v3-crds): Kubernetes 1.34+ for MutatingAdmissionPolicy (beta `v1beta1` on 1.34/1.35 with the `v3_projectcalico_org-v1beta1.yaml` variant; GA `admissionregistration.k8s.io/v1` on 1.36+ with `v3_projectcalico_org.yaml`); do not install both the v1 (`crd.projectcalico.org`) and v3 CRD sets; the `APIServer` CR is still created in native mode (deploys the webhooks pod, not the aggregation API server); `calicoctl` remains supported for `node`/`ipam` subcommands.
- Both roles pin K8s 1.36 (`tcharl.kubernetes/defaults/main.yml` `kubernetes_version: '1.36'`; orchestration `k8s_version: "1.36"`), so the GA manifest is the correct default. The upstream manifest set is verified present at tag `v3.33.0` (`v3_projectcalico_org.yaml`, `tigera-operator.yaml`, `custom-resources.yaml`, `calicoctl.yaml` all HTTP 200), and `v3.33.0` is the latest 3.33 patch release.
- No `v1_crd_projectcalico_org.yaml` / `crd.projectcalico.org` reference exists anywhere in `ansible/roles` — the "never install both CRD sets" constraint is already honored.

## Goals / Non-Goals

**Goals:**
- Zero commented-out tasks and zero orphaned files in the Calico install path of `tcharl.kubernetes` (monorepo "no dead code" rule).
- One Calico version of record for the native-v3 flow: `v3.33.0` in both roles, so the standalone CI playbook (`molecule/default/calico.yml`) tests what production runs.
- README and comments that describe the native-v3 manifest flow as actually implemented, including the K8s version gate.

**Non-Goals:**
- No switch to the Helm-chart install path from the upstream doc (see D1).
- No *semantic* change to the orchestration's `templates/calico_configuration.yml.j2` — the `APIServer` CR stays (see D3). (Round-1 verification found the CR was silently never applied due to a missing `---` document separator; restoring the separator is a defect fix realizing D3, tracked as task 5.1, not a semantic change.)
- No Calico version bump of the orchestration's `calico_cni_version` (already `v3.33.0`), no K8s version change.
- No behavioral gate added for K8s <1.34 users (documented instead; see Risks).

## Decisions

**D1 — Keep the manifest-fetch install; do not adopt the Helm path.**
The upstream doc offers Helm (`projectcalico/projectcalico.org.v3` CRD chart + `tigera-operator` chart) as an alternative to manifests. The role's existing `kubernetes.core.k8s` + `server_side_apply` flow against raw.githubusercontent URLs is the documented manifest path, needs no helm binary on targets (which this monorepo has repeatedly found missing on masters), and is already green. Adopting Helm would add a host dependency for zero behavioral gain. Alternative considered and rejected: hybrid (helm-template the CRDs, kubectl-apply the rest) — pointless indirection.

**D2 — Bump the standalone `calico_version` default to exactly `v3.33.0`.**
Rationale: v3.33.0 is the latest 3.33 patch, is the version the integration role pins and the molecule cycle validates end-to-end, and its `v3_projectcalico_org.yaml` uses the GA `admissionregistration.k8s.io/v1` API that the pinned K8s 1.36 provides natively. Alternatives: `v3.32.3` (newest patch of the stale 3.32 line — keeps the two roles divergent and tests an older native-v3 flow than production); a floating `latest` reference (breaks reproducibility, and the role pins by tag everywhere else). Pin-by-tag convention preserved.

**D3 — Keep the `APIServer` CR in the orchestration template.**
Under API-server mode the CR ran the aggregation API server; under native v3 it deploys the validation/defaulting webhooks pod instead (upstream doc: "Create the APIServer CR to deploy the webhooks pod"). Deleting it — the superficially "clean the old mode" move — would remove admission defaulting/validation. Decision: unchanged; the README wording will state this explicitly so the next reader doesn't repeat the false-positive. Verification round 1 exposed that "unchanged" had silently meant "never applied": the template lacked a `---` between the `APIServer` and `GatewayAPI` documents, so YAML merged them and only `GatewayAPI` survived. Task 5.1 restores the separator (matching upstream `v3.33.0` `custom-resources.yaml`, which separators every document) so the D3 intent actually deploys; the cycle-2 re-gate confirmed the corrected expectation: the operator brings up `calico-webhooks` (2/2 Ready) in `calico-system` and the CR reports `state: Ready` — in native-v3 mode there is no separate `calico-apiserver` namespace (that belongs to the retired aggregation apiserver).

**D4 — Delete, don't re-comment, the dead block and orphan file.**
Git history preserves the API-server-mode code; a re-commented block is exactly the review finding this change removes. The commented block also carries latent breakage (its `tigera-operator` namespace task predates the current flow and would conflict with `tigera-operator.yaml` ownership) — resurrecting it via uncomment would be wrong anyway.

**D5 — README documents the GA default and names the 1.34/1.35 escape hatch, without switching it.**
The README section will list the five real variables (`calico_version`, `kubernetes_calico_crds_file`, `kubernetes_calico_manifest_file`, `kubernetes_calico_configuration_file`, `kubernetes_calicoctl_file`) with their native-v3 URLs, state the K8s 1.34+ gate, and note that on 1.34/1.35 users must override `kubernetes_calico_crds_file` to `v3_projectcalico_org-v1beta1.yaml` (and enable the `MutatingAdmissionPolicy` feature gate on the API server). Default stays on the GA manifest because the role pins 1.36.

## Risks / Trade-offs

- [Standalone CI exercises v3.33.0 for the first time on merge] → The bump rides the existing `calico.yml` playbook in the role's GitHub Actions matrix; a failure is a one-line revert of `defaults/main.yml`. The orchestration path is unaffected (it passes its own `calico_version`).
- [A user pins `kubernetes_version` below 1.34 and `kubectl apply` of the GA manifest fails] → Documented in README (D5); not gated in code — the role already assumes the pinned version for the whole install, and an in-code gate would duplicate upstream version logic. Failing loudly at apply is acceptable and informative.
- [Deleting `files/api-server-config.yml` breaks a hypothetical external consumer] → Role-internal file referenced only by dead code; removal noted in the commit message; git restores on request.
- [Upstream removes the aggregation-API-server manifests in a future release, stranding anyone still on v1 CRDs] → Not reachable from this role: no code path applies the v1 set (verified); the README actively steers users to the native set.

## Migration Plan

Plain merge — nothing to migrate on running clusters (orchestration already runs v3.33.0 native mode). Rollback is a git revert of the single commit; no cluster-side procedure needed. Implementation order within the change: delete dead code → bump default → docs; the molecule gate runs after all three.
