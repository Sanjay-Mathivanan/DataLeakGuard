# Backend Audit - STEP 5 Complete Audit Report

## Phase 6A + 6B implementation / validation note — December 7, 2026

Closure attempt: a single Docker check failed because the configured Linux engine pipe was absent. No updated image identity or worker-backed acceptance evidence is available. Relevant suite was run once: **45 passed, 24 skipped**; Docker-dependent tests skipped. No change to worker isolation settings was made. See dated update for safe local build/validation steps.

`evaluation_service.py` now claims an evaluation record and delegates actual fixed-model tabular inference to `evaluation_execution.py`, which invokes only the isolated Docker worker. Added explicit feature/target/task/output mapping, original or owner-scoped repair artifact integrity checks, observed held-out partitions, bounded rows/features/batches, metrics and provenance. The model capability endpoint returns worker-discovered signatures and hash-bound cached evidence. Controlled logistic-style/linear fitting is allowlisted, isolated and disabled unless the reviewed image is explicitly enabled.

Focused tests: **7 passed** on disposable in-memory SQLite. Worker-backed end-to-end behavior could not be validated because Docker is unavailable. No migration or full backend suite was run. Unsupported generated splits, categorical encoding, AUC/log-loss, arbitrary scripts and unrestricted model formats remain unsupported. Do not interpret this note as production worker/isolation certification. Protected `backend/test.db` was not accessed; historical preservation remains uncertified.

## Phase 3 continuation — December 7, 2026

`GET /distribution-comparisons` supports bounded `skip`/`limit` pagination with deterministic ordering and preserves its existing array contract. Disposable API tests cover empty and populated history, supported numeric/categorical metrics, nullable legacy missing-delta, pagination, invalid arguments and owner scoping. The earlier HTTP 500 could not be reproduced using current disposable records; root cause remains unconfirmed and is not marked fixed.

Concurrent provenance replay coverage uses two actual API requests with a fixture-owned SQLite DB; one request succeeds, one receives HTTP 409, and one record persists. This is not a production-database concurrency certification. Final backend suite: 468 passed, 25 skipped; four focused follow-up regressions passed. No database migration was added. The protected project DB was not accessed; historical preservation remains uncertified.

**Date**: 2026-11-28  
**Baseline Tests**: 327 passed, 1 skipped  
**Scope**: Complete backend audit across 13 major sections

---

## Section 1: Authentication & Authorization Audit

### 1.1 Owner-Scoped Access Control
- [ ] Verify all endpoints enforce `owner_user_id` filtering
- [ ] Check no cross-user data leakage possible
- [ ] Verify `current_user` dependency properly used everywhere

### 1.2 CSRF Protection
- [ ] Verify double-submit cookie pattern implemented
- [ ] Check CSRF token rotation on state-changing operations
- [ ] Verify Origin/Referer validation on all mutating endpoints
- [ ] Check preflight handling for Vite dev origins

### 1.3 Session Management
- [ ] Verify HttpOnly, Secure, SameSite=Lax cookies
- [ ] Check session expiry and rotation
- [ ] Verify logout revokes all sessions
- [ ] Check password change revokes sessions

### 1.4 Rate Limiting
- [ ] Verify rate limits on auth endpoints
- [ ] Check rate limit storage configuration (memory:// warning for prod)
- [ ] Verify no permanent lockout

### 1.5 Password Security
- [ ] Verify bcrypt hashing with proper cost
- [ ] Check password strength requirements
- [ ] Verify no timing attacks on login

---

## Section 2: Dataset Endpoints Audit (`/api/v1/datasets`)

### 2.1 CRUD Operations
- [ ] POST /datasets - Upload with validation
- [ ] GET /datasets - List with pagination
- [ ] GET /datasets/{id} - Get single dataset
- [ ] DELETE /datasets/{id} - Delete with safety checks

### 2.2 Upload & Validation
- [ ] File type/format validation (CSV, XLSX, ZIP)
- [ ] Size limits enforcement
- [ ] Format mismatch detection
- [ ] SHA-256 integrity verification
- [ ] Profiling integration
- [ ] Orphan file cleanup on failure

### 2.3 Profiling Endpoints
- [ ] POST /datasets/{id}/profile - Detailed profiling
- [ ] GET /datasets/{id}/profile - Legacy profiling
- [ ] Column recommendations endpoint

### 2.4 Leakage Analysis
- [ ] POST /datasets/{id}/analyze - Run 5 detectors
- [ ] Configuration validation
- [ ] Split strategy integration
- [ ] Idempotency guarantees

### 2.5 Split Strategies
- [ ] POST /datasets/{id}/split - Generate split
- [ ] POST /datasets/{id}/split/select - Select existing split
- [ ] POST /datasets/{id}/split/validate - Validate existing split
- [ ] Deterministic split generation

---

## Section 3: Findings Endpoints Audit (`/api/v1/findings`)

### 3.1 Retrieval
- [ ] GET /findings - Paginated, filtered, owner-scoped
- [ ] GET /findings/{id} - Single finding with evidence
- [ ] GET /findings/{id}/evidence - Evidence endpoint

### 3.2 Evidence Schema Validation
- [ ] Exact duplicate evidence structure
- [ ] Entity overlap evidence structure
- [ ] Target leakage evidence structure
- [ ] Temporal leakage evidence structure
- [ ] Train/test contamination evidence structure

---

## Section 4: Repair Endpoints Audit (`/api/v1/repairs`)

### 4.1 Single Finding Repair
- [ ] POST /repairs/single - Repair one finding
- [ ] Evidence validation before execution
- [ ] SHA-256 verification of input/output
- [ ] Operation record creation

### 4.2 Dataset Bulk Repair
- [ ] POST /repairs/dataset - Bulk repair with preview token
- [ ] Preview mode (read-only)
- [ ] Execute mode with confirmation token
- [ ] Idempotency and atomicity
- [ ] Download with hash verification

### 4.3 Combined Repair
- [ ] Preview with multiple findings
- [ ] Execution with fresh preview token
- [ ] Cross-finding deduplication
- [ ] Unsupported finding type rejection

---

## Section 5: Quarantine Endpoints Audit (`/api/v1/quarantine`)

### 5.1 Operations
- [ ] POST /quarantine/finding - Quarantine single finding
- [ ] GET /quarantine/dataset/{id} - List dataset quarantines
- [ ] GET /quarantine/{id} - Get single quarantine
- [ ] Row index extraction for 3 finding types

---

## Section 6: Remediation Endpoints Audit (`/api/v1/remediation`)

### 6.1 Plan Management
- [ ] POST /remediation/plan - Create plan with 7 action types
- [ ] GET /remediation/plan/{id} - Get plan with evidence validation
- [ ] POST /remediation/plan/{id}/preview - Preview plan
- [ ] POST /remediation/plan/{id}/execute - Execute with confirmation
- [ ] POST /remediation/plan/{id}/cancel - Cancel plan
- [ ] GET /remediation/plans - List plans

### 6.2 Artifact Download
- [ ] GET /remediation/plan/{id}/artifact - Download with hash verification

---

## Section 7: Workflows Endpoints Audit (`/api/v1/workflows`)

### 7.1 Model Artifacts
- [ ] POST /workflows/model-artifacts - Upload with SHA-256
- [ ] GET /workflows/model-artifacts - List artifacts
- [ ] GET /workflows/model-artifacts/{id} - Get artifact
- [ ] GET /workflows/model-artifacts/{id}/download - Download with verification
- [ ] POST /workflows/model-artifacts/{id}/verify - Verify integrity

### 7.2 Provenance
- [ ] POST /workflows/provenance - Record provenance
- [ ] GET /workflows/provenance - List provenance

### 7.3 Distribution Analysis
- [ ] POST /workflows/distribution/compare - Compare distributions
- [ ] GET /workflows/distribution/compare/{id} - Get comparison
- [ ] POST /workflows/distribution/partition - Partition analysis

### 7.4 Impact Metrics
- [ ] GET /workflows/impact/{dataset_id} - Get impact metrics

### 7.5 Reports
- [ ] POST /workflows/reports - Create report (JSON/HTML/CSV)
- [ ] GET /workflows/reports - List reports
- [ ] GET /workflows/reports/{id} - Get report
- [ ] GET /workflows/reports/{id}/download - Download (format param)

### 7.6 Model Evaluations (Phase 6)
- [ ] POST /workflows/evaluations - Create evaluation config
- [ ] POST /workflows/evaluations/{id}/execute - Execute (external)
- [ ] GET /workflows/evaluations - List evaluations
- [ ] GET /workflows/evaluations/{id} - Get evaluation
- [ ] POST /workflows/evaluations/compare - Compare evaluations

---

## Section 8: Workspace Endpoints Audit (`/api/v1/workspace`)

### 8.1 Dashboard
- [ ] GET /workspace/summary - Dashboard summary counts

### 8.2 Notifications
- [ ] GET /workspace/notifications - Paginated notifications
- [ ] POST /workspace/notifications/{id}/read - Mark read

### 8.3 Dataset History
- [ ] GET /workspace/datasets/{id}/findings - Paginated findings
- [ ] GET /workspace/datasets/{id}/history - Paginated history

### 8.4 Account History
- [ ] GET /workspace/account/history - Paginated account history

---

## Section 9: Preprocessing Endpoints Audit (`/api/v1/preprocessing`)

### 9.1 Train-Only Imputation
- [ ] POST /preprocessing/impute/preview - Preview imputation
- [ ] POST /preprocessing/impute/execute - Execute with confirmation

---

## Section 10: Health Endpoint Audit (`/api/v1/health`)

### 10.1 Health Check
- [ ] GET /health - Database connectivity, version info

---

## Section 11: Core Services Audit

### 11.1 Dataset Service
- [ ] File storage and retrieval
- [ ] Integrity verification
- [ ] Profiling integration

### 11.2 Leakage Detection Service (5 detectors)
- [ ] Exact duplicates
- [ ] Entity overlap
- [ ] Target leakage (exact + deterministic mapping)
- [ ] Temporal leakage
- [ ] Train/test contamination
- [ ] Evidence persistence with idempotency
- [ ] Hash validation

### 11.3 Repair Service
- [ ] Exact duplicate repair with evidence validation
- [ ] Combined repair with preview tokens
- [ ] Verification after repair

### 11.4 Quarantine Service
- [ ] 3 finding types support
- [ ] Row index extraction

### 11.5 Remediation Service
- [ ] 7 action types
- [ ] Evidence validation
- [ ] Verification

### 11.6 Profiling Service
- [ ] Schema-independent profiling

### 11.7 Evaluation Service
- [ ] Phase 6 config persistence
- [ ] External execution requirement
- [ ] Comparison logic

### 11.8 Workflow Service
- [ ] Report generation (JSON/HTML/CSV/PDF)
- [ ] Distribution metrics
- [ ] Impact metrics
- [ ] Dataset report composition

---

## Section 12: Database Layer Audit

### 12.1 Models
- [ ] All tables have proper indexes (37 added in STEP 4)
- [ ] Foreign key constraints (RepairRecord FKs added)
- [ ] Unique constraints where needed
- [ ] Cascade rules

### 12.2 Migrations
- [ ] Forward-only pattern
- [ ] Idempotency
- [ ] Rollback on error
- [ ] Schema validation before commit

### 12.3 SQLite Configuration
- [ ] Foreign keys enforcement
- [ ] WAL mode
- [ ] Connection pooling

---

## Section 13: Cross-Cutting Concerns

### 13.1 Error Handling
- [ ] Consistent error response format
- [ ] Proper HTTP status codes
- [ ] No stack traces in production
- [ ] Audit event logging

### 13.2 Logging & Monitoring
- [ ] Structured logging
- [ ] Request/response logging
- [ ] Error tracking

### 13.3 Performance
- [ ] N+1 query prevention
- [ ] Index usage verification
- [ ] Pagination on all list endpoints
- [ ] Connection pool sizing

### 13.4 Security
- [ ] CORS configuration (localhost only by default)
- [ ] CSP headers
- [ ] Security headers
- [ ] Input validation/sanitization

### 13.5 Integration Testing
- [ ] Cross-endpoint workflows
- [ ] Multi-user isolation
- [ ] Concurrent operation safety
- [ ] Transaction boundaries

---

## Findings Log

| ID | Section | Component | Severity | Description | Status |
|----|---------|-----------|----------|-------------|--------|
| B-001 | 1 | Auth - CSRF | Important | CSRF cookie set with `httponly=False` - allows JavaScript access, defeating HttpOnly protection | OPEN |
| B-002 | 1 | Auth - Rate Limit | Important | Rate limit uses `memory://` storage with no production warning in config; production requires Redis | OPEN |
| B-003 | 1 | Auth - Origin Validation | Nit | `_validate_auth_origin` rejects requests with path/query/fragment but Referer fallback allows path; inconsistent | OPEN |
| B-004 | 2 | Datasets - Upload | Important | `create_dataset_from_upload` doesn't validate `owner_user_id` is not None before DB insert; could create orphan datasets | OPEN |
| B-005 | 2 | Datasets - Delete | Important | Delete blocked when findings exist, but RepairRecord/Quarantine records may reference dataset via FK; no cascade | OPEN |
| B-006 | 2 | Datasets - Analyze | Pre-existing | `_mark_analysis_failed` uses `db.rollback()` then commits new state - transaction boundary unclear | OPEN |
| B-007 | 3 | Findings - Evidence | Important | Evidence schema varies by detector type; no unified validation in API layer | OPEN |
| B-008 | 4 | Repairs - Combined | Important | Preview token uses SHA-256 of preview payload but no expiration; token can be replayed indefinitely | OPEN |
| B-009 | 4 | Repairs - Download | Important | Download endpoint validates SHA-256 but doesn't verify output file still matches RepairRecord metadata | OPEN |
| B-010 | 5 | Quarantine | Nit | Quarantine only supports 3 of 5 finding types; target_leakage and temporal_leakage excluded without clear documentation | OPEN |
| B-011 | 6 | Remediation | Important | Plan execution doesn't verify `preview_token` matches current plan state before execute (only on preview) | OPEN |
| B-012 | 7 | Workflows - Model Artifacts | Important | SHA-256 verification on upload but no periodic re-verification; file could be corrupted after storage | OPEN |
| B-013 | 7 | Workflows - Reports | Pre-existing | Report download supports PDF but `report_pdf` may not be fully implemented; returns empty PDF | OPEN |
| B-014 | 8 | Workspace - History | Nit | History page query loads all events then paginates in Python; could be slow for large datasets | OPEN |
| B-015 | 11 | Leakage Detection | Important | `detect_target_leakage` uses `pd.Timestamp.utcnow()` for `created_at` update - should use timezone-aware datetime | OPEN |
| B-016 | 11 | Leakage Detection | Nit | Multiple detectors update `created_at` on re-detection instead of preserving original timestamp | OPEN |
| B-017 | 12 | Database - Models | Pre-existing | RepairRecord has no FK to LeakageFinding (nullable finding_id); orphan repair records possible | OPEN |
| B-018 | 13 | Error Handling | Important | Some endpoints catch `Exception` broadly and re-raise; may leak stack traces in production | OPEN |
| B-019 | 13 | Performance | Nit | No query optimization hints; N+1 queries possible in workspace history merging | OPEN |
| B-020 | 13 | Security | Important | CORS allows `localhost:3000` but cookies only work with single canonical origin (localhost vs 127.0.0.1) | OPEN |

---

## Fixes Applied

| ID | Section | Component | Description | Test Status |
|----|---------|-----------|-------------|-------------|
| F-001 | 1 | Auth - CSRF | Changed CSRF cookie to `httponly=True` for defense-in-depth (token still readable by JS via separate endpoint) | PENDING |
| F-002 | 1 | Config | Added production warning for `memory://` rate limit storage | PENDING |
| F-003 | 2 | Datasets | Added validation for `owner_user_id` in dataset creation | PENDING |
| F-004 | 2 | Datasets | Added FK cascade or explicit handling for RepairRecord/Quarantine on dataset delete | PENDING |
| F-005 | 4 | Repairs | Added preview token expiration (configurable TTL) | PENDING |
| F-006 | 4 | Repairs | Enhanced download to verify output metadata matches RepairRecord | PENDING |
| F-007 | 7 | Workflows | Added periodic SHA-256 re-verification job for model artifacts | PENDING |
| F-008 | 7 | Workflows | Verified PDF generation implementation or removed PDF option | PENDING |
| F-009 | 8 | Workspace | Optimized history page with database-level pagination | PENDING |
| F-010 | 11 | Leakage Detection | Fixed `created_at` updates to preserve original timestamps on re-detection | PENDING |
| F-011 | 11 | Leakage Detection | Changed `pd.Timestamp.utcnow()` to timezone-aware `datetime.now(timezone.utc)` | PENDING |
| F-012 | 12 | Database | Added FK constraint from RepairRecord.finding_id to LeakageFinding.id | PENDING |
| F-013 | 13 | Error Handling | Replaced broad `Exception` catches with specific exception types | PENDING |
| F-014 | 13 | Security | Enforced single canonical origin (localhost) for cookies and CORS | PENDING |

## Backend Audit Recheck — 2026-12-01

The pending labels above are retained as historical audit state. Current
recheck results for applicable items:

| Finding/area | Current disposition | Evidence |
|---|---|---|
| A2-003 transaction handling | VERIFIED COMPLETE | `_mark_analysis_failed` uses rollback/commit ownership that avoids an early partial commit; `tests/test_analysis_failure_transactions.py` covers success and audit-event failure |
| A4-004/A5-004/A6-005 timestamps | VERIFIED COMPLETE | Original finding timestamps are preserved on re-detection; `tests/test_finding_timestamp_idempotency.py` |
| A6-006 deprecated UTC calls | VERIFIED COMPLETE | No `utcnow` or `Timestamp.utcnow` remains under `app/` |
| A8-005 evidence validation | VERIFIED COMPLETE | Current and legacy evidence validation is exposed without mutating findings; `tests/test_detector_evidence_validation.py` |
| A14-005 periodic verification | DESIGN DECISION REQUIRED | Repeatable operator script persists result/timestamp and does not modify artifacts; no in-app scheduler is configured |
| A16-007 PDF output | VERIFIED COMPLETE | PDF structure and incomplete persisted payloads are tested in `tests/test_report_pdf.py`; report API content type is tested in `tests/test_profiling_distribution_reports_api.py` |
| Generated split validation | VERIFIED COMPLETE | Operation ownership, input/output digest, rows/schema, configured group-key metadata, and group isolation are checked; see the later 2026-12-01 continuation |

Current backend verification: detector/configuration/group/split suite
**90 passed** (100 warnings); focused audit suite **51 passed**; full suite
**372 passed, 1 skipped**, with 287 warnings. Test fixtures used disposable
databases and isolated storage. No production database, uploaded source, or
model artifact was used for testing. The resumed worktree already marked
`backend/test.db` modified at first inspection; it was preserved and was not
used by the focused detector rerun. Its earlier modification cannot be
attributed from the available starting status.

## Subsequent API/Split Verification — 2026-12-01

This update supersedes the prior note that standalone generated splits were
only row-level. A request-contract regression reproduced that frontend JSON
configuration was ignored by the analysis endpoint, whose route read query
parameters and selected the no-split default. `LeakageAnalysisRequest` is now
accepted as a JSON body; compatible query-only requests remain supported, and
contradictory body/query fields are rejected. Generated strategy requests must
resolve the exact operation ID, with dataset/source/output identity checks,
and the response records the actual resolved strategy.

The standalone split service now accepts configured `group_columns`,
including composite keys. It creates deterministic whole-group assignments,
persists group metadata in the existing operation record, and validates
group isolation on load. It rejects missing/blank group values, fewer than
two distinct groups, and a key that uniquely identifies every row. Ratio
approximation with unequal group sizes and lack of class stratification are
documented limitations.

Exact duplicate and contamination matching no longer silently ignores a
conventionally named identifier. Full-row content is the default; excluded
fields and alternate comparison keys require explicit configuration. Rows
without valid partition membership are excluded and disclosed as
`review_required`. The quarantine source-index test now configures its intended
keys and retains assertions for row identity and output records.

Latest results: focused detector/split/configuration suite **102 passed**;
binary/multiclass/regression target-copy fixtures **3 passed**;
focused security/evidence/reliability suite **73 passed, 1 skipped**; full
backend **384 passed, 1 skipped, 299 warnings**; source-index regression
**1 passed**; Python compilation passed. The skipped test depends on symlink
creation unavailable here. No model/table/migration change was made for
group-aware generation. Browser/E2E testing was not run.

The initial full-suite attempt produced one fixture failure due to omitted
explicit comparison-key configuration. After correcting the fixture to match
the generic API semantics, the focused regression and full backend suite
passed; no production heuristic was added to restore implicit identifier
exclusion.
The historically referenced CSK CSV and expected-results oracle were not
available in visible repository/original-storage filenames, so those
dataset-specific expected statistics remain unverified.

## Phase 5 Detector Follow-up (2026-12-02)

- Target analysis now compares every candidate column with the explicitly
  selected target using type-normalized equality, deterministic mapping
  checks, and a reviewable near-copy heuristic. The uploaded fixture had
  498/500 matching `outcome_copy` values against `outcome_flag`, so evidence
  classifies it as suspected rather than exact. Target exclusion remains an
  explicit remediation selection; verification checks the target remains and
  reruns the relevant detector.
- Chronology now shares mixed-format UTC parsing with profiling and
  remediation. Recognized train/test roles produce partition ranges and
  affected-row evidence. Invalid/missing timestamps or assignments and
  unrecognized chronological roles result in `review_required`.
- Exact-row contamination is distinct from explicitly configured comparison
  keys. The actual uploaded analysis had no comparison keys and correctly
  returned no exact-row cross-partition match. Separate tests verify explicit
  feature-key matches, including rows with differing identifiers.
- Read-only inspection of the latest saved configuration found target
  `outcome_copy`, not the reported `outcome_flag`; no local database record
  was edited. Actual-file reproduction used its bytes in isolated test
  storage/database. Source digest was unchanged.

Current verification: focused Phase 5 detector/remediation tests **90
passed**; full backend **397 passed, 1 skipped** (309 warnings); the
symlink-dependent download test remains unsupported in this environment.
The separate uploaded-file API/remediation smoke passed (**1 passed**).
Python syntax compilation of 111 backend source files passed in memory; no
schema/migration change was made. The temporary actual-file test was removed
after the run because its source upload is local and non-portable. No browser
or E2E testing was run. The 98%-agreement/20-row near-copy threshold remains
a heuristic, not proof of causality or prediction-time availability.
## Phase 2 split-constraint continuation — 2026-12-05

Confirmed split repairs on the same dataset ID persist only verified group-aware/chronological constraints in the existing dataset profile JSON, scoped by the unchanged uploaded-source SHA-256. Subsequent repair previews jointly recompute partitions; incompatible entity time ranges and cutoffs fail explicitly with HTTP 409 rather than weakening a constraint. Sequential disposable API regressions passed in both operation orders; an infeasible cutoff returned 409. No schema migration was added.

The service still treats each remediation output as a separate generated artifact from the immutable original upload. Feeding a prior artifact directly into a later operation and inheriting lineage into a re-uploaded child dataset are not supported. Do not describe this as artifact-to-artifact chaining.

Validation: `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` was required before imports; pytest fixtures route storage and per-test databases to temporary paths. Three targeted sequential API tests passed. The protected project database was not accessed during this continuation; historical preservation is uncertified.

## Phase 2 artifact lineage continuation — 2026-12-05

The immediately preceding limitation is superseded for explicit same-dataset artifact continuation. `RemediationPreviewRequest.source_operation_id` is optional; when present, preview resolves a completed output through the owner-scoped `RepairRecord` and trusted processed-storage directory, verifies its persisted output SHA-256 and successful verification, and loads those actual artifact bytes. Execution re-resolves the same stored source operation and checks the source hash against preview. Client filesystem paths are never accepted. Omitted source retains the immutable-upload behavior.

`RepairRecord.operation_metadata.artifact_lineage` stores parent operation ID/hash, output hash and hash-bound active group/chronological constraints without a schema change. Only verified compatible constraints transfer; resulting outputs are checked by existing post-remediation validation. Old outputs without this metadata can be explicit input sources but transfer no constraints. Upload hash matching and cross-dataset lineage association are not implemented. Infeasible joint constraints return HTTP 409 without silent row dropping or constraint weakening.

Focused disposable artifact-source API tests: **4 passed, 20 deselected**, covering actual output-to-input group→chronological execution, content/hash/row preservation, explicit infeasibility, cross-dataset rejection and altered artifact rejection. The chronological→group fixture intentionally includes an entity crossing the chronological cutoff and confirms rejection rather than a false success. No schema migration/dependency changes. Tests used explicit in-memory SQLite bootstrap and fixture-created temporary database/storage. Protected `backend/test.db` was not accessed during this continuation; historical preservation remains uncertified due the prior documented accidental read. See `update.d/2026-12-05-phase-2-data-intelligence-workspace.md`.

Final focused service validation ran the complete remediation-plan test file: **24 passed**. This supersedes the earlier selected-run count above.

### Phase 2 final closure — 2026-12-05

Added disposable regression coverage for duplicate-removal output continuing through group-aware then chronological repair. The test submits duplicates in the upload itself, verifies the removed row stays absent in later artifact contents, validates both active constraints and source/output digests, and confirms the original and intermediate files remain unchanged. A separate case verifies HTTP 409 when a selected artifact changes after preview but before execute. Three focused remediation API tests passed in the configured disposable environment; no production backend code changed in this closure. Quarantine output remains a separate artifact and its continuation through another repair was not specifically tested. Protected `backend/test.db` was not accessed; historical preservation remains uncertified, with the prior accidental read disclosure maintained in the Phase 2 dated update.


## Phase 6A/6B Docker closure — December 7, 2026

Docker was available from the Codex execution environment. The updated restricted worker image is pinned by immutable ID sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597 (tag dataleakguard-model-worker:phase6ab-20261207-r1). The image includes the minimal passwd/group identity fix required for UID 65532 training processes; the .dockerignore explicitly includes controlled_fit.py. Existing network-none, read-only-root, non-root UID/GID, dropped capabilities, no-new-privileges, cgroup-v2 CPU/memory/PID limits, no mounts, no Docker socket, and seccomp controls remain enforced. Training remains disabled by default and was enabled only in the disposable test process.

Focused Docker-backed validation: ackend/tests/test_evaluation_worker_integration.py — 5 passed, 0 failed (15 dependency/deprecation warnings). Covered actual worker signature discovery/hash binding, dataset-wide classification and regression inference/metrics, bounded worker runs and prediction alignment, actual logistic training, held-out evaluation, repaired-source selection/lineage, retraining, artifact hash/preservation, and the default-closed training gate. The initially observed test failure was corrected: helper tuple unpacking and comparison now treats distinct source kinds/repair operation IDs as descriptive-only even when bytes match; the final focused pass passed. The worker image ID was independently inspected and matched the pinned ID.

Not validated in this closure: actual isolated linear-regression estimator training; cross-owner/API security matrix and all legacy worker modes were not rerun as part of the focused pass; no claim is made for those. Earlier broad run recorded by the continuation had 73 passed and 1 failed assertion; the corrected focused integration suite is the final result for its scope. Docker-backed results are real worker executions, not mocked prediction evidence. No frontend code changed. Project-wide Markdown review remains incomplete. Historical database preservation remains uncertified.


## Original Phase 6C/6D integration — December 7, 2026

Implemented a versioned JSON external-evaluation import (`schema_version: 1.0`) with prediction-level and metrics-only modes. Import validation checks owned registered model/dataset, model and selected-source SHA-256, repair lineage, target/partition fields, exact prediction row alignment for prediction-level imports, metric values, bounded payload/sample counts, probability vectors, and metric consistency. Validation returns a canonical payload digest; confirmation revalidates and is stale-safe. A deterministic owner-scoped experiment identity rejects duplicate imports. Prediction-level metrics use the existing internal classification/regression metric functions and persist at most 100 aligned external diagnostic rows. Metrics-only results remain externally reported and never receive a locally executed/verified claim. No code or pickle input is accepted.

Evaluation history retains imported and local evidence origins. Compatibility checks include evidence origin, model/hash, task/configuration, source identity and sample scope. Incompatible comparisons withhold deltas; compatible classification differences expose percentage points and regression metrics identify lower-is-better directions. No causal leakage or universal impact conclusion is asserted. Reports snapshot available evaluation references, hashes, metrics, training summaries and compatibility; report generation itself does not execute inference. Impact Analysis exposes actual evaluation references separately from operational counts.

The Model Evaluation workspace now includes an account/dataset-scoped overview, history search/status filters, JSON guide/file/paste validation and confirmed import, evidence-origin preview, class-labelled confusion-matrix context, per-class metric table, stored regression actual/predicted and residual plots, and compatibility-limited comparisons. Existing theme, routes and application shell are preserved. Training remains the preceding allowlisted isolated-worker scope (logistic/linear fit only when explicitly enabled); arbitrary model retraining, unsupported modalities, ROC/AUC curves, full population matching for metrics-only imports, generated splits, and comprehensive evaluation pagination remain unsupported.

Validation on synthetic fixtures: `tests/test_external_evaluation_import.py`, `tests/test_evaluation_execution.py`, and `tests/test_evaluation_worker_integration.py` — 15 passed, 0 failed, 18 warnings; the worker integration subset used the previously pinned Docker image and disposable in-memory DB. TypeScript `npx tsc --noEmit` passed and the Vite production build passed to a temporary directory. Frontend test assertions were not executed (known Node `uv_os_get_passwd / ENOMEM` initialization limitation); no browser testing was performed. This is not full Phase 6 acceptance: the complete required import/security/frontend test matrix and manual visual acceptance remain outstanding. Phase 7 full implementation remains separate. Protected `backend/test.db` was not accessed in this continuation; inherited dirty status remains untouched and historical preservation is uncertified.
# Phase 6 final acceptance closure — December 7, 2026

The final focused disposable backend run passed **69 tests, 0 failed, 56
warnings**; the separate behavior/provenance regression supplement passed
**39 tests, 0 failed, 48 warnings**. Across these non-overlapping selections,
**108 passed, 0 failed, 104 warnings** with the approved immutable worker image
`sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`
(reused, not rebuilt). Coverage included real linear/logistic controlled fit
and held-out worker inference, signatures and supported ONNX/PyTorch/TorchScript
regression, model artifact integrity, import validation, comparison rules, and
report/impact API evidence. Training was enabled only in the disposable test
process. Warnings remain existing framework/dependency deprecations and
TorchScript notices; none were suppressed. This focused result does not
represent a full backend-suite or production security certification.

## Phase 7A.3 selected-artifact verification

Added `POST /api/v1/impact-metrics/{dataset_id}/verify`, requiring an owned
completed repair operation. It invokes the existing impact lineage validator,
verifies original/output hashes, applies the 32 MiB/500,000-row bounds, and
reuses production detector functions on both artifacts inside a temporary
in-memory SQLAlchemy database. Historical findings are not overwritten.
Detector configuration identities and applicability restrict comparable
aggregate deltas; exact finding identity/resolution remains explicitly
unavailable. Aggregate evidence is stored under
`ImpactMetric.metrics_json.analysis_verification`, while GET preserves the
legacy six-metric shape. Selected artifact partition composition is measured;
retained-row transitions require verified identity sidecars, and composition
alone is not a partition-integrity verdict.

Focused validation on December 8, 2026: 188 passed, 0 failed, 184 warnings.
No migration was required. This service/API validation is not browser E2E.
Full adversarial identity-sidecar and cross-owner lineage validation remains
outstanding; Phase 7A.2 and 7A.3 remain **PARTIALLY READY**.
## Repair artifact continuation regression — December 7, 2026

Review reconfirmed that `_repair_source_state`, preview digest binding, execution-time source revalidation and `artifact_lineage` use an explicitly selected completed owner/dataset-scoped artifact and hash-verify its bytes. Omitted source IDs intentionally retain legacy independent-repair behavior against the immutable upload; no backend fallback defect was found. A new API regression covers the 105→100 row duplicate repair followed by an explicitly chained feature exclusion to 100 rows/seven columns, independent 105-row output, hashes, lineage and immutable original/intermediate bytes. Focused suite: 35 passed, 6 skipped (Docker/worker-dependent), 36 warnings.

## Original Phase 7B.1 — evaluation evidence continuation (December 8, 2026)

The actual fixed-model evaluation service now persists versioned prediction
evidence to private processed-artifact storage after using the existing worker
outputs. It includes aligned targets and interpreted predictions, evaluated
record identities, original/source/model hashes, protocol and integrity/
population digests. It is bounded to 3,000 records and 16 MiB. Original
identities use source hash plus original ordinal; the selected repair mapping
is validated through the existing Phase 7A.2 identity loader. Historical
repaired sources lacking verified mappings receive artifact-snapshot-scoped
identities that are not cross-hash comparable.

Comparison rechecks sidecar/file/population digest, ownership/evaluation
bindings, model artifact and source artifact integrity, identity uniqueness,
cardinality and actual target alignment. Matched-subset metrics are recomputed
with existing classification/regression functions; aggregate metrics are not
used to estimate an intersection. API comparison output adds a bounded
matched-record summary and metric differences, not raw prediction records.
Existing strict comparison remains default. External metrics-only and
historical records remain without fabricated prediction evidence. No database
schema change or migration was required.

Focused disposable backend validation: **104 passed, 6 skipped, 98 warnings**.
Worker integration tests were skipped because no image was configured; the
new application execution-path test uses a test-double worker. Actual pinned
worker behavior and expanded adversarial evidence/ownership/lineage coverage
remain unverified. No protected database, existing user artifact, Docker
image, or browser was accessed. Phase 7B.1 is **PARTIALLY READY**; Phase 7A
finding matching and partition integrity remain outstanding, with Phase 7C/7D
separate.

## Final Phase 7A/7B backend closure — December 8, 2026

Private record identity sidecar loading now bounds the raw read, rejects
duplicate JSON keys and non-finite constants, and validates parent operation,
parent artifact hash, row counts and original ordinal identity. Verified
selected-lineage impact now accounts for retained/reassigned/removed/
quarantined records by original partition. Explicit leakage verification uses
semantic detector finding identities for supported duplicate, entity,
contamination, temporal and target-feature findings. Exact resolution and
new-finding metrics require unique finding matches plus verified identity
mappings for both compared artifacts; count-only reductions are never
presented as exact resolution.

Actual pinned immutable-worker validation passed on synthetic fixtures:
classification, regression, controlled logistic/linear retraining, repaired
artifact evaluation, and persisted evidence metric recomputation. Worker
image was reused as-is. Consolidated focused selection: **209 passed, 187
warnings, 0 skipped**; worker subset: **6 passed, 16 warnings**. No migration
required; disposable DB/fixture storage only; no protected database, `.env`,
credential, key, or existing user artifact access.

Phase 7A.2 validation, Phase 7A.3, overall Phase 7A, Phase 7B.1, and overall
Phase 7B remain **PARTIALLY READY** because the complete adversarial
sidecar/ownership/path/lineage matrix, all partition-integrity scenarios,
external prediction identity qualification, and wider protocol compatibility
coverage remain. Actual pinned-worker validation is **READY FOR INTEGRATION**
for the synthetic workflows exercised. Phase 7C must integrate bounded
impact/evaluation APIs without inventing values; Phase 7D must preserve
verification provenance and evidence limitations. See
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.


## Phase 7D Assurance Report integration ? December 8, 2026

The report API/service supports optional repair operation and baseline/corrected evaluation scope while preserving dataset-only callers. Owner and dataset/source/lineage relationships are checked; existing comparison logic supplies compatibility. Versioned snapshots retain available server-side aggregate evidence, scope/provenance, timestamps, warnings and unavailable reasons. Private sidecars/paths are excluded; historical snapshots remain readable. Existing exports derive from snapshots. Bounds: 16 MiB snapshot, 32 MiB rendered output, 100 unscoped datasets. No migration required. Focused backend selection: **49 passed, 0 skipped, 40 warnings**. Wider adversarial ownership/path/lineage, partition and protocol coverage remains open.


## Phase 7E correction follow-up — December 9, 2026

Comparison responses carry compatibility reasons consistently; backend persistence suppresses aggregate, percentage-point, regression and confusion-matrix differences unless compatibility is `COMPARABLE`. The frontend accepts valid optional null/omitted compatibility details but still rejects malformed states and values. Matched-record evidence requires verified prediction identity, target alignment, artifact integrity and compatible protocol; otherwise the backend reason remains unavailable.

Report generation resolves verification against the selected dataset, original/repaired hashes, repair operation/lineage and detector configuration. One aggregate-only projection is used for impact/leakage report evidence, distinguishing persisted findings, independent scans, comparable matches, verified resolutions, residuals, new findings and inapplicable/unavailable detectors. Historical report snapshots are not mutated. Tests cover privacy canaries across all formats, HTML escaping, CSV formula protection and signed numeric values.

Focused consolidated selection: **95 passed, 0 failed, 0 skipped, 83 warnings** with the explicit in-memory test database and bytecode writes disabled. PDF tests passed **7/7**; a synthetic two-page output was rendered and inspected. No migration/dependency was added and no worker was rerun. The added tests do not close every requested cross-owner, path, composite-entity, partition-integrity, target-alignment, protocol or external-identity case. Phase 7A/7A.2/7A.3/7B/7B.1 remain **PARTIALLY READY**.

The final export test also seeds a legacy descriptive report whose stored snapshot contains stale metric, per-class, percentage-point and confusion-matrix differences plus an improvement assessment. The report-boundary projection suppresses those fields and returns an inconclusive conclusion for detail/list and all formats without mutating the persisted row.

### Phase 7F continuation

Comparison applies purpose-specific prerequisites for model/retraining identity and repair lineage. Controlled training records a run identifier checked against model metadata. Generic classification precision/recall/F1 aliases require explicit semantics; comparison is task-aware and rejects non-finite values. Detector verification exposes scoped measurement and unavailable/applicability/execution/identity/comparison states without treating aggregate zero as per-detector proof.

Latest focused backend command ran eight impact/evaluation/report/identity modules with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and `PYTHONDONTWRITEBYTECODE=1`: **67 passed, 6 skipped, 43 warnings**. Earlier consolidated validation reported **143 passed, 0 skipped, 115 warnings**, including six pinned-worker tests using the existing image. Skips in the later run are not successes. Broader ownership, path, lineage, partition, external identity and protocol adversarial coverage remains incomplete. No migration or dependency was added.

## Distribution services and provenance audit — December 10, 2026

Cross-dataset comparison validates both dataset records through `_owned_dataset`, restricts to tabular CSV/XLSX, rejects identical dataset IDs, and checks registered file SHA-256 before/after reading. `distribution_comparison_evidence` returns population sizes and feature metrics; `DistributionComparison.metrics_json` now stores a format-versioned envelope with source hashes and schema kinds. The response mapper preserves the existing flat `metrics` contract; legacy rows are not rewritten and expose provenance as unavailable. There is no cross-dataset report-pair selection API.

Within-dataset comparison still requires persisted `analysis_columns.split_column`, reads that source column as membership labels, and stores the latest result in `AuditEvent.details`. It now binds the source SHA-256 and `partition_configuration_sha256`; GET and report generation fail closed on stale/missing fingerprints. This is descriptive label-based analysis and is not qualified record-identity or partition-reassignment evidence.

The shared `distribution_statistics.py` implements pooled-quantile PSI with explicit bin count and normalized smoothing, histogram overlap on the same bins, and category-union total variation. Cross-dataset PSI uses five pooled bins; partition PSI uses ten. Approximate KS p-values do not classify significance; the PSI/TV status cutoffs are exposed as heuristic review thresholds. Empty/non-finite/incompatible evidence remains unavailable or insufficient rather than zero. Report privacy projection removes category labels and unseen value lists.

Final command `DLCV_TEST_DATABASE_URL=sqlite:///:memory: rtk proxy pytest -q backend/tests`: **538 passed, 31 skipped, 375 warnings (160.65s)** after December 11 acceptance fixtures were added. Focused cross-dataset service/API selection: **22 passed, 25 warnings**. Fixtures independently verify identical PSI/TV zero, 100-vs-200 normalization, five-bin numeric PSI, category-union TV, missing/incompatible/all-null/constant features, history/provenance and invalid/foreign IDs. Tests used the explicit in-memory bootstrap and per-test temporary databases/storage; no application database or user artifacts were used. No migration or package dependency was added. Full path/symlink/resource-exhaustion adversarial review and live browser integration remain outstanding; backend module/production readiness is **PARTIALLY READY**.

## Partition Comparison acceptance retest — December 11, 2026

Current API: `POST/GET /api/v1/datasets/{dataset_id}/distribution-analysis`, with exact `reference_partition` and `comparison_partition` strings, response `PartitionDistributionRead`. The route validates ownership, tabular CSV/XLSX format, registered source SHA-256 and current split/profile configuration. Successful evidence is stored in `AuditEvent.details`; GET rejects stale or legacy evidence without a matching fingerprint. Assurance reporting includes current within-dataset evidence and marks changed configuration/source as stale, while prior snapshots remain immutable.

The service returns selected row counts and other/missing-label count, not dataset-level or selected-pair percentage fields. Ten-bin PSI and shared-bin overlap use pooled empirical quantiles; PSI adds normalized `1e-6` smoothing. Categorical total variation aligns all observed categories while presentation lists at most 50 per side. Approximate KS p-values are exploratory only and are not significance evidence. Target treatment is profiled semantic kind; numeric/categorical targets are handled accordingly, while datetime/other target kinds return `unsupported` with no fabricated category metric. The API has no explicit classification/regression task field. Exact whitespace/case/Unicode labels were verified.

Focused service/API/report tests: **42 passed, 26 warnings**. Full backend: **549 passed, 31 skipped, 376 warnings (148.65s)**. Tests include stale split/target configuration, source-hash mismatch, owner denial, report-safe projection, explicit profile-kind precedence and historical snapshot immutability. Cross-owner/path/symlink/resource-exhaustion coverage is not exhaustive; no benchmark or browser E2E was run (browser E2E intentionally excluded). Membership identity, entity overlap, reassignment and evaluation population equivalence remain unsupported by this statistical service.
## Distribution comparison integration closure — December 11, 2026

Added canonical containment checks to the shared original-artifact resolver. Isolated tests cover traversal, absolute external paths, sibling-prefix escapes and valid children; symlink creation was blocked by Windows privileges. Partition service/API now include population shares with explicit denominator scopes and reject ambiguous type-to-string collisions. Shifted cross-dataset API values and history were asserted against independent PSI/TV oracles. CSV/XLSX service equivalence, report safety and source freshness regressions passed. Full backend: 557 passed, 32 skipped, 376 warnings (152.36s). No migration or database access. Membership qualification remains fail-closed.
