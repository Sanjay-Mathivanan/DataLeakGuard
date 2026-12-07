# Backend Audit - STEP 5 Complete Audit Report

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
