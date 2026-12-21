# DataLeakGuard-CV — Project Master Context

**December 7, 2026 — Original Phase 6 final acceptance closure:** The approved
worker image `sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`
was available and reused without a rebuild. The consolidated disposable
backend suite passed **69 tests, 0 failed, 56 existing warnings**, including
actual isolated logistic and linear regression training/evaluation, signature
discovery, inference, import validation, comparison, integrity and
report/impact regressions. Training remains disabled by default and was
enabled only in the disposable test process. Frontend tests remain blocked by
the known `uv_os_get_passwd / ENOMEM` initialization issue; visual acceptance
is still owner-pending. No Phase 7 work was started. The protected
`backend/test.db` was not accessed; historical preservation remains
uncertified. Full repository-wide Markdown review is not certified.

**December 3, 2026:** Feature-page UI follow-up: reuse `FeatureGuide` and `EvidenceDetails` for instructions and copyable technical output. Provenance reads existing owner-scoped check history and presents each backend verification dimension separately. Do not treat the mocked browser smoke as backend verification.

**December 2, 2026 — current model execution boundary:** FastAPI stores bytes, verifies registered artifacts, and passes only a verified immutable byte snapshot and validated vectors to the restricted Docker worker. It does not load user models. Actual inference, versioned fingerprints, approved golden-vector checks, drift results and history use the existing owner-scoped `AuditEvent` store. Current environment-specific evidence and limits: [Step 8](STEP_8_MODEL_INTEGRITY.md).

**December 3, 2026 — database configuration safety:** Normal application startup now requires an explicit `DATABASE_URL`; the prior implicit `sqlite:///./test.db` fallback is removed. Backend tests still require `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and use isolated per-test databases; E2E uses temporary database/vault resources. The tracked `backend/test.db` must not be used for testing. This prevents the identified default-configuration risk going forward, but does not establish the historical writer or certify the database's prior preservation.

**December 3, 2026 — frontend design refresh:** Shared layout and design tokens now provide a collapsible grouped sidebar, consistent page canvas and responsive spacing, a backend-driven security overview, and refined account forms. Existing routes and API workflows remain the source of truth; the dashboard has no invented security score or fabricated records. Mocked browser checks covered dashboard overflow at 1440/1024/768/390px and desktop/mobile navigation. Backend-integrated browser workflows were not run.

**December 3, 2026 — Inference Provenance:** New authenticated endpoints reuse the model worker and persist signed evidence, nonce challenges, and verification events without a migration; `/provenance` remains metadata-only for compatibility. Ed25519 signing is disabled by default and currently has only an explicit local external-key-file provider; production KMS integration and browser E2E remain outstanding. The test database hash changed during focused testing and the cause is unknown; do not claim it was preserved or run further backend tests until isolation is resolved. Details and evidence are in [Step 8](STEP_8_MODEL_INTEGRITY.md).

**December 7, 2026 — Phase 6A/6B status supersedes the older configuration-only evaluation notes below:** evaluation now supports actual bounded fixed-model inference in the isolated Docker worker for explicitly mapped numeric CSV/XLSX inputs, a selected existing held-out partition, and ONNX/TorchScript/allowlisted `linear-f32-v1` PyTorch artifacts. Capabilities and signatures are exposed through an authenticated owner-scoped endpoint; discovered metadata is cached against the artifact hash and worker image. Actual metrics/results are persisted in existing evaluation JSON with source/model hashes and execution evidence. Binary/multiclass classification and single-output regression are supported; probability calibration metrics, categorical preprocessing, generated splits, arbitrary models and arbitrary training scripts are not.

**Closure check later December 7:** the configured Docker Desktop Linux engine pipe was absent (`npipe:////./pipe/dockerDesktopLinuxEngine`). No image was built or worker-backed evaluation/training run. Consolidated relevant tests: **45 passed, 24 skipped**, with the skips including Docker/image-dependent scenarios; passing tests do not establish worker-backed functionality. The prior known Step 8 digest does not contain the new worker protocol and must not be used as evidence for this code. See the existing Phase 6A/6B dated update for the owner-run build/test commands and exact prerequisites.

Controlled logistic/linear fitting exists behind `MODEL_WORKER_TRAINING_ENABLED=true` and requires an operator-reviewed immutable worker image containing the new fitting protocol. Training preprocessing is fit on training rows only. The Docker daemon/pipe was unavailable during this continuation, so real worker-backed signature discovery, evaluation and training remain unverified; no deployment capability is certified. Focused disposable tests passed 7/7; lint and production build completed. Frontend tests remain blocked by the known `uv_os_get_passwd` / `ENOMEM` initialization issue. Full Markdown review was not completed. The protected `backend/test.db` was not accessed; historical preservation remains uncertified.

  > **Project title:** DataLeakGuard-CV — An Evidence-Based Integrity Assurance Platform for Trustworthy Machine Learning and Computer Vision Pipelines
  > **Updated:** 4 November 2026
  > **Purpose:** A reusable project context for future ChatGPT, Claude Code, and developer sessions.

  ## 1. Project Goal

  DataLeakGuard-CV helps assess dataset and ML/CV pipeline integrity by profiling datasets, detecting leakage and integrity risks, preserving evidence, and supporting repair or quarantine of eligible records.

  **Intended workflow**
  1. Upload and profile a dataset.
  2. Run configured leakage and integrity checks.
  3. Review persisted findings and supporting evidence.
  4. Repair or quarantine eligible records.
  5. Review operation history and re-analyse where supported.
  6. Extend integrity assurance to model, inference, CV and distribution-shift workflows where implemented.
  7. Produce assurance reports where implemented.

  > **Scope note:** This is the intended product workflow. Not every stage has been confirmed as fully implemented or connected to the real backend. Verify the current code before making feature claims.

  ## 2. Technology Stack

  ### Frontend
  - React
  - TypeScript
  - Vite
  - React Router
  - Lucide React, Recharts, Motion and Tailwind/Vite tooling (reported in the project)

  ### Backend
  - Python
  - FastAPI
  - Uvicorn
  - SQLAlchemy 2
  - Pydantic 2 and pydantic-settings
  - Pandas
  - openpyxl for XLSX
  - Pillow for basic image-ZIP profiling

  ### Database and file storage
  - SQLite was used in the reviewed snapshot.
  - The reviewed historical snapshot configured `DATABASE_URL` as `sqlite:///./test.db`; that implicit default has since been removed.
  - Current startup requires an explicit `DATABASE_URL`; the checked-in development example uses a separate `dataleakguard_dev.sqlite` file.
  - Backend tests require the independent `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` guard; never use tracked `backend/test.db` as a test database.
  - Storage directories:
    - `backend/storage/original/`
    - `backend/storage/processed/`
    - `backend/storage/quarantine/`
  - Uploaded files use UUID-based storage names and a SHA-256 digest is calculated.

  ## 3. Leakage Detection

  The project has been reported to support five leakage/integrity detector categories:

  1. **Exact duplicate detection**
  2. **Entity overlap detection**
  3. **Target leakage detection**
  4. **Temporal leakage detection**
  5. **Train/test contamination detection**

  Detection depends on valid input data and the required configuration/columns. These checks should not be described as a general-purpose model retraining or model-quality evaluation engine.

  ## 4. Evidence, Repair and Quarantine

  Later project progress reports describe:
  - Persisted leakage findings and evidence.
  - Finding detail and evidence API workflows.
  - Repair and quarantine operations.
  - Operation/history records.
  - Combined repair support and regression fixes for recorded hash-excluded-column settings, stale settings, idempotency and legacy evidence enrichment.

  **Important limitation:** Do not assume every finding category has a complete automated repair path. Verify current service rules and tests before claiming support for a specific finding type.

  ## 5. Authentication and Account Features

  Later progress reports describe:
  - Password hashing using scrypt.
  - Opaque random sessions with token hashes.
  - Default session expiry of 12 hours.
  - Session revocation.
  - HttpOnly session cookie and `SameSite=Lax`.
  - CSRF cookie/checks and Origin/Referer validation on login and registration.
  - Default rate limits reported as 5 login attempts per minute and 3 registrations per hour.
  - Profile/account APIs, ownership checks, dashboard data, notifications and audit events.

  Security configuration notes:
  - Process-local rate limiting was the default. Shared multi-worker rate-limit storage was configurable but not reported as fully installed/tested.
  - `AUTH_COOKIE_SECURE` was reported to default to `false` for local HTTP; production behind TLS should set it to `true`.
  - CORS should allow the exact frontend origin. Do not use wildcard CORS as a shortcut for credentialed requests.
  - Review trusted-proxy/client-IP assumptions before production deployment.

  These are reported implementation details, not a substitute for a fresh security review.

  ## 6. Frontend Integration and Verification

  The original reviewed ZIP snapshot described some pages as mock-driven, while later project reports described additional backend integration. Therefore, inspect the current `src/services/api.ts` and relevant page/service before classifying any screen as real API-backed.

  Later reports included:
  - Dashboard data wiring checked through isolated API tests.
  - Authentication lifecycle and access-denial checks through API workflows.
  - Persisted findings/timestamps and failed-analysis timestamp behavior.
  - Repair/quarantine/history and download hash verification.
  - Notification persistence, read state and user isolation through API checks.

  Still requiring browser-level confirmation in the reports:
  - Notification UI click/navigation.
  - Complete dataset-tab UI workflows.
  - Full end-to-end browser behavior across the app.
  - Download history persistence was reported as not implemented.
  - Dataset distribution/split counts should not be presented as a distribution-shift detector without further evidence.

  ## 7. Test Results (Historical Reports)

  The following are historical test results from different project states, not a single current run:
  - Phase D report: backend 215 passed, 1 skipped; frontend 48 passed; TypeScript/build passed.
  - Phase E report: backend 227 passed, 1 skipped; frontend 48 passed; TypeScript/build passed.
  - Later repair/functional verification report: focused backend tests 22 passed; full backend suite 229 passed, 1 skipped; frontend 48 passed; TypeScript/build passed.
  - Earlier reports also mentioned 147 backend tests passing.

  Warnings reported:
  - Node 20.13.1 was below the stated Vite requirement of Node 20.19+ or 22.12+.
  - Vite `__dirname` configuration warning.
  - Large frontend JavaScript chunk warning (>500 kB).
  - Pydantic `orm_mode` deprecation in favor of `from_attributes`.
  - Pandas parsing/deprecation warnings.

  Run relevant tests against the current working tree before using these counts as current status. Avoid repeated artifact-generating full test runs.

  ## 8. Run Locally

  ### Backend
  Run from the backend directory:

  ```powershell
  cd C:\Users\sanja\my_project\dataleakguard-cv\backend
  python -m uvicorn app.main:app --reload
  ```

  Health endpoint reported by the project:

  ```text
  http://127.0.0.1:8000/api/v1/health
  ```

  The `/health` route returned 404 in a prior run; use `/api/v1/health` if that remains the route in the current code.

  ### Frontend
  Use the existing frontend setup and inspect `package.json` for the current start command and port. The reviewed snapshot declared Vite port 3000, while prior local runs used port 3001. Confirm the browser address before changing settings.

  ### CORS / Login `Failed to fetch`
  A previous local run reported `OPTIONS /api/v1/auth/login` and `OPTIONS /api/v1/auth/register` returning 400. This may mean the exact frontend origin/port is not included in `BACKEND_CORS_ORIGINS`.

  1. Confirm the frontend origin in the browser address bar, including the port.
  2. Allow that exact local origin in backend CORS configuration.
  3. Preserve credentialed requests and existing Origin/Referer/CSRF checks.
  4. Do not use wildcard CORS.
  5. Test that allowed-origin preflight succeeds and disallowed-origin preflight is rejected.
  6. Do not rerun database migrations to fix CORS.

  A 401 from `/api/v1/auth/me` while logged out may be expected. A missing `/favicon.ico` is usually non-critical.

  ## 9. Database Migration and Backups

  A migration was reported as applied once to this local database only:

  ```text
  C:\Users\sanja\my_project\dataleakguard-cv\backend\test.db
  ```

  Reported checks:
  - `users`, `auth_sessions`, `audit_events`, and `notifications` tables created.
  - `datasets.owner_user_id` nullable.
  - SQLite integrity check passed; no foreign-key violations.
  - Counts preserved at that time: 10 datasets, 23 leakage findings, 17 repair records.
  - Existing repair metadata was preserved.
  - Ten legacy datasets remained unowned.
  - Migration was not rerun after success.

  **RepairRecord Foreign Key Migration (2026-11-28):**
  - Added `backend/migrations/add_repair_record_foreign_keys.py` - Recreates `repair_records` table with proper FK constraints to `datasets.id` and `leakage_findings.id` (nullable)
  - Migration is idempotent, validates schema before commit, rolls back on error, refuses missing database
  - Tested on disposable databases - all backend regression tests pass (326 passed, 1 skipped)

  Reported backup locations:
  - `C:\Users\sanja\AppData\Local\Temp\DataLeakGuard-CV-backup-20261027-db1307ba43c941128c74cfce9ba68f3a`
  - `C:\Users\sanja\AppData\Local\Temp\DataLeakGuard-CV-storage-backup-20261027-13d5d91ebc9748adb971d5ea4e7d2dfb`

  These are historical paths. Confirm that backups still exist and are valid before relying on them. Do not assume another database, such as production, was migrated.

  ## 10. Important Source Paths

  ### Backend
  - `backend/app/main.py`
  - `backend/app/core/config.py`
  - `backend/app/core/dataset_service.py`
  - `backend/app/db/base.py`
  - `backend/app/db/session.py`
  - `backend/app/db/models.py`
  - `backend/app/db/leakage_models.py`
  - `backend/app/db/schemas.py`
  - `backend/app/api/v1/health.py`
  - `backend/app/api/v1/datasets.py`
  - `backend/app/api/v1/findings.py`
  - `backend/app/api/v1/repairs.py`
  - `backend/app/api/v1/quarantine.py`
  - `backend/app/services/leakage_detection_service.py`
  - `backend/app/services/evidence_service.py`
  - `backend/app/services/repair_service.py`
  - `backend/app/services/quarantine_service.py`
  - `backend/app/services/repair_quarantine_utils.py`
  - `backend/app/utils/file_storage.py`
  - `backend/app/utils/row_hashing.py`
  - `backend/app/utils/profiling/tabular.py`
  - `backend/app/utils/profiling/image_zip.py`

  ### Frontend
  - `src/App.tsx`
  - `src/services/api.ts`
  - `src/types/index.ts`
  - `src/pages/DatasetsPage.tsx`
  - `src/pages/DatasetDetailPage.tsx`
  - `src/pages/LeakageAnalysisPage.tsx`
  - `src/pages/RepairPage.tsx`
  - `src/components/common/StatusBadge.tsx`
  - Other feature pages under `src/pages/`

  ### Tests
  Tests are under `backend/tests/`. Reported coverage includes upload, health, leakage detection, evidence, repair and quarantine. Verify the current test tree before relying on this list.

  ## 11. Git and Repository Safety

  The reviewed ZIP snapshot contained databases, dependencies/build output, logs/debug scripts, storage files and a `.git` directory. Its historical status report showed 560 modified tracked paths, 26 deleted tracked paths and 11,502 untracked paths. These numbers are snapshot-specific.

  The project `.gitignore` was reported updated to ignore database files/sidecars, storage, Python bytecode/caches, pytest cache and local environment files while allowing `.env.example`. Ignoring files does not untrack files already in Git.

  Rules:
  - Never run `git reset`, `git clean`, `git checkout .`, broad restore commands or bulk storage deletion.
  - Do not restore or remove deleted files without inspecting exact paths and diffs.
  - Preserve source files, tests and intentional changes.
  - Do not delete storage merely because a file is absent from current database rows.
  - Inspect exact tracked generated files before changing the Git index; `git rm --cached` stages index removals.
  - Do not stage, commit or push unless explicitly requested.
  - Never print secrets from `.env.local` or other environment files.

  ## 12. Known Risks and Limits

  1. Relative SQLite paths can open/create a different database if the working directory is wrong.
  2. Current frontend integration may differ from the older ZIP snapshot.
  3. Verify whether debug prints or `debug_api.txt` writes remain in the current code.
  4. Verify whether dataset deletion also removes stored files; check retention requirements first.
  5. Broad exception handling in profiling was a concern in the older snapshot; verify current code.
  6. Basic image-ZIP metadata profiling is not equivalent to full CV leakage, out-of-distribution, label-anomaly or model-integrity detection.
  7. Automated repair support may differ by finding category.
  8. Download history was reported as not persisted.
  9. API/unit tests do not prove full browser end-to-end behavior.
  10. Production auth requires review of secure cookies, HTTPS, rate-limit storage, proxy configuration and secrets.
  11. Do not claim model retraining, inference provenance, distribution-shift detection or real assurance-report generation unless implemented and tested.

  ## 13. Rules for Future ChatGPT / Claude Code Sessions

  - Read this README and inspect the current source before proposing changes.
  - The live working tree takes precedence over this document if they differ.
  - Follow: **understand → verify → plan → smallest safe change → test once → confirm**.
  - Address one blocking issue at a time.
  - Do not redesign UI or refactor unrelated modules.
  - For coding prompts, specify files, expected behavior, non-goals, safety constraints and verification commands.
  - Ask for inspection and a proposed diff before editing when scope is unclear.
  - Verify exact changed paths and command output after edits.
  - Do not claim “done” without actual verification.
  - Label historical test results as historical.
  - Do not expose credentials, session tokens, secrets or personal data in logs or reports.

  ---

  **Status note:** This README is a maintained project-context document based on an uploaded snapshot and later progress reports. It is not a fresh independent audit. Current source code, database path, and newly captured test output take precedence over historical notes.

  ## 14. Batch 1 implementation update (2026-11-02)

  Completed Batch 1 Phases 1–4 only:

  - Persisted findings use a new owner-scoped paginated/filterable endpoint
    (`GET /api/v1/datasets/{dataset_id}/findings/page`) while the legacy array
    endpoint remains available. The UI groups actual detector types and
    severities and distinguishes page records from global and filtered counts.
  - Dataset Audit History uses the new owner-scoped paginated endpoint
    (`GET /api/v1/datasets/{dataset_id}/history/page`) and a timeline with
    event/status/date/search filters and persisted operation details.
  - Feature Profiles search, filter, sort, summarize, and paginate stored
    profiling metadata without rescanning dataset files.
  - Detector configuration uses `GET
    /api/v1/datasets/{dataset_id}/column-recommendations`, a deterministic
    metadata-only heuristic service for target/entity/split/timestamp roles.
    Suggestions do not auto-select or execute detectors; submission requires
    explicit user confirmation.

  No database schema or migration change was introduced. Focused API/service
  tests cover pagination, ownership, historical null-owner denial, heuristic
  signals, ambiguous candidates, missing profile data, and large schemas.
  Final isolated regression: backend **245 passed, 1 skipped**; frontend
  **61 passed**; TypeScript/lint and production build passed. Browser interaction
  for the new controls is NOT VERIFIED because no browser automation tool was
  available. Phases 5–8 were not included in Batch 1.

  ## Batch 2 implementation and verification update (2026-11-03)

  Batch 2 work now covers:

  - **Phase 5:** explicit `existing`, `generated`, and `none` split strategies
    in `POST /api/v1/datasets/{dataset_id}/analyze/leakage`; deterministic,
    separately stored generated-split outputs at
    `POST /api/v1/datasets/{dataset_id}/split-strategies/generate`; split
    validation and strategy/audit metadata. Explicit existing mode requires
    complete membership. Legacy callers without `split_strategy` retain
    established API semantics, including ignoring rows with absent split
    membership and returning the previous paired-column validation errors.
  - **Phase 6:** the Analysis workspace integrates profile/configuration
    summaries, split mode, advisory recommendations, detector execution
    results, skipped-check explanations, grouped findings, and navigation to
    persisted findings and dataset history.
  - **Phase 7:** combined cleaning uses a read-only preview, explicit
    confirmation, a recomputed preview token, separate output, operation
    metadata/evidence references, stale-input rejection, and idempotent
    retries. Exact duplicates only are eligible.
  - **Phase 8:** individual automatic repair remains deterministic
    exact-duplicate “keep first” only. It validates current finding evidence,
    verifies output hash/schema/row count and the affected duplicate group,
    and persists verification details. Other detector types remain
    unsupported for automatic repair.

  These workflows reuse `RepairRecord.operation_metadata`, `AuditEvent`, and
  existing dataset profile data. No new Batch 2 database schema or migration
  was added or applied. Existing model/identity migrations are a separate
  project concern and were not run in this continuation.

  Final automated regression on 2026-11-03: backend full suite in a disposable
  copy **256 passed, 1 skipped, 0 failed**; frontend configured suite **74
  passed, 0 failed**; `npm run lint`/TypeScript passed; Vite production build
  passed. Build emitted environment/configuration advisories: installed Node
  v20.13.1 is below the Vite requirement, the Vite config uses `__dirname`
  under native config loading, and one JS bundle exceeds 500 kB. No live
  browser verification was run for Batch 2, so interactive workflows remain
  NOT VERIFIED despite automated test results. The failed initial backend run
  and compatibility correction are documented in the E2E report.

  Preserve the inherited dirty Git worktree, including the staged and unstaged
  state of `backend/test.db`. No staging, commit, reset, clean, migration,
  project DB/storage/backup access, or destructive cleanup was performed for
  this Batch 2 continuation.

  ## Browser-verification maintenance addendum — 2026-11-03

  - Added response-only operation metadata normalization for repair, quarantine,
    combined-cleaning and audit/history responses. Historical missing/null
    `skipped_findings` becomes `[]` with an explicit unavailable indicator;
    persisted records are not rewritten.
  - Frontend operation parsing and Repair & Quarantine rendering tolerate
    legacy metadata and distinguish missing historical information from an
    actual recorded empty list.
  - Combined-cleaning preview exposes bounded actual source row positions,
    total count, truncation, and a digest of the complete row-position list;
    UI supports cancel before explicit confirmation. Raw row contents are not
    returned to limit sensitive-data exposure.
  - Readmission target name tokens improve recommendation ranking, while
    derived/post-outcome names receive heuristic warnings/downranking.
    Recommendations remain advisory, user-selected targets are not overridden,
    and analysis context/evidence continues to use the submitted target.
  - Fresh disposable regression: backend **263 passed, 1 skipped**; frontend
    **78 passed**; TypeScript/lint and production build passed. Detailed
    commands/evidence are in the E2E report.
  - The supplied 6,224-row CSV was not located in the repository root, and no
    browser automation package was installed. Browser workflows remain NOT
    VERIFIED; automated split-mode coverage does not establish live UI behavior.
  - No database schema/migration or project data changed. Preserve the inherited
    dirty worktree and `backend/test.db` index/worktree state.

  ## Remediation Center / Analysis Setup implementation addendum — 2026-11-03

  - Frontend routes: `/analysis-setup/:id` is the explicit column/split setup;
    `/analysis/:id` presents a confirmed configuration and executes only after
    a separate user action; `/remediation/:id` is the consolidated
    detector-grouped remediation workflow. `/repair/:id` remains a compatible
    entry route to the center.
  - `RemediationCenterPage` uses the owner-scoped findings page endpoint.
    Collapsed detector summaries are bounded to one item; expanded pages contain
    at most 10 findings. Search/severity/status are server-filtered; backend
    ordering remains stable. All-open selection is server-resolved and described
    as candidates because the preview may identify evidence-ineligible findings.
  - Remediation actions are supported only when evidence and configuration
    validate: exact duplicate keep-first; entity group split or row-evidence
    quarantine; confirmed target-feature exclusion; explicit-cutoff chronological
    split; and contamination handling with explicit retained partition or
    quarantine. Unknown or unsupported findings remain review-only/unresolved.
  - Plans bind source SHA-256 and a finding/evidence snapshot; preview supports
    cancellation and explicit confirmed execution. Output files are separate
    from source and include final CSV, repair report CSV, JSON manifest and
    optional quarantine CSV. Post-output verification/status and output hashes
    are stored in existing repair-operation metadata; audit events use existing
    audit records.
  - Analysis Setup passes the user's confirmed choices to Analysis via
    dataset-keyed sessionStorage; no role recommendation is silently applied
    and no detector runs as a result of selecting a suggestion.
  - No schema/migration change was required. Fresh isolated regression:
    backend 277 passed/1 skipped; frontend 86 passed; lint/typecheck and Python
    compilation passed; build passed with existing Node/Vite/config/chunk
    warnings. Exact commands and limitations are in the E2E report.
  - Live browser, authenticated workflow, real click-through/download events,
    supplied synthetic dataset execution and production-scale memory/latency
    are NOT VERIFIED. Existing deployment caveats remain; no production-ready
    claim is made.

  ## Generic leakage/remediation maintenance update (2026-11-04)

  Current source includes generalized user-confirmed analysis configuration for
  arbitrary single/composite entity keys, target, timestamp, split, temporal
  objective and optional contamination comparison keys. Configuration is
  validated at the API, persisted in dataset profile/audit metadata, and carried
  into remediation plan and manifest snapshots. Recommendations remain advisory
  and do not silently replace manual configuration.

  Composite entity overlap and exact/configured-key cross-partition
  contamination include evidence and applicability states. Missing configuration
  is requires-configuration or skipped; missing values in configured keys,
  timestamps or split membership are review-required rather than clean passes.
  Target leakage reports exact copies, reversible mappings and suspected
  deterministic associations without treating every correlation as confirmed.
  Temporal checks distinguish future-prediction from randomized holdout and
  normalize timestamps to UTC. Evidence-backed remediation preserves the
  original source and verifies the actual output.

  Optional train-only imputation is available at
  `POST /api/v1/datasets/{id}/preprocessing/imputation/preview` and
  `POST /api/v1/datasets/{id}/preprocessing/imputation/execute`. It fits selected
  mean/median/mode values on a specified training partition only, supports
  constant and leave-missing policies, protects configured analysis columns,
  requires preview confirmation and writes a separate CSV operation. Source and
  output hashes plus postconditions are persisted. XLSX imputation and large
  scale/background-job performance are not verified/supported by this route.

  Fresh 2026-11-04 automated regression: backend **301 passed, 1 skipped, 244
  warnings** in a disposable source copy; frontend **95 passed**; TypeScript
  check and Python compilation passed; production build passed (2,282 modules).
  The build has existing Node/Vite/config-loader/chunk advisories. Browser E2E
  and the supplied prior dataset remain NOT VERIFIED; automated tests do not
  establish live browser behavior. No database schema/migration change was made.

  ## Post-remediation verification consistency fix (2026-11-05)

  `remediation_service.py` now carries an explicit output-ordinal-to-original-
  source-position map. Row identity is bound to the original source SHA-256 and
  zero-based source position. The verifier validates the map digest and compares
  the actual CSV readback to the expected projection after configured split
  updates, row removals and feature exclusions. Quarantine output receives
  parallel source-identity and readback checks.

  Selected exact-duplicate findings require the deterministic keep-first source
  row to remain; zero detected duplicates after deleting the whole group is not
  resolution. Selected contamination findings require the user-selected
  retained source row(s) to survive in the requested partition and the evidenced
  copies to be removed, or require all evidence rows to be preserved in
  quarantine. A failed per-finding postcondition reconciles the aggregate
  detector state to `review_required`; it cannot be hidden by a zero-count
  detector scan. Finding status changes happen only after identity, file
  round-trip, source hash and output hash checks pass.

  Preview rejects chronological split assignments that move a contamination
  row out of its explicitly retained partition. All operations use immutable
  source positions, and incompatible constraints fail before execution. No API,
  database schema, or migration changed.

  Fresh 2026-11-05 suite results: backend **307 passed, 1 skipped, 247 warnings**;
  frontend **95 passed**; `npm run lint` / TypeScript passed; production build
  passed. Browser interaction and the provided failed-operation manifest/report
  were unavailable and remain NOT VERIFIED. Existing Node/Vite/config-loader/
  bundle-size advisories remain; no project database/storage was used.

  ### Follow-up verification mismatch correction (2026-11-05)

  A new synthetic API regression reproduced a selected contamination policy
  failing while the aggregate output scan reported zero remaining groups. The
  cause was the verifier requiring all original contamination `matching_fields`
  to exist in the output even when a selected, confirmed feature exclusion
  intentionally removed one. The verifier now validates the evidence hash
  against the source, proves retained/excluded rows using stable source
  identities and the verified output projection, and checks the retained
  partition. It still uses output matching fields when they remain available.
  The verification basis is persisted. The unavailable uploaded operation
  artifacts were not independently inspected, so the reproduction proves the
  generic code defect and symptom, not the exact stored evidence for the named
  finding.

  Chronology/contamination constraints are rechecked during preview; compatible
  combined transformations remain valid, and a cutoff that moves a retained row
  is rejected before execution. Fresh regression: focused remediation **20
  passed**, full backend **307 passed, 1 skipped**, frontend **95 passed**,
  TypeScript/lint and production build passed, and `git diff --check` exited 0.
  Browser verification remains NOT VERIFIED. No API, database schema, migration,
  project database, or source dataset was changed or used.

  ## Dataset analysis and reporting milestone (2026-11-05)

  Current architecture additions/reuse:

  - Tabular upload and manual profile refresh persist detailed generic profile
    fields in `Dataset.profile` JSON and adapt the same data to existing
    `Dataset.columns` metadata; no migration is required.
  - The new profiling service classifies numeric, categorical, and sufficiently
    parseable datetime fields, bounds category display, and reports missing,
    duplicate, range, and quality metrics. Refresh is rejected if the uploaded
    source hash no longer verifies.
  - Partition distribution analysis requires the persisted user-selected split
    column and two actually observed labels. The latest response is persisted as
    an authenticated audit event; retrieval checks source integrity and stale
    hashes. Approximate KS, empirical Wasserstein, quantile-binned PSI, and
    categorical total-variation/unseen-category metrics are descriptive only.
  - Target/class distribution is analyzed separately from predictor features
    and shown in the new `/distribution-analysis` page alongside numeric and
    categorical feature comparisons.
  - Existing report persistence now includes per-dataset profile, analysis
    configuration/applicability, findings, distribution comparison, remediation
    operation/verification summaries, unresolved items, and not-performed
    sections. Authenticated report detail/download supports JSON, HTML, PDF,
    and flattened CSV.

  No report or analysis fabricates detector results, model evaluation,
  performance estimates, or assurance decisions. The profile service currently
  uses pandas in-memory loading; the API bounds categorical displays but does
  not provide streaming/async profiling. The PDF is a plain text snapshot, not a
  fully typeset analytical document. Browser E2E and large-scale resource
  behavior remain unverified.

  Profile retrieval and report snapshot generation both check the actual source
  hash. When source integrity fails, current-derived profile, analysis/finding
  and distribution sections are labeled stale rather than represented as current;
  historical operations remain preserved.

  Latest verification: backend **329 passed, 1 skipped**; focused profile/
  distribution/report tests **21 passed**; frontend **100 passed**;
  TypeScript/lint passed; production build passed (2,283 modules) with Node/Vite
  and bundle-size advisories. No database schema or migration change was made.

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

## STEP 5: Backend Bug Fixes Verification — 2026-11-28

### Summary of Fixes Verified

Three critical backend bugs were fixed and verified:

| Fix | Issue | Root Cause | Fix Applied | Files Modified |
|-----|-------|------------|-------------|----------------|
| **F-001** | `NameError: name 'hmac' is not defined` in `execute_remediation_plan()` | Missing `import hmac` in service imports | Added `import hmac` to imports | `backend/app/services/remediation_service.py` (line 11) |
| **F-002** | "Imputation preview is stale" (HTTP 409) in train-only imputation | `_build_imputation_plan()` adds `preview_token` to plan dict; `execute_train_only_imputation()` hashed plan AFTER this addition, while preview hash was computed before | Exclude `preview_token` key when computing hash for validation | `backend/app/services/preprocessing_service.py` (lines 392-400) |
| **F-003** | Idempotency check failed — repeated execution returned different operation IDs | Compared full `preview_token` (hash\|timestamp) which changes each call | Extract and compare only hash portion via `split("|", 1)[0]` | `backend/app/services/preprocessing_service.py` (lines 402-423) |

### Verification Results

| Test | Before Fix | After Fix | Status |
|------|------------|-----------|--------|
| `test_user_configured_contamination_key_propagates_through_analysis_and_manifest` | Failed (NameError: hmac) | Passed | ✅ PASS |
| `test_imputation_fits_training_only_preserves_source_and_is_idempotent` | Failed (409 stale preview / idempotency) | Passed | ✅ PASS |
| Full backend regression suite | 326 passed, 1 skipped | 326 passed, 1 skipped | ✅ PASS (no regressions) |
| Frontend test suite | 100 passed | 100 passed | ✅ PASS |
| TypeScript check | Passed | Passed | ✅ PASS |

---

## PHASE 1 Security Audit — A11-004, A11-005, A11-006 (2026-12-01)

### Summary
Automated security audit test coverage and implementation fixes for three critical preview token and artifact integrity findings.

### Findings Addressed

#### A11-004: Preview Token Expiration
**Requirement:** Preview tokens must expire after TTL (1 hour / 3600 seconds).
**Implementation:**
- Composite token format: `SHA256_hash|ISO8601_timestamp` (e.g., `a1b2c3...|2026-12-01T10:00:00+00:00`)
- TTL enforced in `remediation_service.py:execute_remediation_plan()` (line 3185) and `preprocessing_service.py:execute_train_only_imputation()` (line 381)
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
| Vite production build | Passed | Passed | ✅ PASS |
| Python compilation | Passed | Passed | ✅ PASS |

### Technical Details

**Fix F-001 (hmac import):**
```python
# Added to imports in remediation_service.py
import hmac
```

**Fix F-002 (preview-token hash validation):**
```python
# In execute_train_only_imputation(), before hash comparison:
plan_for_hash = {k: v for k, v in plan.items() if k != "preview_token"}
plan_hash = _sha256_json(plan_for_hash)
if not hmac.compare_digest(expected_hash, plan_hash):
    raise HTTPException(status_code=409, detail="Imputation preview is stale...")
```

**Fix F-003 (idempotency hash comparison):**
```python
# Extract hash portion only (timestamp varies per call)
preview_token_hash = preview_token.split("|", 1)[0]
stored_hash = stored_token.split("|", 1)[0]
if hmac.compare_digest(preview_token_hash, stored_hash):
    # Return existing operation for idempotency
```

### Files Modified
- `backend/app/services/remediation_service.py` — Added `import hmac`
- `backend/app/services/preprocessing_service.py` — Fixed hash validation (lines 392-400) and idempotency comparison (lines 402-423)

### Regression Tests
The two targeted test cases that were failing now pass:
1. `test_user_configured_contamination_key_propagates_through_analysis_and_manifest` — Verifies contamination key propagates through analysis and manifest
2. `test_imputation_fits_training_only_preserves_source_and_is_idempotent` — Verifies train-only imputation fits on training partition only, preserves source, and is idempotent

No new regressions introduced. All 326 backend tests and 100 frontend tests pass.

---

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

**Verification Results:**
- Backend tests: **326 passed, 1 skipped** (full suite)
- Frontend tests: **100 passed, 0 failed, 0 skipped**
- TypeScript check: **Passed** (`npx tsc --noEmit`)
- Production build: **Passed** (2,284 modules transformed)
- Python compilation: **Passed**

---

## STEP 7: Verify Every Module — 2026-11-28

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

---

## Current Audit State — 2026-12-01

This section supersedes older status summaries for the audit items below while
preserving prior phase history.

### Verified in current automated checks

- Preview-token expiry/current-plan checks and artifact-download digest
  associations remain covered by the security regression suite.
- Analysis failure status/audit-event persistence now has rollback and
  failure-path regression coverage.
- Entity, target, and temporal finding re-detection preserves original
  `created_at`.
- Evidence responses expose non-mutating detector-specific validation
  metadata while accepting supported historical evidence formats.
- PDF generation handles missing/legacy persisted content honestly; PDF
  structure and the API's PDF content type are tested.
- Split handoff preserves and validates the generated operation reference;
  generated output is checked against source ownership, digest, rows, and
  schema.
- Backend: **372 passed, 1 skipped** (symlink creation unavailable for the
  platform-specific download test). Focused audit tests: **51 passed**.
- Follow-up detector/configuration/group/split regression suite:
  **90 passed**, 100 warnings.
- Frontend unit/component suite: **101 passed** with a temporary Node 26
  `os.userInfo()` preload workaround. TypeScript, production build and Python
  compilation passed.

### Current limitations and operational decisions

- Group-aware split rebuilding exists in remediation, including configured
  composite keys, but the standalone generated-split operation is row-level
  (`group_aware: false`). Its UI discloses this. Do not claim generated split
  group isolation.
- Model artifact verification is operator-invoked; this application does not
  configure a scheduler. Deployment ownership must decide whether a periodic
  schedule is required and implement it operationally.
- Browser E2E/manual browser verification was not run for this audit
  continuation. Historical browser results elsewhere in this document remain
  tied to their original dates.
- No database schema migration was added. Automated tests used disposable
  SQLite databases/storage and a temporary database URL.
- The inherited worktree already showed `backend/test.db` as modified when this
  continuation began; it was preserved and was not used by the focused rerun.
  The earlier change cannot be attributed from the available starting status.

See `COMPREHENSIVE_AUDIT_REPORT.md` for the finding-by-finding status table
and `DataLeakGuard-CV_E2E_TEST_REPORT.md` for exact current test commands and
the Node test-environment workaround.

## Later Continuation — Analysis API and Standalone Group Splitting (2026-12-01)

This section supersedes the earlier same-date statement that standalone
generated splits were row-level only. A regression reproduced the manual
Analysis Setup → Analysis inconsistency: the frontend submitted JSON, but the
FastAPI analysis endpoint consumed query parameters and silently selected
`none`. The endpoint now validates a JSON `LeakageAnalysisRequest`, continues
to support non-conflicting legacy query clients, rejects conflicting
configuration, and requires the selected generated operation to resolve.
Frontend service logic rejects a backend response that fails to confirm the
requested split strategy or operation ID.

Standalone split generation now supports explicit configured group columns,
including composite keys. It uses deterministic whole-group assignment,
persists group/ratio metadata in the existing operation record, validates
group isolation when loading the generated copy, and rejects missing group
values, fewer than two groups, and keys that uniquely identify all rows.
Class stratification is not performed and row ratio is approximate when group
sizes differ. The original dataset remains the split source and is not
rewritten.

Duplicate matching now defaults to exact full-row content (excluding the
partition-assignment field where applicable), with identifiers excluded only
when explicitly selected. Contamination comparison keys are similarly
explicit. Rows with absent/blank split membership are not compared and the
detector reports `review_required`; the quarantine regression verifies stable
source identities using configured matching fields.

Latest verification: full backend **384 passed, 1 skipped** (299 warnings);
focused detector/split/configuration **102 passed**; binary, multiclass and
regression target-copy fixtures **3 passed**; focused
security/evidence/reliability/PDF **73 passed, 1 skipped**; quarantine
source-index regression **1 passed**; frontend unit/component **108 passed**;
TypeScript, Vite production build (2,285 modules), Python compilation, and
`git diff --check` are reported in the latest E2E test report. No browser/E2E
tests were run. The single backend skip is due to unavailable symlink creation.
No database schema or migration was added. The inherited modified test database
and bytecode were preserved; the test suite used temporary per-test storage.
The referenced CSK synthetic CSV/expected oracle was not available in the
visible repo or original-storage filename inventory, so its historical data
counts and planted signals were not independently validated.

Remaining limitations: generated group splitting is not stratified and may
miss the requested row ratio due to group sizes; periodic model-artifact
verification remains an operational design decision without an application
scheduler. The full audit tracker in `COMPREHENSIVE_AUDIT_REPORT.md` carries
the current per-finding statuses and evidence.

## Phase 5 detector correction (2026-12-02)

The target, temporal, and contamination detector paths were rechecked against
an uploaded 500-row CSV using isolated API tests. Target comparison now
evaluates configured targets against candidate features, supports exact and
deterministic mappings, and labels high-agreement non-identical features as
suspected near-copies rather than confirmed leakage. Target-feature exclusion
remains explicit and verifies target preservation.

Profiling and temporal checks now share mixed-format UTC datetime parsing.
Future-prediction chronology uses recognized partition roles and reports
incomplete timestamps, memberships, or unknown roles as `review_required`.
Temporal evidence carries partition ranges and affected source-row positions;
chronological remediation is reverified with the same parser.

Contamination retains exact-row-content matching and supports explicit
comparison-key columns for cross-partition sample matching. The uploaded CSV's
stored configuration had no comparison keys, so its zero exact-row matches
are not evidence that feature-key comparisons were performed. The frontend
displays the selected mode and sends configured keys; backend responses
confirm the effective configuration.

Current verification on 2026-12-02: backend **397 passed, 1 skipped**;
frontend unit/component **109 passed**; TypeScript and Vite production build
passed; Python syntax compilation passed. An isolated API/remediation smoke
against a temporary copy of the uploaded CSV verified a 498/500 suspected
target near-copy, a valid-timestamp temporal overlap, zero exact-row
contamination under exact-row mode, target preservation/exclusion, and
chronological post-verification. The source digest was unchanged. No browser
or E2E test was run.

The reported persisted target selection differed from the stated configuration:
read-only inspection found `outcome_copy` selected instead of
`outcome_flag`. Also, the uploaded `outcome_copy` is not a perfect duplicate,
so it is not presented as confirmed exact leakage. Exact-row matching does
not detect a shared subset of fields when other row content differs; configure
comparison keys explicitly. See the Phase 5 implementation and audit addenda
for exact commands, evidence, and remaining limitations.

## Current Model Integrity completion addendum — 2026-12-02

Historical “model execution unavailable” statements above describe the earlier non-Docker environment and are superseded for the verified Docker development setup. Registered ONNX, PyTorch `.pt/.pth` (explicit `linear-f32-v1` only), and TorchScript artifacts now execute only in a pinned-image Docker worker with no mounts, no network, read-only root, non-root UID, dropped capabilities, no-new-privileges, cgroup/rlimit controls, bounded I/O, timeout, and cleanup. Artifact SHA-256 and behavioral results remain separate.

Persisted owner-scoped audit events hold actual inference, approved golden sets, fingerprint baselines, behavioral checks and drift evidence without a schema migration. Model Integrity UI exposes actual API actions and history. Deployment variables, endpoint contracts, security validation and limitations are documented in `STEP_8_MODEL_INTEGRITY.md`.

Current verification (2026-12-02): full backend **454 passed, 1 skipped**; frontend **113 passed**; TypeScript/lint and production build passed; Chromium **6 scenarios passed** across actual uploaded model formats, golden/fingerprint approval, behavioral check, drift, reload/history and negative cases. One existing symlink test is skipped on Windows. Docker validation is specific to the verified WSL2 Docker Desktop environment. A post-run read-only hash audit found one change in the already-dirty `backend/test.db` and no missing files among 13,749 database/storage entries; cause is unknown and it was not restored. Do not claim preservation of that DB; inspect it before further tests. Project artifact vault files did not change in that comparison. Do not treat the historical Phase 5 no-browser results or earlier backend counts as current Step 8 test evidence.

## UI transformation continuation — 2026-12-04

The current frontend worktree uses shared workspace views for related tasks and progressively disclosed technical settings/evidence. Inference Provenance leaves history unselected initially and isolates a selected historical record from the new-prediction view; input vectors start empty and the JSON editor is collapsed. The dataset remains a context association, not a claim of dataset-derived inference. Existing request/verification sequence is retained.

Verification on December 4, 2026: `npm test` passed 115/115; `npm run lint` passed (`tsc --noEmit`, not ESLint); production build passed (2,288 modules). No browser or screenshot review was performed; manual visual acceptance remains pending. No backend/database commands or dependencies were used in this continuation. The dirty `backend/test.db` remains an unresolved historical concern; preservation is not certified. See `update.d/2026-12-04-complete-ui-ux-transformation.md`.

### UX follow-up — December 4, 2026

The 115-test/build summary above records an earlier checkpoint and is superseded by the final targeted UX validation: `npm test` passed 119/119; `npm run lint` passed (`tsc --noEmit`); `npm run build -- --outDir C:\Users\sanja\AppData\Local\Temp\dlcv-targeted-ux-20261204` passed (2,289 modules). Required inference tensors are visible in the prediction workflow and can be edited structurally or as raw JSON; no generic sample is silently submitted. Workspace view state is controlled where the prediction/history flow requires it, and dataset tabs follow URL query state. No browser, screenshot, backend, or database validation was performed. Manual visual review remains pending. The full documentation-read checklist is not certified; see the dated update entry for scope and limitations.

### Final targeted UI polish — December 4, 2026

See `update.d/2026-12-04-complete-ui-ux-transformation.md` for final polish scope and changed files. Shared structured tensor inputs now serve both prediction interfaces. Dataset/report/account lists use compact presentation and pagination; route PUSH/REPLACE navigation starts at the top while POP navigation is left to browser history. Current final check: `npm run lint` passed; production build passed (2,291 modules). The frontend test runner could not initialize test files because Node 26.13.1 reported `uv_os_get_passwd` / `ENOMEM` (including a serial retry); zero tests ran in this final polish. No browser or screenshot review was performed. Do not claim visual acceptance or historical database preservation.

## Phase 1 premium UI foundation — December 5, 2026

Phase 1 establishes the midnight/indigo design tokens and light analytical canvas, shared typography and controls, branded `DataLeakGuard` shell/auth presentation, compact navigation, keyboard page search (Ctrl/Cmd+K and `/`), and a real-data dashboard. The dashboard reuses existing APIs only: `getDashboardSummary` for account inventory/recent dataset scope; one selected recent dataset's `getFindingsPage` counts and `getDatasetById` profile; `getModels` for file-integrity status only; and `getAccountHistory(6)` for recent activity. Account-wide metrics remain separate from selected-dataset findings. No behavioral/drift status is inferred from file integrity, and unavailable model counts remain unavailable. No API contracts or dependencies changed.

Phase 1 changed: `index.html`; `src/index.css`; `src/layouts/DashboardLayout.tsx`; `src/components/layout/Sidebar.tsx`; `src/components/layout/Navbar.tsx`; `src/components/common/Breadcrumb.tsx`; new `src/components/common/BrandMark.tsx`; new `src/components/auth/AuthFrame.tsx`; `src/pages/DashboardPage.tsx`; `src/pages/LoginPage.tsx`; `src/pages/RegisterPage.tsx`.

Current checks (December 5, 2026): `npm run lint` passed (`tsc --noEmit`); production build passed to `%TEMP%\dlcv-phase1-premium-ui-20261205`. `npm test` could not initialize test modules: Node 26.13.1 raised `uv_os_get_passwd` / `ENOMEM`; zero assertions ran. No browser, screenshot, backend, or database validation was performed. Manual design approval is required before Phase 2. Phase 2 data-workspace redesign and Phase 3 model/product completion remain deferred. Known distribution-comparison history HTTP 500 and chronological-versus-grouping limitation remain unresolved; they were not investigated or changed in Phase 1. Historical `backend/test.db` preservation is not certified.

### Phase 1 correction — Premium Minimal workspace

The signed-in shell now owns the light/dark palette and stores only the display preference under `dlcv.workspace.theme`. Login, registration, and their shared frame are unchanged. The dashboard separates account inventory from dataset-scoped findings and a contextual work queue, with a compact recorded activity and asset region. No API or workflow contracts changed. TypeScript and the temporary production build passed; `npm test` failed during `tsx` initialization (`uv_os_get_passwd` / `ENOMEM`), before assertions. Both themes still need manual visual review, especially on legacy routes. See `update.d/2026-12-05-phase-1-premium-ui-foundation.md`; do not start Phase 2 without user approval.

### Advanced security intelligence UI — December 5, 2026

The frontend adds a real-data security dashboard with account inventory metrics separated from selected-dataset findings, compatible open/resolved status counts, detector-category navigation, observed partition summaries, recorded activity, and file-integrity status kept distinct from behavioral/drift checks. Impact analysis now presents persisted findings, open/high-severity findings, recorded operations, and affected rows as independent metrics; unavailable values remain unreported rather than defaulting to zero. Dataset profiling and split views use available data only, scan results distinguish current runs from persisted findings, and repair/model/prediction workspaces expose status and evidence without claiming unsupported outcomes. Dashboard findings/profile requests use a selected-dataset scope rather than per-dataset request fan-out.

Validation for this continuation: `npm run lint` passed (`tsc --noEmit`); `npm run build -- --outDir %TEMP%\dlcv-advanced-intelligence-build-20261205` passed. `npm test` was not rerun because the preceding attempt failed before tests loaded with Node `uv_os_get_passwd` / `ENOMEM`; zero tests ran. No browser, screenshot, backend, or database validation was performed. Manual visual review remains pending. Existing backend, cryptographic, and database changes in the dirty worktree were not part of this frontend task and were not inspected or modified here; historical `backend/test.db` preservation is not certified. See `update.d/2026-12-05-advanced-security-intelligence-ui.md`.


## Phase 1 final visual correction (2026-12-05)

Dashboard and shared workspace updates are recorded in update.d/2026-12-05-phase-1-premium-ui-foundation.md. The dashboard now scopes account inventory separately from selected recent-dataset analytics, with accessible detector bars, an exhaustive status donut (including other statuses), observed partition counts, compact task links, and actual recent records. The picker searches only the dashboard summary recent-dataset list and links to /datasets; no extra dataset or model fan-out was introduced. Light/dark token styling now consistently renders open findings amber and resolved green, with improved Comparisons navigation and shared table/metadata/warning presentation. Login/Register/AuthFrame and backend/database/security code were preserved. Checks: lint and build passed; tests did not execute because Node 26.13.1 test initialization failed with uv_os_get_passwd / ENOMEM. Manual visual review is pending. Findings/Reports workflow redesign and known distribution comparison / split-repair limitations remain deferred.

## Phase 2 data workspace continuation (2026-12-05)

Phase 2 data workflows received focused updates: dataset management/upload and contextual details, profile summaries and missingness bars, dataset navigation, findings master/detail and pagination, shared anchored record actions, scan configuration/result presentation, repair preview/history, and semantic light/dark workspace styling. Charts use stored counts; integer count axes have unique ticks. Central date formatting treats naive service timestamps as UTC and respects explicit offsets. Column-role recommendations penalize partition-membership evidence generically rather than relying on a particular field name.

Sequential split repairs on the same dataset ID now persist verified active split constraints in the existing dataset profile JSON, tagged to the unchanged source-file SHA-256. A subsequent group-aware or chronological repair recomputes assignments against the immutable uploaded source while jointly enforcing the retained constraint. Source-hash mismatch and infeasible joint assignments fail with HTTP 409. This does not make a downloaded repair artifact the input to a later operation; outputs remain separate artifacts computed from the original upload. Re-uploaded child datasets do not inherit lineage constraints. No database schema migration was added.

Focused disposable regression result on 2026-12-05: three remediation API sequential cases passed (group then chronology, chronology then group, and infeasible cutoff rejection). `npm run lint` and production build passed; `npm test` remains blocked before assertions by Node 26.13.1 `uv_os_get_passwd` / `ENOMEM` and was not retried. No rendered/browser validation was performed. Manual visual review remains pending. Phase 2 documentation review was targeted, not a complete repository-wide Markdown review.

Safety incident disclosure: a prior continuation mistakenly ran `Get-Content backend/test.db`. That read exposed file output in the tool log; no write by that command was reported. A pre-test metadata/hash fingerprint could not be obtained because the file was locked. During this continuation, backend tests used only the explicit in-memory test database and pytest temporary storage; the protected database was not inspected or used. Database preservation remains uncertified. See `update.d/2026-12-05-phase-2-data-intelligence-workspace.md` for scope, checks, limitations, and affected files.

### Phase 2 final closure — December 5, 2026

The repair source selector now pages older artifacts via bounded batches (10 per request), separate from the visible history page, and preserves loaded options during post-operation refreshes. It labels the immutable upload, recorded parent operation when available, and outputs without recorded parent lineage. Selecting a source invalidates preview/confirmation. Duplicate-removal → group-aware → chronological API coverage passed using uploaded duplicate fixture rows; actual output confirms removed rows do not reappear, both constraints hold, hashes bind correctly, and original/intermediate artifacts remain unchanged. A modified selected artifact after preview is rejected at execution. Final focused tests: 3 passed; `npm run lint` and temporary-output production build passed. Quarantine chaining is not specifically regression-tested; standalone quarantine UI and optional row-level/cross-dataset heatmaps remain deferred. No production backend change, migration, or dependency was needed in this closure. Frontend unit testing remains unrun due the known Node initialization failure. Full Markdown review and manual visual review remain incomplete. Protected database was not accessed; historical preservation remains uncertified. The prior accidental read remains disclosed in the dated update. Phase 3 has not started.

### Phase 2 continuation: artifact-to-artifact repair (December 5, 2026)

The preceding limitation above is superseded for direct, same-dataset artifact continuation: repair preview accepts an explicit owner-scoped `source_operation_id`; omitted source continues to mean original upload. Completed output is resolved from trusted server storage, hash-verified, required to have passed verification, and bound to its output record. Preview and execution use the same explicit source. Output metadata stores direct parent operation/hash, output hash, and verified split constraints keyed to the output hash. Compatible active group/chronological constraints are inherited and revalidated against actual output. No schema migration or dependency was added. Legacy outputs lacking lineage can be selected as data but do not transfer unproven constraints. Ordinary re-uploads are independent and do not receive hash-based lineage association.

Validation on December 5, 2026: the complete `backend/tests/test_remediation_plans.py` file passed (**24 passed**; explicit in-memory SQLite bootstrap and pytest temporary storage), including real group-to-chronological artifact continuation and content/hash/row checks, explicit rejection of a cross-cutoff entity conflict, cross-dataset source rejection, and altered-artifact hash rejection. Frontend `npm run lint` and temporary-output production build passed. `npm test` was not retried because the known Node initialization failure remains; zero current-run frontend unit assertions. The original upload remained hash-identical in sequential tests. Only the source selector for completed artifacts on the currently loaded repair-history page is exposed; older-page source selection and standalone quarantine management remain limited/deferred. Row-level and cross-dataset heatmaps remain deferred. Full Markdown review and manual visual review remain incomplete. No access to protected `backend/test.db` occurred during this continuation; historical preservation remains uncertified, and the prior accidental read is disclosed in the dated Phase 2 update. Phase 3 has not started.

### Phase 3 continuation — December 7, 2026

The existing dirty worktree already contains the Phase 3 model, prediction/provenance, evaluation, reports, impact and settings UI transformations. This continuation corrected the distribution comparison experience: it uses owner-scoped, deterministic, bounded history paging; supports selecting recorded comparisons; presents actual PSI/category-delta values without unsupported fixed thresholds or “simulated” wording; and surfaces malformed history rather than silently coercing it. The historical HTTP 500 was not reproduced under current disposable fixtures; root cause remains unknown, not resolved.

Final backend suite at the implementation checkpoint: **468 passed, 25 skipped** with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and fixture-owned temporary DB/storage. Four focused tests passed after subsequent regression-only changes: quarantine artifact chaining, cross-owner artifact rejection, concurrent single-use provenance nonce, and distribution comparison history. Frontend `npm run lint` and production build passed (2,296 modules). Frontend unit tests were not run because the known Node initialization blocker remains. No browser or rendered visual review was done. Backend worker-image-dependent tests were skipped as indicated by the test suite.

No dependencies or migrations changed. The protected database was not accessed in this continuation; historical preservation remains uncertified and the earlier accidental read remains documented. Documentation review is incomplete; generated/history-heavy Markdown was not exhaustively reviewed. Production deployment, production key custody, worker-image readiness, production-database replay concurrency and manual UI acceptance remain unverified. Phase 3 is partially ready; see `update.d/2026-12-07-phase-3-enterprise-product-completion.md`.
# December 7, 2026 — Phase 3 frontend continuation

The model inventory now supports search and format filtering; Model Behavior presents independent recorded golden-set, fingerprint, behavior, and drift evidence without promoting missing records to passes. Golden/fingerprint records and event history expose actual stored details through expandable evidence. Structured tensor inputs accept comma-separated dimensions and finite values with existing shape/dtype/size checks; advanced JSON remains available. Signed provenance output is displayed per recorded input-set identifier and remains uninterpreted raw output. No backend, worker isolation, signing, database, or model artifact behavior changed in this continuation. TypeScript/lint and production build passed (2,296 modules); frontend tests were not run due Node `uv_os_get_passwd` / `ENOMEM`. Manual visual acceptance and complete Markdown review remain pending. See the December 7 Phase 3 update for exact scope and limitations.


## Phase 6A/6B Docker closure — December 7, 2026

Docker was available from the Codex execution environment. The updated restricted worker image is pinned by immutable ID sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597 (tag dataleakguard-model-worker:phase6ab-20261207-r1). The image includes the minimal passwd/group identity fix required for UID 65532 training processes; the .dockerignore explicitly includes controlled_fit.py. Existing network-none, read-only-root, non-root UID/GID, dropped capabilities, no-new-privileges, cgroup-v2 CPU/memory/PID limits, no mounts, no Docker socket, and seccomp controls remain enforced. Training remains disabled by default and was enabled only in the disposable test process.

Focused Docker-backed validation: ackend/tests/test_evaluation_worker_integration.py — 5 passed, 0 failed (15 dependency/deprecation warnings). Covered actual worker signature discovery/hash binding, dataset-wide classification and regression inference/metrics, bounded worker runs and prediction alignment, actual logistic training, held-out evaluation, repaired-source selection/lineage, retraining, artifact hash/preservation, and the default-closed training gate. The initially observed test failure was corrected: helper tuple unpacking and comparison now treats distinct source kinds/repair operation IDs as descriptive-only even when bytes match; the final focused pass passed. The worker image ID was independently inspected and matched the pinned ID.

Not validated in this closure: actual isolated linear-regression estimator training; cross-owner/API security matrix and all legacy worker modes were not rerun as part of the focused pass; no claim is made for those. Earlier broad run recorded by the continuation had 73 passed and 1 failed assertion; the corrected focused integration suite is the final result for its scope. Docker-backed results are real worker executions, not mocked prediction evidence. No frontend code changed. Project-wide Markdown review remains incomplete. Historical database preservation remains uncertified.


## Original Phase 6C/6D integration — December 7, 2026

Implemented a versioned JSON external-evaluation import (`schema_version: 1.0`) with prediction-level and metrics-only modes. Import validation checks owned registered model/dataset, model and selected-source SHA-256, repair lineage, target/partition fields, exact prediction row alignment for prediction-level imports, metric values, bounded payload/sample counts, probability vectors, and metric consistency. Validation returns a canonical payload digest; confirmation revalidates and is stale-safe. A deterministic owner-scoped experiment identity rejects duplicate imports. Prediction-level metrics use the existing internal classification/regression metric functions and persist at most 100 aligned external diagnostic rows. Metrics-only results remain externally reported and never receive a locally executed/verified claim. No code or pickle input is accepted.

Evaluation history retains imported and local evidence origins. Compatibility checks include evidence origin, model/hash, task/configuration, source identity and sample scope. Incompatible comparisons withhold deltas; compatible classification differences expose percentage points and regression metrics identify lower-is-better directions. No causal leakage or universal impact conclusion is asserted. Reports snapshot available evaluation references, hashes, metrics, training summaries and compatibility; report generation itself does not execute inference. Impact Analysis exposes actual evaluation references separately from operational counts.

The Model Evaluation workspace now includes an account/dataset-scoped overview, history search/status filters, JSON guide/file/paste validation and confirmed import, evidence-origin preview, class-labelled confusion-matrix context, per-class metric table, stored regression actual/predicted and residual plots, and compatibility-limited comparisons. Existing theme, routes and application shell are preserved. Training remains the preceding allowlisted isolated-worker scope (logistic/linear fit only when explicitly enabled); arbitrary model retraining, unsupported modalities, ROC/AUC curves, full population matching for metrics-only imports, generated splits, and comprehensive evaluation pagination remain unsupported.

Validation on synthetic fixtures: `tests/test_external_evaluation_import.py`, `tests/test_evaluation_execution.py`, and `tests/test_evaluation_worker_integration.py` — 15 passed, 0 failed, 18 warnings; the worker integration subset used the previously pinned Docker image and disposable in-memory DB. TypeScript `npx tsc --noEmit` passed and the Vite production build passed to a temporary directory. Frontend test assertions were not executed (known Node `uv_os_get_passwd / ENOMEM` initialization limitation); no browser testing was performed. This is not full Phase 6 acceptance: the complete required import/security/frontend test matrix and manual visual acceptance remain outstanding. Phase 7 full implementation remains separate. Protected `backend/test.db` was not accessed in this continuation; inherited dirty status remains untouched and historical preservation is uncertified.
## Cumulative repair correction — December 7, 2026

Root cause of the reported duplicate-removal → target-feature-exclusion reset was frontend source selection: `RemediationCenterPage` initialized `repairSourceOperationId` to the empty original-upload choice and did not select the completed output after execution. `handlePreview` omitted `source_operation_id` for that state, and the backend’s documented backward-compatible behavior correctly read the immutable original. Backend explicit artifact chaining, integrity checks, preview binding and lineage were reused. The UI now preserves explicit source selection in the URL, offers a continuation action, and blocks unavailable explicit sources. See `update.d/2026-12-07-cumulative-repair-engine-correction.md`.

## Model Evaluation comparison crash correction — December 7, 2026

The comparison API returns persisted `comparison_json`; generic camel-case conversion exposes that field as `comparisonJson`, while the page expected `comparison`. `mapModelEvaluationComparison` now normalizes and validates the backend contract. The comparison panel handles absent/legacy evidence, loading, errors, stale selections, and descriptive-only different-population comparisons without inventing compatibility or metric deltas. Backend comparison safeguards were unchanged. Details and actual validation results: `update.d/2026-12-07-model-evaluation-comparison-crash-correction.md`.

## Safe local development database — December 7, 2026

Local development now uses the explicit absolute SQLite URL for
`backend/dataleakguard_dev.sqlite`. `backend/init_dev_database.py` is the
guarded, idempotent fresh-schema initializer and validates all 14 currently
registered ORM tables without dropping or migrating records. Historical
`backend/test.db` remains protected; pytest uses explicit in-memory SQLite and
fixture-owned temporary databases. Local artifacts continue using the
existing `backend/storage` paths. Controlled training remains disabled unless
the operator explicitly sets `MODEL_WORKER_TRAINING_ENABLED=true` in the
development process. This session validated the gate and application database
startup, not worker execution; Docker engine access was unavailable. See
`update.d/2026-12-07-safe-development-database-initialization.md`.

## Authorized historical data recovery — December 7, 2026

Under explicit owner authorization, `backend/test.db` was opened read-only and
snapshotted with SQLite's backup API. Its contents were restored from a
staging copy into `backend/dataleakguard_dev.sqlite`; the source fingerprint
remained unchanged. The staging schema received the one missing non-unique
`ix_repair_records_id` index. Per-table counts and exact recovery limitations
are recorded in
`update.d/2026-12-07-historical-data-recovery.md`. Password hashes and primary
keys matched; 1,442 unrevoked session rows were revoked in the destination
while retaining session history. Most referenced files validate, but two
dataset artifacts and one model artifact remain missing; therefore recovery
is partial, not complete. The original account can be tried with its existing
email/password, but successful login has not been manually verified.

## Controlled training form validation correction — December 8, 2026

The Model Evaluation training form displayed `train` and `test` fallback
values while submit validation checked only the unset React state. Leaving
those displayed defaults unchanged therefore rejected the form before an API
request. The page now builds and validates one normalized controlled-training
request, preserves ordered features and the explicitly selected source
operation, clears stale selections when the dataset or repair source changes,
and prevents duplicate in-flight submits. Field-specific errors replace the
misleading generic rejection. Backend ownership, actual-source schema,
integrity, partition, task, and worker validations remain authoritative.

Four synthetic request-builder tests, TypeScript, production build, and 10
focused backend evaluation/capability tests passed. No browser or actual Docker
training run was performed. Repaired-artifact-specific column discovery and
manual workflow acceptance remain limitations; see
`update.d/2026-12-08-generic-controlled-training-workflow-correction.md`.

## Original Phase 7A/7B impact-engine checkpoint — December 8, 2026

The existing impact endpoints now preserve the six legacy operational metrics
and add an additive versioned (`analysis.schema_version: "1.0"`)
dataset-scoped evidence summary. Persisted findings are broken down by
detector and severity; workflow-recorded resolutions remain distinct from
independently verified resolutions. Operation-level affected-row totals remain
explicitly non-distinct. Unique source-row identities are counted only when
completed operations carry the supported SHA-256/position scheme, a matching
position digest, and successful recorded execution verification from one
source snapshot. Legacy, incomplete, or cross-snapshot lineage evidence is
unavailable rather than guessed.

Evaluation comparison retains strict identical-population mode by default.
Explicit model-versus-model and retraining-impact modes allow different model
identities only when the remaining protocol and exact source artifact match.
Matched-record comparisons are unavailable until record identities and
aligned targets are persisted. Remediation/partition modes do not relax
population checks. This is a Phase 7 foundation, not completion: artifact-pair
rescans, row/entity/partition quality measurements, and lineage-aware
population matching remain outstanding. Phase 7C and 7D remain separate.

Focused disposable validation on December 8: **27 passed, 0 failed** across
impact API/service, evaluation compatibility, and external-evaluation
regression tests (28 existing warnings). No Docker worker, browser, persistent
database, or existing user artifact was used. See
`update.d/2026-12-08-original-phase-7a-7b-impact-analysis-engine.md`.

## Original Phase 7A/7B continuation — December 8, 2026

Impact GET accepts optional `repair_operation_id`; the impact POST schema
accepts the same field. The service resolves only a completed, same-dataset
chain with explicit parent/output hash bindings and successful verification,
checks the original and each output artifact, and rejects invalid lineage
without falling back. CSV/XLSX inspection is bounded to 32 MiB and 500,000
rows per artifact.

For verified selections it measures original, immediate source and retained
rows, net count change, retention, before/after columns, missingness counts
and rates, and duplicate counts. These are descriptive, not causal. Exact
removed/quarantined identities, entity, partition, and detector-rescan
metrics remain unavailable. Legacy metrics and the versioned response remain
backward compatible.

Focused disposable validation: **28 passed, 0 failed, 29 warnings** across
impact, evaluation, and external-import suites. No frontend, Docker, protected
database, backup, or existing user artifact was used. Phase 7A and 7B remain
**PARTIALLY READY**. See
`update.d/2026-12-08-original-phase-7a-7b-impact-engine-completion.md`.

## Original Phase 7A.2 — persistent record identity checkpoint (December 8, 2026)

New duplicate-removal and consolidated-remediation executions now write a
private versioned identity sidecar bound by SHA-256 to the dataset, operation,
parent/output artifacts, and original artifact. Each original record is
identified by the verified original artifact hash plus its original row
ordinal, so identical duplicate occurrences remain distinct and supported
transformations preserve identity from execution mappings. Sidecars include
retained identities and affected/removed/quarantined dispositions; quarantine
may overlap removed rows and is reported separately.

Selected impact validates the exact repair ancestor chain and sidecar
hash/digest, then reports verified retained, unique affected, removed and
quarantined rows, rates, and configured entity counts without exposing
identities or entity values. Entity counts require consistent, complete
configured single/composite entity evidence; otherwise they remain
unavailable. Historical operations without mappings retain measured artifact
counts but do not receive guessed exact identities. Legacy metrics remain
unchanged; the versioned response is extended.

Focused backend validation: 74 passed across remediation-plan, impact,
individual repair, combined repair, and repair-service tests using disposable
SQLite and fixture-owned temporary storage. Scoped `git diff --check` passed.
No persistent database, existing user artifact, Docker worker, frontend
build, or browser E2E was used. Phase 7A.2 is **PARTIALLY READY** pending
broader integrity/ownership edge-case coverage and rollout review. Phase 7A.3
detector verification, Phase 7B prediction/partition impact, Phase 7C frontend
work, and Phase 7D assurance integration remain separate. See
`update.d/2026-12-08-original-phase-7a2-record-identity-and-remediation-accounting.md`.

## Phase 7A.3 continuation — December 8, 2026

An explicit authenticated `POST /api/v1/impact-metrics/{dataset_id}/verify`
accepts an owned `repair_operation_id`. It validates the selected hash-bound
lineage through the existing impact resolver, verifies the exact original and
repaired artifacts, and runs existing detector functions against each frame
in a temporary isolated SQLite store. Historical finding rows and workflow
statuses are not overwritten. Only bounded detector aggregates and
artifact/configuration hashes are persisted in existing impact-history JSON;
`GET` continues returning the unchanged six legacy metrics.

Comparable net count change is calculated only for detectors applicable to
both artifacts with matching detector-configuration identities. Exact finding
resolutions and newly introduced finding identities remain unavailable
because aggregate detection cannot prove cross-artifact finding identity. A
removed target/partition/entity field is recorded as detector inapplicability,
not counted as a verified resolution. Verification requires persisted
confirmed `analysis_columns`; no configuration is fabricated.

Selected-artifact partition composition reports actual before/after row
counts, arbitrary normalized partition-label counts and proportions, missing
partition labels, and configured target class counts. When selected-lineage
sidecars fully verify, retained-record partition transitions are counted
using original ordinals and private identities. Historical or incomplete
mappings leave transition metrics unavailable. Cross-partition
entity/duplicate contamination and temporal/group integrity are not inferred
from descriptive distributions.

Validation after this continuation: 188 focused backend tests passed with 184
existing warnings, disposable SQLite and fixture-owned temporary artifacts.
The explicit verification regression confirms original and repaired detector
execution without changing persisted findings. Python AST parsing and scoped
`git diff --check` passed. No Docker, frontend build, browser E2E, protected
database, backup, credential, or existing user artifact was accessed.
Phase 7A.2 adversarial integrity validation and Phase 7A.3 remain
**PARTIALLY READY**. Phase 7B prediction-level evidence and matched
evaluation, Phase 7C frontend integration, and Phase 7D assurance integration
remain separate; see
`update.d/2026-12-08-original-phase-7a3-leakage-verification-and-partition-impact.md`.

## Original Phase 7B.1 — matched evaluation evidence continuation (December 8, 2026)

New locally executed evaluations now persist a private versioned prediction
sidecar from the actual already-produced worker outputs. The evidence binds the
evaluation, owner, dataset, model/hash, original/source hashes, selected repair
operation, task/protocol, aligned targets and predictions, and evaluated
record identities. Original identities use the Phase 7A.2 original-artifact
hash/ordinal scheme. Verified repaired-artifact sidecars preserve those IDs;
historical repaired artifacts without a verified mapping use source-snapshot
identities that cannot be joined across hashes. The sidecar is limited to
3,000 records/16 MiB and is protected by canonical content, file and population
digests. Raw targets/predictions remain private and are not included in
evaluation API payloads.

Comparison validates the evidence against the evaluation record and current
owned model/source artifacts. It recomputes classification or regression
metrics on the verified identity intersection, checks target agreement,
reports identical versus partial populations and coverage, and exposes
matched-subset-only differences. Strict identical-population remains the
default; purpose-aware model/retraining and remediation comparisons preserve
protocol checks. Classification rates expose percentage-point differences;
regression reports direction-aware MAE/MSE/RMSE/R² changes. Deterministic
metric tolerances are descriptive only, not statistical tests or causal
claims. Existing metrics-only external imports and historical evaluations
remain without fabricated prediction evidence.

Focused disposable backend validation: **104 passed, 6 skipped, 98 warnings**.
The evaluation service path used a test-double worker for evidence-generation
coverage; six existing Docker-worker cases were skipped because no worker image
was configured, so no actual Docker execution is claimed for this continuation.
Python bytecode generation was disabled. No schema migration, frontend change,
protected database access, or existing user artifact access occurred. Phase
7B.1 remains **PARTIALLY READY** pending actual pinned-worker verification and
broader adversarial evidence/security coverage. Phase 7A remains **PARTIALLY
READY**, including exact finding matching and full partition-integrity
assessment. Phase 7C frontend and Phase 7D assurance integration remain
separate. See
`update.d/2026-12-08-original-phase-7b1-scientific-model-impact-and-matched-evaluation.md`.

## Original Phase 7A/7B final backend closure — December 8, 2026

Closure hardening completed bounded record-identity sidecar parsing: duplicate
JSON keys and non-finite constants are rejected, evidence size is rechecked
while reading, and parent artifact hash, parent operation, row-count types and
identity ordinals are validated. Selected verified repair summaries now
report original-partition retained, reassigned, removed and quarantined counts
when complete identity lineage exists; quarantine remains a subset of removal.

Explicit selected-artifact verification now creates deterministic,
detector-specific finding identities from semantic evidence and verified
original-record IDs for duplicate, entity-overlap, contamination, temporal and
target-feature findings. It reports matched residual, verified resolved and
new findings separately from aggregate residual scan totals. Both artifact
identity mappings are required before exact resolution is claimed; unsupported
or ambiguous evidence remains unavailable/partial. This is not a claim that
the dataset is leakage-free.

Actual pinned immutable Docker-worker validation used the already available
image `sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`
without rebuilding or pulling. Classification, regression, controlled
logistic/linear training and repaired-source execution passed, including
recomputation of persisted evaluation metrics from the saved actual targets
and predictions. The consolidated focused disposable backend selection
reported **209 passed, 187 warnings, 0 skipped**. No migration or frontend
change was required. `PYTHONDONTWRITEBYTECODE=1` and `python -B` were used;
scoped `git diff --check` passed.

Readiness remains qualified: Phase 7A.2 validation, Phase 7A.3 and overall
Phase 7A are **PARTIALLY READY** because the full adversarial identity,
ownership/path, detector identity, and partition-integrity matrix is not
closed. Phase 7B.1 and overall Phase 7B are **PARTIALLY READY** pending the
broader evidence tampering/ownership/protocol and external prediction identity
matrix. Actual pinned-worker validation is **READY FOR INTEGRATION** for the
tested synthetic supported workflows. Phase 7C frontend/manual integration
and Phase 7D assurance integration remain separate. No protected persistent
database, credentials, private keys, or existing user artifacts were
accessed. See
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.

## Original Phase 7C — evidence-driven impact workspace (December 8, 2026)

The Impact Analysis route now integrates the versioned impact evidence and
explicit selected-repair verification APIs while retaining legacy metric
normalization. It provides Overview, Leakage impact, Dataset quality,
Partition impact, Model performance, and Impact history sections. Scope
selection is dataset/operation-aware and URL-backed; only completed repair
outputs are selectable. Verification is user-triggered and its result is
refreshed from the backend. Missing evidence remains unavailable, and dynamic
detector/partition keys are preserved.

Model comparisons use the existing evaluation list and comparison contracts,
including the backend-supported purpose modes. Metric deltas render only when
the response says `COMPARABLE`; matched-population counts, coverage and
recomputed subset metrics are labeled as such. Classification metrics,
per-class values and valid confusion matrices are shown from recorded
evidence; regression metrics remain individually reported. No private
prediction, target or identity sidecar is fetched or displayed.

Focused frontend/API validation: **66 passed, 0 failed, 0 skipped**.
TypeScript (`npm run lint`) and the Vite production build passed (2,298
modules). No browser E2E or manual visual verification was performed.
Phase 7A and 7B remain **PARTIALLY READY** under their documented backend
limitations; Phase 7C is **READY FOR MANUAL VERIFICATION**, not production
approval. Phase 7D assurance-report integration remains out of scope.
Details: `update.d/2026-12-08-original-phase-7c-premium-impact-analysis-workspace.md`.


## Original Phase 7D ? evidence-driven Assurance Reports (December 8, 2026)

Assurance Report generation now supports optional repair-operation and baseline/corrected evaluation scope while preserving dataset-only requests. Server-side checks bind owner, dataset, evaluation source and repair lineage; the existing comparison service supplies scientific compatibility and warnings. Versioned `2.0` snapshots preserve scope, available timestamps, aggregate impact/verification, quality/partition and evaluation evidence, provenance, unavailable reasons and warnings. Private record-level sidecars and storage paths are excluded. Existing history and PDF/HTML/JSON/CSV exports derive from the immutable stored snapshot; historical reports remain readable. Bounds are 16 MiB per snapshot, 32 MiB per rendered export and 100 datasets for unscoped selection. No migration or dependency was added.

Focused backend validation: **49 passed, 0 skipped, 40 warnings**. Focused frontend API/component validation: **60 passed, 0 skipped**. TypeScript and production build passed (2,298 modules); scoped `git diff --check` passed. No browser E2E, manual visual/PDF review or Phase 7D Docker/worker run was performed. Disposable test databases and fixture-owned temporary artifacts only; protected databases, `.env`, credentials, keys, backups and existing user artifacts were not accessed.

Phase 7A/7B remain **PARTIALLY READY**; Phase 7C/7D are **READY FOR MANUAL VERIFICATION**; overall Phase 7 is **PARTIALLY READY**. Backend adversarial ownership/path/lineage, partition-integrity, external prediction identity and protocol-compatibility qualifications remain. Report integration does not certify regulatory compliance, causality, statistical significance, generalization or absence of leakage. See `update.d/2026-12-08-original-phase-7d-assurance-integration-and-final-validation.md`.


## Original Phase 7E — manual-acceptance corrections (December 9, 2026)

Phase 7E corrected comparison response handling for all seven supported purposes, including valid nullable/omitted optional compatibility details while continuing to reject malformed evidence. Scientific differences are withheld unless compatibility is `COMPARABLE`. Impact and assurance summaries now use scope-qualified persisted verification for the selected dataset, artifacts, repair lineage and detector configuration; historical findings remain distinct from independent scans and unavailable/inapplicable detector results are not treated as resolved.

Report read/export applies an aggregate-only privacy projection without rewriting historical snapshots. HTML, PDF, JSON and CSV remain derived from the stored snapshot; human-facing ratios are formatted as percentages while JSON retains canonical numeric ratios. CSV preserves finite signed numeric values while formula-protecting untrusted strings. PDF metric value/status/reason rows are consolidated and section context is repeated across page breaks.

Focused validation: **95 backend tests passed, 0 failed, 0 skipped, 83 warnings** on disposable in-memory databases; **67 frontend tests passed, 0 failed, 0 skipped**; `npm run lint` (`tsc --noEmit`) and production build (2,298 modules) passed; scoped `git diff --check` passed. A synthetic two-page PDF was rendered and inspected without clipping/overlap. Browser E2E and a real persisted-scope report review were not performed.

The refreshed documentation inventory covered **40 project-owned Markdown files** before this update. Phase 7A/7A.2/7A.3/7B/7B.1 remain **PARTIALLY READY**; Phase 7C/7D are **READY FOR MANUAL VERIFICATION** after correction; Phase 7E and overall Phase 7 remain **PARTIALLY READY** pending safe browser/manual retesting and broader adversarial qualification. No migration or dependency was added. Protected databases, `.env`, credentials and user artifacts were not accessed; existing dirty-worktree indicators were preserved. See `update.d/2026-12-09-original-phase-7e-final-corrections-and-integration-closure.md`.

## Phase 7F continuation — December 9, 2026

Purpose-specific comparison gates now require distinct model hashes and training-run identity for retraining, distinct model hashes for model-versus-model, and verified original-to-repair lineage for remediation impact. Partition comparison remains descriptive/non-comparable without qualified membership evidence. Controlled-training run identity is checked against model metadata. Ambiguous generic classification precision/recall/F1 aliases are not copied from macro metrics; metric comparisons are task-aware and reject non-finite values.

Leakage verification exposes detector-scoped measurement, applicability, execution, identity and comparison states. Measured zero differs from unavailable; aggregate zero does not prove every detector measured zero or that findings were resolved. Impact Analysis consumes these states. HTML/PDF use a shared presentation model; synthetic three-page PDF inspection found no observed clipping/overlap.

Earlier consolidated backend validation reported **143 passed, 0 failed, 0 skipped, 115 warnings**, including **6 pinned-worker integration tests passed** using the existing image without rebuilding. A subsequent focused backend recheck had **67 passed, 6 skipped, 43 warnings**. Focused frontend tests previously passed **74/74**; TypeScript and the 2,298-module build passed. A later frontend rerun failed before tests initialized with Node `uv_os_get_passwd returned ENOMEM` and was not retried. Browser E2E, live report/export workflow, standalone HTML browser inspection and full adversarial validation remain unverified. No migration/dependency was added. Phase 7F and overall Phase 7 remain **PARTIALLY READY**; Phase 8 was not started. Details: `update.d/2026-12-09-original-phase-7f-universal-defect-correction-and-integration-closure.md`.

Final export audit also covered legacy report snapshots created before the comparison safeguard: unqualified deltas and performance assessments are presented as unavailable/inconclusive at read/export time, while the stored historical snapshot remains unchanged.

## Distribution Shift and Partition Comparison audit — December 10, 2026

Source review confirms two distinct, owner-scoped workflows. Cross-dataset Distribution Shift uses `POST/GET /api/v1/distribution-comparisons` and persisted `DistributionComparison` records. Within-dataset Partition Distribution uses `POST/GET /api/v1/datasets/{id}/distribution-analysis`, the persisted analysis split-column configuration, and audit-event snapshots. Neither workflow supplies record-identity proof, partition reassignment proof, model-performance causality, or leakage certification.

Cross-dataset comparisons now align named columns and profiled semantic types, preserve missing/incompatible/datetime-unsupported features as explicit unavailable evidence, report actual population sizes, and capture registered source hashes/schema kinds in the persisted evidence envelope. Existing flat historical records remain readable and are marked as lacking captured source provenance. Both source files are integrity-checked before and after analysis. No database migration was required.

Both workflows use the shared `distribution_statistics.py` PSI/total-variation primitives. PSI uses pooled empirical-quantile bins and normalized smoothing; partition comparisons use ten bins and cross-dataset comparisons use five. Approximate KS p-values are exploratory only and no longer drive significance statuses. Built-in PSI/TV cutoffs are documented descriptive review heuristics, not configurable universal scientific or safety limits. Partition labels are matched exactly rather than trimmed. Persisted partition results are bound to both source hash and a partition/profile configuration fingerprint; stale snapshots are not silently reused. Reports redact category-label values and unseen-label lists. Assurance snapshots include the within-dataset partition result only; the existing report API has no selected cross-dataset comparison-pair scope.

Validation on December 10: full backend suite **534 passed, 31 skipped, 375 warnings (145.29s)** with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:`; focused distribution/API/report tests **33 passed**; targeted frontend/API tests **64 passed**; TypeScript passed; Vite production build transformed 2,298 modules. Full `npm test` executed 142 cases (**141 passed, 1 failed**) on a pre-existing unrelated `FindingEvidencePanel` expectation mismatch. Browser E2E was not run: the checked-in Playwright fixture targets an existing `localhost:8001` backend, mutates backend state, and does not establish disposable DB/artifact roots. Docker Engine is available, but no Compose file exists (`docker compose ps` reports no configuration). No production/development database, Docker volume, user dataset, model, repair output, evaluation, report, or historical snapshot was intentionally accessed or modified. Module readiness remains **PARTIALLY READY**, pending safe browser/runtime, responsive/accessibility and performance acceptance.

### Distribution Shift acceptance retest — December 11, 2026

## Partition Comparison acceptance retest — December 11, 2026

Partition Comparison remains the within-dataset `POST/GET /api/v1/datasets/{dataset_id}/distribution-analysis` workflow. It requires the persisted `analysis_columns.split_column`, compares two distinct exact observed labels, reports counts and descriptive feature/target distributions, and stores the latest result in an owner-scoped audit-event snapshot. New evidence is bound to the source SHA-256 and a fingerprint of analysis columns, split strategy, and profiled column kinds; retrieval and report projection reject or mark stale evidence after those inputs change. Report snapshots remain immutable.

The shared statistics implementation uses ten pooled empirical-quantile bins for PSI and histogram overlap, category-union total variation, and finite descriptive summaries. Approximate KS p-values remain exploratory (uncorrected for ties and multiple testing), and do not drive significance claims. Review thresholds are heuristic, not universal scientific cutoffs. Partition labels are matched exactly; whitespace, case and Unicode fixtures passed.

The target contract has no explicit classification/regression `task_type` field. Target handling follows profiled numeric versus categorical kind: numeric targets receive numerical summaries and string/categorical targets receive category proportions and TV. Numeric-encoded classification therefore cannot be distinguished from regression by this module. Dataset/selected-pair percentage fields are not emitted as a separate population metric; counts are reported, while feature-category proportions use each partition's non-missing feature values.

Acceptance added independent 10-bin PSI/TV tests, unequal-size normalized-population checks, target/profile-kind checks, exact-label checks, configuration/source freshness and immutable-report checks, plus deterministic stale-request handling. A target-kind defect was corrected: datetime/unknown targets no longer fall through to categorical TV, and profiled semantic kind takes precedence over dtype. Current verification: focused backend/API/report **42 passed, 26 warnings**; focused frontend/API **67 passed**; full backend **549 passed, 31 skipped, 376 warnings**; full frontend **144 passed, 1 unrelated existing failure**; TypeScript and production build passed (2,299 modules). Browser E2E was intentionally excluded. Partition membership/identity, entity overlap, reassignment and evaluation-population qualification remain outside this descriptive tool and remain unverified here.

Added deterministic synthetic acceptance fixtures for identical distributions, measured-zero PSI/TV, a known numeric shift (independent five-bin PSI oracle), categorical TV 0.30 and new-category TV 0.50, unequal population sizes (100 versus 200), incompatible/missing schemas, all-null and constant features. API negative coverage now includes missing/nonexistent dataset selections. Focused backend/API: **22 passed**; targeted frontend/API: **64 passed**. Final backend suite: **538 passed, 31 skipped, 375 warnings (160.65s)**. TypeScript and production build passed (2,298 modules). Full frontend: **141 passed, 1 unrelated existing `FindingEvidencePanel` assertion failure**. Browser E2E was explicitly excluded and no live application resources were used. This verifies service/API behavior but does not complete actual browser acceptance; module readiness remains **PARTIALLY READY**. Details and eight-test matrix: `update.d/2026-12-11-distribution-shift-comprehensive-acceptance-and-defect-closure.md`.
## Universal comparison integration closure — December 11, 2026

The current closure pass added explicit full-dataset and selected-pair partition percentages, collision rejection for ambiguous legacy typed labels, canonical dataset artifact path containment, and shared request-generation handling for Distribution Shift. Task type remains evaluation-scoped rather than authoritative dataset metadata; numeric classification is unqualified. Partition membership/evaluation estimand evidence remains purpose-specific and Phase 7F stays fail-closed. Final backend: 557 passed, 32 skipped, 376 warnings; frontend: 148 passed; TypeScript and 2,299-module build passed. Browser E2E was excluded. Overall readiness remains PARTIALLY READY. See `update.d/2026-12-11-distribution-shift-partition-comparison-universal-integration-and-final-closure.md`.

### Frontend presentation continuation — December 12, 2026

Shared presentation work aligned the existing shell, themes, controls, feedback, chart/table treatments and accessible table regions; confirmation dialogs use native modal semantics. Partition chart keys are stable internal series names while exact user labels remain display text. No API, scientific logic, authorization, report snapshot or route contract was changed. This continuation passed 153 frontend tests, TypeScript and a 2,302-module production build. Browser/viewport/runtime accessibility checks were not run by instruction; overall readiness remains **PARTIALLY READY**, not production-certified. See `update.d/2026-12-12-impeccable-comprehensive-frontend-ui-ux-transformation.md`.
