# Original Phase 7A/7B — Evidence-driven impact analysis foundation

**Date:** December 8, 2026
**Status:** Phase 7A and 7B are partially ready for integration. This does not
complete Phase 7; Phase 7C premium workspace and Phase 7D assurance
integration remain separate.

## Existing implementation and confirmed limitations

The previous impact implementation computed six dataset-level operational
metrics: total/open/high-severity findings; total/completed repair operations;
and the sum of operation-level `affected_rows`. That sum can overlap and is
not a distinct-row count. Persisted evaluation compatibility was strict and
already withheld metric deltas when evidence scope differed. Local evaluation
results persist aggregate metrics and bounded regression diagnostics, not
record-level prediction IDs. Repair records contain additive
`artifact_lineage` and, for supported recent operations, source-position and
verification metadata; historical records may not.

No independently comparable detector rescan is persisted as evidence of
finding resolution. Completed operations alone do not establish that every
finding was removed. The impact summary does not select or inspect a specific
repair artifact, so full before/after dataset and partition accounting cannot
be established from it.

## Phase 7A implementation

`workflow_service.impact_analysis` supplies an additive versioned `analysis`
object on the existing authenticated impact POST and GET endpoints. The
existing `metrics` object remains unchanged for old consumers.

The v1 contract includes analysis ID/time, dataset scope, explicit
not-selected/unavailable original and repaired artifact/lineage states,
persisted finding totals and detector/severity groups, open and
workflow-recorded resolved counts, operation counts and operation-level row
sum, row identity coverage/status, dataset-quality and partition assessment
states, model-performance separation, warnings, and reasons for unavailable
evidence. Existing evaluation references remain in their current field.

An operation's row positions contribute only when metadata declares
`source_sha256_plus_zero_based_position_v1`, the positions are valid and
unique, their recorded digest matches, and recorded verification states that
all checks passed and execution completed for selected rules. Identities
deduplicate by `(input_file_sha256, zero_based_source_position)`. They are
reported only if every completed operation is covered and all use one source
snapshot. Different snapshots are not joined without a validated mapping.
The original operation-level sum is preserved separately. Identity evidence
processing is bounded to 500 completed operations and 100,000 positions per
operation; uninspected/truncated evidence makes the unique metric unavailable.

Recorded `resolved`/`fixed` finding statuses are reported separately from
verified resolutions. Verified resolutions, newly introduced findings,
residual detector rescans, entity counts, original/selected/retained/removed/
quarantined rows, retention/removal rates, dataset-quality deltas, and
partition composition remain explicitly unavailable or not assessed in this
increment. No artifacts are scanned, no raw records are returned, and no
finding is declared absent from a completed repair alone.

## Phase 7B comparison compatibility

`POST /api/v1/model-evaluations/compare` accepts optional
`comparison_mode`; omission retains `strict_identical_population`.

| Mode | Current behavior |
|---|---|
| `descriptive` | Show independent evaluations; withhold metric deltas. |
| `strict_identical_population` | Existing strict evidence equality; default. |
| `model_versus_model` | Model ID/hash may differ; source artifact and evaluation protocol must still match. |
| `retraining_impact` | Different model identity is allowed under the same common-source/protocol requirements; differences remain observational, not causal. |
| `verified_matched_record` | Explicitly `MATCHED_COMPARISON_UNAVAILABLE`; local prediction IDs/targets are not persisted for this workflow. |
| `remediation_impact` / `partition_impact` | No population relaxation; absent record identity evidence, comparison stays descriptive. |

For model/retraining modes, dataset, sample count, target, partition and
label, ordered feature configuration, task, output interpretation,
preprocessing, class semantics, metric definitions, evidence origin, source
kind, source operation and source hash remain compatibility checks. Equal
counts alone do not prove identical populations. Existing metric direction,
percentage-point handling, evidence-origin distinctions and no-causal-claim
behavior are preserved.

## Security and data isolation

The existing authenticated owner-scoped dataset and comparison routes remain
in force. Impact reads persisted structured summaries only and does not
return raw dataset rows, private paths, or credentials. No schema migration,
worker call, Docker rebuild, training, persistent database access, recovery
snapshot access, or existing user artifact access was performed. Tests used
the explicit in-memory SQLite bootstrap and test-owned temporary fixtures.

## Validation

Executed after implementation:

```text
tests/test_impact_analysis.py
tests/test_evaluation_execution.py
tests/test_external_evaluation_import.py
27 passed, 0 failed, 28 existing warnings
```

Coverage includes backward-compatible six metrics; two independently named
synthetic dataset schemas; detector/severity breakdowns; overlapping
same-snapshot row identities; unavailable legacy identity evidence; strict
versus explicit different-model comparison; same-source compatibility;
different-source rejection; matched-record unavailable status; and existing
external-evaluation import behavior. This is focused unit/service/API
validation, not browser E2E, full backend regression, actual worker
verification, or broad multi-lineage scientific validation. No frontend
source changed, so frontend tests, TypeScript and production build were not
run. Docker was not required and was not invoked.

## Remaining limitations and manual verification

Still required for full Phase 7A: bounded artifact-aware rescans with
comparable detector configuration and stable finding identities; selected
repair artifact and verified ancestor resolution; cross-artifact row lineage;
actual row/entity/quarantine accounting; quality and arbitrary-label
partition comparisons; and unavailable-evidence/history coverage beyond this
summary contract.

Still required for full Phase 7B: prediction-level identity/target persistence
for local execution; verified matched-subset metric recomputation; common
population comparisons across distinct repaired hashes where record evidence
permits; richer per-class/regression metric change reporting; and API security
matrix coverage for every purpose mode. Do not infer statistical significance,
leakage causation, or remediation causation.

Manual check with disposable synthetic data:

1. Call `GET /api/v1/impact-metrics/{owned_dataset_id}` and confirm the legacy
   `metrics` values coexist with `analysis.schema_version`, dataset scope,
   timestamp, finding groups and explicit unavailable reasons.
2. Use overlapping completed repairs with verified same-source position
   metadata and confirm the operation sum differs from the deduplicated
   identity count; use a legacy operation and confirm unique identities
   become unavailable.
3. Compare evaluations without `comparison_mode` and confirm strict behavior
   remains. Then use `model_versus_model` for different models on the same
   verified source/protocol and confirm deltas are allowed but no causal
   statement is emitted.
4. Change the source hash or population and confirm comparison is
   descriptive. Request `verified_matched_record` and confirm it reports
   unavailable rather than estimating from aggregate metrics.
5. Confirm the existing Impact Analysis page still renders its legacy fields;
   the advanced workspace visualization is Phase 7C.

## Continuation note — December 8, 2026

This entry records the initial impact-summary checkpoint. A later continuation
added optional selection and verification of a completed, explicit repair
lineage, plus bounded artifact-backed row counts and descriptive column,
missingness, and duplicate comparisons. It does not implement cross-artifact
row/entity identity, exact removed/quarantined records, detector rescans,
partition impact, local prediction identity persistence, or matched-record
metric recomputation. See
`2026-12-08-original-phase-7a-7b-impact-engine-completion.md`.
