# Generic controlled-training workflow correction — December 8, 2026

## Confirmed root cause

The message **“Training configuration required”** was emitted in
`src/pages/ModelEvaluationPage.tsx::handleTrain` before any API request. The
train/test fields displayed fallback values (`train` and `test`) while their
React state properties were absent. Validation checked the raw state as
non-empty; request construction later applied the display fallbacks. Thus the
form could look populated and still fail client-side. The backend schema and
worker did not cause this particular error.

## Correction

- Added `src/pages/controlledTrainingConfig.ts::buildControlledTrainingRequest`
  as a single normalization/validation/request-building path used by the
  submit handler.
- The builder checks dataset, target, nonempty unique ordered features,
  partition column, nonblank distinct train/test labels, classification labels,
  and required repair selection for post-remediation training. It emits
  actionable field-specific errors and preserves exact feature order and
  selected `source_operation_id`.
- Displayed train/test defaults and submitted labels now come from the same
  normalized values; explicitly clearing a field yields a field-specific
  error.
- Dataset and repair-source changes clear stale target, feature and split
  selections.
- A synchronous in-flight guard prevents repeated clicks from starting
  duplicate requests.
- The existing API contract is unchanged:
  `POST /api/v1/model-evaluations/train`, encoded as snake-case JSON fields
  (`dataset_id`, optional `source_operation_id`, `feature_columns`,
  `target_column`, `partition_column`, `train_label`, `test_label`,
  `task_type`, `estimator`, and bounded fit options).
- No backend schema, algorithm, worker image, database, or security control
  was changed. Backend source ownership/hash/schema validation remains
  authoritative; no fallback to original data is introduced.

## Generic coverage and limits

Four synthetic request-builder tests cover the displayed-default regression;
two unrelated target/feature schemas; arbitrary partition names and labels;
feature ordering; original versus repaired-source selection; classification
and regression; and missing/incompatible form values.

The UI's selectable columns still come from dataset profile metadata rather
than a selected repair artifact schema endpoint. When a repaired artifact has
a different schema, the backend validates the actual selected output and
rejects unavailable columns, but artifact-specific UI discovery remains
unimplemented. This correction did not execute or modify Docker training.
Mounted-page/browser acceptance and generic worker-backed execution across
all repair source kinds remain outstanding.

## Validation

- `node --import tsx --test src/pages/controlledTrainingConfig.test.ts`:
  **4 passed, 0 failed**.
- Backend `tests/test_evaluation_execution.py`: **10 passed, 13 warnings**,
  with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:`,
  `MODEL_WORKER_TRAINING_ENABLED=false`, and `MODEL_WORKER_IMAGE` unset for
  this test process.
- `npx tsc --noEmit`: passed.
- Vite production build: passed, 2,298 modules, emitted to a unique temporary
  directory.
- No mounted-page/browser E2E, actual API submission, or Docker-backed
  training was run. The four frontend assertions exercise the production
  request builder, not browser behavior.

## Safety and manual verification

No persistent database, recovery snapshot, `.env`, credential, private key,
or existing user artifact was accessed. Backend tests used an explicit
disposable in-memory database and controlled training was disabled. No Docker
image was rebuilt.

For manual review, use a disposable dataset in an explicitly enabled local
worker session. In Model Evaluation leave the displayed default labels
unchanged, configure a valid partition/target/ordered numeric features, and
submit. Then try distinct arbitrary partition labels and a completed repair
artifact. Confirm source selection is preserved, changing dataset/artifact
clears stale choices, invalid labels/features return specific errors, and
success appears only after actual worker completion. Manual browser and worker
verification remain required.
