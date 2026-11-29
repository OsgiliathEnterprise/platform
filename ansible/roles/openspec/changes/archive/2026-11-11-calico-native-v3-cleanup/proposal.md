# Proposal

## Why

`tcharl.kubernetes` has already migrated Calico to the native `projectcalico.org/v3` CRDs (`kubernetes_calico_crds_file` → `manifests/v3_projectcalico_org.yaml`, applied before `tigera-operator.yaml`), matching Calico's documented native-v3 mode (https://docs.tigera.io/calico/latest/operations/native-v3-crds) — the aggregation API server it replaced is on a removal path. But the migration left residues of the old mode that are review findings under the monorepo "no dead code" rule and actively mislead standalone-role users: a commented-out API-server task block plus its orphaned support file, README documentation describing a completely different single-file `calico.yaml` install, and a standalone `calico_version` default (v3.32.1) that drifted from the v3.33.0 the integration role actually runs and validates.

## What Changes

- **Remove dead code** in `roles/oss/tcharl.kubernetes`:
  - Delete the commented-out aggregation-API-server tasks in `tasks/networking.yml` (the "Create temp directory to host calico configmap" / "Copy strict calico configmap" / "Configure tigera namespace" / "Tweak calico operator api server port" block, lines 12–50) — they belong to the retired API-server mode and are superseded by the native-v3 CRD + operator flow that follows.
  - Delete `files/api-server-config.yml` — its only consumers are the commented-out tasks (verified by repo-wide grep).
- **Align the standalone Calico default** in `roles/oss/tcharl.kubernetes/defaults/main.yml`: `calico_version: v3.32.1` → `v3.33.0` (latest 3.33 patch release). This makes the role's own Calico CI playbook (`molecule/default/calico.yml`) exercise the exact same native-v3 manifest set the production integration path uses (`calico_cni_version: v3.33.0` in `tcharl.ansible_orchestration`), instead of a stale older line.
- **Update documentation** to match the native-v3 reality:
  - `roles/oss/tcharl.kubernetes/README.md`: replace the stale `kubernetes_calico_manifest_file: https://projectcalico.docs.tigera.io/manifests/calico.yaml` section with the actual Calico variable set (`calico_version`, `kubernetes_calico_crds_file` → `v3_projectcalico_org.yaml`, `kubernetes_calico_manifest_file` → `tigera-operator.yaml`, `kubernetes_calico_configuration_file` → `custom-resources.yaml`, `kubernetes_calicoctl_file` → `calicoctl.yaml`), and document that Calico runs in native `projectcalico.org/v3` CRD mode (no aggregation API server), which requires Kubernetes 1.34+ for MutatingAdmissionPolicy (GA `admissionregistration.k8s.io/v1` on 1.36+, beta `v1beta1` on 1.34/1.35 where the `v3_projectcalico_org-v1beta1.yaml` variant applies).
  - `roles/tcharl.ansible_orchestration/defaults/main.yml` line 25: refresh the stale comment that cites a v3.30.3 `custom-resources.yaml` URL — the custom resource is rendered from `templates/calico_configuration.yml.j2` and pinned by `calico_cni_version`.

No runtime behavior change on the deployed cluster: the orchestration path already pins v3.33.0, already applies only the native v3 CRD manifest set (no `v1_crd_projectcalico_org.yaml` anywhere in the monorepo), and already creates the `APIServer` CR (which in native mode deploys the validation/defaulting webhooks pod, per the upstream doc).

## Capabilities

### New Capabilities

None.

### Modified Capabilities

None — this change removes dead code, corrects documentation, and aligns a dependency version default. No spec-level behavior changes, so this change opts out of deltas via `skip_specs: true` in `.openspec.yaml`.

## Impact

- **`roles/oss/tcharl.kubernetes`** (target role for rule-4 compliance): `tasks/networking.yml` (commented block removal), `files/api-server-config.yml` (deleted), `defaults/main.yml` (`calico_version` bump), `README.md` (Calico section rewrite).
- **`roles/tcharl.ansible_orchestration`**: comment-only touch in `defaults/main.yml`.
- **Validation surfaces**: the kubernetes role's GitHub Actions matrix (`calico.yml` playbook) covers the standalone default bump; the orchestration molecule cycle (`destroy → converge-monorepo → verify-monorepo`, scenario matched to host OS: macOS→`parallels`) is the integration gate proving the native-v3 install path stays green.
