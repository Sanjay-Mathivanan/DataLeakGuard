# DataLeakGuard-CV Implementation Report

## Original Phase 6 final acceptance closure — December 7, 2026

This status supersedes the earlier Docker-unavailable closure note below.
The approved immutable image
`sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`
was available and reused without rebuilding. One consolidated disposable
backend regression pass completed **69 passed, 0 failed, 56 warnings**.
The separate worker behavior/provenance supplement passed **39 passed, 0
failed, 48 warnings**; combined, the disjoint selections yielded **108 passed,
0 failed, 104 warnings**. Actual worker-backed linear and logistic controlled
training, held-out evaluation, ONNX/restricted PyTorch/TorchScript execution
and signatures were covered, along with behavioral fingerprints, drift,
signed provenance, imports, ownership/integrity, comparison and report/impact
regressions. Linear fitting remains the allowlisted single-output estimator;
training is disabled by default. Frontend production files were unchanged,
and manual visual acceptance remains pending. Frontend unit tests remain
blocked by the known `uv_os_get_passwd / ENOMEM` initialization issue. This
does not certify production readiness or historical database preservation.

## Phase 6A + 6B — December 7, 2026 (current implementation addendum)

**Closure validation update, December 7, 2026:** One Docker availability check failed because the configured Docker Desktop Linux engine named pipe was absent. No Docker image was built; no new immutable worker ID exists, and the historical Step 8 ID does not identify the changed worker source. Relevant consolidated backend tests: **45 passed, 24 skipped**; all worker-image-dependent test cases were skipped, so the suite does not validate isolated inference or training. The dated Phase 6A/6B update now records this exact blocker and owner-run commands. No code changes were needed in this closure.

The earlier Phase 6 section below documents the configuration-only implementation and is superseded for current code status by this addendum. Added bounded fixed-model evaluation through the existing isolated Docker worker, with numeric explicit feature ordering, existing held-out partitions only, selected original or owner-verified repair sources, artifact hashes, named input/output selection, classification/regression metrics, bounded regression diagnostics, and execution evidence persisted in existing JSON fields. Added worker-backed signature/capability discovery with hash/image-bound cache evidence and a gated allowlist controlled-fit protocol. Training supports logistic-style classification and linear regression only, with train-partition-only standardization, bounded iterations and immutable newly registered state-dictionary artifacts. ONNX/TorchScript and the explicit `linear-f32-v1` PyTorch architecture are the supported inference scope.

The Model Evaluation page now selects model/dataset/repair source, displays discovered input metadata, configures ordered numeric features, task/output mapping and observed split labels, launches evaluation, exposes actual results/history and shows controlled training only when the server advertises it. No database migration was added. Unsupported categorical encoding, generated splits, probability AUC/log-loss, arbitrary model retraining and user-supplied training code remain unsupported.

Validation: focused backend tests **7 passed** using `DLCV_TEST_DATABASE_URL=sqlite:///:memory:`. `npm run lint` (TypeScript no-emit) and production build completed successfully. Docker daemon/pipe unavailable, so no worker-backed end-to-end evaluation, signature or training was validated. Frontend tests were not run due the known Node `uv_os_get_passwd` / `ENOMEM` initialization blocker. Full project Markdown review was not completed. `backend/test.db` was not accessed; its historical preservation remains uncertified. Exact changed files and limitations are listed in `update.d/2026-12-07-original-phase-6a-6b-evaluation-training.md`.

## Phase 3 continuation — December 7, 2026

Distribution Shift now selects actual persisted comparisons from bounded history, supports deterministic offset pagination, and labels stored PSI/categorical deltas as recorded measurements rather than applying unsupported fixed thresholds. Malformed metrics are surfaced, not silently replaced. Existing model, prediction/provenance, evaluation, report, impact and account worktree changes were preserved.

Validation: backend **468 passed, 25 skipped** at the full-suite checkpoint; four focused follow-up regressions passed. `npm run lint` and production build passed (2,296 modules). Frontend tests were not run due the known Node `uv_os_get_passwd` / `ENOMEM` initialization blocker. The prior distribution-history HTTP 500 was not reproduced, so its cause remains unknown. No dependencies or migrations changed. Manual visual and deployment validation remain outstanding; see the dated Phase 3 update.

**December 3, 2026:** Feature-page UI follow-up: added profiling meters, finding severity bars, generated split distribution, a keyboard-operable upload chooser, guided model and provenance workflows, report search labeling, and account section links. No backend changes.

**UI/UX refresh, December 3, 2026:** Reworked the authenticated shell, grouped/collapsible navigation, dashboard hierarchy, mobile navigation, account forms, and global visual tokens. Summary values remain backend-derived. Frontend tests: **115 passed**; TypeScript check and production build passed. A Playwright browser check with test-only mocked API responses passed at 1440, 1024, 768, and 390px, including mobile navigation and desktop sidebar collapse. No backend-integrated browser test was run.

**Database safety improvement, December 3, 2026:** Removed the implicit
`sqlite:///./test.db` application setting. Startup now fails with an actionable
configuration error unless `DATABASE_URL` is explicitly set. The development
example uses `dataleakguard_dev.sqlite`; backend tests continue to require the
separate in-memory `DLCV_TEST_DATABASE_URL` guard, per-test temporary database
fixtures, and E2E temporary database/vault. Focused validation: **15 passed,
2 deselected, 0 failed**; an intentional missing-test-URL bootstrap exited 4
with the expected fail-closed error. No migration or database connection to
`backend/test.db` was performed. The historical writer/cause remains unknown;
the change prevents the identified implicit-default risk going forward, not
the historical anomaly.

**Step 8, December 2, 2026 — Docker-backed implementation verified on the stated development host.** Registration and byte checks are connected to a pinned restricted worker for actual registered-model inference; persisted golden vectors, approved fingerprints, behavioral verification, drift and frontend history are implemented. Runtime formats remain intentionally constrained. See the latest [implementation, contracts, evidence and deployment limitations](STEP_8_MODEL_INTEGRITY.md); subsequent dated sections supersede earlier partial-status claims.

**Inference Provenance addendum, December 3, 2026:** Signed actual inference, Ed25519 evidence verification, one-time request-bound nonce challenges, and append-only verification history were added using the existing Docker worker and `AuditEvent`/`ProvenanceRecord` stores. Signing is disabled by default; a production KMS provider is not implemented. Focused provenance tests passed **14/14**, including actual Docker ONNX, PyTorch `linear-f32-v1`, and TorchScript inference; frontend **115/115**, TypeScript, and production build passed. Full backend regression and browser E2E were not run. Database isolation remains unresolved because `backend/test.db` changed across test runs; do not claim that database remained untouched or run further backend tests until the cause is understood. See the dated section in `STEP_8_MODEL_INTEGRITY.md`.

## Scope

This implementation connects the previously frontend-only model, provenance,
distribution, impact, and report workflows to owner-scoped FastAPI endpoints.
The scope follows the approved product contract:

- model artifacts are registered and verified by SHA-256;
- provenance records persist supplied metadata and explicitly use
  `prediction_status=no_prediction`;
- distribution comparisons persist tabular reference/current metrics;
- impact metrics persist findings, operations, and affected-row counts;
- reports persist JSON payloads and support JSON/HTML downloads.

No inference engine, model retraining, behavioral model verification, accuracy
comparison, HMAC signing, or PDF generator was added.

## Backend changes

- Added additive SQLite tables for artifacts, provenance, comparisons, impact
  metrics, and report metadata.
- Added authenticated, owner-scoped create/list/read/verify/download routes in
  [`backend/app/api/v1/workflows.py`](backend/app/api/v1/workflows.py).
- Added workflow schemas, tabular metric calculations, report HTML rendering,
  and isolated artifact storage.
- Added the forward-only migration
  [`backend/migrations/001_add_scoped_workflows.sql`](backend/migrations/001_add_scoped_workflows.sql).
- Created and validated a SQLite backup before migration. Existing data was
  preserved and `PRAGMA integrity_check` returned `ok`.
- **Phase 6 Model Evaluation migrations (2026-11-28):**
  - Added `backend/migrations/add_model_evaluations.py` - Creates `model_evaluations` and `model_evaluation_comparisons` tables with full FK constraints, indexes, and validation
  - Added `backend/migrations/add_model_artifact_format.py` - Adds `format` column to `model_artifacts` table for model format detection (ONNX, PyTorch, TorchScript)
  - Both migrations are forward-only, idempotent, and include schema validation with rollback on failure
  - Tested on disposable databases - all backend regression tests pass (328 passed, 1 skipped)

## Frontend changes

- Replaced model listing and verification mock calls with artifact APIs.
- Replaced provenance listing with persisted metadata records.
- Replaced distribution, impact, and report reads with API calls.
- Replaced simulated PDF success with actual HTML report download.
- Fixed HTML report rendering and removed the fabricated accuracy-inflation
  value from the report detail view.
- Removed fabricated inference execution from the request path; the UI now
  receives an explicit configuration error because no inference engine exists.
- Added service methods for artifact upload, provenance creation, distribution
  comparison, and report download.
- Connected the model upload modal to real file selection/upload/download
  behavior.
- Added owned-dataset selectors for distribution comparison, impact metrics,
  and provenance metadata creation.
- Removed unsupported contaminated-versus-sanitized impact claims from the
  impact page and corrected dashboard model/report counts.
- Updated the README endpoint and capability documentation.

## Verification

| Check | Result |
|---|---|
| Backend regression suite | 235 passed, 1 skipped |
| Frontend tests | 48 passed, 0 failed |
| TypeScript check | Passed |
| Vite production build | Passed |
| Python compilation | Passed |
| SQLite integrity check | Passed before and after migration |

The build reports existing environment warnings: Node 20.13.1 is below the
preferred Vite 20.19+ floor, the bundle is large, and dependency deprecations
remain. These warnings did not prevent the build.

## Live browser verification

A fresh browser run registered disposable users, uploaded disposable CSV
datasets, exercised all five configured detector paths, inspected persisted
findings/evidence, completed exact-duplicate repair and entity-overlap
quarantine, verified artifact tamper detection and restoration, validated
report JSON/HTML responses, and confirmed cross-user isolation plus post-logout
401 rejection. The supplied hospital dataset was also uploaded and exercised:
76 findings were persisted across five completed detectors, with repair and
quarantine operations recorded. The detailed matrix and exact
PASS/PARTIAL/NOT VERIFIED scenarios are in
[`DataLeakGuard-CV_E2E_TEST_REPORT.md`](DataLeakGuard-CV_E2E_TEST_REPORT.md).

## Remaining limitations

The backend remains a local SQLite application and is not production
deployment hardening. Browser download-event capture remains incomplete because
the integrated browser reports attachment requests as `ERR_ABORTED`;
authenticated response bytes and SHA-256 values were independently validated
for model artifacts and reports, while the supplied-dataset operation download
object was not exposed. User A was unavailable, so disposable users were used
for isolation.

## Codex continuation — report honesty correction (2026-10-29)

Read-only code review found the report API mapper was synthesizing severity
counts, a 0% confidence score, `MODERATE` risk, and `REVIEW` disposition even
though the persisted report payload contains only dataset manifest fields and
impact counts. The frontend now maps the persisted payload, labels unsupported
assessment fields `NOT ASSESSED`/unavailable, displays the persisted dataset
manifest and impact counts, and states that model performance, full evidence,
severity breakdowns, risk scoring, and disposition are not provided by this
report generator. Report list/detail also display API errors separately from
empty/not-found states.

Fresh focused verification after this change:

- `rtk proxy node --import tsx --test src/services/api.test.ts`: 25 passed,
  0 failed, including two new report mapping/creation tests.
- Post-fix `rtk proxy npm test`: 50 passed, 0 failed, 0 skipped.
- Post-fix `rtk proxy npm run lint` (`tsc --noEmit`): passed without diagnostics.
- Production build after the fix was pending at the time of this report update;
  its result is recorded in the E2E report after completion.
- No backend, database, migration, storage, or report-record changes were
  made. Browser rendering of the changed report pages remains NOT VERIFIED.

### Codex continuation — honest distribution and provenance states (2026-10-29)

The frontend distribution mapper now consumes persisted per-column metrics
without substituting zero for absent scores. Numeric PSI and categorical
distribution deltas remain distinguishable; the displayed mean PSI includes
numeric columns only. The UI explicitly marks Wasserstein distance, OOD rate,
and target-class prevalence unavailable because these are not persisted by the
current comparison workflow, and avoids claiming a fixed/moderate drift result
without evidence.

Metadata-only provenance records now carry a null confidence value, which the
UI displays as unavailable rather than `0%`. Provenance-entry controls no
longer start with fictional sample asset names, a made-up model ID, or
preselected preprocessing settings. This does not add model inference,
behavioral verification, or target-distribution analysis.

Fresh checks on 2026-10-29: frontend suite **51 passed**; TypeScript
`npm run lint` passed; production build passed to a new temporary output
directory outside the repository. Browser rendering remains NOT VERIFIED.

The final display-only refinement separates the numeric PSI chart from
categorical distribution deltas and uses a truthful empty state when there are
no numeric PSI metrics. Metadata-only confidence no longer renders an empty
zero-width confidence bar. Final frontend tests (51 passed), TypeScript check,
and production build all passed after these refinements.

## Batch 1 — Phase 1: Findings UI and server pagination (2026-11-02)

Added an authenticated owner-scoped paginated findings endpoint at
`GET /api/v1/datasets/{dataset_id}/findings/page`. It validates page offsets and
sizes, supports server-side search over persisted finding ID, detector type,
description, and serialized evidence, plus detector/severity/status filters.
The response separates dataset-wide totals from the totals matching the
current search and filters. Unknown detector and nonstandard severity values
are retained as “other”; they are not mapped to one of the five known
detectors. The existing array endpoint remains unchanged for compatibility.

The frontend now has reusable detector/severity grouping, a paginated
persisted-findings browser, summary totals, server-backed search/filter
controls, and pagination. Persisted findings in the dataset detail tab and
Leakage Analysis workspace use the browser. The current analysis response uses
the grouping component with a distinct source label and is not presented as
the complete persisted query. Finding ID, type, severity, status, creation
time, description, and evidence remain inspectable.

No new database table, column, or migration was introduced. Focused isolated
backend verification: 4 passed. Focused frontend/API verification: 29 passed;
TypeScript check passed. Browser interaction has not been verified. Details
and exact commands are in `DataLeakGuard-CV_E2E_TEST_REPORT.md`.

## Batch 1 — Phase 2: Dataset audit-history timeline (2026-11-02)

Added `GET /api/v1/datasets/{dataset_id}/history/page` while retaining the
existing history array API. The endpoint checks dataset ownership, combines
persisted `AuditEvent` and `RepairRecord` rows, avoids duplicating operation
records already linked to audit events, and supports bounded pagination,
activity type, status, date range, and operation/dataset search. It exposes
only fields available from the persisted models, including operation IDs,
finding IDs, actor ID, start/completion timestamps, operation metadata, and
failure reason where present. Timestamp-based upload/analysis fallback items
remain identified by their persisted source metadata rather than presented as
independent audit records.

The Dataset Detail → Audit History tab now renders a filterable timeline with
distinct loading, error, and empty states, expandable details, and
status-specific styling. No database schema or migration change was needed.
Focused isolated backend coverage passed (6 tests including Phase 1); frontend
suite passed (56 tests); TypeScript passed. Browser interaction is NOT
VERIFIED. Detailed test evidence is in the E2E report.

## Batch 1 — Phase 3: Feature Profiles (2026-11-02)

Enhanced the existing Feature Profiles tab using only persisted
`dataset.columns` metadata. Added case-insensitive column-name search, type,
missing-value, and high-cardinality filters, numeric/string sorting, a
50-column display page, and summary counts for columns by identified profile
kind and stored missing values. Numeric statistics remain distinct from
categorical top-value frequencies. Categorical frequencies show a short
preview and expand to the stored values (at most the backend's existing top
ten); absent metadata is labelled unavailable instead of being filled with
zeroes.

Column kinds use the stored dtype/profile metadata. Date/time identification
is limited to dtype markers containing date/time/timestamp. High-cardinality
is an explicit display heuristic: unique count >20 and unique/sample ratio
≥0.5; it is not a statistical claim. No backend, schema, or migration change.
Frontend suite passed (58 tests) and TypeScript passed; browser interaction is
NOT VERIFIED. See E2E report for command evidence.

## Batch 1 — Phase 4: Intelligent detector-column configuration (2026-11-02)

Added the metadata-only service
`backend/app/services/column_recommendation_service.py` and authenticated,
owner-scoped `GET /api/v1/datasets/{dataset_id}/column-recommendations`.
Supported tabular CSV/XLSX datasets use persisted profile columns and no more
than six stored preview rows; no repeated full file scan or third-party AI
service is used. Arbitrary raw preview values are not returned. Split-label
evidence is limited to the recognized train/test/validation vocabulary.

The service ranks candidates for target, entity, split, and timestamp roles
using token-aware names, stored dtype, unique/missing ratios, recognized split
labels, and bounded date parsing. Scores are heuristic points, never
probabilities. Weights and confidence/acceptance cutoffs are recorded in the
E2E report and covered by representative score tests. It returns reasons,
signals, candidate profile fields, alternatives, ambiguity warnings, and
“no reliable recommendation” when the best score is below 50.

The analysis UI now displays candidates and profile metadata without
auto-selecting them. A searchable type-filtered selector renders 50 columns at
a time, with keyboard/tab-accessible native controls. Manual selections and
recommendation choices are possible, and a separate explicit configuration
confirmation is required before running detector analysis. No change to
detector algorithms, database schema, or migration. Focused backend tests: 10
passed including Phases 1–2; frontend suite: 61 passed; TypeScript passed.
Browser interaction and actual analysis submission through these controls
remain NOT VERIFIED.

## Batch 1 final regression (2026-11-02)

The complete backend suite passed in a disposable source copy: **245 passed,
1 skipped, 191 warnings**. The frontend suite passed: **61 passed**; the
TypeScript/lint command passed; the production build passed to a new temporary
directory. Build warnings are the installed Node 20.13.1 version below Vite's
minimum, Vite's existing native config-loader/`__dirname` warning, and the
advisory oversized JavaScript chunk. Browser interaction for the new controls
remains NOT VERIFIED. The full diff check is PARTIAL due to pre-existing
trailing whitespace on master-context lines 3–4. No database migration or
schema change was made.

## Batch 2 — Phase 5: Dataset split strategy (2026-11-02)

Added an owner-scoped split-copy generation endpoint,
`POST /api/v1/datasets/{dataset_id}/split-strategies/generate`, with bounded
test ratio and signed 32-bit random seed validation. Generation writes a
separate CSV/XLSX output using the deterministic
`sha256_seeded_row_order_v1` row-order algorithm; the original is never
overwritten. Equivalent requests reuse a completed output only when the input
digest, configuration, and output digest still verify. The operation is
persisted in the existing `repair_records` metadata and a corresponding
`AuditEvent` records configuration and hashes.

The existing analysis endpoint now explicitly supports `existing`, `generated`,
and `none` strategies while preserving legacy requests (`split_column` means
existing split; no split column means no split). Existing splits are manually
selected and validated for column existence, nonblank membership, and at
least two groups. Generated analysis requires a dataset-owned completed split
operation, a matching source digest, a verified output digest, and valid split
metadata. In no-split mode, split-dependent checks are omitted and returned as
`skipped_detectors`; they are not reported as clean. The chosen strategy is
stored in dataset profile metadata and analysis audit details. Detector
services accept an optional in-memory frame, retaining existing call
signatures and avoiding repeated full-file reads.

No schema migration or database change was introduced. Focused verification
ran in the disposable backend copy
`C:\Users\sanja\AppData\Local\Temp\DataLeakGuard-CV-B2-phase5-20261102-splits`:
`rtk proxy python -m pytest tests/test_split_strategy.py tests/test_leakage_api.py -q -p no:cacheprovider`
passed **14 tests, 0 failed, 21 warnings**. Coverage includes all three
strategies, split validation, generated-output determinism/reuse, audit and
profile persistence, source preservation, owner isolation, request bounds,
and compatibility with existing analysis tests. The first run exposed a test
harness issue (an import-time reference bypassed the fixture's disposable DB
monkeypatch); the test was corrected to resolve the fixture session at
runtime, then the command passed. The frontend configuration and browser
status are superseded by the Batch 2 continuation entry below.

## Batch 2 continuation — Phases 5–7 (2026-11-02)

The Analysis workspace now offers explicit existing/generated/no-split
selection, a confirmed deterministic split-copy generation flow, and
configuration/profile/result summaries. Detector recommendations remain
advisory and are not silently applied. The workspace keeps current-run
findings separate from paginated persisted findings, reports skipped
split-dependent checks explicitly, and links to dataset profile, findings and
history. The split-generation operation and analysis strategy use existing
repair/audit metadata; no schema migration was added.

Combined cleaning now has a read-only server preview and a separate confirmed
execution step. The preview token binds the current source digest, selected
and eligible finding IDs, excluded-finding reasons, row counts, and affected
indices. The execution endpoint requires explicit confirmation and a token
that still matches the recomputed preview. It writes a separate output and
persists evidence references and preview provenance in existing operation
metadata. Equivalent confirmed request retries return the existing operation.
Only exact-duplicate findings are eligible; unsupported or stale findings are
reported as excluded, while cross-dataset selections are rejected.

No database schema or migration changes were required. Focused isolated
verification on 2026-11-02: backend combined-cleaning and authentication
tests **31 passed, 0 failed**; frontend API and RepairPage tests **49 passed,
0 failed**; TypeScript check passed. Browser interaction remains NOT
VERIFIED. Phase 8 individual-repair preview/confirmation and post-repair
verification are not yet complete; automatic repair remains limited to
exact duplicates. Full regression is pending. No project database, storage,
backup, migration, or Git index was modified.

## Batch 2 final verification update — Phases 5–8 (2026-11-03)

The previously noted Phase 8/full-regression status above is historical and
is superseded by this final continuation:

- **Phase 5 — split strategy:** existing, generated-copy, and no-split modes
  are integrated into the analysis endpoint and workspace. Explicit existing
  mode rejects missing split membership; generated mode verifies its
  dataset-owned operation and source/output digests; no-split reports
  split-dependent detectors as skipped. Generated output is separate and
  deterministic. A regression check found that legacy API callers without an
  explicit strategy had lost their previous behavior for sparse split
  columns and incomplete entity/time configuration. The route now preserves
  the legacy HTTP 400 validation messages and permits legacy detectors to
  ignore rows without split membership, while explicit Phase 5 existing mode
  remains strict.
- **Phase 6 — analysis workspace:** the UI displays split strategy and
  selected configuration, uses recommendations as advisory inputs, shows
  actual run status/findings and skipped-check explanations, and links to
  persisted findings/history. Current-run and persisted findings remain
  distinct. Automated tests cover the existing grouped-findings and split
  controls; live browser workflows remain NOT VERIFIED.
- **Phase 7 — combined cleaning:** owner-scoped preview is read-only;
  execution requires explicit confirmation and a still-valid preview token.
  Exact-duplicate findings are the only eligible type. A separate output,
  evidence/operation metadata, stale-preview rejection and idempotent retry
  are covered by automated tests.
- **Phase 8 — repair safeguards:** automatic repair remains deterministic
  exact-duplicate “keep first” only. Current evidence and row positions are
  checked before output creation; output hash, schema, row count and the
  remaining duplicate group are verified and recorded. Unsupported detector
  findings receive no invented automatic repair.

No database schema change, migration, or project-data operation was made.
The final backend regression ran against disposable copy
`C:\Users\sanja\AppData\Local\Temp\DataLeakGuard-CV-B2-final-backend-e674dbdb09014248a693fb3e26ac3a50`:
`rtk proxy python -m pytest tests -q -p no:cacheprovider` — **256 passed,
1 skipped, 0 failed, 202 warnings**. The first full run had 7 failures in
legacy split-route expectations. After the compatibility correction, the
same full suite passed. The frontend suite (`rtk proxy npm test`) reported
**74 passed, 0 failed**; `rtk proxy npm run lint` passed; the production build
completed after an initial sandbox path-access denial. The successful build
transformed 2,277 modules. Existing warnings include Node 20.13.1 being
below the installed Vite requirement (20.19+ or 22.12+), Vite's
`__dirname` config-loader warning, and a large JS chunk advisory.

Browser-based Batch 2 workflows are NOT VERIFIED; automated component/API
tests do not substitute for live browser verification. The staged and
unstaged `backend/test.db` worktree state was present before this continuation
and was not accessed. No storage, backup, migration, Git index, or Git history
was modified.

## Browser-verification maintenance addendum — 2026-11-03

### Operation metadata response contract

Added a backward-compatible response normalizer for repair/quarantine/
combined-cleaning operations and operation history. The repair-history route
includes all operation kinds, while split-generation metadata has a different
shape than combined repair; requiring combined-only fields was the underlying
response-contract mismatch. Every normalized
`operation_metadata` object contains an array-valued `skipped_findings`.
`skipped_findings_recorded` distinguishes a persisted empty list from legacy
missing/null metadata. Populated findings and unrelated existing metadata are
preserved. This is response serialization only: historical JSON is not
rewritten and there is no database migration.

The frontend operation mapper now accepts historical metadata without
combined-cleaning fields and renders unavailable fields as “Not recorded”.
The Repair & Quarantine page no longer fails solely because a historical
operation predates `skipped_findings`.

### Recommendation and preview usability

Target recommendations include explicit readmission outcome terms and
conservative downranking/warnings for copied, derived, proxy, and post-outcome
column names. The service remains deterministic, metadata-based and advisory;
it does not assign a target or change detector behavior. The Analysis page
shows the manually selected target and heuristic feature-name warnings.
Target-leakage findings remain tied to the target column explicitly submitted
by the user and stored in the analysis profile/audit event.

Combined-cleaning preview returns bounded zero-based source row positions,
total affected-position count, truncation state and SHA-256 of the full sorted
position list. The UI displays this actual row-reference preview and allows
cancellation before confirmation. It intentionally does not include raw row
values in the preview, to avoid broad disclosure of potentially sensitive
dataset contents.

### Verification and limitations

Fresh isolated regression on 2026-11-03: backend focused tests **71 passed**;
full backend suite **263 passed, 1 skipped**; frontend suite **78 passed**;
TypeScript/lint passed; Vite production build passed (2,278 modules). Exact
commands, corrected initial test-run issues, and warning details are recorded
in `DataLeakGuard-CV_E2E_TEST_REPORT.md`.

No Split and Existing Split have automated-test coverage, not browser
verification. Combined preview/cancel/confirmation and the full 6,224-row
synthetic dataset workflow remain NOT VERIFIED in a browser: the supplied CSV
was not found at the repository root and no Playwright/Puppeteer package was
installed. No database schema or migration was changed.

## Remediation Center — backend implementation in progress (2026-11-03)

The first backend work unit adds:

- `backend/app/schemas/remediation.py` for bounded, validated remediation
  actions and explicit-confirmation requests.
- `backend/app/services/remediation_service.py` for persisted, source-hash-
  and finding-snapshot-bound preview plans, deterministic transformations,
  separate output generation, post-output verification, cancellation, plan
  history and SHA-256-checked artifacts.
- `backend/app/api/v1/remediation.py`, registered in `main.py`, for
  authenticated owner-scoped preview, execute, cancel, paginated history and
  artifact download routes.
- A compatibility extension to repair operation serialization/downloads for
  the consolidated-remediation operation type.
- `backend/tests/test_remediation_plans.py` for the action/API/provenance
  contract.

The implementation reuses the existing `RepairRecord` JSON metadata and
`AuditEvent`; no schema or migration change is required. The original source
file is only read and SHA-256-checked. Outputs are new files in processed
storage. Evidence schemas are checked against current source rows/ranges
before planning and again before execution. Exact duplicate removal is
keep-first; entity overlap supports seeded group-aware split rebuilding or
quarantine of the selected evidenced entity rows; target leakage supports
confirmed feature exclusion with target retention; temporal leakage supports
an explicit-cutoff chronological split; contamination requires the user to
choose the retained partition or explicitly quarantine all evidenced copies.
No unsupported finding is changed, and review-only findings remain
unresolved.

### Final Remediation Center and Analysis UX implementation — 2026-11-03

The frontend now has:
- `src/pages/RemediationCenterPage.tsx`: five detector groups backed by the
  paginated findings API; current-page and all-open server-side selection;
  detector-specific safe action forms; evidence inspection; server preview,
  cancel, explicit execute confirmation; paginated plan history; audit-event
  summary; and owner-authenticated artifact downloads.
- `src/pages/AnalysisSetupPage.tsx`: separate setup route with compact
  advisory recommendations, searchable manual selectors, split strategy and
  explicit confirmation. Configuration moves to Analysis through
  dataset-keyed session storage only after user confirmation.
- `src/pages/AnalysisPage.tsx`: a concise confirmed configuration summary for
  setup-originated analysis and a separate explicit run action. Direct legacy
  analysis route remains usable.
- `src/App.tsx` and `src/pages/DatasetDetailPage.tsx`: `/analysis-setup/:id`,
  `/remediation/:id`, compatible `/repair/:id`, and workflow navigation,
  including the dataset Audit History tab.
- API contract and view tests are registered in `package.json`.

The remediation API/service, added earlier in this task continuation, reuses
persisted `RepairRecord.operation_metadata` and `AuditEvent`; there is no
schema change or migration. Preview/execution routes are owner-scoped and
revalidate dataset hash plus finding snapshot. Action policies are:
exact duplicate keep-first; entity group-aware split rebuild or evidenced
quarantine; target feature exclusion while preserving target; explicit-cutoff
chronological split rebuild; contamination removal only after an explicit
retained-partition choice or quarantine of evidenced copies; review-only
otherwise. Unknown types are not mapped into supported categories. Source
files remain unchanged. Outputs are separate
`DataLeakGuard_Final_Cleaned_Dataset.csv`,
`DataLeakGuard_Final_Repair_Report.csv`,
`DataLeakGuard_Repair_Manifest.json`, and optional quarantine CSV. Verification
results/status are persisted; unresolved findings are not marked resolved.

Final fresh automated checks: backend **277 passed, 1 skipped, 0 failed**;
frontend **86 passed, 0 failed**; `npm run lint` / TypeScript passed; Python
compilation passed; Vite production build passed (2,281 modules). Exact
commands, warning detail and isolated-copy location are recorded in the E2E
report. Browser E2E is **NOT VERIFIED**; no authenticated live-browser
workflow or supplied synthetic dataset run was performed. The implementation
does not claim production-readiness or large-scale performance.

### Remediation Center and Analysis Setup UI checkpoint — 2026-11-03

The new frontend Remediation Center is routed at `/remediation/:id`; the
existing `/repair/:id` bookmark remains compatible and resolves to the same
center. Detector groups use server-side filtering and page size 10, with
bounded fetching while collapsed. The screen exposes evidence, eligible
action choices, current-page and all-open candidate selection, consolidated
preview, explicit confirmation/cancel, plan history, audit-event summary, and
owner-authenticated artifact downloads. The server remains authoritative for
selection/evidence validation and operation status.

`/analysis-setup/:id` is a separate setup page. It reuses recommendations,
searchable column selection and split strategy components; recommendations
are compact/advisory and are not auto-applied. A user-confirmed setup is held
in session storage only for navigation to Analysis; the analysis run still
requires its own explicit run action. Analysis entered directly by legacy
routes retains the prior configuration form.

Fresh UI verification at this checkpoint: frontend suite **81 passed**;
`npx tsc --noEmit` passed; focused isolated backend remediation suite
**14 passed**. Full backend regression, production build, live browser
interaction and real download verification remain pending and must not be
inferred from these results. No database schema change was made.

## Generic detector configuration, verification and preprocessing — 2026-11-04

The shared configuration path now carries user-selected single/composite
entity columns, optional contamination comparison keys, target, timestamp,
split, temporal objective, and explicit confirmation through Analysis Setup,
the typed frontend request, backend validation, persisted dataset profile and
analysis audit event. Remediation preview binds the persisted configuration
snapshot and carries it through execution, output verification and the JSON
manifest. Missing or invalid role configuration is not replaced with a guessed
column.

Entity overlap supports generic composite keys. Rows with incomplete key or
split values are excluded from grouping and cause review-required
applicability. Group-aware remediation uses a deterministic seeded greedy
heuristic to keep each whole entity group in one partition and approximately
balance row count and the explicitly selected target-class distribution.
It is not a statistically optimal stratified group splitter.

Target leakage now distinguishes exact copies and reversible encodings from
suspected one-way deterministic associations. It avoids classifying
high-cardinality identifiers solely from a one-way mapping. Exclusion remains
an explicit user-selected model-input transformation; the target and original
upload are preserved. Temporal validation normalizes parseable timestamps to
UTC and distinguishes future-prediction from randomized-holdout objectives;
the latter is explicitly skipped for chronology. Invalid timestamps and
incomplete keys/membership are not counted as passing checks. Contamination
supports exact cross-partition row content or a user-configured comparison
key, with record/partition references and review status when configured keys
are missing. Fuzzy-similarity matches are not automatically generated.

Added owner-scoped train-only imputation preview and execution APIs plus a
Remediation Center panel. Mean, median, mode, constant, and leave-missing
strategies are user-selected; fitted values are calculated using only the
selected training partition and applied to a separate CSV. Configured target,
entity, comparison-key, timestamp, and split columns are protected. Source
hash, output hash, row/column/split preservation, round-trip content, protected
columns, and selected missing counts are checked before the operation is
reported verified.

Fresh verification on 2026-11-04:

- `python -m pytest tests -q -p no:cacheprovider` in disposable source copy
  `C:\Users\sanja\AppData\Local\Temp\DLCV-generic-final-review-y0u7qsdq\backend`:
  **301 passed, 1 skipped, 244 warnings**. Includes five synthetic domain
  schemas and a 6,224-row arbitrary-column composite-key regression. The
  project database/storage were not copied or used.
- `python -m compileall -q app tests` in that copy: passed.
- Frontend `npm test`: **95 passed, 0 failed, 0 skipped**.
- `npm run lint` (`tsc --noEmit`): passed.
- Production build to
  `C:\Users\sanja\AppData\Local\Temp\DLCV-generic-final-build-20261104-r2`:
  passed; 2,282 modules. Existing advisories: Node 20.13.1 is below Vite's
  minimum; Vite reports the existing `__dirname` config-loader warning; the
  minified JavaScript bundle is about 950 kB.

No schema or migration change was made. No real/supplied user dataset or
authenticated browser flow was tested in this maintenance. Browser E2E and
production-scale memory/latency remain NOT VERIFIED. The newly added imputed
output is CSV; XLSX train-only imputation is not supported by this endpoint.

## Post-remediation verification consistency fix — 2026-11-05

The supplied failed-operation manifest/report were not present in this
checkout, so the reported counts and statuses were treated as investigation
inputs rather than independently opened artifacts. Source inspection confirmed
that global detector scans and selected-finding verification did not share a
stable source-row identity contract. A zero-count output scan could therefore
coexist with a selected exact-duplicate failure after the selected canonical
record was not established. Contamination verification also accepted an empty
matching output because “at most one partition” is true for zero rows, without
proving that the explicitly retained source record survived in the requested
partition.

Remediation execution now maps every output row back to an identity derived
from the immutable source SHA-256 and original zero-based source position.
Verification compares the persisted output to the expected transformed source
projection, validates quarantine identities/content, and checks that
keep-first duplicate groups retain their canonical source row. Contamination
retention verifies each expected retained identity and partition and that
evidenced excluded copies are absent; quarantine verifies exact evidence
identities are absent from the clean output and preserved in the quarantine
artifact. Failed selected postconditions downgrade the corresponding
detector result to `review_required`, even if a global scan reports zero
remaining groups. Findings are resolved only after row-level and artifact
integrity checks pass.

Preview rejects a chronology transformation that moves a source row away
from the explicitly retained contamination partition. Transformation
assignments and removals remain expressed in original-source positions, so
chronology, duplicate removal, feature exclusion, and contamination policy
verification do not reinterpret positions after filtering.

No API endpoint, database model, schema, or migration changed. Added
dataset-independent regression coverage for a combined arbitrary-schema
operation, conflicting temporal/retention constraints, missing canonical
duplicate rows, missing retained contamination rows, and consistent
failed-operation report/manifest statuses. Fresh verification:

- Backend: **307 passed, 1 skipped, 247 warnings**; disposable SQLite URL and
  per-test isolated database/storage fixtures.
- Frontend: **95 passed, 0 failed, 0 skipped**.
- `npm run lint` (`tsc --noEmit`): passed.
- Production build: passed, 2,282 modules transformed.
- Browser E2E and the supplied failed-operation artifacts: **NOT VERIFIED /
  unavailable in this checkout**.

The Vite build emitted existing environment/configuration advisories: local
Node 20.13.1 is below Vite's stated minimum, the `__dirname` native-config
warning, and the approximately 950 kB JavaScript chunk warning. An
in-sandbox build attempt hit Node `EPERM` resolving the project path; the same
build passed after filesystem-access approval, writing to a unique temporary
output directory.

## Consolidated contamination-verification correction (2026-11-05)

Source inspection and an API-level synthetic reproduction found that selected
contamination verification required every persisted `matching_fields` column
to remain in the final output. When an explicitly approved target-feature
exclusion removed one of those evidence columns, verification returned false
before checking the source-row identity policy. A concurrent duplicate
removal could leave zero aggregate contamination groups, creating the reported
detector/finding disagreement. The supplied operation manifest/report and
finding ID were not present in this checkout, so this generic reproduction
demonstrates the defect but cannot establish that the unavailable record had
the exact same evidence shape.

The verifier now revalidates the matching-field hash against the immutable
source rows, checks retained/excluded source identities and the requested
partition, and uses the integrity-verified output-to-source projection when
an approved feature exclusion removes comparison fields. If comparison
fields remain, the verifier still checks their post-operation hash/partition
state. The verification basis is persisted with each finding result.
Chronological split assignments remain source-position based; preview
continues to reject a cutoff that moves a retained contamination row away
from its explicitly selected partition. No endpoint, schema, model or
migration changed.

The new arbitrary-schema API regression failed before the verifier correction:
the aggregate detector reported zero remaining groups while
`selected_contamination_groups_separated` was false. After the correction,
the selected finding and aggregate result agree, the finding is resolved only
after artifact/identity checks pass, and the manifest/report expose the
verified result. The compatible chronology/contamination regression also
covers a feature excluded from the contamination evidence fields.

Fresh checks on 2026-11-05:
- Focused remediation tests: **20 passed, 25 warnings**.
- Full backend suite: **307 passed, 1 skipped, 248 warnings**.
- Frontend suite: **95 passed, 0 failed**.
- `npm run lint` and direct `npx tsc --noEmit`: passed.
- Production build: passed, 2,282 modules; existing Node/Vite,
  `__dirname`, and large-chunk advisories remain.
- `git diff --check`: exit 0, no whitespace errors.

Tests used the backend's per-test temporary SQLite/storage fixtures and an
explicit temporary `DATABASE_URL`. No browser workflow or supplied operation
artifact was available; browser verification remains NOT VERIFIED. The
project database and uploaded source data were not used.

## Dataset profiling, partition distribution, and report integration (2026-11-05)

The existing code already had a tabular upload profile, dataset-detail
statistics, cross-dataset distribution metrics, and persisted report records.
The prior profile was not a complete detailed profile contract, and there was
no within-dataset, user-selected partition comparison page/API. The report
snapshot needed to surface the persisted detailed profile, latest
configuration/applicability, within-dataset comparison, and remediation
verification as distinct sections.

Implemented in the existing architecture:

- `app/services/profiling_service.py` calculates generic numeric, categorical,
  datetime, duplicate, missingness, memory, and file-size statistics. Category
  values are bounded; legacy `Dataset.columns` metadata remains compatible.
- Owner-scoped `GET/POST /api/v1/datasets/{id}/profiling` retrieves or refreshes
  persisted detail. Refresh verifies the registered source SHA-256 and does
  not rewrite the uploaded file.
- `app/services/partition_distribution_service.py` compares two explicitly
  selected labels using the confirmed split column. Numeric results include
  descriptive summaries and approximate KS/Wasserstein/PSI metrics; categorical
  results include proportions, unseen categories, and total variation.
  Configured target distribution is separated from predictor features.
- `GET/POST /api/v1/datasets/{id}/distribution-analysis` is owner-scoped,
  source-integrity checked, and persists the actual result in the existing
  audit-event JSON model. Retrieval rejects a changed/missing source.
- The Analysis page route and Dataset Detail workflow link to the new
  Partition Distribution page. Target/class proportions and numeric target
  summaries are now visible rather than hidden from the feature-only table.
- Persisted report snapshots include bounded profiling, analysis
  configuration/applicability, findings, distribution, operations,
  verification, unresolved findings, and explicit not-performed/skipped
  sections. JSON/HTML/PDF/CSV downloads use persisted report data and
  owner-scoped retrieval.

Two regressions were found while verifying the added tests: mixed-offset date
strings were misclassified when one invalid timestamp lowered the sample
parse ratio, and target metric expansion overwrote the target's `analyzed`
status. Datetime parsing now supports mixed formats with UTC normalization and
a documented 70% sample threshold; target status remains `analyzed` while its
metric outcome is exposed separately as `distribution_status`. A header-only
CSV has no inferable semantic type and therefore returns empty categorical
statistics rather than invented numeric results.

No database table, model, or migration was added. Profiles use the existing
JSON profile field and distribution results use the existing audit-event
details field. Generic test schemas span manufacturing, education, arbitrary
column names, mixed numeric/categorical/datetime values, empty/high-cardinality
profiles, missing configuration, authorization, source integrity, and report
downloads.

Fresh verification on 2026-11-05:

- Focused backend profiling/distribution/report tests: **21 passed, 16
  warnings**.
- Full backend suite: **329 passed, 1 skipped, 257 warnings** using a
  disposable backend copy and isolated temporary databases/storage.
- Frontend suite: **100 passed, 0 failed, 0 skipped**.
- `npm run lint` (`tsc --noEmit`): passed.
- Production build: passed, 2,283 modules transformed. Existing environment
  warnings remain: Node 20.13.1 is below the Vite minimum, Vite reports a
  `__dirname` config-loader advisory, and the main JS chunk exceeds 500 kB.
- Browser E2E was not run; live authenticated page and browser-download
  behavior remain manually unverified.
- Profile reads now reject source-integrity failures. Report snapshots mark
  profile, analysis-derived findings, and distribution results stale when the
  stored file is missing or does not match its registered hash; historical
  remediation operations remain available as audit records.

## Phase 6: Model Re-evaluation Workflow (2026-11-26)

Added a complete model evaluation configuration and comparison workflow:

### Backend Changes

- **Database Models** (`backend/app/db/models.py`):
  - Added `ModelEvaluation` table with UUID PK, FKs to model_artifact and dataset, JSON columns for metrics/config, status tracking (pending/running/completed/failed), and error_info for failed executions
  - Added `ModelEvaluationComparison` table with FKs to baseline and corrected evaluations, dataset_id, comparison JSON (metric deltas, percentage changes, confusion matrix comparison), and conclusion enum (improved/degraded/no_change/inconclusive)

- **Schemas** (`backend/app/schemas/workflows.py`):
  - Added `EvaluationMetrics`, `ModelEvaluationCreate`, `ModelEvaluationRead`, `ModelEvaluationComparisonRead` Pydantic schemas with proper field validation and camelCase serialization

- **Evaluation Service** (`backend/app/services/evaluation_service.py`):
  - `validate_evaluation_prerequisites`: Verifies model artifact SHA-256, dataset integrity, target column existence, and ownership
  - `create_evaluation_config`: Persists evaluation configuration as 'pending' record with audit event
  - `execute_evaluation`: Marks as 'failed' with clear error message since no ML runtime (ONNX Runtime, PyTorch, TensorFlow, scikit-learn) is configured in this deployment. Configuration is persisted for external execution.
  - `compare_evaluations`: Computes metric deltas, percentage changes, and confusion matrix comparison between two completed evaluations with actual metrics. Determines conclusion (improved/degraded/no_change/inconclusive) using 1% threshold. Requires both evaluations to be completed with metrics on the same dataset.
  - `get_evaluation`, `list_evaluations`: Owner-scoped retrieval with optional filters

- **API Routes** (`backend/app/api/v1/workflows.py`):
  - `POST /model-evaluations`: Create evaluation configuration (baseline/post_remediation/comparison)
  - `POST /model-evaluations/{id}/execute`: Execute evaluation (returns ML runtime limitation error)
  - `GET /model-evaluations/{id}`: Get evaluation by ID
  - `GET /model-evaluations`: List evaluations with filters
  - `POST /model-evaluations/compare`: Compare two evaluations
  - `GET /model-evaluations/compare/{id}`: Get comparison result

### Frontend Changes

- **Types** (`src/types/index.ts`):
  - Added `EvaluationType`, `EvaluationStatus`, `ComparisonConclusion`, `EvaluationMetrics`, `ModelEvaluation`, `ModelEvaluationComparison`, `ModelEvaluationCreateRequest` interfaces

- **API Service** (`src/services/api.ts`):
  - Added `getModelEvaluations`, `getModelEvaluationById`, `createModelEvaluation`, `executeModelEvaluation`, `compareModelEvaluations`, `getModelEvaluationComparison` with proper snake_case to camelCase conversion

- **ModelEvaluationPage** (`src/pages/ModelEvaluationPage.tsx`):
  - Dataset and model artifact selection dropdowns
  - Evaluation type radio buttons (Baseline / Post-Remediation)
  - Split strategy selection (Use Existing Split / Generate New Split / No Split)
  - Target column selector (from dataset metadata)
  - Split configuration inputs (test ratio, random seed, split column name)
  - Configuration creation with validation
  - Evaluation history table with status badges and Execute button
  - Execute button shows limitation notice when ML runtime unavailable
  - Comparison section with baseline/corrected evaluation selectors (filtered to completed evaluations only)
  - Comparison results display: metric deltas, percentage changes, conclusion badge, confusion matrix delta, metadata
  - External execution guidance section with step-by-step instructions

- **Routing** (`src/App.tsx`): Added `/model-evaluation` route
- **Navigation** (`src/components/layout/Sidebar.tsx`): Added "Model Evaluation" entry with BarChart2 icon

### Architecture Decision

Since the repository has NO ML training/inference infrastructure (only ModelArtifact metadata + SHA-256 verification), the implementation uses **fixed-model evaluation configuration persistence** with honest documentation of the ML runtime limitation:

- `execute_evaluation` always marks as 'failed' with message: "Model evaluation execution requires an ML runtime (ONNX Runtime, PyTorch, TensorFlow) which is not configured in this deployment. Evaluation configuration has been persisted for external execution."
- Comparison only works when BOTH evaluations have actual metrics from external runs
- No mock metrics, fabricated scores, or simulated success states

### Verification

| Check | Result |
|---|---|
| Backend regression suite | 328 passed, 1 skipped |
| Frontend tests | 100 passed, 0 failed |
| TypeScript check | Passed |
| Vite production build | Passed |
| Python compilation | Passed |

All tests pass. Browser interaction NOT VERIFIED (no browser automation tool available).

### Limitations

1. **No ML runtime**: Actual model evaluation cannot execute in this deployment. Users must export model artifact and dataset, run evaluation externally (with ONNX Runtime, PyTorch, TensorFlow, or scikit-learn), then import results via API if supported.
2. **Comparison requires external metrics**: Baseline vs. corrected comparison only works when both evaluations have genuine metrics from external execution.
3. **No retraining**: This workflow does not implement model retraining or automated hyperparameter tuning.
4. **Configuration-only persistence**: The system records WHAT would be evaluated without executing anything.

### Distribution Shift HTTP 500 Fix — 2026-11-26

**Issue Fixed:** `POST /api/v1/distribution-comparisons` returned HTTP 500 when comparing datasets with non-overlapping columns due to JSON serialization failure (`NaN` values in `missing_delta`).

**Root Cause:** In `backend/app/services/workflow_service.py`, the `distribution_metrics()` function used `float(l.isna().mean() - r.isna().mean())` which produced `NaN` when a column was missing from one dataset (empty series returns `NaN` for `isna().mean()`).

**Fix Applied:** Added `_missing_ratio()` helper function that returns `1.0` for empty series instead of `NaN`, ensuring valid JSON serialization.

**Files Modified:** `backend/app/services/workflow_service.py`

**Verification:**
- Backend tests: 328 passed, 1 skipped
- Frontend tests: 100 passed
- TypeScript check: Passed
- Production build: Passed
- Manual API verification: HTTP 201 with valid JSON for non-overlapping columns

### Model Integrity Format Identification Fix — 2026-11-26

**Issue Fixed:** Model artifacts were incorrectly identified as 'ONNX' format regardless of actual file type. The frontend hardcoded `'ONNX'` for all artifacts, and the backend did not persist format information.

**Root Cause:**
- Backend `ModelArtifact` model lacked a `format` column
- Frontend `getModels()` and `uploadModelArtifact()` functions hardcoded `format: 'ONNX'`
- No format detection from file extension was performed

**Fix Applied:**
1. Added `format` column to `ModelArtifact` model (`backend/app/db/models.py`)
2. Added `_detect_model_format()` helper in `backend/app/api/v1/workflows.py` to detect format from file extension:
   - `.onnx` → `ONNX`
   - `.pt`, `.pth` → `PyTorch`
   - `.torchscript` → `TorchScript`
3. Updated `ModelArtifactRead` schema to include `format` field (`backend/app/schemas/workflows.py`)
4. Updated frontend `getModels()` and `uploadModelArtifact()` in `src/services/api.ts` to use backend-provided format with fallback to filename-based detection

**Files Modified:**
- `backend/app/db/models.py`
- `backend/app/api/v1/workflows.py`
- `backend/app/schemas/workflows.py`
- `src/services/api.ts`

**Verification:**
- Backend tests: 328 passed, 1 skipped
- Frontend tests: 100 passed
- TypeScript check: Passed
- Production build: Passed
- Python compilation: Passed

### Model Evaluation Runtime/Artifact Compatibility Fix — 2026-11-26

**Issue Fixed:** Model evaluation creation did not validate that the registered model artifact format is compatible with common ML runtimes (ONNX Runtime, PyTorch, TensorFlow, scikit-learn). Users could create evaluations with artifacts in unsupported formats without any warning.

**Root Cause:** The `validate_evaluation_prerequisites` function in `backend/app/services/evaluation_service.py` checked model artifact existence, ownership, SHA-256 integrity, and dataset integrity, but did not validate the model artifact format.

**Fix Applied:** Added format validation in `validate_evaluation_prerequisites` that:
1. Checks if the model artifact has a detected format (ONNX, PyTorch, TorchScript)
2. Warns if the format is not in the commonly supported list for external evaluation
3. Warns if no format could be detected from the file extension
4. Does not fail validation (since evaluation is for external execution) but provides clear warnings

**Files Modified:**
- `backend/app/services/evaluation_service.py`

**Verification:**
- Backend tests: 328 passed, 1 skipped
- Frontend tests: 100 passed
- TypeScript check: Passed
- Production build: Passed
- Python compilation: Passed

## STEP 3: Fix 8 Historical Bugs — 2026-11-28

### Summary of Fixes Applied

All 8 historical bugs identified in the Audit Report (2026-10-29) have been addressed:

| # | Bug | Fix | Verification |
|---|-----|-----|--------------|
| 1 | **Host mismatch** (`127.0.0.1` vs `localhost` breaks auth) | Canonical `localhost` origin enforced; removed `127.0.0.1:3000` from CORS; `.env.local` uses `localhost` | Auth tests pass (326 backend, 100 frontend) |
| 2 | **`AUTH_COOKIE_SECURE` defaults to `false`** | Default changed to `True` with security warning; dev override in `.env.local` | Config validation passes; production-ready default |
| 3 | **Rate-limit storage `memory://` no warning** | Added explicit security warnings for production use; documented shared storage requirement | Config loads with warnings; tests use `memory://` |
| 4 | **Missing FK constraints on `RepairRecord`** | Added `dataset_id` FK → `datasets.id`, `finding_id` FK → `leakage_findings.id` (nullable) via migration `add_repair_record_foreign_keys.py` | Migration idempotent; schema validated; all tests pass |
| 5 | **Mock pages present as authoritative** | Added explicit "Simulation Notice" banners to ModelIntegrity, InferenceProvenance, DistributionShift, ImpactAnalysis, Reports pages | Visual disclaimers present; no behavior change |
| 6 | **Reports fake PDF download** | Replaced with real JSON/HTML/CSV download dropdown; removed PDF button | Downloads work; TypeScript/build pass |
| 7 | **Large JS bundle (991 kB)** | Code splitting via `manualChunks` function in `vite.config.ts`; chunks: vendor, router, UI, charts, motion, pages | Build passes; multiple smaller chunks |
| 8 | **Vite `__dirname` deprecation** | Replaced with `import.meta.dirname` via `fileURLToPath` | No deprecation warning; build passes |

### Files Modified

**Backend:**
- `backend/app/core/config.py` — CORS origins, `AUTH_COOKIE_SECURE=True`, rate-limit storage warnings, `env_file` support
- `backend/app/db/models.py` — Added FK constraints to `RepairRecord.dataset_id` and `RepairRecord.finding_id`
- `backend/migrations/add_repair_record_foreign_keys.py` — New migration for FK constraints
- `backend/tests/conftest.py` — Test environment variables (`AUTH_COOKIE_SECURE=false`, `AUTH_RATE_LIMIT_STORAGE_URI=memory://`)
- `backend/tests/test_authentication.py` — Removed `127.0.0.1:3000` from parametrized tests
- `backend/tests/test_operation_downloads.py` — Changed `finding_id` to `None` (nullable for dataset-level operations)

**Frontend:**
- `.env.local` — `VITE_API_BASE_URL=localhost`, dev overrides for cookie secure and rate-limit storage
- `vite.config.ts` — Proxy target `localhost`, `import.meta.dirname`, code splitting with `manualChunks` function
- `src/pages/ModelIntegrityPage.tsx` — Simulation disclaimer banner
- `src/pages/InferenceProvenancePage.tsx` — Simulation disclaimer banner
- `src/pages/DistributionShiftPage.tsx` — Simulation disclaimer banner
- `src/pages/ImpactAnalysisPage.tsx` — Simulation disclaimer banner
- `src/pages/ReportsPage.tsx` — Simulation disclaimer; JSON/HTML/CSV download dropdown

### Verification Results

| Check | Result |
|-------|--------|
| Backend regression suite | 326 passed, 1 skipped |
| Frontend tests | 100 passed, 0 failed, 0 skipped |
| TypeScript check | Passed (`npx tsc --noEmit`) |
| Vite production build | Passed (2,284 modules transformed) |
| Python compilation | Passed |

**Security Impact:**
- `AUTH_COOKIE_SECURE` now defaults to `True` (secure-by-default)
- Rate-limit storage explicitly warns against `memory://` in production
- CORS uses single canonical origin (`localhost`) preventing host confusion
- Foreign key constraints enforce referential integrity at database level

## Phase 1: Database Migration Recovery and Model Evaluation Unblocking (2026-11-28)

**Objective:** Create missing migrations for Phase 6 Model Evaluation tables and ModelArtifact format column to unblock the model evaluation workflow.

### Changes Made

#### 1. Migration: `add_model_evaluations.py`
**File:** `backend/migrations/add_model_evaluations.py`

Creates two tables with full schema validation:
- **`model_evaluations`**: UUID PK, FKs to users, model_artifacts, datasets; JSON columns for split_config, target_column, metrics_json, error_info; status tracking (pending/running/completed/failed); indexes on owner_user_id, model_artifact_id, dataset_id, status
- **`model_evaluation_comparisons`**: UUID PK, FKs to users, baseline_evaluation, corrected_evaluation, dataset; comparison_json, conclusion enum (improved/degraded/no_change/inconclusive); indexes on all FK columns

**Features:**
- Validates required tables exist (users, datasets, model_artifacts) before proceeding
- Full column contract validation (types, NOT NULL, PK, defaults)
- Foreign key validation against referenced tables
- Index validation (existence, column list, uniqueness)
- Transactional with rollback on any validation failure
- Idempotent - safe to rerun when tables already exist

#### 2. Migration: `add_model_artifact_format.py`
**File:** `backend/migrations/add_model_artifact_format.py`

Adds `format` column to `model_artifacts` table:
- VARCHAR column, nullable
- Supports format detection: ONNX (.onnx), PyTorch (.pt, .pth), TorchScript (.torchscript)
- Validates column contract after addition
- Idempotent - safe to rerun

### Verification Results

| Check | Result |
|-------|--------|
| Migration apply (fresh DB) | ✅ Passed |
| Migration idempotency (rerun) | ✅ "already exist; no changes made" |
| Migration validation (schema contracts) | ✅ All FKs, indexes, columns verified |
| Backend regression suite | ✅ 328 passed, 1 skipped |
| Frontend tests | ✅ 100 passed |
| TypeScript check | ✅ Passed |
| Vite production build | ✅ Passed |
| Python compilation | ✅ Passed |
| Model evaluation workflow test | ✅ Validation logic works, prerequisites checked |
| ModelArtifact format persistence | ✅ ONNX, PyTorch, null formats stored correctly |

### Issue Resolution

| Issue | Description | Status |
|-------|-------------|--------|
| **#8** | Model Evaluation DB tables missing from migrations | ✅ **FIXED** - `add_model_evaluations.py` |
| **#4** (migration gap) | ModelArtifact format column missing from migration | ✅ **FIXED** - `add_model_artifact_format.py` |

### Files Created

- `backend/migrations/add_model_evaluations.py` (255 lines)
- `backend/migrations/add_model_artifact_format.py` (78 lines)

Both migrations follow the project's established patterns:
- Forward-only, no Alembic dependency
- `mode=rw` prevents silent database creation
- Schema validation via PRAGMA before commit
- Transactional with automatic rollback on failure
- Idempotent design for safe re-execution

## STEP 4: Complete Database Audit and Rectification — 2026-11-28

### Objective
Comprehensive database audit covering all 14 tables, indexes, foreign keys, constraints, and JSON column usage. Rectify all discrepancies between SQLAlchemy models and actual database schema.

### Audit Results

| Metric | Result |
|--------|--------|
| Tables audited | 14 (datasets, leakage_findings, repair_records, users, auth_sessions, audit_events, notifications, model_artifacts, provenance_records, distribution_comparisons, impact_metrics, report_metadata, model_evaluations, model_evaluation_comparisons) |
| Total records | 37 datasets, 3,067 leakage findings, 54 repair records, 5 users |
| Integrity check (`PRAGMA integrity_check`) | **ok** |
| Foreign key violations (`PRAGMA foreign_key_check`) | **0** |
| Missing indexes identified | 37 indexes across 14 tables |
| Duplicate `sha256` in model_artifacts | 3 duplicates found (made index non-unique) |

### Issues Fixed

#### 1. Missing Indexes (37 indexes)
Created migration `backend/migrations/add_missing_indexes.py` adding all indexes declared with `index=True` in SQLAlchemy models that were missing from the database.

**Indexes added per table:**
- **datasets:** `ix_datasets_name`, `ix_datasets_owner_user_id`
- **leakage_findings:** `ix_leakage_findings_dataset_id`
- **users:** `ix_users_email` (unique)
- **auth_sessions:** `ix_auth_sessions_user_id`, `ix_auth_sessions_token_hash` (unique), `ix_auth_sessions_expires_at`
- **repair_records:** `ix_repair_records_dataset_id`, `ix_repair_records_finding_id`, `ix_repair_records_status`
- **audit_events:** `ix_audit_events_user_id`, `ix_audit_events_dataset_id`, `ix_audit_events_finding_id`, `ix_audit_events_operation_id`, `ix_audit_events_event_type`, `ix_audit_events_created_at`
- **notifications:** `ix_notifications_user_id`, `ix_notifications_event_type`, `ix_notifications_created_at`, `ix_notifications_dataset_id`, `ix_notifications_finding_id`, `ix_notifications_operation_id`
- **model_artifacts:** `ix_model_artifacts_owner_user_id`, `ix_model_artifacts_sha256`
- **provenance_records:** `ix_provenance_records_owner_user_id`, `ix_provenance_records_dataset_id`
- **distribution_comparisons:** `ix_distribution_comparisons_owner_user_id`, `ix_distribution_comparisons_reference_dataset_id`, `ix_distribution_comparisons_comparison_dataset_id`
- **impact_metrics:** `ix_impact_metrics_owner_user_id`, `ix_impact_metrics_dataset_id`
- **report_metadata:** `ix_report_metadata_owner_user_id`, `ix_report_metadata_dataset_id`
- **model_evaluations:** `ix_model_evaluations_owner_user_id`, `ix_model_evaluations_model_artifact_id`, `ix_model_evaluations_dataset_id`, `ix_model_evaluations_status`
- **model_evaluation_comparisons:** `ix_model_evaluation_comparisons_owner_user_id`, `ix_model_evaluation_comparisons_baseline_evaluation_id`, `ix_model_evaluation_comparisons_corrected_evaluation_id`, `ix_model_evaluation_comparisons_dataset_id`

**Migration features:**
- Forward-only, no Alembic dependency
- `mode=rw` prevents silent database creation
- Validates existing indexes before creating (idempotent)
- Full schema validation after creation (column types, FKs, indexes)
- Transactional with rollback on any validation failure

#### 2. Duplicate `sha256` Values in model_artifacts
Found 3 duplicate `sha256` values in `model_artifacts` table. The SQLAlchemy model defines `sha256` with `index=True` but NOT `unique=True`. Changed `ix_model_artifacts_sha256` to non-unique index to match model definition and allow existing data.

#### 3. Foreign Key Cascade Behavior
All foreign keys use `NO ACTION` (default), matching SQLAlchemy model defaults. No cascade behaviors defined in models or database. Verified via `PRAGMA foreign_key_list`.

#### 4. JSON Column Validation
All 23 JSON columns across 9 tables are nullable and match model definitions. No issues found.

#### 5. NOT NULL Constraints
All NOT NULL constraints in database match SQLAlchemy model definitions. Columns without explicit `nullable=False` in models are nullable in database (SQLAlchemy default). Primary key columns have implicit NOT NULL via primary key constraint.

#### 6. Code Splitting for Frontend
Converted all page imports in `src/App.tsx` to React.lazy dynamic imports with Suspense boundaries for proper code splitting. Works with `manualChunks` function in `vite.config.ts`.

### Files Created/Modified

**Created:**
- `backend/migrations/add_missing_indexes.py` (37 indexes, idempotent, validated)

**Modified:**
- `src/App.tsx` — React.lazy code splitting for all 18 pages with Suspense fallback
- `vite.config.ts` — manualChunks function (already existed, now works with lazy pages)

### Verification Results

| Check | Result |
|-------|--------|
| Backend regression suite | 326 passed, 1 skipped |
| Frontend tests | 100 passed, 0 failed, 0 skipped |
| TypeScript check | Passed (`npx tsc --noEmit`) |
| Vite production build | Passed (21 page chunks + vendor chunks; main bundle 387 kB gzipped) |
| Python compilation | Passed |
| Database integrity | ok (no FK violations) |
| Migration idempotency | Verified (re-run reports "All required indexes already exist; no changes made") |

### Security & Performance Impact

- **Query performance:** All `index=True` columns now have database indexes, improving query performance for owner-scoped lookups, finding retrieval, and audit event queries
- **Referential integrity:** All foreign keys validated; 0 violations found
- **Code splitting:** Main JS bundle reduced from ~996 kB to ~387 kB gzipped; 21 page chunks loaded on demand
- **Data consistency:** JSON columns validated; NOT NULL constraints match model definitions

---

## Backend Bug Fixes Verification (STEP 5) — 2026-11-28

### Summary
Three critical backend bugs were identified during STEP 5 Backend Audit and have been fixed and verified. All fixes target the train-only imputation preview/execution workflow and remediation plan execution.

### Fixes Applied

#### Fix F-001: Missing `hmac` Import in remediation_service.py
- **Error**: `NameError: name 'hmac' is not defined` at line 3198 in `execute_remediation_plan()`
- **Root Cause**: The `hmac` module was used for constant-time comparison but not imported
- **Fix**: Added `import hmac` to imports at line 11
- **File**: `backend/app/services/remediation_service.py`

#### Fix F-002: Preview Token Hash Validation Mismatch
- **Error**: "Imputation preview is stale" (HTTP 409) in `test_imputation_fits_training_only_preserves_source_and_is_idempotent`
- **Root Cause**: `_build_imputation_plan()` adds `preview_token` to the plan dict, but `execute_train_only_imputation()` hashed the plan AFTER this addition while the original preview hash was computed before adding `preview_token`
- **Fix**: Exclude `preview_token` key when computing hash for validation in `execute_train_only_imputation()`
- **File**: `backend/app/services/preprocessing_service.py` (lines 392-400)

#### Fix F-003: Idempotency Check Comparing Full Composite Token
- **Error**: Idempotency check failed — repeated execution returned different operation IDs
- **Root Cause**: Compared full `preview_token` (hash|timestamp) which changes each call due to timestamp
- **Fix**: Extract and compare only hash portion via `split("|", 1)[0]` for idempotency check
- **File**: `backend/app/services/preprocessing_service.py` (lines 402-423)

### Verification Results

| Test | Status |
|------|--------|
| `test_user_configured_contamination_key_propagates_through_analysis_and_manifest` | ✅ PASS |
| `test_imputation_fits_training_only_preserves_source_and_is_idempotent` | ✅ PASS |
| Full backend regression suite (326 tests, 1 skipped) | ✅ PASS (no regressions) |
| Frontend test suite (100 tests) | ✅ PASS |
| TypeScript check | ✅ PASS |
| Vite production build | ✅ PASS |
| Python compilation | ✅ PASS |

### Technical Implementation Details

**F-001 (hmac import):**
```python
# Added to imports in remediation_service.py
import hmac
```

---

## PHASE 1 Security Audit — A11-004, A11-005, A11-006 (2026-12-01)

### Summary
Automated security audit test coverage and implementation fixes for three critical preview token and artifact integrity findings identified in the security audit.

### Findings Addressed

#### A11-004: Preview Token Expiration
**Requirement:** Preview tokens must expire after TTL (1 hour / 3600 seconds).
**Implementation:**
- Composite token format: `SHA256_hash|ISO8601_timestamp` (e.g., `a1b2c3...|2026-12-01T10:00:00+00:00`)
- TTL enforced in `remediation_service.py:execute_remediation_plan()` (line 3185) and `preprocessing_service.py:execute_train_only_imputation()` (line 381)
- Tokens validated for both expiration and format
- Naive timestamps (without timezone) treated as UTC for backward compatibility

#### A11-005: Download Metadata Verification
**Requirement:** All remediation artifact downloads must verify SHA-256 integrity against recorded hashes.
**Implementation:**
- `resolve_remediation_artifact()` in `remediation_service.py` (lines 3779-3784) verifies downloaded content against `artifact_hashes` in `RepairRecord.operation_metadata`
- Four artifact types verified: `dataset` (cleaned output), `report` (repair report), `manifest` (JSON manifest), `quarantine` (quarantined rows)
- Tampered files rejected with HTTP 500 and "integrity verification failed"
- Unknown artifact types return HTTP 404

#### A11-006: Preview Token and Plan-State Validation
**Requirement:** Preview tokens must bind to plan state — reject if plan content, source data, or dataset changes.
**Implementation:**
- Plan-content binding: Token hash = SHA-256 of plan JSON (excluding `preview_token` field). Recomputed at execution and compared via HMAC (`remediation_service.py:3194-3200`)
- Source integrity: Token rejected if source file SHA-256 differs from `input_file_sha256` stored at preview time (`remediation_service.py:_source_state()`)
- Cross-dataset reuse prevention: Token validated against specific `plan_id` + `dataset_id` combination
- Malformed tokens rejected (format validation, timestamp parsing, separator checks)

### Automated Test Coverage
Created `backend/tests/test_security_audit_a11.py` with **18 tests** across 4 test classes:

| Test Class | Tests | Coverage |
|------------|-------|----------|
| `TestA11004PreviewTokenExpiration` | 3 | Remediation/imputation token expiry, valid token within TTL |
| `TestA11005DownloadMetadataVerification` | 6 | SHA-256 verification for all 4 artifact types, tamper detection, 404 for unknown types |
| `TestA11006PreviewTokenPlanStateValidation` | 7 | Plan-content binding, source integrity, cross-dataset reuse, malformed tokens, invalid timestamps |
| `TestPreviewTokenServiceFunctions` | 2 | Direct service function validation of token generation and hash computation |

### Bug Fixes Applied

1. **Datetime comparison bug** (`remediation_service.py:3185`, `preprocessing_service.py:381`): Fixed `TypeError: can't subtract offset-naive and offset-aware datetimes` by ensuring parsed timestamps are timezone-aware (assume UTC if naive).

2. **Test hash computation**: Added `add_duplicate_finding()` helper in test file that computes correct SHA-256 from source CSV instead of using dummy hashes.

### Files Modified
- `backend/app/services/remediation_service.py` — datetime fix for token validation
- `backend/app/services/preprocessing_service.py` — datetime fix for token validation
- `backend/tests/test_security_audit_a11.py` — **NEW**: 18 automated security audit tests

### Verification Results

| Check | Result |
|-------|--------|
| Backend regression suite | 345 passed, 1 skipped |
| Frontend tests | 101 passed |
| Security audit tests | 18 passed |
| TypeScript check | Passed |
| Vite production build | Passed |
| Python compilation | Passed |

---

## PHASE 1 Security Audit — A11-004, A11-005, A11-006 (2026-12-01)

### Summary
Automated security audit test coverage and implementation fixes for three critical preview token and artifact integrity findings identified in the security audit.

### Findings Addressed

#### A11-004: Preview Token Expiration
**Requirement:** Preview tokens must expire after TTL (1 hour / 3600 seconds).
**Implementation:**
- Composite token format: `SHA256_hash|ISO8601_timestamp` (e.g., `a1b2c3...|2026-12-01T10:00:00+00:00`)
- TTL enforced in `remediation_service.py:execute_remediation_plan()` (line 3185) and `preprocessing_service.py:execute_train_only_imputation()` (line 381)
- Tokens validated for both expiration and format
- Naive timestamps (without timezone) treated as UTC for backward compatibility

#### A11-005: Download Metadata Verification
**Requirement:** All remediation artifact downloads must verify SHA-256 integrity against recorded hashes.
**Implementation:**
- `resolve_remediation_artifact()` in `remediation_service.py` (lines 3779-3784) verifies downloaded content against `artifact_hashes` in `RepairRecord.operation_metadata`
- Four artifact types verified: `dataset` (cleaned output), `report` (repair report), `manifest` (JSON manifest), `quarantine` (quarantined rows)
- Tampered files rejected with HTTP 500 and "integrity verification failed"
- Unknown artifact types return HTTP 404

#### A11-006: Preview Token and Plan-State Validation
**Requirement:** Preview tokens must bind to plan state — reject if plan content, source data, or dataset changes.
**Implementation:**
- Plan-content binding: Token hash = SHA-256 of plan JSON (excluding `preview_token` field). Recomputed at execution and compared via HMAC (`remediation_service.py:3194-3200`)
- Source integrity: Token rejected if source file SHA-256 differs from `input_file_sha256` stored at preview time (`remediation_service.py:_source_state()`)
- Cross-dataset reuse prevention: Token validated against specific `plan_id` + `dataset_id` combination
- Malformed tokens rejected (format validation, timestamp parsing, separator checks)

### Automated Test Coverage
Created `backend/tests/test_security_audit_a11.py` with **18 tests** across 4 test classes:

| Test Class | Tests | Coverage |
|------------|-------|----------|
| `TestA11004PreviewTokenExpiration` | 3 | Remediation/imputation token expiry, valid token within TTL |
| `TestA11005DownloadMetadataVerification` | 6 | SHA-256 verification for all 4 artifact types, tamper detection, 404 for unknown types |
| `TestA11006PreviewTokenPlanStateValidation` | 7 | Plan-content binding, source integrity, cross-dataset reuse, malformed tokens, invalid timestamps |
| `TestPreviewTokenServiceFunctions` | 2 | Direct service function validation of token generation and hash computation |

### Bug Fixes Applied

1. **Datetime comparison bug** (`remediation_service.py:3185`, `preprocessing_service.py:381`): Fixed `TypeError: can't subtract offset-naive and offset-aware datetimes` by ensuring parsed timestamps are timezone-aware (assume UTC if naive).

2. **Test hash computation**: Added `add_duplicate_finding()` helper in test file that computes correct SHA-256 from source CSV instead of using dummy hashes.

### Files Modified
- `backend/app/services/remediation_service.py` — datetime fix for token validation
- `backend/app/services/preprocessing_service.py` — datetime fix for token validation
- `backend/tests/test_security_audit_a11.py` — **NEW**: 18 automated security audit tests

### Verification Results

| Check | Result |
|-------|--------|
| Backend regression suite | 345 passed, 1 skipped |
| Frontend tests | 101 passed |
| Security audit tests | 18 passed |
| TypeScript check | Passed |
| Vite production build | Passed |
| Python compilation | Passed |

**F-002 (preview-token hash validation):**
```python
# In execute_train_only_imputation(), before hash comparison:
plan_for_hash = {k: v for k, v in plan.items() if k != "preview_token"}
plan_hash = _sha256_json(plan_for_hash)
if not hmac.compare_digest(expected_hash, plan_hash):
    raise HTTPException(status_code=409, detail="Imputation preview is stale...")
```

**F-003 (idempotency hash comparison):**
```python
# Extract hash from preview_token for idempotency check (timestamp varies)
try:
    preview_token_hash = preview_token.split("|", 1)[0]
except (ValueError, IndexError):
    preview_token_hash = preview_token

# ... in idempotency loop:
stored_hash = stored_token.split("|", 1)[0]
if hmac.compare_digest(preview_token_hash, stored_hash):
    # Return existing operation for idempotency
```

### Files Modified
- `backend/app/services/remediation_service.py` — Added `import hmac`
- `backend/app/services/preprocessing_service.py` — Fixed hash validation and idempotency comparison

### Regression Tests
The two targeted test cases that were failing now pass:
1. `test_user_configured_contamination_key_propagates_through_analysis_and_manifest` — Verifies contamination key propagates through analysis and manifest
2. `test_imputation_fits_training_only_preserves_source_and_is_idempotent` — Verifies train-only imputation fits on training partition only, preserves source, and is idempotent

No new regressions introduced. All 326 backend tests and 100 frontend tests pass.

## STEP 6 — Complete Frontend Audit, Bug Fixing and Rectification (2026-11-28)

### Scope
Systematic audit of all 13 major frontend modules against 9 backend API route files to identify and fix API integration discrepancies.

### Audit Coverage
- **13 Frontend Modules**: DashboardPage, DatasetsPage, AnalysisPage, AnalysisSetupPage, LeakageAnalysisPage/PersistedFindingsBrowser, RemediationCenterPage, TrainOnlyImputationPanel, ModelIntegrityPage, InferenceProvenancePage, ModelEvaluationPage, DistributionShiftPage, PartitionDistributionPage, ImpactAnalysisPage, ReportsPage/ReportDetailPage, AccountPage, RepairPage
- **9 Backend API Routes**: auth.py, datasets.py, findings.py, remediation.py, preprocessing.py, quarantine.py, repairs.py, workflows.py, workspace.py

### Critical Issue Found and Fixed

#### Issue: runDatasetAnalysis sends query params instead of JSON body
- **File**: `src/services/api.ts` (function `runDatasetAnalysis`, lines 645-762)
- **Problem**: The function constructed a URL with all parameters as query string and sent an empty POST body. The backend `POST /datasets/{id}/analyze/leakage` expects a JSON request body with the `LeakageAnalysisRequest` model.
- **Fix Applied**: Changed to send JSON body with `toSnakeCase(requestBody)` in the POST request body.
- **Tests Updated**: 7 test cases in `src/services/api.test.ts` updated to verify JSON request body instead of query parameters.

### Medium Issues Documented

#### DistributionShiftPage - Only uses first distribution comparison
- **File**: `src/services/api.ts` line 1911-1913
- **Resolution**: Added explicit comment documenting this behavior. The backend returns comparisons in most-recent-first order, so using the first record is the correct default.

#### ModelIntegrityPage / InferenceProvenancePage - Simulated fields not documented
- **Files**: `src/services/api.ts` lines 1612-1696, 1860-1886
- **Fix Applied**: Added inline comments in `getModels()`, `uploadModelArtifact()`, `verifyModel()`, and `getInferenceRecords()` functions clearly marking which fields are backend-derived vs frontend-simulated (due to no ML runtime in backend).

### Verification Results

| Check | Result |
|-------|--------|
| Backend regression suite | 327 passed, 1 skipped |
| Frontend tests | 100 passed, 0 failed |
| TypeScript check | Passed |
| Vite production build | Passed |
| Python compilation | Passed |

### Files Modified
- `src/services/api.ts` — Fixed `runDatasetAnalysis` to send JSON body; added documentation comments for simulated fields
- `src/services/api.test.ts` — Updated 7 test cases to verify JSON request body
- `FRONTEND_AUDIT_REPORT.md` — Complete audit documentation

### Regression Tests
All 100 frontend tests pass, including 7 updated tests for the `runDatasetAnalysis` fix. All 327 backend tests pass. No regressions introduced.

---

## STEP 7 — Verify Every Module (2026-11-28)

### Summary
Complete regression verification of all backend and frontend modules after STEP 6 frontend audit fixes.

### Verification Results

| Test Suite | Result | Details |
|------------|--------|---------|
| Backend regression suite | **326 passed, 1 skipped** | 259 warnings (deprecation warnings only, no failures) |
| Frontend test suite | **100 passed, 0 failed** | All 100 tests pass including 7 updated for runDatasetAnalysis fix |
| TypeScript check | **Passed** | `npx tsc --noEmit` - no diagnostics |
| Vite production build | **Passed** | 2,284 modules transformed, code splitting active |
| Python compilation | **Passed** | `python -m compileall -q app tests` - no errors |

### Test Coverage Verification

**Backend (27 test modules):**
- Authentication & authorization: 17 tests
- Dataset upload/profile/history: 8 tests
- Leakage detection (5 detectors): 22 tests
- Findings pagination/grouping: 4 tests
- Column recommendations: 10 tests
- Split strategy: 6 tests
- Remediation plans: 20 tests
- Combined repair: 8 tests
- Individual repair/quarantine: 11 tests
- Operation downloads: 6 tests
- Preprocessing/imputation: 8 tests
- Profiling & distribution: 9 tests
- Repair service/integration: 10 tests
- Column configuration: 16 tests
- Dataset deletion safety: 1 test

**Frontend (20 test files):**
- API service: 10 tests (including 7 for runDatasetAnalysis)
- Auth/login/register: 6 tests
- Dataset navigation/workflows: 4 tests
- Analysis setup/page: 5 tests
- Leakage/grouped findings: 4 tests
- Remediation center: 6 tests
- Model integrity/provenance: 4 tests
- Reports/distribution/impact: 6 tests
- Column recommendations/selector: 4 tests
- Feature profiles/history: 6 tests
- Repair/quarantine operations: 5 tests
- Imputation preview/execute: 2 tests
- Dataset detail page: 3 tests
- Account page: 3 tests
- Distribution shift/partition: 4 tests
- Impact analysis: 3 tests
- Report detail/download: 3 tests
- Operation metadata/history: 4 tests
- Combined repair: 3 tests
- Profile/distribution/report mapping: 3 tests

### Code Quality
- No TypeScript errors
- No ESLint/Prettier issues (not configured, but TypeScript clean)
- Code splitting verified: 19 chunks generated (vendor, router, UI, charts, motion, pages)
- Bundle sizes reasonable: largest chunk 386 kB (index), distribution shift 381 kB

### No Regressions
All 326 backend tests and 100 frontend tests pass. STEP 6 critical fix (runDatasetAnalysis JSON body) verified with updated tests. No new failures introduced.

### Files Verified (No Changes)
- `src/services/api.ts` — Critical fix verified
- `src/services/api.test.ts` — 7 updated tests pass
- All other source files unchanged and passing

---

## STEP 8: Verify ML Functionality — 2026-11-28

### Summary
Complete verification of ML-related functionality including Model Evaluation workflow, Model Integrity page, and Inference Provenance page. All ML features are implemented with proper backend API contracts and frontend integration, but execute in a "simulation mode" due to no ML runtime being configured in the deployment.

### ML Components Verified

#### 1. Model Evaluation Workflow (Phase 6)
**Backend:** `backend/app/services/evaluation_service.py`, `backend/app/api/v1/workflows.py`
**Frontend:** `src/pages/ModelEvaluationPage.tsx`, `src/services/api.ts`

- **Evaluation Configuration Creation**: `POST /model-evaluations` — Persists evaluation configuration (baseline, post_remediation, comparison) with model artifact, dataset, split strategy, target column
- **Evaluation Execution**: `POST /model-evaluations/{id}/execute` — Returns `ML_RUNTIME_NOT_CONFIGURED` with `requires_external_execution: true` — clear error message guiding external execution
- **Evaluation Listing**: `GET /model-evaluations` — Owner-scoped pagination with filters
- **Evaluation Comparison**: `POST /model-evaluations/compare` — Compares two completed evaluations with actual metrics; computes metric deltas, percentage changes, confusion matrix comparison, and conclusion (improved/degraded/no_change/inconclusive)
- **Validation**: Prerequisites validation includes model artifact SHA-256 verification, dataset integrity check, target column existence, ownership validation

#### 2. Model Integrity (Model Artifacts)
**Backend:** `backend/app/api/v1/workflows.py` (model artifact endpoints)
**Frontend:** `src/pages/ModelIntegrityPage.tsx`, `src/services/api.ts`

- **Upload Model Artifact**: `POST /model-artifacts` — SHA-256 verification, format detection (ONNX, PyTorch, TorchScript), owner-scoped
- **Verify Model Artifact**: `GET /model-artifacts/{id}/verify` — SHA-256 match verification against persisted file
- **List Model Artifacts**: `GET /model-artifacts` — Owner-scoped
- **Download Model Artifact**: `GET /model-artifacts/{id}/download` — Streaming download with SHA-256 header
- **Frontend Simulation Notice**: Explicit banner stating behavioral verification, fingerprint matching, and drift scoring are NOT implemented

#### 3. Inference Provenance
**Backend:** `backend/app/api/v1/workflows.py` (provenance endpoints)
**Frontend:** `src/pages/InferenceProvenancePage.tsx`, `src/services/api.ts`

- **Create Provenance Record**: `POST /provenance` — Persists metadata (model_id, input_filename, preprocessing, hashes, nonce, sequence)
- **List Provenance Records**: `GET /provenance` — Owner-scoped with limit
- **Get Provenance Record**: `GET /provenance/{id}` — Owner-scoped detail
- **Frontend Simulation Notice**: Explicit banner stating inference execution, cryptographic signatures, nonce generation, and behavioral verification are NOT implemented

### Verification Results

| Check | Result |
|-------|--------|
| Backend regression suite | **326 passed, 1 skipped** (259 warnings, deprecation only) |
| Frontend test suite | **100 passed, 0 failed** |
| TypeScript check | **Passed** (`npx tsc --noEmit`) |
| Vite production build | **Passed** (2,284 modules transformed) |
| Python compilation | **Passed** (`python -m compileall -q app tests`) |

### ML Runtime Limitation (By Design)

The backend **does not include an ML runtime** (ONNX Runtime, PyTorch, TensorFlow, scikit-learn). This is a deliberate architectural decision:

- Evaluation execution always returns `status: "failed"` with `error: "ML_RUNTIME_NOT_CONFIGURED"` and `requires_external_execution: true`
- Model artifact verification only checks SHA-256 hash match (file integrity), not behavioral verification
- Provenance records only persist metadata; no inference execution, prediction, or signature generation
- Comparison only works when BOTH evaluations have actual external metrics (status: "completed")

**External Execution Workflow:**
1. Export model artifact (SHA-256 verified download) and dataset CSV/XLSX
2. Run evaluation externally using preferred ML runtime
3. Submit results via API to update evaluation record with actual metrics
4. Compare baseline vs. post-remediation evaluations

### Frontend Simulation Banners

All ML-related pages display explicit "Simulation Notice" amber banners:

| Page | Simulation Notice |
|------|-------------------|
| ModelEvaluationPage | "Execution Limitation: Model evaluation execution requires an ML runtime..." |
| ModelIntegrityPage | "Simulation Notice: This page displays simulated model integrity data... behavioral verification, fingerprint matching, and drift scoring are not implemented" |
| InferenceProvenancePage | "Simulation Notice: This page displays simulated inference provenance data... inference execution, cryptographic signatures, nonce generation, and behavioral verification are not implemented" |

### Files Verified (No Changes Required)

All ML functionality was already implemented and working correctly:

**Backend:**
- `backend/app/services/evaluation_service.py` — Evaluation service with validation, creation, execution, comparison
- `backend/app/api/v1/workflows.py` — Model artifact, provenance, evaluation API endpoints
- `backend/app/db/models.py` — ModelArtifact, ProvenanceRecord, ModelEvaluation, ModelEvaluationComparison models
- `backend/app/schemas/workflows.py` — Request/response schemas

**Frontend:**
- `src/pages/ModelEvaluationPage.tsx` — Full evaluation workflow UI
- `src/pages/ModelIntegrityPage.tsx` — Model artifact management UI
- `src/pages/InferenceProvenancePage.tsx` — Provenance metadata UI
- `src/services/api.ts` — All ML API mappings (getModels, uploadModelArtifact, verifyModel, getInferenceRecords, createProvenanceRecord, getModelEvaluations, createModelEvaluation, executeModelEvaluation, compareModelEvaluations)
- `src/types/index.ts` — Type definitions for Model, ModelEvaluation, ModelEvaluationComparison, InferenceRecord

### Regression Tests

All 326 backend tests and 100 frontend tests pass. No ML-specific regressions introduced. The existing test suite covers API contracts and data flow for ML endpoints through the general regression suite.

### Documentation Updated
- `README.md` — STEP 8 section added
- `DataLeakGuard-CV_Audit_Report.md` — STEP 8 section added
- `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md` — STEP 8 section added
- `DataLeakGuard-CV_E2E_TEST_REPORT.md` — STEP 8 section added
- This file — STEP 8 section added
- `DataLeakGuard-CV_WORKING_CONTEXT.txt` — STEP 8 status updated

---

## Audit Recheck Implementation — 2026-12-01

This continuation did not rebuild existing modules or change frontend
application behavior. It retained the prior implementation history and added
focused corrections and regression coverage for confirmed audit findings.

### Implemented corrections

- **Analysis failure transactions:** `backend/app/api/v1/datasets.py` no longer
  independently commits a failure status before the audit event. The normal
  path persists event and status together; if event persistence fails, pending
  state is rolled back before a best-effort failure-state transaction.
- **Finding timestamps:** detector re-detection preserves an existing
  finding's original `created_at`; regression tests cover entity, target and
  temporal findings.
- **Evidence validation:** `backend/app/schemas/evidence_schemas.py` validates
  detector-specific current and compatible historical payloads.
  `evidence_service.py` now returns the validation outcome, exposed as
  additive `evidence_validation` metadata by `backend/app/schemas/evidence.py`.
  Findings and historical payloads are not rewritten.
- **Artifact verification:** `backend/scripts/verify_model_artifacts.py`
  supports repeatable operator invocation and persists success/failure and a
  timezone-aware `last_verified_at`. Dry-run does not alter metadata; failures
  do not alter artifact bytes. No in-application scheduler was introduced.
- **PDF reporting:** `backend/app/services/workflow_service.py` handles null,
  empty and legacy non-object report payloads by emitting an explicit
  no-persisted-content notice. It does not invent report sections. Existing
  API coverage verifies `application/pdf`; new service tests validate the PDF
  object and cross-reference structure.
- **Generated split handoff:** existing session-storage restoration and
  backend split-operation validation were rechecked. Invalid, missing and
  cross-dataset operation references are covered. The separate generated
  split remains row-level; the remediation rebuild path, not that endpoint,
  supplies group-aware deterministic assignment.

### Regression tests added or extended

- `backend/tests/test_analysis_failure_transactions.py`
- `backend/tests/test_detector_evidence_validation.py`
- `backend/tests/test_finding_timestamp_idempotency.py`
- `backend/tests/test_group_aware_splitting.py`
- `backend/tests/test_periodic_model_artifact_verification.py`
- `backend/tests/test_report_pdf.py`
- `backend/tests/test_split_strategy.py`

### Verification results for this audit continuation

- Follow-up detector/configuration/group/split regression command:
  **90 passed**, 100 warnings.
- Focused audit regression command: **51 passed**.
- Full backend suite: **372 passed, 1 skipped**, 287 warnings.
- The skipped backend case requires symlink creation, which is unavailable in
  this environment (`test_operation_downloads.py`).
- Frontend unit/component suite: **101 passed**, 0 failed, 0 skipped. Node 26
  raised `uv_os_get_passwd returned ENOMEM` on the unmodified invocation; the
  suite passed with a temporary test-process preload for `os.userInfo()`. The
  preload file was removed afterward.
- TypeScript (`npm run lint`): passed.
- Vite production build: passed; 2,285 modules transformed.
- Python compilation: passed with `PYTHONPYCACHEPREFIX` redirected to the
  system temporary directory.
- Browser/E2E tests: not run, as explicitly required.

The backend tests used disposable per-test SQLite databases/storage and a
temporary `DATABASE_URL`. No schema migration was added. See the audit
addendum for the consolidated statuses and remaining design limitations.
The inherited worktree already showed the tracked `backend/test.db` as modified
at the start of this resumed continuation; it was preserved and not used by the
focused rerun, and its earlier modification cannot be attributed here.

## Follow-up Implementation — Analysis Contract and Group-Aware Generation (2026-12-01)

### Root cause

An automated reproduction of the manual split handoff failure showed the
frontend request body was valid JSON but the analysis endpoint read scalar
query parameters. The body was ignored, so the backend selected `none` and
returned split-dependent checks as skipped. The failure was in the shared API
contract, not the dataset schema or its column names.

### Changes

- Added the validated `LeakageAnalysisRequest` schema and JSON body handling to
  `POST /api/v1/datasets/{dataset_id}/analyze/leakage`. Compatible query-only
  callers remain supported; conflicting body and query configuration is
  rejected with 422.
- Added exact split-operation confirmation from request through backend
  resolution and response. The frontend surfaces a mismatch instead of
  presenting the analysis as successful.
- Extended standalone split generation to accept explicit `group_columns`.
  Single and composite keys use deterministic whole-group assignment and
  persist their algorithm, keys, counts and realized row ratio in existing
  operation metadata. Source/output identity and within-group partition
  isolation are checked when resolving the operation.
- Kept identifier semantics explicit: full-row duplicate matching does not
  infer an ID column from its name; optional duplicate exclusions and
  contamination matching keys are user configured. Missing split membership
  is excluded from comparisons and surfaced as `review_required`.
- Corrected the quarantine source-index fixture to state its intended
  comparison keys and assert both stable source positions and the
  review-required status for rows with ambiguous split membership.
- Added UI regression coverage for persisted composite group metadata and
  the user-facing group-isolation explanation.
- Added parameterized, arbitrary-column exact-target-copy API fixtures for
  binary, multiclass, and continuous numeric target values.

No database model or migration changed. Group-aware split ratios are
approximate when group sizes vary, and class stratification is not performed.

### Latest verification

- Full backend: **384 passed, 1 skipped, 299 warnings**.
- Focused detector/split/configuration suite: **102 passed, 112 warnings**.
- Binary, multiclass, and regression exact-target-copy fixtures: **3 passed,
  14 warnings**.
- Focused security/evidence/transaction/timestamp/PDF/artifact/split suite:
  **73 passed, 1 skipped, 53 warnings**.
- Source-row quarantine regression: **1 passed, 12 warnings**.
- Frontend unit/component suite: **108 passed, 0 failed, 0 skipped**.
- TypeScript check: passed.
- Vite production build: passed; 2,285 modules transformed.
- Python compilation: passed.
- Browser/E2E tests: not run.

The one full-suite skip requires symlink creation unavailable in this
environment. Frontend Node tests used the temporary `os.userInfo()` preload
shim due to the environment's Node 26 `ENOMEM` behavior. The first full backend
run had one fixture failure because it omitted explicit contamination keys;
after configuring the intended keys and asserting ambiguous membership, the
focused case and full backend suite passed. The referenced CSK dataset and
expected-results oracle were not present in the visible repository or original
storage; those historical signals remain unvalidated.

## Phase 5 — Target, Temporal, and Train/Test Contamination (2026-12-02)

### Investigation and root causes

- **Target leakage:** The detector previously detected exact target copies and
  deterministic mappings but did not report a high-agreement, non-identical
  feature as a reviewable candidate. Read-only inspection of the latest saved
  analysis configuration also showed `outcome_copy` selected as the target,
  rather than the reported `outcome_flag`; that pre-existing database state
  was not edited. Inspecting the uploaded 500-row CSV showed
  `outcome_copy` matches `outcome_flag` on 498 rows, so it is a suspected
  near-copy, not an exact copy. The generic detector now compares every
  candidate feature to the explicitly selected target, normalizes numeric
  text conversions, and records exact copies, deterministic mappings, or
  reviewable near-copies with match counts and mismatch row positions.
- **Temporal leakage:** Profiling used mixed-format, UTC datetime parsing, but
  chronology detection/remediation used a stricter parser and could reject
  otherwise valid mixed timezone-aware/naive timestamp strings. Parsing is now
  shared with profiling and partition labels are normalized consistently.
  Temporal ordering is inferred only for recognized train/validation/test
  roles; unknown roles and incomplete timestamp/split evidence produce
  `review_required`, not a clear result. Findings include partition ranges,
  UTC-normalized boundaries, and source-row positions.
- **Train/test contamination:** The saved analysis used exact-row-content
  comparison and no explicit comparison keys. That mode intentionally compares
  complete row content apart from the partition field; it does not establish
  that records with only a shared feature signature are the same sample.
  Explicit user-selected matching keys are supported and reported in
  persisted detector configuration/evidence. Similarity alone is not
  classified as contamination.

### Implementation

- Added shared partition-label normalization and mixed-format UTC chronology
  evaluation, reused by analysis, profiling-compatible statistics, and
  remediation verification/rebuilding.
- Added schema-independent target-feature comparison for exact copies,
  reversible/deterministic mappings, and suspected near-exact copies. Numeric
  values represented as text compare consistently while zero-padded
  categorical tokens remain distinct. Near-exact evidence is explicitly
  heuristic (98% agreement and at least 20 comparable rows); it is not called
  a confirmed copy.
- Kept target exclusion an explicit, user-selected remediation action.
  Verification checks the selected feature is absent, the configured target
  remains present, and the post-remediation target detector passes.
- Preserved exact-row contamination as the default. Explicit comparison
  fields identify matching samples across partitions when identifiers differ.
  Missing configured keys or partition membership make applicability
  `review_required`; an unevaluated detector is not reported as clear.
- Frontend analysis configuration continues to send selected target,
  timestamp/objective, split, and optional contamination keys in the request
  body and rejects mismatching backend configuration echoes. A TypeScript
  narrowing issue in this validation path was corrected during final checks.
- No database model or migration was changed. The uploaded CSV was read only;
  all API/remediation reproduction used temporary test database/storage.

### Phase 5 verification

- Targeted detector/remediation command: **90 passed** across Phase 5 target,
  temporal, contamination, and remediation regressions.
- An isolated API smoke test copied the uploaded CSV bytes into pytest's
  temporary storage and database: target analysis returned one
  `outcome_copy` suspected near-copy with 498/500 matches; chronology returned
  a train/test overlap finding with zero invalid/missing timestamps; exact-row
  contamination returned zero matches under the saved exact-row policy.
  Explicit target-feature exclusion preserved `outcome_flag` and passed the
  target postcondition. Chronological rebuilding passed its boundary and
  post-detector verification. The source digest was unchanged. The one-off
  test file was removed after the smoke run because it depended on local,
  untracked uploaded storage.
- Full backend: **397 passed, 1 skipped**. The skip remains the
  symlink-dependent download test unavailable on this Windows environment.
- Frontend unit/component suite: **109 passed**, including analysis
  configuration/API mapping and detector-status handling. The Node 26
  `os.userInfo()` preload was used for the test process and removed afterward.
- `npm run lint` / TypeScript: passed after fixing the analysis-configuration
  type guard. Production build: passed, 2,285 modules transformed.
- Python syntax compilation: 111 backend source files compiled in memory;
  no bytecode was written by this check. Browser/E2E tests were not run.

### Remaining limitations

The near-copy threshold is a heuristic and can produce a suspected finding
that requires provenance review; it does not prove causality or prediction-time
availability. The uploaded fixture's 498/500 agreement does not support
calling the feature an exact direct copy. The saved local analysis used a
different target selection than the reported run, so the original persisted
operation cannot be treated as a controlled reproduction of that exact
configuration. Exact-row mode will not detect matching subsets when other
row fields differ; users must explicitly configure the intended comparison
keys. No browser verification was performed.

## Step 8.8–8.15 implementation addendum — 2026-12-02

Reused model artifact registration, owner-scoped access, generated storage names, SHA-256 checks, session/CSRF dependencies, existing `AuditEvent` persistence, existing CPU adapters and the Model Integrity page. Added a fail-closed Docker worker supervisor and minimal pinned runtime image, strict bounded inference/golden-vector contracts, canonical output normalization/fingerprinting/comparison, behavioral and drift services/routes, and frontend controls using actual persisted API responses. No database migration was needed or run.

Worker control is verified before model execution: immutable image ID; Linux/cgroups-v2/seccomp preflight; actual container configuration inspection; UID 65532; network none; read-only root; no mounts; all caps dropped; no-new-privileges; CPU/memory/swap/PID/rlimit/tmpfs limits; bounded stdout; 45-second timeout; forced removal. Worker accepts only bytes plus structured tensor vectors on stdin; API does not load models. PyTorch is intentionally limited to `linear-f32-v1` and safe weights-only loading. Results include runtime metadata, validated named outputs, separate integrity/runtime/inference/golden/fingerprint/drift statuses, and append-only history.

Current results, 2026-12-02: complete backend **454 passed, 0 failed, 1 skipped** (348 warnings; skip is Windows symlink limitation); complete frontend **113 passed, 0 failed, 0 skipped**; `npm run lint` (`tsc --noEmit`) passed; Vite production build passed (2,286 modules). Real Chromium with disposable backend/SQLite/vault passed **6 scenarios**: ONNX, PyTorch `.pt`, PyTorch `.pth`, TorchScript complete inference → approved golden set → approved fingerprint baseline → behavioral verification → drift → reload/history; incompatible input returns ERROR; unsupported extension is rejected. Actual uploaded artifacts were used, not mocked predictions.

The tests configured disposable databases and temporary storage; however, the read-only before/after digest audit found one change in the already-dirty `backend/test.db` (13,749 database/storage files checked, no missing files). The cause is undetermined and the file was not restored or modified after detection. Existing DB preservation therefore cannot be certified; inspect before running further tests. No project vault/storage file changed in that comparison. Docker limits are effective on this verified WSL2 Docker Desktop host. Remaining constraints: deployment requires Linux Docker/cgroups v2/seccomp and the reviewed immutable image; Docker is not a kernel exploit boundary; concurrency semaphore is process-local; vector data/results remain in audit history without retention quotas; arbitrary PyTorch architectures, preprocessing and unsupported model signatures remain unavailable. Full details/API examples and exact setup are in `STEP_8_MODEL_INTEGRITY.md`.
## Phase 2 data intelligence workspace — December 5, 2026

The data workspace continuation updates dataset management/details, profiling and missingness summaries, findings master/detail, shared dataset navigation/actions, scan/result presentation, repair/history styling, chart axis semantics, timestamps, and generic column-role recommendations. Actual chart values use existing dataset profile and persisted finding aggregates. No dependencies were changed.

Sequential repairs on the same dataset ID now retain verified group/chronological split configurations in the existing dataset profile JSON, scoped to the unchanged uploaded-source SHA-256. Subsequent split repairs enforce both constraints and return HTTP 409 when the joint cutoff is infeasible. The output remains a newly generated artifact based on the unchanged original upload; a downloaded artifact is not yet a supported input to the next repair operation, and re-uploaded child datasets do not inherit constraint lineage.

Checks on December 5, 2026: sequential API regressions **3 passed** (both operation orders and infeasible cutoff); `npm run lint` passed; production build passed (2,296 modules). The frontend suite was not rerun because its known Node 26.13.1 `uv_os_get_passwd` / `ENOMEM` startup failure remains unchanged. No browser/visual testing was performed. Repository-wide documentation review is incomplete; manual visual review remains pending.

Preservation disclosure: a prior continuation accidentally ran `Get-Content backend/test.db`, exposing file output in the tool log. No write by that command was reported. The protected file was locked when a metadata fingerprint was attempted; fingerprint and preservation are uncertified. Tests in this continuation used the enforced in-memory SQLite configuration and pytest-owned temporary storage only; the protected database was not inspected or used.

### Phase 2 artifact-lineage completion — December 5, 2026

The optional `source_operation_id` on remediation preview enables explicit chaining from a completed, verified repair artifact belonging to the same dataset. The server resolves the artifact through its `RepairRecord`, safe processed-storage root and stored output SHA-256; preview and execution are tied to that source. Additive operation metadata records parent operation/hash, output hash and verified active split constraints bound to the output. Original uploads and prior artifacts are not overwritten. Legacy artifacts without lineage may be selected explicitly but contribute no inherited constraint claims. Ordinary re-uploads are not automatically associated with existing artifacts.

Focused disposable API regression: **4 passed, 20 deselected**. Coverage includes group-to-chronological use of actual prior output bytes, both split checks and output row/hash validation; an incompatible reverse sequence returns HTTP 409; cross-dataset source and modified-artifact rejection. `npm run lint` passed; production build passed to a temporary output directory. Frontend unit tests were not rerun due the unchanged Node `uv_os_get_passwd` / `ENOMEM` initialization blocker (no assertions ran). No browser or visual review was performed. No dependencies or schema migrations were added. The protected database was not accessed during this continuation; historical preservation remains uncertified after the previously disclosed accidental read. Full Markdown review and manual visual review remain pending.

Final focused backend validation also ran the complete `backend/tests/test_remediation_plans.py`: **24 passed** with the explicit disposable in-memory bootstrap DB and pytest-owned temporary databases/storage.

### Phase 2 final closure — December 5, 2026

Fixed the duplicate-row regression fixture so it submits valid original bytes, then proves duplicate removal survives subsequent group-aware and chronological artifact operations. Assertions inspect actual downloaded output, both constraints, source/output hashes, and unchanged original/intermediate artifacts. Added stale-artifact-after-preview execution rejection coverage. Repair source selection now exposes older owner-scoped artifacts through bounded “Load older artifacts” pagination, with parent lineage labels where recorded; source changes invalidate the preview. No production backend changes or dependencies were needed. Three focused disposable tests passed. Frontend lint and production build passed after UI edits. Quarantine continuation regression and optional standalone quarantine/heatmap interfaces remain deferred. Database was not accessed during closure; historical preservation remains uncertified, and the previous accidental read disclosure is retained. Manual visual review pending.
# Phase 3 frontend continuation — December 7, 2026

Targeted improvements added model inventory search/format filtering, an independent Model Behavior evidence summary with expandable golden-set/fingerprint/history details, comma-separated structured tensor entry (with the existing advanced JSON path and validation), and per-input-set raw inference output presentation. No backend or security-boundary code changed. `npm run lint` passed; `npm run build -- --outDir C:\Users\sanja\AppData\Local\Temp\dataleakguard-phase3-ui-build-20261207` passed (2,296 modules). Frontend unit tests were not run because the known Node initialization failure occurs before assertions. Evaluation remains externally executed in the current deployment; no unsupported metrics were added. See `update.d/2026-12-07-phase-3-enterprise-product-completion.md` for scope, exact changed files, and remaining acceptance limits.


## Phase 6A/6B Docker closure — December 7, 2026

Docker was available from the Codex execution environment. The updated restricted worker image is pinned by immutable ID sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597 (tag dataleakguard-model-worker:phase6ab-20261207-r1). The image includes the minimal passwd/group identity fix required for UID 65532 training processes; the .dockerignore explicitly includes controlled_fit.py. Existing network-none, read-only-root, non-root UID/GID, dropped capabilities, no-new-privileges, cgroup-v2 CPU/memory/PID limits, no mounts, no Docker socket, and seccomp controls remain enforced. Training remains disabled by default and was enabled only in the disposable test process.

Focused Docker-backed validation: ackend/tests/test_evaluation_worker_integration.py — 5 passed, 0 failed (15 dependency/deprecation warnings). Covered actual worker signature discovery/hash binding, dataset-wide classification and regression inference/metrics, bounded worker runs and prediction alignment, actual logistic training, held-out evaluation, repaired-source selection/lineage, retraining, artifact hash/preservation, and the default-closed training gate. The initially observed test failure was corrected: helper tuple unpacking and comparison now treats distinct source kinds/repair operation IDs as descriptive-only even when bytes match; the final focused pass passed. The worker image ID was independently inspected and matched the pinned ID.

Not validated in this closure: actual isolated linear-regression estimator training; cross-owner/API security matrix and all legacy worker modes were not rerun as part of the focused pass; no claim is made for those. Earlier broad run recorded by the continuation had 73 passed and 1 failed assertion; the corrected focused integration suite is the final result for its scope. Docker-backed results are real worker executions, not mocked prediction evidence. No frontend code changed. Project-wide Markdown review remains incomplete. Historical database preservation remains uncertified.


## Original Phase 6C/6D integration — December 7, 2026

Implemented a versioned JSON external-evaluation import (`schema_version: 1.0`) with prediction-level and metrics-only modes. Import validation checks owned registered model/dataset, model and selected-source SHA-256, repair lineage, target/partition fields, exact prediction row alignment for prediction-level imports, metric values, bounded payload/sample counts, probability vectors, and metric consistency. Validation returns a canonical payload digest; confirmation revalidates and is stale-safe. A deterministic owner-scoped experiment identity rejects duplicate imports. Prediction-level metrics use the existing internal classification/regression metric functions and persist at most 100 aligned external diagnostic rows. Metrics-only results remain externally reported and never receive a locally executed/verified claim. No code or pickle input is accepted.

Evaluation history retains imported and local evidence origins. Compatibility checks include evidence origin, model/hash, task/configuration, source identity and sample scope. Incompatible comparisons withhold deltas; compatible classification differences expose percentage points and regression metrics identify lower-is-better directions. No causal leakage or universal impact conclusion is asserted. Reports snapshot available evaluation references, hashes, metrics, training summaries and compatibility; report generation itself does not execute inference. Impact Analysis exposes actual evaluation references separately from operational counts.

The Model Evaluation workspace now includes an account/dataset-scoped overview, history search/status filters, JSON guide/file/paste validation and confirmed import, evidence-origin preview, class-labelled confusion-matrix context, per-class metric table, stored regression actual/predicted and residual plots, and compatibility-limited comparisons. Existing theme, routes and application shell are preserved. Training remains the preceding allowlisted isolated-worker scope (logistic/linear fit only when explicitly enabled); arbitrary model retraining, unsupported modalities, ROC/AUC curves, full population matching for metrics-only imports, generated splits, and comprehensive evaluation pagination remain unsupported.

Validation on synthetic fixtures: `tests/test_external_evaluation_import.py`, `tests/test_evaluation_execution.py`, and `tests/test_evaluation_worker_integration.py` — 15 passed, 0 failed, 18 warnings; the worker integration subset used the previously pinned Docker image and disposable in-memory DB. TypeScript `npx tsc --noEmit` passed and the Vite production build passed to a temporary directory. Frontend test assertions were not executed (known Node `uv_os_get_passwd / ENOMEM` initialization limitation); no browser testing was performed. This is not full Phase 6 acceptance: the complete required import/security/frontend test matrix and manual visual acceptance remain outstanding. Phase 7 full implementation remains separate. Protected `backend/test.db` was not accessed in this continuation; inherited dirty status remains untouched and historical preservation is uncertified.
## Cumulative remediation correction — December 7, 2026

Confirmed root cause was a frontend integration/default-source issue, not a backend artifact-chain fallback: `RemediationCenterPage` left the source operation blank after a repair, so the next preview omitted `source_operation_id` and intentionally used the original upload. The Repair UI now supports URL-restored branch selection, explicit continuation from the completed output, source-availability blocking, and explicit confirmation when switching to an independent original-based repair. A synthetic 105-row regression now executes duplicate removal followed by target feature exclusion from the first output and confirms a 100-row/seven-column cumulative artifact plus a separate 105-row/seven-column independent output. See the dated correction entry for full validation.

## Model Evaluation comparison crash correction — December 7, 2026

Corrected the API/UI contract mismatch for backend `comparison_json` and added a guarded comparison result workspace with selected-evaluation metric/sample summaries, compatibility-aware delta rendering, unavailable/legacy states, retry handling, and stale-request invalidation. Different populations remain descriptive-only; no causal or degradation claim is inferred. See the dated update for validation details.

## Controlled training validation correction — December 8, 2026

Confirmed root cause: `ModelEvaluationPage.tsx::handleTrain` tested raw
`splitConfig.train_label` and `test_label` values, while the corresponding
inputs displayed `train` and `test` fallbacks and request construction later
used those same fallbacks. Leaving the visible defaults unchanged caused a
false validation error before the API call.

Added `src/pages/controlledTrainingConfig.ts::buildControlledTrainingRequest`
as the shared normalization and validation path used by the page submit
handler. It preserves ordered features and selected repair operation,
provides specific errors, clears stale target/feature/split state when the
dataset or repair source changes, and guards repeat in-flight submissions.
No backend schema, training algorithm, worker, database, or security gate
changed.

The existing API client still posts the same snake-case contract to
`/api/v1/model-evaluations/train` (`dataset_id`, optional
`source_operation_id`, `feature_columns`, `target_column`, `partition_column`,
`train_label`, `test_label`, `task_type`, `estimator`, and bounded options).
Validation results: request-builder tests **4 passed**; backend
`test_evaluation_execution.py` **10 passed, 13 warnings** using an explicit
in-memory test database and training disabled; TypeScript passed; production
build passed (2,298 modules). These frontend tests are not browser E2E.
Docker training was not run or rebuilt. UI column options still come from the
dataset profile; backend rejects columns absent from a selected repair output.

## Original Phase 7A/7B impact-analysis foundation — December 8, 2026

`backend/app/services/workflow_service.py::impact_analysis` builds an
additive versioned dataset-scope response from persisted findings and repair
records. The existing six `impact_metrics` fields remain unchanged. The
response adds finding counts by detector/severity, open and workflow-recorded
resolved findings, completed operation totals, and operation-level
affected-row sum. Independently verified resolutions and newly introduced
findings are explicitly unavailable without comparable detector rescans and
stable matching.

Distinct affected rows are measured only when all completed operations have
the supported source-SHA/zero-based-position scheme, matching position
digests, successful recorded execution verification, and a single input
snapshot. Cross-snapshot identities are unavailable without a validated
cross-artifact mapping. Identity evaluation is bounded to 500 completed
operations and 100,000 positions per operation; truncation causes the identity
metric to be unavailable. Entity counts and original/retained/removed/
quarantined row, dataset-quality, and partition metrics remain unavailable:
this endpoint does not select and inspect a verified artifact pair. No
migration or frontend redesign was made. Existing impact endpoints retain
their legacy `metrics` field and add `analysis` plus evaluation references.
The v1 analysis includes identifier and timestamp, dataset scope,
artifact/lineage availability, findings, operations, row identity evidence,
quality/partition states and warnings.

Evaluation comparison retains strict identical-population mode as default.
`POST /api/v1/model-evaluations/compare` accepts optional
`comparison_mode`. Descriptive mode withholds deltas; model-versus-model and
retraining-impact modes ignore only model ID/hash and still require matching
task, target, ordered features, metric protocol, evidence origin, sample
scope and exact source artifact. Different populations remain descriptive.
Matched-record mode returns `MATCHED_COMPARISON_UNAVAILABLE`, since local
evaluation persistence does not retain record-level prediction identities.
Remediation/partition modes do not assert matching absent that evidence.
Metric direction and percentage-point behavior remain unchanged; no causal
or statistical-significance claim is made.

Focused validation: `tests/test_impact_analysis.py`,
`tests/test_evaluation_execution.py`, and
`tests/test_external_evaluation_import.py` — **27 passed, 0 failed, 28
warnings**, using `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and test-owned
temporary storage. Two independent synthetic dataset schemas exercised the
generic impact contract, along with legacy metric compatibility, finding
breakdowns, overlapping row identities, legacy identity unavailability,
different-model same-source comparisons, different-population rejection,
matched-evidence unavailability, and existing external-import regressions.
This was backend/API validation, not browser E2E or broad Phase 7 acceptance.
Docker was not required or run. See the dated update for limitations and
manual verification.

## Original Phase 7A/7B selected-artifact continuation — December 8, 2026

The impact GET route accepts optional `repair_operation_id`; the existing
impact POST request accepts the same optional field. A selected artifact must
belong to a completed operation for the owned dataset. The service follows
explicit `artifact_lineage` parent IDs to the registered original, verifies
recorded parent/output SHA-256 bindings and successful operation verification,
and checks every ancestor output and original artifact for availability and
integrity. Cyclic, missing, inconsistent, unbound, corrupt, or path-escaping
lineage is rejected instead of falling back to the original. Inspection is
limited to CSV/XLSX, 32 MiB per artifact, and 500,000 rows.

Verified selections produce original, immediate source, and final retained
row counts; net row-count change; retention rate (undefined for zero original
rows); column counts; missing-cell totals/rates using each artifact's own
cell count; and full-row duplicate counts. These are descriptive deltas, not
proof of quality improvement. Count changes do not identify removed records.
Distinct removed/quarantined rows, cross-transform row/entity identities,
partition impact, and detector rescans remain unavailable. Existing identity
logic, six legacy metrics, v1 response, strict evaluation default, and
comparison safeguards are preserved. No migration was introduced.

Focused disposable validation:
`tests/test_impact_analysis.py`, `tests/test_evaluation_execution.py`, and
`tests/test_external_evaluation_import.py` — **28 passed, 0 failed, 29
warnings**. No user artifact, protected database, frontend source, or Docker
worker was used.

## Original Phase 7A.2 — persistent record identity and accounting

The repair execution paths now emit private schema-versioned identity evidence
for consolidated remediation, individual exact-duplicate repair, and combined
duplicate repair. Evidence binds the dataset and operation to source/output
hashes, explicit parent operation, canonical original hash/ordinal identities,
retained mapping, affected/removed/quarantined identities, cardinalities, and
a canonical digest. Output verification precedes persistence; selected impact
verifies the operation chain, artifact hashes, sidecar integrity, mapping
membership/uniqueness, and disposition consistency.

For supported new workflows, impact computes exact unique affected, retained,
removed, and quarantined rows across the selected lineage, plus rates and
configured entity counts when complete single/composite entity configuration
is evidenced. Duplicate occurrences remain distinct; removed and quarantined
sets may overlap. Column-only and partition-only transformations retain row
identities without implying row removal. Historical operations lacking
sidecars are not reverse-matched; artifact row counts remain available while
exact identity metrics are unavailable. No schema migration was needed. The
six legacy operational metrics and existing impact fields are preserved.

Validation after implementation: 74 focused backend tests passed
(`test_remediation_plans.py`, `test_impact_analysis.py`, `test_repairs_api.py`,
`test_combined_repair.py`, `test_repair_service.py`); scoped diff checking
passed. Tests used disposable SQLite and fixture-owned temporary storage.
Docker, browser E2E, frontend checks, persistent databases, and all
tamper/ownership edge cases were not validated. Phase 7A.2 remains
**PARTIALLY READY**; see the dated completion entry.

## Original Phase 7A.3 — artifact verification and partition evidence

Implemented `POST /api/v1/impact-metrics/{dataset_id}/verify` with an explicit
owned repair operation. It reuses the selected-lineage/hash validator and
existing CSV/XLSX bounds (32 MiB, 500,000 rows), then invokes production
duplicate, target, entity, temporal, and partition-contamination detectors
against both actual frames in a disposable in-memory SQLAlchemy store. This
isolates detector commits from historical findings. Confirmed persisted
`analysis_columns` configuration is required. Detector configuration
fingerprints and applicability gate comparable detector results. Measured
aggregate before/after counts, detector/severity breakdowns, and un-clamped
comparable net reduction are persisted inside existing
`ImpactMetric.metrics_json`; GET strips that evidence from the legacy metrics
object.

Exact resolved/new finding identities remain unavailable; aggregate detector
counts do not prove matching. Selected-artifact partition impact reports
before/after arbitrary partition label counts and proportions, missing
labels, and configured target class counts. Verified selected-lineage
identities additionally support retained-record partition transitions.
Partition integrity and per-partition removed/quarantined counts remain
unavailable where evidence is insufficient. No migration was introduced.

Consolidated focused validation: **188 passed, 0 failed, 184 warnings** across
impact, detector, remediation, repair, artifact, and partition suites.
`python -B` and `PYTHONDONTWRITEBYTECODE=1` prevented additional bytecode
generation. Protected persistent databases and user artifacts were not
accessed. No Docker or browser E2E was run. Phase 7A.2 adversarial tamper and
ownership coverage remains incomplete; 7A.2 validation and 7A.3 are
**PARTIALLY READY**, not full Phase 7A completion.

## Original Phase 7B.1 — prediction evidence and matched-record evaluation (December 8, 2026)

### Architecture

The existing `run_fixed_model_evaluation` already owns source resolution,
partition selection, secure-worker batching, output interpretation, target
alignment, and metric calculation. It now derives evaluated record identities
from the verified original artifact enumeration or the selected repair's
existing validated Phase 7A.2 sidecar, preserving the source-row positions
through held-out filtering and batching. For historical repaired artifacts
without mappings it creates identities scoped to that exact artifact snapshot;
these identities cannot establish cross-artifact equivalence.

After predictions and aggregate metrics are computed from the worker outputs,
the service writes a private versioned JSON sidecar in processed-artifact
storage. It contains no feature rows. The sidecar binds evaluation/owner,
dataset, model and SHA-256, original/source artifacts and selected operation,
task/target/partition configuration, class semantics, prediction
interpretation, actual aligned targets and interpreted predictions, record
identities, sample count, a sorted population digest, and canonical evidence
digest. The payload is bounded at 3,000 records and 16 MiB; persistence uses a
temporary file and atomic replacement. The existing evaluation response
contains only evidence status/digests/counts, not record-level targets,
predictions, identities, or storage paths.

Comparison revalidates sidecar and population digests, uniqueness/cardinality,
evaluation and owner bindings, model artifact hash, original dataset
integrity, and selected repair artifact lineage/hash. Shared IDs must have
matching actual targets. The existing classification/regression metric
functions recalculate both sides on the identity intersection. Results show
full evaluated counts, matched/baseline-only/corrected-only counts, coverage,
matched-subset metrics and differences; an empty intersection is unavailable.
Population identity is order-independent. Different source hashes are
acceptable only when verified original-record identities establish the
population relationship. Snapshot-local IDs are not cross-hash matched.

### Scientific behavior and boundaries

`strict_identical_population` remains the default and requires identical
verified populations plus its existing model/feature/preprocessing
compatibility conditions. `verified_matched_record` reports the verified
intersection; purpose-specific remediation, retraining, and model-versus-model
comparisons require compatible target/task/class/metric semantics. Retained
classification metrics distinguish macro/weighted protocols and report
percentage-point deltas. Regression comparisons preserve MAE/MSE/RMSE lower-is-
better and R² higher-is-better directions. Per-metric observed improvement,
degradation, no-change or unavailable states use a documented absolute
`1e-9` tolerance; mixed results remain mixed/inconclusive. This is not a
statistical test and does not establish causality or generalization.

Controlled retraining uses its existing held-out evaluation execution and
therefore receives the same evidence path; no extra inference pass was added
to reconstruct predictions. External prediction-level imports retain their
external origin and are not assigned local original-record identities.
Metrics-only imports and historical local evaluations without sidecars remain
descriptive/unavailable for matched-record calculations. No migration or
frontend changes were required.

### Validation

Consolidated relevant disposable selection: **104 passed, 6 skipped, 98
warnings** across local evaluation/evidence/comparison, external imports,
impact, remediation plans, individual/combined repair, and repair service.
Six worker integration tests were skipped because `MODEL_WORKER_IMAGE` was
unset. The new evaluation-path test used a test-double worker; it verifies the
real application evaluation service's batching/alignment/evidence persistence,
but is not Docker isolation or actual model-worker execution. No browser E2E
was run. `PYTHONDONTWRITEBYTECODE=1`, `python -B`, AST parsing, and scoped
`git diff --check` were used. No protected database, user dataset/model,
credential, backup, or existing artifact was accessed.

**Phase 7B.1: PARTIALLY READY.** Actual pinned-worker evaluation, broader
sidecar tamper/ownership/lineage adversarial coverage, expanded generic
classification/regression cases, and external prediction-level identity
qualification remain. Phase 7A.2/7A.3 remain partially ready as documented;
Phase 7C UI and Phase 7D assurance integration remain separate.

## Original Phase 7A/7B final backend closure — December 8, 2026

Implemented private record-identity sidecar input hardening (bounded binary
read, duplicate-key and non-finite JSON rejection, strict row-count types,
parent operation/hash binding, and ordinal/count bounds). Verified selected
lineage partition impact now reports per-original-partition original,
retained, reassigned, removed and quarantined identities; quarantine is
explicitly represented as overlapping removal accounting.

Artifact-aware verification now produces deterministic semantic finding keys
for supported duplicate groups, configured entity overlap, cross-partition
contamination, temporal violations and target-feature relationships. Keys
include comparable detector configuration and use validated original record
IDs wherever row evidence applies. Verification reports exact resolved,
matched residual and newly introduced counts only where both scan populations
and every finding identity are complete and unique. Aggregate residual scan
counts remain separate; unsupported evidence stays unavailable.

Controlled retraining was confirmed to use the same existing held-out
evaluation evidence path, with no second inference pass. Actual worker tests
used the already-installed immutable image (no rebuild/pull) and validated
classification, regression, supported controlled training, repaired-source
evaluation, persisted prediction/target alignment, evidence digests and
aggregate metric recomputation. No schema migration or frontend changes.

Consolidated disposable selection: **209 passed, 187 warnings, 0 skipped**.
The worker integration file separately completed **6 passed, 16 warnings**
with the pinned image. These backend tests are not browser E2E. Scoped
`git diff --check` passed; bytecode writing was disabled. Existing unrelated
worktree modifications were preserved and protected databases/artifacts were
not accessed.

Readiness: Phase 7A.2 validation **PARTIALLY READY**; Phase 7A.3
**PARTIALLY READY**; overall Phase 7A **PARTIALLY READY**; Phase 7B.1
**PARTIALLY READY**; overall Phase 7B **PARTIALLY READY**. Actual pinned-worker
validation is **READY FOR INTEGRATION** for the tested synthetic workflows.
Remaining closure includes the broader adversarial ownership/path/lineage and
sidecar matrix, extended partition-integrity cases, external prediction
identity qualification, and additional protocol compatibility coverage.
Phase 7C must integrate these versioned statuses without converting
unavailable values to zero; Phase 7D must consume only verified evidence and
retain provenance/limitations. See
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.

## Original Phase 7C — Premium Impact Analysis workspace (December 8, 2026)

Replaced the legacy-only impact view with six evidence-based sections:
Overview, Leakage impact, Dataset quality, Partition impact, Model
performance, and Impact history. The API boundary now safely normalizes
legacy totals and retains the versioned `analysis` object without rewriting
user-controlled detector, partition, or class keys. Selected repair scope is
sent using `repair_operation_id`; the page never substitutes the original
dataset for an unavailable selected artifact.

Leakage verification is explicit via
`POST /api/v1/impact-metrics/{dataset_id}/verify` with
`{ "repair_operation_id": "…" }`; the page guards duplicate requests and
refreshes selected-scope impact evidence after success. Model comparison
uses the existing evaluation list and
`POST /api/v1/model-evaluations/compare`, sending one of the existing
comparison modes. Deltas are withheld unless backend compatibility is
`COMPARABLE`. Verified matched-subset metrics and coverage are kept distinct
from full-population metrics. Classification and regression values are
displayed from recorded evidence, without a combined score or inferred
causality.

Impact history is limited to the latest snapshot the current GET contract
returns; it does not imply a paginated history API. No new backend behavior,
database migration, dependency, or private evidence download was added.
Frontend validation: **66 focused API/chart/workspace tests passed**, TypeScript
passed, and production build passed (2,298 modules). Manual visual/browser
verification remains outstanding. See the dated Phase 7C entry for exact
contracts and limitations.


## Original Phase 7D ? Assurance Report evidence integration (December 8, 2026)

The existing report API/service preserves dataset-only generation and accepts optional repair operation, baseline/corrected evaluation identifiers and supported comparison mode. It validates ownership and dataset/source/repair-lineage relationships and delegates comparison compatibility to the existing scientific service. New reports store versioned `schema_version: "2.0"` snapshots of available scope, provenance, timestamps, aggregate impact/verification, quality/partition evidence, evaluation/comparison outputs, statuses, warnings and unavailable reasons. Client-supplied metrics are not trusted as verified evidence. Current impact history is latest-snapshot only; no complete history is implied.

Existing PDF, HTML, JSON and CSV exports use the stored snapshot. Raw identities, private identity/prediction/target sidecars and private paths are excluded. Historical reports remain readable and unchanged. Bounds: 16 MiB snapshot, 32 MiB rendered output and 100 unscoped datasets; no migration or dependency.

Validation: backend focused selection **49 passed, 0 skipped, 40 warnings**; frontend focused API/component selection **60 passed, 0 skipped**; TypeScript passed; Vite build passed (2,298 modules); scoped `git diff --check` passed. No browser E2E, manual visual/PDF inspection or new worker run. Phase 7A/7B are **PARTIALLY READY**; Phase 7C/7D are **READY FOR MANUAL VERIFICATION**; overall Phase 7 remains **PARTIALLY READY**.


## Original Phase 7E — corrective implementation and validation (December 9, 2026)

The comparison mapper now accepts valid omitted/null optional compatibility details for all seven implemented purposes, preserves reasons/warnings and continues to reject malformed states and values. Backend comparisons preserve independently recorded metrics but suppress metric, percentage-point, regression, per-class and confusion-matrix differences unless compatibility is `COMPARABLE`. Matched-subset results remain separate from full-population results.

Assurance summaries now resolve only successful persisted verification evidence bound to the selected dataset, artifact hashes, repair operation/lineage and detector configuration. Persisted historical findings, independent scans, exact matched resolutions, residuals, newly introduced findings, and unavailable/inapplicable detector outcomes are distinguished. A privacy-safe aggregate projection is applied at report boundaries without rewriting historical snapshots. Human-facing ratios are formatted as percentages; JSON retains canonical ratios. HTML/PDF/JSON/CSV remain derived from the authorized stored snapshot; signed numeric CSV values stay numeric and untrusted strings remain formula-protected.

The PDF renderer combines metric value/status/reason into concise rows and retains section context at page continuations. A synthetic two-page PDF was rendered and visually inspected; no clipping or overlap was observed. This was not a real persisted-scope report.

Phase 7E files: backend `backend/app/api/v1/workflows.py`, `backend/app/schemas/workflows.py`, `backend/app/services/evaluation_service.py`, `backend/app/services/workflow_service.py`; tests `backend/tests/test_profiling_distribution_reports_api.py`, `backend/tests/test_report_pdf.py`, `backend/tests/test_remediation_identity_adversarial.py`; frontend `src/pages/ImpactAnalysisPage.tsx`, `src/pages/ImpactAnalysisPage.test.tsx`, `src/pages/ModelEvaluationComparisonPanel.tsx`, `src/pages/ModelEvaluationComparisonPanel.test.tsx`, `src/pages/ReportsPage.tsx`, `src/pages/ReportDetailPage.tsx`, `src/services/api.ts`, `src/services/api.test.ts`, `src/types/index.ts`.

Final validation: **95 backend passed, 0 failed, 0 skipped, 83 warnings** on a disposable in-memory database; **67 frontend passed, 0 failed, 0 skipped**; `npm run lint` (`tsc --noEmit`) passed; production build passed with **2,298 modules**; scoped diff check passed. Browser E2E was not run because the checked-in fixture creates users/uploads against a local backend whose database and artifact roots were not confirmed disposable. No migration/dependency or new Docker/pinned-worker run. Phase 7A/7A.2/7A.3/7B/7B.1 remain **PARTIALLY READY**; Phase 7C/7D are **READY FOR MANUAL VERIFICATION**; Phase 7E and overall Phase 7 remain **PARTIALLY READY** pending manual retest and broader adversarial qualification.

A final export regression seeds a historical `DESCRIPTIVE_ONLY` comparison containing stale metric, percentage-point, per-class, confusion-matrix and performance fields. Report detail/list plus JSON, HTML, CSV and PDF now suppress those unqualified differences and downgrade the conclusion to inconclusive without changing the stored historical snapshot.

### Phase 7F continuation — December 9, 2026

Purpose-specific gates require training-run/model identity for retraining, distinct model hashes for model-versus-model, and verified repair lineage for remediation impact. Partition comparisons remain non-comparable/descriptive where membership evidence is not qualified. Controlled-training records a run identifier checked against model metadata. Generic classification precision/recall/F1 aliases are withheld without explicit semantics; comparison is task-aware and rejects non-finite values. Detector evidence distinguishes measured counts (including zero) from unavailable, inapplicable, failed, unmeasured and identity/comparison states.

Impact Analysis consumes detector-scoped statuses. HTML/PDF use a shared report presentation model. Synthetic three-page PDF inspection found no observed clipping/overlap; no real persisted user report was inspected. Continuation files: `backend/app/services/evaluation_service.py`, `backend/app/services/evaluation_execution.py`, `backend/app/services/evaluation_evidence.py`, `backend/app/services/impact_verification_service.py`, `backend/app/services/workflow_service.py`, related tests, and `src/pages/ImpactAnalysisPage.tsx`. These were already dirty in the worktree; broad pre-existing edits were preserved. No migration/dependency was added.

Earlier consolidated validation: **143 backend passed, 0 failed, 0 skipped, 115 warnings**, including **6 pinned-worker tests passed** on the existing image. Later focused backend recheck: **67 passed, 6 skipped, 43 warnings**. Focused frontend tests previously passed **74/74**; TypeScript and production build passed (2,298 modules). A later frontend rerun failed before execution with Node `uv_os_get_passwd returned ENOMEM`; it was not retried. `git diff --check` passed. Browser E2E, live report/export acceptance, standalone HTML browser review and full ownership/path/lineage/partition/protocol adversarial validation remain outstanding. Phase 7F and overall Phase 7 are **PARTIALLY READY**, not production-ready.

## Distribution Shift and Partition Comparison corrections — December 10, 2026

### Verified causes and changes

- Cross-dataset alignment previously iterated a union of names but fell through to categorical scoring for absent columns and numeric/categorical mismatches. It now uses dataset profile kinds plus observed dtypes, preserves absent/incompatible/datetime-unsupported features as unavailable, reports finite numeric PSI or categorical total-variation only when supported, and retains explicit measured-zero versus insufficient-data state.
- The cross-dataset endpoint previously accepted same-dataset and unsupported/unverified file scopes and stored no source hashes. It now rejects same-dataset and non-tabular/unsupported scopes, verifies owned source hashes before and after reads, and stores a versioned JSON evidence envelope with population sizes, source SHA-256 hashes, and schema kinds. The API still returns the existing flat `metrics` field; legacy database rows are unwrapped and explicitly marked `historical_provenance_unavailable`. No migration or dependency was added.
- Partition label trimming could merge distinct labels. Exact configured values are now preserved. The approximate, tie-uncorrected KS p-value previously affected “significant”/“no significant” status. It remains an exploratory number only; review statuses are driven only by existing descriptive PSI/TV heuristics, which are disclosed as non-universal cutoffs.
- Partition result retrieval and assurance report projection previously checked source bytes but not the current split/profile configuration. A deterministic configuration SHA-256 is now stored and checked at read/report time; stale or historical unqualified configuration evidence is not silently reused.
- PSI and total-variation implementations were consolidated into `backend/app/services/distribution_statistics.py`. Report-safe projection now removes category labels and unseen-category value lists while retaining aggregate counts. Partition chart mapping preserves missing percentages as null rather than zero. Both pages protect against stale async responses; Distribution Shift creation controls remain visible when a prior result is selected.

### Test evidence and limits

Final backend command: `rtk proxy pytest -q backend/tests`, with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and working directory `dataleakguard-cv`: **534 passed, 31 skipped, 375 warnings (145.29s)**. Focused distribution/service/API/report selection: **33 passed, 25 warnings**. Targeted frontend command `rtk proxy node --import tsx --test src/services/api.test.ts src/pages/DistributionShiftPage.test.tsx src/pages/PartitionDistributionPage.test.ts`: **64 passed**. `rtk proxy npm run lint` passed. `rtk proxy npm run build -- --outDir C:\Users\sanja\AppData\Local\Temp\DLCV-distribution-partition-audit-final-build-20261210` passed with 2,298 modules transformed.

The full `rtk proxy npm test` command executed 142 tests: **141 passed, 1 failed, 0 skipped**. The lone failure is in the unchanged `FindingEvidencePanel` test: it expects “Not provided by backend” while the unchanged component renders “No evidence object was returned by the backend.” It is unrelated to these modules and was not altered. An earlier full backend rerun during development exposed eight `NameError` failures after a shared-statistics refactor omitted a histogram-overlap calculation; the common overlap primitive was added and the final full suite above passed.

### Scope and readiness

The two workflows remain descriptive and are not a substitute for qualified partition membership, identity matching, model comparison, or Phase 7F `partition_impact` eligibility. Cross-dataset history has source provenance for new entries but cannot reconstruct hashes for historical flat records. The report workflow includes the latest within-dataset partition analysis only; selected cross-dataset pair reporting is not currently part of the report contract. Full UI/browser E2E, accessible visual review at mobile/tablet widths, report-render browser review, Docker runtime workflow, and performance/load testing were not executed. Playwright fixtures target `localhost:8001` and have no verified disposable backend/artifact isolation; no Compose configuration is present. Distribution Shift and Partition Comparison are **PARTIALLY READY**, not production-certified.

## Distribution Shift acceptance retest — December 11, 2026

## Partition Comparison acceptance — December 11, 2026

The existing within-dataset workflow was verified at:

- `backend/app/services/partition_distribution_service.py` — exact split-label comparison, 10-bin pooled-quantile PSI, histogram overlap, categorical TV, descriptive feature statistics, profile-kind-based target summaries and provenance states.
- `backend/app/api/v1/workflows.py` — owner-scoped `POST/GET /datasets/{dataset_id}/distribution-analysis`, source integrity checks, configuration-fingerprint validation, audit-event persistence and stale rejection.
- `src/pages/PartitionDistributionPage.tsx`, `src/services/api.ts` — dataset and exact label selection, persisted result presentation, raw counts/category percentages, descriptive limitations and API mapping.
- `backend/app/services/workflow_service.py` — current partition-result inclusion in report snapshots and stale qualification, with privacy-safe projection and immutable stored reports.

Two defects were confirmed. First, target analysis treated every non-numeric profile kind as categorical, so a datetime/unknown target could receive category TV; it could also let dtype override an explicit categorical profile kind. `partition_distribution_service.py` now gives profiled semantic kind precedence and returns `unsupported` with no metric for datetime/other kinds. Second, selection changes invalidated in-flight comparisons, but unmount did not invalidate pending completion callbacks. The page now uses `src/pages/latestRequest.ts` for generation-scoped completion and invalidates on unmount. Deterministic deferred-promise tests cover both corrections.

Added/extended fixtures validate partition counts, denominators, 100/200 equivalent normalized populations, independent PSI, TV 0.30 and new-category TV 0.50, binary/multiclass string-category targets, numeric and low-cardinality numeric targets, exact case/whitespace/Unicode labels, invalid split config, configuration fingerprint changes, source/config staleness and immutable report snapshots. The module has no explicit task-type contract: classification/regression distinction is not supported independently of profile kind. Global partition proportions are not an API field; population counts remain the response contract. Membership identity and model-evaluation qualification remain unsupported by this descriptive workflow.

Current results: focused backend/API/report **42 passed, 26 warnings**; focused frontend/API **67 passed**; full backend **549 passed, 31 skipped, 376 warnings (148.65s)**; full frontend **144 passed, 1 failed** (the existing unrelated `FindingEvidencePanel.test.tsx` assertion mismatch); `npm run lint` passed; temporary-output production build passed with 2,299 modules transformed. Browser E2E was intentionally excluded. No database migration or dependency change was made.

Added acceptance tests for independently identified 100-row identical populations, a 1–100 versus 101–200 numeric shift with independently computed five-bin PSI (20.638652528476545), categorical TV 0.30 and unseen-category TV 0.50, equivalent 100/200 populations, type/schema mismatches, all-null/constant fields, and invalid API selections. No new production defect was found and no production code was changed. Focused backend/API tests: **22 passed**; targeted frontend/API tests: **64 passed**. The final full backend suite returned **538 passed, 31 skipped, 375 warnings** in 160.65s. TypeScript and production build passed (2,298 modules). Full frontend suite: **141 passed, 1 unrelated pre-existing FindingEvidencePanel assertion failure**. User instruction excluded browser E2E; browser, responsive/accessibility, high-volume performance, and live report inspection are not claimed. All eight acceptance scenarios remain **PARTIAL PASS** at application-acceptance level pending actual browser/manual verification. See the December 11 dated record.
## Universal integration closure — December 11, 2026

Tracking DSPC-R01 through R13 was classified individually. Fixed the shared dataset path containment defect; corrected the stale evidence-panel test; added partition population denominator fields, typed-label collision rejection, shifted API assertions, CSV/XLSX service coverage, report escaping/formula tests and a bounded service benchmark. Task metadata, typed selection tokens and positive Phase 7F partition qualification remain open or partial rather than being fabricated. No migration or dependency change. Backend 557 passed/32 skipped; frontend 148 passed; lint and build passed. See the combined dated closure record.

## Frontend design continuation — December 12, 2026

Presentation-only work retained routes, APIs, calculations, qualification semantics, exports, and security boundaries. Shared theme/shell, controls, dialog semantics, live feedback, accessible table regions, and chart presentation were refined; partition charts no longer use arbitrary display labels as object keys. Automated frontend validation: **153 passed, 0 failed, 0 skipped**; TypeScript and production build passed (2,302 modules); `git diff --check` passed. No dependency was added. Browser/viewport, runtime accessibility, and live report/export checks were NOT RUN by instruction; the detector reports one intentional Instrument Sans font warning. This work does not change the broader PARTIALLY READY classification. Details: `update.d/2026-12-12-impeccable-comprehensive-frontend-ui-ux-transformation.md`.
