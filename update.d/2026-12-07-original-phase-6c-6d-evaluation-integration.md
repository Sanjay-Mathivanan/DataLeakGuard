# Original Phase 6C + 6D — Evaluation Integration

## Original Phase 6C/6D integration — December 7, 2026

Implemented a versioned JSON external-evaluation import (`schema_version: 1.0`) with prediction-level and metrics-only modes. Import validation checks owned registered model/dataset, model and selected-source SHA-256, repair lineage, target/partition fields, exact prediction row alignment for prediction-level imports, metric values, bounded payload/sample counts, probability vectors, and metric consistency. Validation returns a canonical payload digest; confirmation revalidates and is stale-safe. A deterministic owner-scoped experiment identity rejects duplicate imports. Prediction-level metrics use the existing internal classification/regression metric functions and persist at most 100 aligned external diagnostic rows. Metrics-only results remain externally reported and never receive a locally executed/verified claim. No code or pickle input is accepted.

Evaluation history retains imported and local evidence origins. Compatibility checks include evidence origin, model/hash, task/configuration, source identity and sample scope. Incompatible comparisons withhold deltas; compatible classification differences expose percentage points and regression metrics identify lower-is-better directions. No causal leakage or universal impact conclusion is asserted. Reports snapshot available evaluation references, hashes, metrics, training summaries and compatibility; report generation itself does not execute inference. Impact Analysis exposes actual evaluation references separately from operational counts.

The Model Evaluation workspace now includes an account/dataset-scoped overview, history search/status filters, JSON guide/file/paste validation and confirmed import, evidence-origin preview, class-labelled confusion-matrix context, per-class metric table, stored regression actual/predicted and residual plots, and compatibility-limited comparisons. Existing theme, routes and application shell are preserved. Training remains the preceding allowlisted isolated-worker scope (logistic/linear fit only when explicitly enabled); arbitrary model retraining, unsupported modalities, ROC/AUC curves, full population matching for metrics-only imports, generated splits, and comprehensive evaluation pagination remain unsupported.

Validation on synthetic fixtures: `tests/test_external_evaluation_import.py`, `tests/test_evaluation_execution.py`, and `tests/test_evaluation_worker_integration.py` — 15 passed, 0 failed, 18 warnings; the worker integration subset used the previously pinned Docker image and disposable in-memory DB. TypeScript `npx tsc --noEmit` passed and the Vite production build passed to a temporary directory. Frontend test assertions were not executed (known Node `uv_os_get_passwd / ENOMEM` initialization limitation); no browser testing was performed. This is not full Phase 6 acceptance: the complete required import/security/frontend test matrix and manual visual acceptance remain outstanding. Phase 7 full implementation remains separate. Protected `backend/test.db` was not accessed in this continuation; inherited dirty status remains untouched and historical preservation is uncertified.

## Final Phase 6 acceptance closure — December 7, 2026

The final consolidated backend regression run completed **69 passed, 0 failed,
56 warnings** using `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and temporary
artifact storage. A distinct worker behavior/provenance supplement passed
**39 passed, 0 failed, 48 warnings**. Across the two non-overlapping selected
runs: **108 unique tests passed, 0 failed, 104 warnings**. The approved
immutable worker image was verified as
`sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`;
it was reused without rebuilding. Actual Docker-backed linear-regression
training and held-out inference passed in addition to the existing logistic,
ONNX, restricted PyTorch and TorchScript worker coverage.

The external import validation regression added schema/task/class-label,
probability, finite/range/sample/alignment, target/source/model hash,
ownership and payload-size rejection cases. Comparison regressions cover
evidence origin, class mapping, metric definitions, source kind and distinct
repair operation IDs. Existing report/impact API coverage ran in the same
consolidated suite. This does not constitute the full original security matrix
or a causal leakage-impact study.

Frontend production sources did not change in this closure. Frontend tests
remain unexecuted due the known `uv_os_get_passwd / ENOMEM` initializer issue;
the owner can run `npm test` from the project root in a suitable local Node
environment. Manual visual acceptance remains outstanding. No Phase 7
implementation was started. `backend/test.db` was not accessed; historical
preservation remains uncertified.
## Repair artifact handoff note — December 7, 2026

The evaluation workflow continues to receive repaired artifact IDs from the existing repair inventory; the cumulative repair defect was the Repair page failing to carry the selected parent into the next preview, not an evaluation fallback. The UI handoff now keeps `source_operation_id` URL-backed and provides a continue action. Evaluation still requires explicitly selecting the final artifact and remains bound to that artifact’s verified hash. No automatic model retraining or evaluation behavior was added in this repair correction.
