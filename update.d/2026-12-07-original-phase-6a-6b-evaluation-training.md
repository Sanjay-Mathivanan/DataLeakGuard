# Phase 6A + 6B — evaluation and restricted training

**Date:** December 7, 2026  
**Status:** Partially implemented; isolated-worker end-to-end validation is pending.

## Implemented

- Added authenticated, owner-scoped model capability/signature discovery. Runtime metadata comes from the isolated worker, with a bounded cached signature keyed by model identity, model SHA-256, worker image and selected architecture.
- Added actual fixed-model evaluation for explicit numeric tabular mappings and an existing held-out partition. The selected original dataset or explicit repair artifact is integrity checked; evaluation does not fall back between sources. Repair artifacts must belong to the selected owned dataset.
- Inference executes in batches through the existing restricted Docker worker. The evaluator bounds source size, rows, features, tensor elements and worker calls, preserves row order, checks returned output shapes/dtypes, and persists actual metrics plus source/model hash and execution provenance in the existing JSON result field.
- Supported tasks are binary classification, multiclass classification and single-output regression. Implemented classification confusion matrix, per-class and aggregate precision/recall/F1, accuracy and balanced accuracy; regression MAE/MSE/RMSE/R²/mean residual and bounded actual/predicted/residual samples. ROC-AUC and log loss are explicitly unavailable.
- Added restricted controlled training for linear/logistic estimators in a separate worker protocol, with explicit labels and train/test partitions, deterministic seed and bounded iterations. Standardization is fit only on training rows. New state-dictionary artifacts are stored separately with source, feature, preprocessing, training and worker-runtime metadata.
- Extended the Model Evaluation workspace with model capability/signature evidence, ordered feature and target mapping, task/output interpretation, original/repaired source selection, evaluation execution/results/history and a training action shown only when enabled by the API.
- Evaluation comparisons now include a compatibility assessment and do not generate a directional conclusion when evidence scopes/populations differ.

## Supported artifacts and limits

- Signature/inference formats: ONNX Runtime metadata, TorchScript metadata where discoverable (partial where shape/output detail is not reliable), and the explicitly allowlisted PyTorch `linear-f32-v1` state-dictionary architecture.
- Evaluation inputs: one rank-2 numeric tabular model input, CSV/XLSX sources, explicit existing partition and target/features. The implementation rejects unsupported formats, missing/non-finite values, incompatible input/output dimensions, generated splits, categorical/text encoding, and arbitrary preprocessing for uploaded fixed models.
- Training: fixed logistic-style classifier and linear regressor only, using numeric tabular data and existing train/held-out labels. It is disabled by default; `MODEL_WORKER_TRAINING_ENABLED=true` must not be set until an operator reviews and rebuilds the immutable worker image containing `controlled_fit.py`, pins its new digest, and validates the configured isolation host.
- No arbitrary user code, pickle/joblib model loading, general ONNX/TorchScript retraining, generated split, multi-input table mapper, calibrated probability metrics, ROC-AUC/log loss, or cancellation/background job system is implemented.

## Validation

- Closure check (December 7): the one Docker availability check failed because `npipe:////./pipe/dockerDesktopLinuxEngine` did not exist. Docker Desktop Linux engine/daemon is unavailable in this host state. No retry, install, WSL change, image build or in-process fallback was attempted. Consequently no new worker image identity exists; the previously documented Step 8 image identity is not valid evidence for the updated worker source.
- Consolidated focused backend regression: **45 passed, 24 skipped** across evaluation execution, CPU adapter, Docker worker, model behavior and inference provenance tests, with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:`. The 24 skips are worker/image-dependent cases (Docker unavailable) and must not be counted as execution validation. The 45 passing cases are pure metric/adapter or API orchestration coverage; none proves Docker isolation for Phase 6A/6B.
- TypeScript lint/build were not rerun in this closure because no frontend production code changed. Prior continuation reported them passing.
- No frontend test suite, browser automation, screenshot, worker-backed evaluation, signature discovery or controlled training was run. Frontend tests remain subject to the known Node `uv_os_get_passwd` / `ENOMEM` initialization blocker.
- Project-owned Markdown review was not fully completed; the relevant evaluation and worker configuration sections were reviewed and updated. Do not claim a complete repository-wide documentation review.

## Exact changed files

- `backend/app/api/v1/workflows.py`
- `backend/app/schemas/workflows.py`
- `backend/app/services/docker_model_worker.py`
- `backend/app/services/evaluation_service.py`
- `backend/app/services/evaluation_execution.py` (new)
- `backend/model_worker/Dockerfile`
- `backend/model_worker/entrypoint.py`
- `backend/model_worker/controlled_fit.py` (new)
- `backend/tests/test_evaluation_execution.py` (new)
- `src/pages/ModelEvaluationPage.tsx`
- `src/services/api.ts`
- `src/types/index.ts`
- `README.md`
- `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md`
- `DataLeakGuard-CV_IMPLEMENTATION_REPORT.md`
- `DataLeakGuard-CV_E2E_TEST_REPORT.md`
- `backend/BACKEND_AUDIT.md`
- `STEP_8_MODEL_INTEGRITY.md`
- `update.d/2026-12-07-original-phase-6a-6b-evaluation-training.md`

No database migration was added. Tests used only explicitly configured in-memory SQLite and test-owned temporary storage. `backend/test.db` was not opened, read, copied, queried, hashed, migrated, restored, reset or otherwise accessed. The previously documented historical database incident remains unresolved, and historical preservation is not certified.

## Remaining Phase 6A/6B acceptance blockers

Run on the approved Linux Docker/WSL2 host with cgroup v2 and seccomp:

```powershell
Set-Location C:\Users\sanja\my_project\dataleakguard-cv\backend\model_worker
docker build --pull=false -t dataleakguard-model-worker:phase6ab-20261207 .
$imageId = docker image inspect dataleakguard-model-worker:phase6ab-20261207 --format '{{.Id}}'
if ($imageId -notmatch '^sha256:[a-f0-9]{64}$') { throw 'Expected immutable image ID' }
$env:MODEL_WORKER_IMAGE = $imageId
$env:MODEL_WORKER_WSL_DISTRO = 'Ubuntu' # only when Docker is reached through this WSL distro
$env:DLCV_TEST_DATABASE_URL = 'sqlite:///:memory:'
$env:PYTHONDONTWRITEBYTECODE = '1'
Set-Location ..
python -m pytest -q tests/test_evaluation_execution.py tests/test_model_worker.py tests/test_docker_model_worker.py tests/test_model_behavior.py tests/test_inference_provenance.py
```

Use a new image tag; do not overwrite the previously trusted image. The test command runs from `backend` after `Set-Location ..`. Review the Docker build output and resulting immutable ID, configure that exact ID for the API, and run the representative synthetic API evaluation/training integration scenarios before enabling `MODEL_WORKER_TRAINING_ENABLED=true`. The command above alone is not the required end-to-end experiment matrix; add/run the synthetic API-level classification, regression, training and repaired-lineage scenarios on that host. Verify model SHA-256, training-only preprocessing, held-out predictions, and unchanged source/artifact hashes. Add focused coverage for original/repaired lineage, cross-owner/tamper rejection, worker failures, training reproducibility and worker signature metadata. Complete the remaining project Markdown review and manual frontend acceptance. Phase 6C/6D analytics work has not started.

No production image identity can be recorded until the owner executes that build; do not reuse the prior Step 8 ID as if it included `controlled_fit.py`.

## Final acceptance closure — December 7, 2026

The approved immutable worker image was available and verified as
`sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`.
No image rebuild was performed. The final consolidated disposable backend
regression pass completed **69 passed, 0 failed, 56 warnings**. A previously
omitted worker compatibility supplement then passed **39 passed, 0 failed,
48 warnings** across behavioral fingerprint/drift and signed-provenance
modules. These are distinct, complementary test selections: **108 unique
tests passed, 0 failed, 104 warnings**. The consolidated pass includes
real Docker signature/inference tests, logistic and linear controlled fitting,
actual held-out model evaluation, repaired-source lineage, worker
isolation/security regressions, import validation, model integrity,
report/impact references and comparison rules; the supplement verifies
existing behavior and provenance compatibility. Controlled training was
enabled only in the test process; the default gate remains closed.

The added isolated linear-regression case uses an independently specified
synthetic linear relationship, a held-out residual, training-partition-only
standardization, repeated-fit behavior checks, separate owner-scoped model
artifacts, SHA-256 verification and actual worker inference. It verifies MAE,
MSE, RMSE and R-squared against independently calculated residuals, persists
evaluation evidence in the disposable database, and confirms source dataset
and pre-existing model bytes remain unchanged. Arbitrary scripts and
uploaded-model retraining remain unsupported.

External import regression coverage now includes schema/task/label,
probability, finite/range/sample/alignment, target/source/model hash,
ownership and payload-size rejection. Comparison checks cover differing
evidence origins, class/metric mappings, source kinds and distinct repair
operation identities. Warnings are existing dependency/runtime notices:
Pydantic/SQLAlchemy/httpx deprecations, pandas' optional-pyarrow notice,
protected-namespace warnings and TorchScript JIT deprecations; none were
suppressed.

Frontend production code was unchanged. Prior TypeScript/build results remain
the recorded results; frontend tests were not retried because
`uv_os_get_passwd / ENOMEM` remains the known initialization blocker. Manual
visual acceptance is still required. Focused relevant documentation was read
and updated; complete repository-wide Markdown review is not certified.
`backend/test.db` was not accessed; its inherited dirty status was preserved
and historical preservation remains uncertified.


## Local development database and training configuration — December 7, 2026

The local `.env` now targets the dedicated absolute database
`backend/dataleakguard_dev.sqlite`; the required `DATABASE_URL` setting remains
explicit with no source-code fallback. The safe initializer registered all
current models and verified 14 tables, including authentication sessions and
users, findings, repairs, model artifacts, evaluations/comparisons, reports,
impact, distribution, audit, notification, and provenance records. It does not
apply historical migrations, drop tables, or transfer old records.

Focused authentication and evaluation tests passed (26 passed, 0 failed); a
new endpoint assertion confirmed controlled training is reported disabled
when the gate is false and enabled only when explicitly set to `true`. Backend
startup/engine connection against the absolute development DB and `/health`
returned 200. Tests used the required in-memory test URL and isolated fixture
databases. The immutable worker image was not inspected in this session
because Docker access to the engine named pipe was denied; no image rebuild or
training execution was attempted. This setup validates configuration, not
actual worker execution.

## Phase 6A/6B Docker closure — December 7, 2026

Docker was available from the Codex execution environment. The updated restricted worker image is pinned by immutable ID sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597 (tag dataleakguard-model-worker:phase6ab-20261207-r1). The image includes the minimal passwd/group identity fix required for UID 65532 training processes; the .dockerignore explicitly includes controlled_fit.py. Existing network-none, read-only-root, non-root UID/GID, dropped capabilities, no-new-privileges, cgroup-v2 CPU/memory/PID limits, no mounts, no Docker socket, and seccomp controls remain enforced. Training remains disabled by default and was enabled only in the disposable test process.

Focused Docker-backed validation: ackend/tests/test_evaluation_worker_integration.py — 5 passed, 0 failed (15 dependency/deprecation warnings). Covered actual worker signature discovery/hash binding, dataset-wide classification and regression inference/metrics, bounded worker runs and prediction alignment, actual logistic training, held-out evaluation, repaired-source selection/lineage, retraining, artifact hash/preservation, and the default-closed training gate. The initially observed test failure was corrected: helper tuple unpacking and comparison now treats distinct source kinds/repair operation IDs as descriptive-only even when bytes match; the final focused pass passed. The worker image ID was independently inspected and matched the pinned ID.

Not validated in this closure: actual isolated linear-regression estimator training; cross-owner/API security matrix and all legacy worker modes were not rerun as part of the focused pass; no claim is made for those. Earlier broad run recorded by the continuation had 73 passed and 1 failed assertion; the corrected focused integration suite is the final result for its scope. Docker-backed results are real worker executions, not mocked prediction evidence. No frontend code changed. Project-wide Markdown review remains incomplete. Historical database preservation remains uncertified.


## Original Phase 6C/6D integration — December 7, 2026

Implemented a versioned JSON external-evaluation import (`schema_version: 1.0`) with prediction-level and metrics-only modes. Import validation checks owned registered model/dataset, model and selected-source SHA-256, repair lineage, target/partition fields, exact prediction row alignment for prediction-level imports, metric values, bounded payload/sample counts, probability vectors, and metric consistency. Validation returns a canonical payload digest; confirmation revalidates and is stale-safe. A deterministic owner-scoped experiment identity rejects duplicate imports. Prediction-level metrics use the existing internal classification/regression metric functions and persist at most 100 aligned external diagnostic rows. Metrics-only results remain externally reported and never receive a locally executed/verified claim. No code or pickle input is accepted.

Evaluation history retains imported and local evidence origins. Compatibility checks include evidence origin, model/hash, task/configuration, source identity and sample scope. Incompatible comparisons withhold deltas; compatible classification differences expose percentage points and regression metrics identify lower-is-better directions. No causal leakage or universal impact conclusion is asserted. Reports snapshot available evaluation references, hashes, metrics, training summaries and compatibility; report generation itself does not execute inference. Impact Analysis exposes actual evaluation references separately from operational counts.

The Model Evaluation workspace now includes an account/dataset-scoped overview, history search/status filters, JSON guide/file/paste validation and confirmed import, evidence-origin preview, class-labelled confusion-matrix context, per-class metric table, stored regression actual/predicted and residual plots, and compatibility-limited comparisons. Existing theme, routes and application shell are preserved. Training remains the preceding allowlisted isolated-worker scope (logistic/linear fit only when explicitly enabled); arbitrary model retraining, unsupported modalities, ROC/AUC curves, full population matching for metrics-only imports, generated splits, and comprehensive evaluation pagination remain unsupported.

Validation on synthetic fixtures: `tests/test_external_evaluation_import.py`, `tests/test_evaluation_execution.py`, and `tests/test_evaluation_worker_integration.py` — 15 passed, 0 failed, 18 warnings; the worker integration subset used the previously pinned Docker image and disposable in-memory DB. TypeScript `npx tsc --noEmit` passed and the Vite production build passed to a temporary directory. Frontend test assertions were not executed (known Node `uv_os_get_passwd / ENOMEM` initialization limitation); no browser testing was performed. This is not full Phase 6 acceptance: the complete required import/security/frontend test matrix and manual visual acceptance remain outstanding. Phase 7 full implementation remains separate. Protected `backend/test.db` was not accessed in this continuation; inherited dirty status remains untouched and historical preservation is uncertified.

## Follow-up: generic controlled-training form correction — December 8, 2026

The Model Evaluation form displayed fallback train/test labels while
`handleTrain` validated the unset state. Leaving the visible defaults
unchanged therefore triggered “Training configuration required” before the
API request. This was a frontend validation defect; the backend request
schema and worker source resolution were not the cause.

The page now uses `src/pages/controlledTrainingConfig.ts` to normalize,
validate, and construct the same request. It preserves ordered features and
optional `source_operation_id`, reports field-specific errors, clears stale
choices when the dataset or repair source changes, and blocks duplicate
in-flight requests. No dataset-specific branch, backend schema, algorithm,
database, worker image, or security change was made.

The API remains `POST /api/v1/model-evaluations/train` with the existing
snake-case JSON contract. Synthetic request-builder coverage includes
displayed defaults, different column/target names, arbitrary partition
columns and values, original/repaired source propagation, feature order,
classification/regression, and invalid form values.

Results: frontend builder **4 passed**; backend evaluation/capability tests
**10 passed, 13 warnings** using an explicitly in-memory test DB and training
disabled; TypeScript passed; production build passed (2,298 modules). No
browser test, real API submission, Docker training, or image rebuild was
performed. Frontend choices still derive from dataset profile metadata;
backend validates the selected output schema and rejects missing columns.
Persistent databases, `.env`, recovery snapshots and existing user artifacts
were not accessed.
