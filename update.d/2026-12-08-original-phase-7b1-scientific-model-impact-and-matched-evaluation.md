# Original Phase 7B.1 — Scientific Model Performance Impact and Verified Matched-Record Evaluation

**Date:** December 8, 2026
**Status:** PARTIALLY READY

## Root cause and implementation

Local evaluation already executed actual model inference and calculated actual
classification/regression aggregates, but discarded individual predictions
and did not persist aligned evaluated-record identities or targets. The
comparison service therefore could not verify population equality or
recalculate either model on an intersection.

The existing `run_fixed_model_evaluation` path now persists a private,
versioned sidecar after it has used the real outputs from that evaluation's
existing worker calls. It does not perform an additional inference pass to
reconstruct evidence. The same path is invoked by the existing controlled
training endpoint for held-out evaluation, retaining training-only
preprocessing and the current closed-by-default training gate.

## Identity, alignment and evidence contract

- Original-source row identities use the existing Phase 7A.2 identity
  derivation from the verified registered original artifact SHA-256 and
  original row ordinal.
- Repaired-source evaluations call the existing identity-sidecar loader for
  the exact selected operation/output. Verified lineage IDs are kept in
  artifact row order through held-out partition filtering and prediction
  batching.
- If a historical repaired artifact lacks a verified identity sidecar, the
  evaluation uses identities scoped to that exact source artifact hash and
  ordinal. Such identities may establish same-snapshot comparison only and
  are not joined across artifact hashes.
- Actual task-aligned targets and interpreted predictions are persisted;
  features and raw dataset rows are not.
- The sidecar binds evaluation/owner, dataset, model ID/hash, original/source
  hashes, selected repair operation, task, target, partition, feature and
  preprocessing configuration, class mapping/positive-class/threshold,
  prediction interpretation, evidence origin, record identities, sample
  count and version.
- Canonical evidence and file SHA-256 values bind the stored envelope to the
  evaluation reference. A sorted identity/target population digest is
  independent of prediction ordering. Limits are 3,000 records and 16 MiB;
  writes use a temporary file and atomic replacement.

The public evaluation result carries only evidence status, digests, identity
scope and counts. Private paths, identities, targets and predictions are not
returned. No schema migration or dependency was added.

## Verification and comparison

Comparison reloads and verifies the sidecar, digest, population digest,
version, owner/evaluation/dataset/model binding, prediction/target/identity
cardinality, uniqueness and protocol. With database context it also verifies
the current model bytes/hash, original dataset integrity and exact selected
repair artifact/lineage/hash. Corrupt evidence or target disagreement fails
closed and does not fall back to aggregate deltas.

`verified_matched_record` constructs the actual identity intersection. It
reports baseline/corrected evaluated counts, matched count, one-sided counts,
and per-population coverage. It validates actual target equality per shared
identity and recalculates both sides with the existing metric functions.
Empty intersections, mismatched target/task/class/metric semantics and
snapshot-local cross-hash matching are unavailable. Returned metrics are
explicitly for the matched subset only.

The strict identical-population mode remains the default. When complete
verified evidence is present, record ordering and differing source hashes do
not alone prevent strict population recognition, but model identity and
existing feature, preprocessing, prediction-interpretation and task protocol
checks remain. Explicit remediation/retraining/model-versus-model purposes
allow only their defined model differences and still require target, class
semantics, decision threshold and metric compatibility. Classification rates
use percentage-point differences; regression exposes MAE/MSE/RMSE
lower-is-better and R² higher-is-better. Per-metric direction states use
absolute delta tolerance `1e-9`. No statistical significance, causality,
generalization guarantee, or composite score is claimed.

External prediction-level imports retain external origin. Existing validated
row IDs are not silently reclassified as original-record identities.
Metrics-only imports and historical evaluations without sufficient evidence
remain descriptive/unavailable; historical predictions are never fabricated
or rerun automatically.

## Validation and safeguards

Final consolidated focused selection:

```text
104 passed, 6 skipped, 98 warnings
```

Covered new actual service-path evidence generation with a deterministic
test-double worker, identity alignment after partition selection, integrity
tampering, classification/regression matched recomputation, coverage and
comparison-service results, plus existing evaluation, import, impact and
repair/identity regression tests. Six existing Docker-worker integration cases
were skipped because `MODEL_WORKER_IMAGE` was unset. Thus this result does not
verify the pinned Docker image or actual worker inference in this continuation.
Warnings are existing framework/dependency deprecations.

Tests used explicit disposable SQLite and fixture-owned temporary source,
model and processed-artifact storage. `PYTHONDONTWRITEBYTECODE=1` and
`python -B` were used. AST parsing and scoped `git diff --check` passed. No
protected persistent database, backup, credential, private key, existing user
dataset/model/evaluation artifact, Docker image, frontend, or browser was
accessed. No migration is required.

## Remaining readiness and follow-up

- **Phase 7B.1: PARTIALLY READY.** Actual pinned-worker evaluation evidence
  validation, broader cross-owner/path/lineage/sidecar adversarial tests,
  additional generic end-to-end classification/regression cases, and
  qualifying external prediction-level original identities remain.
- **Phase 7A.2/7A.3:** remain **PARTIALLY READY**; adversarial identity
  closure, stable cross-artifact leakage finding matching, complete
  partition-integrity assessment and remaining disposition evidence are not
  completed here.
- **Phase 7B remaining:** broader scientifically compatible protocols and
  comprehensive evidence-origin/model/source security matrix remain.
- **Phase 7C:** premium impact/evaluation frontend integration remains
  separate.
- **Phase 7D:** assurance reporting integration remains separate.

No claim is made that all Phase 7A or Phase 7B is complete.

### Final backend closure follow-up — December 8, 2026

The existing pinned immutable worker image was available and reused without
rebuild or pull. Six actual-worker tests passed across original/repaired
classification evaluation, regression evaluation, controlled supported
training, and held-out evidence. Tests loaded private prediction evidence and
recomputed recorded classification/regression metrics from its aligned
targets and predictions. The consolidated relevant backend selection
reported **209 passed, 187 warnings, 0 skipped**. Evaluation evidence and
sidecar parsing receive additional strict binding/resource validation, while
overall Phase 7B remains **PARTIALLY READY** pending broader adversarial,
external prediction identity and protocol-compatibility coverage. See
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.


## Phase 7E comparison correction — December 9, 2026

The response contract accepts valid omitted/null optional compatibility details across all seven comparison purposes while rejecting unknown states and malformed arrays. Backend persistence retains source metrics but removes aggregate, percentage-point, regression and confusion-matrix differences unless compatibility is `COMPARABLE`. Matched-subset calculations still require verified prediction identities, target alignment, artifact integrity and protocol compatibility; otherwise the explicit `MATCHED_COMPARISON_UNAVAILABLE` reason is retained.

Frontend mapper fixtures cover all seven purposes. Focused Phase 7E backend validation passed 95 tests; no pinned worker was rerun. Broader protocol coverage, external prediction identity qualification and the full ownership/path/sidecar adversarial matrix remain open. Phase 7B/7B.1 stay **PARTIALLY READY**.


## Phase 7E comparison correction — December 9, 2026

The response contract accepts valid omitted/null optional compatibility details across all seven comparison purposes while rejecting unknown states and malformed arrays. Backend persistence retains source metrics but removes aggregate, percentage-point, regression and confusion-matrix differences unless compatibility is `COMPARABLE`. Matched-subset calculations still require verified prediction identities, target alignment, artifact integrity and protocol compatibility; otherwise the explicit `MATCHED_COMPARISON_UNAVAILABLE` reason is retained.

Frontend mapper fixtures cover all seven purposes. Focused Phase 7E backend validation passed 95 tests; no pinned worker was rerun. Broader protocol coverage, external prediction identity qualification and the full ownership/path/sidecar adversarial matrix remain open. Phase 7B/7B.1 stay **PARTIALLY READY**.
