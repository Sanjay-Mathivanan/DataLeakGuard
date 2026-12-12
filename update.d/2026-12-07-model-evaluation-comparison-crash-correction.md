# Model Evaluation comparison crash correction — December 7, 2026

## Confirmed root cause

The comparison endpoint in `backend/app/api/v1/workflows.py::compare_model_evaluations` returns the persisted `ModelEvaluationComparisonRead` schema from `backend/app/schemas/workflows.py`. Its comparison payload field is named `comparison_json`. The frontend API's general snake-to-camel conversion changes that top-level key to `comparisonJson`, but `src/pages/ModelEvaluationPage.tsx` treated the result as if it contained `comparison`. The JSX then dereferenced `comparisonResult.comparison.compatibility`, producing the observed `Cannot read properties of undefined (reading 'compatibility')` crash. The backend already persists compatibility inside `comparison_json` and withholds deltas for incompatible scopes; no backend comparison algorithm correction was required.

## Correction

- `src/services/api.ts::mapModelEvaluationComparison` normalizes the actual `comparison_json` response (and supported camel/legacy forms) to the frontend `comparison` contract. It validates compatibility and metric evidence, rejects malformed payloads, and leaves missing compatibility unavailable rather than inventing a decision.
- `src/pages/ModelEvaluationPage.tsx` invalidates pending comparison requests when either evaluation selection or workspace scope changes, ignores stale completions, verifies returned evaluation IDs match the selected pair, surfaces request errors and retry, restores the missing named page export, and wraps the workspace in a small route-level recovery boundary.
- `src/pages/ModelEvaluationComparisonPanel.tsx` renders empty/loading/error states, selected evaluations' stored metric values and sample counts, compatibility reasons, and comparison values only when the backend explicitly marks the pair `COMPARABLE`. Missing legacy comparison/compatibility evidence is described as unavailable. Different-population results remain descriptive, show each recorded evaluation independently, and withhold deltas. Classification and regression metric direction/percentage-point behavior remain represented.
- Focused regression assertions were added to `src/services/api.test.ts` using the backend's snake-case `comparison_json` response and to `src/pages/ModelEvaluationComparisonPanel.test.tsx`, including the formerly crashing missing-comparison shape, compatible and descriptive-only results, different sample counts, failed/loading states, and regression metrics.

## Validation

- Backend comparison/evaluation service tests: **9 passed, 0 failed, 12 warnings**, with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` explicitly set and controlled worker training disabled. Warnings were existing Starlette/AnyIO, SQLAlchemy, Pydantic, and pandas/PyArrow deprecations or advisories; they were not suppressed.
- TypeScript: `npx tsc --noEmit` passed.
- Vite production build passed to `C:\Users\sanja\AppData\Local\Temp\DLCV-model-evaluation-comparison-20261207-final`.
- Frontend test assertions did not execute: Node 26.13.1 failed during `tsx` initialization with `uv_os_get_passwd / ENOMEM`, before tests were imported. The runner was not retried.
- No browser/E2E or visual testing was performed. Manual acceptance remains required.

## Manual verification

Open Model Evaluation, select the saved locally executed baseline and post-remediation evaluations, and run Compare. Confirm each evaluation's own metrics and evaluated sample count remain visible; when the saved evidence identifies different populations, confirm the comparison is labeled descriptive-only, shows the compatibility reason, and does not show a numeric delta or causal/improvement claim. Then compare a backend-designated compatible pair and confirm its supported metric deltas render. Change a selection during an in-flight request if possible and confirm an older response does not replace the current selection's result. Confirm a failed request exposes Retry rather than blanking the workspace.

The reported baseline (25 held-out samples, accuracy 0.96) and repaired evaluation (20 held-out samples, accuracy 0.95) are not embedded in production logic. No evaluation records were modified. Tests used an in-memory disposable database; the protected `backend/test.db` was not accessed. Its pre-existing dirty-worktree status and historical preservation remain uncertified.
