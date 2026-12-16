# Original Phase 7A/7B Impact Engine — continuation

**Date:** December 8, 2026
**Status:** Phase 7A and 7B remain partially ready. Phase 7C and 7D are not
included.

## Prior implementation preserved

The initial Phase 7 increment preserved the six legacy operational impact
metrics and added the versioned dataset-scoped `analysis` contract. Its
same-snapshot source-hash/position count remains conditional on verified,
complete operation evidence. Strict evaluation comparison remains the default;
existing purpose-aware model/retraining modes and the explicit matched-record
unavailable state remain in place. No historical values or identities were
synthesized.

## Selected artifact and repair lineage

`GET /api/v1/impact-metrics/{dataset_id}` accepts optional
`repair_operation_id`; the existing impact POST payload accepts the same
optional field. The service requires a completed operation for the selected
dataset and follows explicit `artifact_lineage.parent_operation_id` links,
bounded to 100 ancestors. Recorded parent/output hashes must agree with each
repair record, and every ancestor output must exist under processed storage,
match its SHA-256, and record successful verification. The chain must terminate
at the registered original hash, whose stored artifact is separately verified.
Missing, cyclic, inconsistent, corrupt, unbound, or path-escaping lineage
fails closed; the service never silently substitutes the original. Legacy
operations that lack explicit hash-bound lineage cannot be selected through
this path. No migration was introduced.

Inspection is limited to CSV/XLSX, 32 MiB per artifact and 500,000 parsed rows.
The byte limit applies to the registered original as well as every repair
output; the row limit is enforced during tabular parsing. These bounds do not
modify immutable artifacts.

## Implemented metric calculations

For a verified selected branch the response includes original row count,
immediate selected source row count (the selected repair's parent output or
the original for a root operation), final retained row count, net row-count
change (`final - original`), and retention rate (`final / original`);
retention is unavailable for an empty original. It also reports before/after
column counts, total missing cells and missing-cell fraction (each divided by
that artifact's own cell count), and before/after full-row duplicate counts.

These are descriptive artifact differences, not proof of improvement or
remediation causation. Net reduction is not distinct removed-identity
evidence. Exact removed and quarantined counts remain unavailable; equal row
counts do not prove the same records were retained. The operation-level
`affected_rows` sum remains separate and may overlap.

## Identity, entities, quarantine, detector and partitions

The initial same-source affected-position scheme is preserved. This
continuation adds no persistent identity mapping through sorting, filtering,
deduplication, cumulative transformations, or quarantine and does not infer
identity from content hashes, current positions, or mutable values.
Cross-artifact unique affected/retained/removed identities, unique affected
entities (including composite keys), and identity coverage remain unavailable
unless existing same-snapshot evidence qualifies. Historical identities are
not fabricated.

No explicit bounded before/after leakage rescan was added. Workflow-recorded
resolved findings remain distinct from independently verified resolutions;
residual/new exact finding matching and comparable leakage reduction remain
unavailable. Detector applicability changes are not counted as verified
resolutions.

Partition composition, label proportions, class distribution, overlap,
contamination, temporal ordering, and reassignment are not calculated here.
No arbitrary partition labels are inferred.

## Evaluation and scientific comparison

No prediction-level local evaluation persistence was added. Existing local
aggregate records therefore cannot support verified matched-record
recomputation; metrics-only imports cannot support record matching either.
Matched comparison remains explicitly unavailable where identity and aligned
targets are absent. Aggregate metrics are not expanded into fabricated
predictions.

Existing strict compatibility and comparison purposes remain unchanged.
Different model identities are allowed only in the already-supported explicit
model/retraining paths when their current evidence requirements pass.
Different populations remain descriptive without verified identity evidence.
Existing metric deltas retain their direction/percentage-point behavior.
No causal or statistical-significance claim is made.

## API, security and validation

The additive `analysis.schema_version: "1.0"` and six-field legacy `metrics`
object are preserved. Optional selection is passed to the existing impact
service; history remains owner-scoped. Responses contain aggregate evidence,
not raw dataset rows or private artifact paths. The calculation enforces the
route's dataset ownership, same-dataset repair rows, explicit lineage, path
containment, integrity hashes, successful repair verification, and bounded
parsing.

Focused disposable validation on December 8, 2026:

```text
tests/test_impact_analysis.py
tests/test_evaluation_execution.py
tests/test_external_evaluation_import.py
28 passed, 0 failed, 29 warnings
```

The synthetic selected-artifact API test used arbitrary column names and a
fixture-owned original/output pair. This was service/API testing, not browser
E2E. Repair/detector suites, Docker worker execution, frontend tests,
TypeScript/build, broader security matrix, and manual workflow verification
were not run in this continuation. No Docker image was rebuilt. No protected
persistent database, backup/recovery snapshot, credential, or existing user
dataset/model/repair artifact was accessed. Tests used disposable databases
and temporary synthetic files.

## Remaining integration work

Phase 7A remains **PARTIALLY READY** until generic original-record lineage,
distinct affected/retained/removed/quarantined row accounting, entity
identity, explicit artifact-aware detector rescans with comparable evidence,
and partition-aware quality calculations are implemented and validated.

Phase 7B remains **PARTIALLY READY** until new local evaluations persist
bounded integrity-protected prediction and original-record identity evidence,
matched-record metrics are recomputed from verified intersections, partition
impact is measured, and compatibility/metric-direction behavior is validated
for supported evidence modes.

Phase 7C must build the Impact Analysis workspace against real
status/value/evidence/reason fields without treating unavailable as zero.
Phase 7D must integrate only verified impact outcomes into assurance reporting.
