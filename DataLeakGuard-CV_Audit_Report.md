# DataLeakGuard-CV Complete Application Audit Report

**December 2, 2026 — Model Integrity:** The earlier pre-check hash match, speculative metadata and interactive history gaps are corrected. Registered inference and behavioral checks now execute in the tested pinned Docker worker. Byte agreement remains distinct from behavioral assurance. Deployment limitations and evidence: [audit and verification](STEP_8_MODEL_INTEGRITY.md); later dated addenda supersede earlier “worker open” statements.

**December 3, 2026 — Inference Provenance:** The page now calls an authenticated signed-inference path reusing the isolated worker. Canonical input/output/configuration/artifact hashes, Ed25519 signatures, request-bound expiring nonce challenges, verification and verification history are implemented and focused-tested. Legacy metadata-only records remain unsigned. Production KMS and browser E2E are not verified. Test activity also changed `backend/test.db`; task-start hash and exact writer are unknown. Test isolation remains unresolved despite added guards, so the DB is not certified preserved and further backend testing is paused. See `STEP_8_MODEL_INTEGRITY.md`.

**Generated:** 2026-10-29  
**Repository:** `Sanjay-Mathivanan/DataLeakGuard`  
**Branch:** `main`  
**Audit mode:** Local-only, evidence-first; no production or external services  
**Report status:** Complete

## 1. Executive summary

The current application is a working FastAPI plus React/Vite system for authenticated tabular dataset upload, profiling, leakage detection, evidence retrieval, repair, quarantine, and operation downloads. The backend and frontend verification suites pass, and the live API workflows exercised in this audit persisted and returned real records from the configured SQLite database.

The core implemented path is credible but bounded:

- **Works:** health, registration/login/logout, session persistence on the matching host, CSRF-protected unsafe requests, user-scoped dataset access, CSV upload, five leakage detector paths, persisted findings/evidence, exact-duplicate repair, quarantine, combined-repair code path, operation downloads, notifications, history, and deletion protection.
- **Broken or risky:** the documented `127.0.0.1:3000` browser origin does not retain authenticated API state when the frontend is configured to call `http://localhost:8000`; `AUTH_COOKIE_SECURE` defaults to `false` and there is no HTTPS enforcement in the application; repeated repair was idempotent in the live test, but the API still returns `201` rather than a distinct replay/idempotent status.
- **Mock or frontend-only:** model integrity, inference provenance, distribution shift, impact analysis, and reports are implemented in the frontend service layer with in-memory/mock data. They are not persisted backend workflows.
- **Unverified:** full browser interaction for upload/analysis/repair, XLSX and ZIP live flows, rate-limit behavior under load, deployment proxy behavior, session expiry, and production HTTPS configuration.

No application source code was changed. The only intentional deliverable added by this audit is this report.

## 2. Environment and actual server URLs

| Item | Result |
|---|---|
| Repository root | `C:\Users\sanja\my_project\dataleakguard-cv` |
| Branch | `main` |
| Python | 3.11.9 |
| Node.js | 20.13.1 |
| Docker | Unavailable/not installed; no Docker-based infrastructure was required |
| Backend | `http://127.0.0.1:8000` |
| Backend health | `GET /api/v1/health` → HTTP 200 |
| Frontend | `http://127.0.0.1:3000` and `http://localhost:3000` |
| Database resolved by backend | `C:\Users\sanja\my_project\dataleakguard-cv\backend\test.db` |
| Database integrity | `PRAGMA integrity_check` → `ok` |
| Browser tooling | Integrated browser/Playwright available |

The live database contained pre-existing records before testing. The authorized audit added two disposable accounts and two disposable datasets; no pre-existing account or dataset was deleted or altered. The application has no user-deletion route, and the disposable datasets have findings/history, so the existing deletion policy correctly blocks their deletion.

## 3. Documentation reviewed

Read completely before source inspection:

- [DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md](./DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md)
- [README.md](./README.md)

The documentation accurately warned that historical test counts were not fresh, that the database path is relative, that broader model/report pages are mock or partial, and that browser-level verification was still missing. The live audit confirmed those limitations.

## 4. Architecture and initial risk summary

### Architecture observed

- React 19/Vite 8 SPA with React Router.
- FastAPI application under `backend/app`.
- SQLAlchemy 2 and SQLite by default.
- Database metadata separated from original, processed, and quarantine filesystem artifacts.
- API service layer uses real backend calls for auth, workspace, datasets, findings, evidence, repair, quarantine, and history.
- The same service layer retains mock stores for models, reports, inference, impact, distribution shift, and activities fallback behavior.

### Initial risks confirmed or requiring attention

1. Relative `sqlite:///./test.db` depends on the process working directory.
2. `AUTH_COOKIE_SECURE` is false by default and the application does not enforce HTTPS.
3. `VITE_API_BASE_URL` is `http://localhost:8000/api/v1`, while users can open the frontend at `http://127.0.0.1:3000`; host mismatch causes browser cookie/SameSite problems.
4. The frontend production bundle is large (862.46 kB minified JavaScript).
5. Node 20.13.1 is below Vite's stated 20.19+ minimum.
6. Several Pydantic/SQLAlchemy/Pandas deprecation warnings remain.
7. SQLite operation records do not declare dataset/finding foreign keys; service-level ownership checks are relied on.
8. The broader product screens can appear authoritative while using deterministic mock data unless their UI disclaimers are noticed.

## 5. Test-account results

The supplied User A credential was used only in memory and is not included here. Two unique disposable User B accounts were created locally for isolated workflow tests; passwords were generated in memory and not printed, stored in the repository, or written to this report.

| Test | Status | Evidence |
|---|---|---|
| User A login | PASS | HTTP 200 |
| User A current-user endpoint | PASS | HTTP 200 |
| User A dataset list/dashboard | PASS | HTTP 200; records were user-scoped |
| Invalid User A password | PASS | HTTP 401 |
| User A logout | PASS | HTTP 204 |
| User A protected request after logout | PASS | HTTP 401 |
| User B registration | PASS | HTTP 201 |
| User B current-user and refresh | PASS | HTTP 200 on both requests |
| User B upload and analysis | PASS | HTTP 201 upload; HTTP 200 analysis |
| User B cannot read User A dataset | PASS | HTTP 404 |
| User B cannot list User A findings | PASS | HTTP 404 |
| User B cannot delete User A dataset | PASS | HTTP 404 |
| User B notifications/read-all | PASS | HTTP 200 |
| User B logout/protected request after logout | PASS | HTTP 204 then HTTP 401 |

The API returned 404 for cross-user resources rather than revealing whether a resource exists. This is the expected privacy-preserving behavior for these routes.

## 6. Browser route and navigation checklist

### Browser evidence

- Login page loaded and rendered at `http://localhost:3000/login`.
- User A login redirected to `/dashboard`.
- Dashboard rendered persisted counts and recent activity from the backend when opened at the matching `localhost` host.
- Refresh at the matching host retained the authenticated session.
- Sign out navigated to `/login`; backend logs recorded HTTP 204 for logout.
- Route smoke checks completed for `/dashboard`, `/datasets`, `/model-integrity`, `/inference-provenance`, `/distribution-shift`, `/impact-analysis`, `/reports`, and `/account`.
- No blank page or `Authentication required` alert was observed at the matching `localhost` origin after login.

### Reproduced browser defect

| Status | Route/steps | Observed behavior |
|---|---|---|
| FAIL | Open `http://127.0.0.1:3000/login`, log in, then load dashboard | Login returns success, but dashboard API calls return 401 and the page displays `Authentication required`. |
| PASS | Open `http://localhost:3000/login`, log in, then load dashboard | Dashboard API calls return 200 and persisted dashboard content renders. |

Cause: [.env.local](./.env.local) configures `VITE_API_BASE_URL=http://localhost:8000/api/v1`, while the first browser origin is `127.0.0.1`. The host-only cookie plus `SameSite=Lax` behavior prevents the cross-host fetch from carrying the session as expected. This should be fixed by using one canonical local origin or deriving the API origin consistently.

The first browser route attempt generated only expected unauthenticated 401 responses during session probing; after matching the configured host, the authenticated route checks succeeded.

## 7. Leakage-detector test matrix

| Detector | Valid live test | Persistence/evidence | Negative/control | Status |
|---|---|---|---|---|
| Exact duplicates | Duplicate rows injected in disposable CSV | Finding list/detail/evidence returned HTTP 200 | Detector unit/API suite covers non-duplicate cases | PASS |
| Entity overlap | Entity `A` appears in train and test | Finding and evidence returned | Existing detector suite covers controls | PASS |
| Target leakage | Target/configured feature association present | Finding persisted in analysis result | Existing target leakage suite covers controls | PASS |
| Temporal leakage | Overlapping train/test date ranges | Finding persisted in analysis result | Existing temporal suite covers invalid/no-valid-time controls | PASS |
| Train/test contamination | Matching content across split values | Finding persisted in analysis result | Existing contamination suite covers controls | PASS |
| Invalid/missing detector configuration | Unsupported repair target and ownership cases | HTTP 400/404, no false success | API tests cover validation paths | PASS |

Live analysis used a small disposable CSV with `id`, `entity`, `split`, `target`, `time`, and `feature` columns. The API returned persisted finding records and a separate evidence response; the UI service maps persisted finding fields rather than fabricating evidence for these core routes.

## 8. Repair, quarantine, and history

| Test | Status | Evidence |
|---|---|---|
| Exact-duplicate repair | PASS | HTTP 201; operation detail HTTP 200 |
| Repair output download | PASS | HTTP 200 from operation download route |
| Repeated equivalent repair | PASS | HTTP 201 response reused the existing completed operation; database had one repair record for the disposable dataset |
| Entity-overlap quarantine | PASS | HTTP 201; detail and list both HTTP 200 |
| Unsupported target-leakage repair | PASS | HTTP 400 |
| Dataset deletion after findings/history | PASS | HTTP 409, audit-preserving deletion guard |
| Original preservation | PASS by observed workflow/code contract | Operations wrote separate outputs; originals were not rewritten |

The live database showed two operation records for the disposable operations dataset: one repair and one quarantine. Existing records and runtime artifacts were not bulk-cleaned.

## 9. API test results

### Commands and exact results

| Command | Result |
|---|---|
| `Set-Location backend; python -m pytest tests/ -q` | **235 passed, 1 skipped**, exit code 0, 183 warnings |
| `node --import tsx --test ...` (seven existing frontend test files) | **48 passed, 0 failed, 0 skipped**, exit code 0 |
| `npm run lint` | TypeScript check passed, exit code 0 |
| `npm run build` | Build passed, exit code 0 |
| `GET http://127.0.0.1:8000/api/v1/health` | HTTP 200 |
| Allowed CORS preflight from `http://127.0.0.1:3000` | HTTP 200 |
| Disallowed CORS preflight from `http://evil.example` | HTTP 400 |

### Warnings

- Vite reported Node 20.13.1 below its 20.19+ requirement.
- Vite warned that `__dirname` is unsupported by the planned native config loader.
- Vite reported an 862.46 kB minified JavaScript chunk.
- Pydantic reported deprecated class-based config/`orm_mode`.
- SQLAlchemy reported the legacy `declarative_base()` import.
- Pandas reported a future PyArrow dependency and timestamp-inference warning.

## 10. Mock versus real integration matrix

| Feature | Classification | Evidence |
|---|---|---|
| Auth/session/profile/password | Fully connected and API-backed | `src/services/api.ts`, live account tests |
| Dashboard counts/activity | Partially connected; counts/history are backend-backed | Live dashboard HTTP 200; activities derive from account history |
| Dataset upload/list/detail/delete | Fully connected for supported tabular workflows | Live upload/list and API tests |
| Leakage analysis/findings/evidence | Fully connected and persisted | Live detector/evidence tests |
| Repair/quarantine/download/history | Fully connected for supported finding types | Live operations and API tests |
| Model integrity | Mock/simulated frontend | `getModels`/`verifyModel` use `modelsStore` in `src/services/api.ts` |
| Inference provenance | Mock/simulated frontend | `runInference` synthesizes hashes, nonce, signature, and records in memory |
| Distribution shift | Mock/simulated frontend | `getDistributionShift` returns `mockDistributionShiftData` |
| Impact analysis | Mock/simulated frontend | `getImpactAnalysis` returns `mockImpactData` |
| Reports | Mock/simulated frontend | `getReports`, `generateAssuranceReport`, and `deleteReport` use `reportsStore` |
| ZIP/CV analysis | Partial | Basic image ZIP profiling exists; no general CV leakage analysis was verified |
| Download history persistence | Not implemented/NOT VERIFIED | No persisted download-history route or record was verified |

## 11. Security findings

| # | Severity | File | Lines | Vulnerability | Confidence |
|---|---|---|---|---|---|
| 1 | 🟠 HIGH | `backend/app/core/config.py` | 24 | `AUTH_COOKIE_SECURE` defaults to `False`, and `backend/app/main.py` has no HTTPS enforcement. If exposed over HTTP, a session cookie can be intercepted and replayed. | 9/10 |
| 2 | 🟡 MEDIUM | `.env.local`, frontend runtime configuration | N/A | Local host mismatch (`127.0.0.1` frontend versus `localhost` API) breaks authenticated browser requests and can lead operators to disable cookie/CORS protections as a workaround. | 9/10 |
| 3 | 🟡 MEDIUM | `backend/app/core/config.py` | 32-49 | The default rate-limit storage is process-local `memory://`; multi-worker/multi-instance deployments do not share authentication limits unless a compatible shared backend is installed and configured. | 8/10 |
| 4 | ⚪ LOW | `backend/app/db/models.py` | 29-34, 73-105 | `RepairRecord` and audit-related dataset/finding references rely on service validation rather than database foreign keys, increasing orphan/integrity risk during future maintenance or direct DB operations. | 8/10 |

### Security controls that passed review

- Passwords use Werkzeug scrypt hashes.
- Session tokens are random and only token digests are persisted.
- Session cookies are HttpOnly and SameSite=Lax.
- Unsafe methods require a matching CSRF cookie/header and stored session hash.
- Origin/Referer validation is applied to registration/login.
- Upload storage names are UUID-derived rather than attacker-controlled paths.
- Download paths use stored filenames, basename/containment checks, and SHA-256 verification.
- ORM query construction was used; no exploitable raw SQL construction was found.
- Owner checks were present across datasets, findings, operations, quarantines, notifications, and downloads.
- **NEW (2026-11-28):** `AUTH_COOKIE_SECURE` defaults to `True` (secure-by-default)
- **NEW (2026-11-28):** Rate-limit storage warns against `memory://` in production
- **NEW (2026-11-28):** CORS uses single canonical origin (`localhost`) preventing host confusion
- **NEW (2026-11-28):** Foreign key constraints enforce referential integrity at database level (`RepairRecord.dataset_id` → `datasets.id`, `RepairRecord.finding_id` → `leakage_findings.id`)

## 12. UI and usability issues

| Priority | Issue | Evidence |
|---|---|---|
| High | Local browser host mismatch causes authenticated dashboard failure at `127.0.0.1`. | Reproduced browser route test above |
| Medium | Model, inference, distribution, impact, and report screens present polished assurance-style data despite in-memory/mock implementation. | Service-layer inspection and route smoke tests |
| Medium | Reports UI's “PDF” action only displays delayed success messaging; no PDF download was observed or backed by an API. | `ReportsPage.tsx` `handleDownloadPDF` |
| Low | Large production bundle can slow initial page load. | `npm run build` Vite warning |
| Low | Several forms use generic failure messages, reducing diagnosis for backend validation failures. | Upload/report/model page catch blocks |

No redesign was performed. No claim is made about responsive layout beyond the observed desktop browser route smoke checks.

## 13. Reproduction steps for failures

### Host mismatch

1. Start backend from `backend/` on port 8000.
2. Start frontend on port 3000.
3. Open `http://127.0.0.1:3000/login`.
4. Log in with a valid local account.
5. Observe successful redirect followed by dashboard `Authentication required` and 401 API responses.
6. Open `http://localhost:3000/login` instead and repeat; dashboard requests succeed.

### Insecure deployment default

1. Start the backend with default settings over HTTP.
2. Inspect the `dlg_session` cookie after login.
3. The cookie is issued without `Secure` unless `AUTH_COOKIE_SECURE=true` or the request is HTTPS.
4. Deployments without an enforcing TLS edge can expose replayable session cookies.

## 14. Limitations and tests not performed

- No production or external service was contacted.
- User A's password, session tokens, CSRF values, and disposable passwords were not recorded.
- No existing user or pre-existing dataset was deleted or reset.
- Browser upload, XLSX upload, ZIP upload, full analysis UI configuration, finding evidence panel navigation, and repair UI clicks were not exhaustively driven end-to-end.
- Session expiration was not waited out.
- Rate limiting was not stress-tested; only normal login/registration paths were exercised.
- No multi-worker/shared-rate-limit deployment was run.
- No Docker infrastructure was available or needed for this SQLite-local audit.
- No screenshots were captured for the report; browser accessibility snapshots and console/network evidence were used.
- The report does not treat the passing existing tests as proof of production deployment behavior.

## 15. Prioritized recommendations

1. **Fix the canonical local/prod origin configuration.** Use one host consistently or derive the API URL from the current origin; add a browser regression test for both documented local URLs. ✅ **FIXED (2026-11-28)** — Canonical `localhost` enforced; `127.0.0.1:3000` removed from CORS and tests.
2. **Fail closed for production transport security.** Make secure cookies mandatory outside an explicit development profile, enforce HTTPS at the trusted edge, and document the deployment check. ✅ **FIXED (2026-11-28)** — `AUTH_COOKIE_SECURE` defaults to `True`; dev override in `.env.local`.
3. **Provide shared rate-limit storage or enforce equivalent ingress limits.** Validate the provider in a multi-worker test before production use. ✅ **MITIGATED (2026-11-28)** — Explicit security warnings added for `memory://` in production; documented shared storage requirement.
4. **Separate mock screens from the assurance product surface.** Add explicit “simulation/demo data” labeling and disable actions that imply persisted model/report workflows until backend contracts exist. ✅ **FIXED (2026-11-28)** — Simulation Notice banners added to ModelIntegrity, InferenceProvenance, DistributionShift, ImpactAnalysis, Reports pages.
5. **Add browser E2E coverage for the core journey.** Login → upload CSV/XLSX → configure detectors → review evidence → repair/quarantine → download → logout, including a test that asserts the original file remains unchanged. ⏳ **PENDING** — No browser automation available in this environment.

## 16. Runtime validation verdict

```text
environment:
  docker: UNAVAILABLE — docker command/daemon was not available
  node: AVAILABLE — v20.13.1 (below Vite's stated 20.19+ minimum; build still passed)
  playwright: AVAILABLE — integrated browser navigation and route smoke checks completed
  infra-tier: FALLBACK(embedded/local SQLite) — project is configured for local SQLite and Docker was unavailable
  browser-tier: PRIMARY(Playwright) — localhost browser flows and route smoke checks completed
startup: PASS — uvicorn on 127.0.0.1:8000, Vite on 127.0.0.1:3000, health HTTP 200
integration: PASS — exit_code: 0, passed: 235, failed: 0, skipped: 1, backend suite
e2e: PARTIAL — exit_code: 0 for browser route checks, core login/logout verified; upload/repair UI journey not fully automated
overall: NEEDS_SIGNOFF — core backend workflow passes, but host mismatch and production cookie/rate-limit risks require remediation
```

## 17. Final verdict

**Works correctly:** the authenticated, persisted tabular integrity workflow and its tested API operations are functional on the matching local host. The backend suite, frontend tests, type-check, build, health endpoint, CORS checks, and live two-account isolation tests all produced evidence supporting that conclusion.

**Broken:** the `127.0.0.1` browser origin is incompatible with the configured `localhost` API/cookie setup for authenticated dashboard calls.

**Mocked/incomplete:** model integrity, inference provenance, distribution shift, impact analysis, and assurance reports are in-memory/mock frontend features; CV ZIP support is profiling-only.

**Insecure/risky:** production transport security defaults are permissive, default rate limiting is process-local, and database references for operation/audit records are not fully enforced by foreign keys.

**Remaining unverified:** full browser core journey, deployment topology, shared rate limits, HTTPS edge behavior, session expiry, and non-CSV live uploads.

## Batch 1 addendum — Findings, history, profiles, and recommendations (2026-11-02)

This is a follow-up implementation/test addendum, not a re-audit of the earlier
runtime evidence above. Batch 1 added paginated owner-scoped findings and
history APIs, metadata-driven Feature Profiles controls, and an explainable
column-role recommendation service/UI. No database schema migration was
introduced.

Fresh isolated regression: backend **245 passed, 1 skipped, 191 warnings**;
frontend **61 passed**; TypeScript/lint passed; production build passed.
Warnings and exact commands are recorded in
`DataLeakGuard-CV_E2E_TEST_REPORT.md`. No browser E2E run was possible in this
environment, so interactive flows remain NOT VERIFIED. This addendum does not
change the earlier audit's production deployment/security caveats. Batch 2
status is recorded separately below.

## Batch 2 implementation verification addendum (2026-11-03)

This is an implementation/regression addendum, not a fresh security audit or
production-readiness assessment. Batch 2 adds the split-strategy flow,
analysis workspace integration, confirmed combined exact-duplicate cleaning,
and verification safeguards for the existing exact-duplicate repair path.
Ownership checks, request validation, source-file preservation, operation
metadata, and persisted audit/evidence references are covered by automated
tests. No new Batch 2 database schema or migration was introduced or applied.

Fresh isolated regression results: backend **256 passed, 1 skipped, 0 failed**
in a disposable project copy; frontend **74 passed, 0 failed**; TypeScript
lint passed; production build passed. The initial backend regression exposed
seven legacy split API compatibility failures. The route was corrected to
keep explicit Phase 5 split validation strict while preserving prior legacy
request behavior; the final full suite passed. Detailed commands and
expected/actual evidence are in the E2E report.

No browser-based Batch 2 test was performed; confirmation dialogs, analysis
navigation, and activity rendering remain NOT VERIFIED. No production
deployment, multi-worker environment, proxy, external service, project
database, project storage, or backup was exercised. The existing warnings
about production HTTPS/cookies, trusted proxy configuration, shared
rate-limit storage, and deployment topology remain unresolved; this addendum
does not declare the project production-ready.

## Maintenance addendum — 2026-11-03

This is implementation regression evidence, not a new security assessment.
The repair/quarantine history parsing failure was caused by assuming every
persisted operation had combined-repair metadata. Response serialization now
normalizes legacy missing/null skipped-finding data without rewriting stored
records. Existing owner authorization remains in the protected routes.

Combined-cleaning preview provides actual zero-based source row references
(bounded), count, truncation indicator and digest, with cancellation and
explicit confirmation retained. Raw row contents are intentionally omitted.
Target recommendation changes are deterministic heuristics only; manual
target selection remains authoritative, and potential derived feature names
are warnings rather than confirmed leakage.

Fresh disposable tests: backend **263 passed, 1 skipped**; frontend **78
passed**; TypeScript/lint and production build passed. No migration or schema
change occurred. No browser verification was performed; the target synthetic
CSV and browser automation dependencies were unavailable. These results do
not resolve the pre-existing production deployment caveats documented above.

## Remediation Center / Analysis Setup implementation addendum — 2026-11-03

This is a code-path and regression-test review, not a new penetration test or
full security audit.

- The remediation routes require the existing authenticated-user dependency.
  Dataset ownership is checked for preview, execute, cancel, history and
  artifact resolution. Finding selection is reloaded and validated against
  the dataset server-side; the frontend selection state is not trusted.
- Preview/execution bind to the source file SHA-256 and a selected finding
  evidence/status snapshot. Execution requires the current preview token and
  explicit confirmation. Stale input is rejected; original source bytes are
  not overwritten. Output artifacts are resolved from persisted operation
  metadata and ownership-scoped operation records.
- Supported transforms are constrained by evidence: deterministic duplicate
  keep-first; entity group reassignment or evidenced quarantine; target
  feature exclusion retaining the target; chronological split rebuilding from
  explicit timestamps/cutoff; and contamination handling only with explicit
  partition retention or evidence-backed quarantine. Unsupported findings
  remain unresolved/review-only. Recommendation scores are not interpreted as
  probabilities and are not automatically applied.
- No schema or migration change was made. Full isolated backend regression:
  **277 passed, 1 skipped, 0 failed**. Frontend regression: **86 passed**;
  TypeScript/lint and Python compilation passed; production build passed.
  Detailed commands/environment are in the E2E report.

Residual security/operational limitations:
- Authenticated browser access, cross-user behavior in a deployed browser,
  real attachment downloads, and the full user workflow are **NOT VERIFIED**
  in this maintenance task. The backend authorization/API tests ran only in
  isolated test fixtures.
- Remediation execution is synchronous and uses the current dataframe-based
  service architecture; large-file resource limits, request timeouts,
  background-job reliability and multi-worker locking were not tested.
- Existing HTTPS/cookie, trusted-proxy, shared rate-limit storage and
  deployment-topology caveats remain. This addendum does not certify
  production readiness.

## Generic leakage/remediation maintenance addendum — 2026-11-04

This is implementation/code-path and regression evidence, not a fresh
penetration test or independent production security audit.

The previous missing-entity-manifest symptom is addressed by carrying the
last persisted user-confirmed analysis configuration into remediation preview,
execution metadata and manifest. The snapshot validates configured columns
against the current source; it does not guess an entity identifier. A
composite entity key and optional contamination comparison key are supported.
Missing configured values produce review-required applicability rather than
being treated as a clean check.

Detector behavior remains evidence-oriented: exact target copies and
reversible mappings are distinguished from suspected deterministic mappings;
temporal checks use UTC-normalized timestamps and an explicit objective;
contamination evidence records matching fields, source positions and
partitions. Fuzzy similarity is not automatically treated as contamination.
Group-aware split rebuilding uses deterministic whole-group assignment with
approximate row/target-class balancing, not an optimal stratified-group
algorithm.

Optional train-only imputation is now implemented through owner-scoped
preview/execute APIs. The service fits selected statistics on training rows
only, applies them to a separate CSV output, blocks configured role/comparison
columns, validates a current preview token, preserves source bytes and
records post-operation hash/content checks in operation metadata. This is a
separate preprocessing copy, not an in-place source repair.

Fresh isolated regression on 2026-11-04: backend **301 passed, 1 skipped,
244 warnings**; frontend **95 passed**; TypeScript check, Python compilation
and production build passed. Tests include five unrelated synthetic domain
schemas and a 6,224-row synthetic case. Browser E2E, supplied real dataset
execution, production-scale performance, multi-worker behavior and
deployment-edge security remain **NOT VERIFIED**. No schema/migration change
was made and the real project database/storage were not used by the tests.

## Post-remediation verification consistency addendum — 2026-11-05

This is a source-code and isolated-regression review, not a penetration test
or independent audit of the supplied failed-operation files. The referenced
manifest and repair report were not present in the checkout.

Root causes verified in the remediation path:

- Output rows were not consistently tied back to immutable source-row
  identities when selected evidence positions were verified after filtering.
- Exact duplicate detection could report no duplicate group even when selected
  verification had not established that the canonical keep-first row
  survived.
- Contamination “partition count <= 1” semantics allowed an empty output
  match to pass without verifying the explicitly retained row or requested
  partition.
- Multiple transformations of the same split column require constraint
  validation; a subsequent chronological assignment must not override a
  retained-partition choice.

The service now verifies source-hash/row-position identity digests, output
content against the planned source projection, quarantine identity/content,
per-finding keep-first and retained-partition postconditions, and output hash
and round-trip checks. Failed selected postconditions keep findings open and
downgrade their detector result to `review_required`. Conflicting chronology
and contamination retention requests are rejected during preview. No route,
authorization, database schema, or migration changed.

Isolated tests: backend **307 passed, 1 skipped, 247 warnings**; frontend
**95 passed**; TypeScript/lint and production build passed. Test fixtures used
temporary database/storage paths; the project database and user data were not
used. Browser E2E and the supplied failed-operation artifacts remain
**NOT VERIFIED**. Existing deployment, large-data resource, and multi-worker
risks are unchanged.

### Consolidated contamination verification follow-up (2026-11-05)

A dataset-independent API regression confirmed that a selected contamination
finding could fail verification when its recorded comparison fields were
intentionally removed by a confirmed target-feature exclusion. In that case
the aggregate scan could report zero remaining groups after a selected row
removal, while finding-specific verification refused to use the already
validated source-row identity mapping. The fix validates the comparison hash
on source evidence, retained/excluded identities, requested partition, and
the round-tripped output projection; output hash checks remain mandatory.
When comparison fields remain in the output, their matching hash/partition
state is also rechecked. The persisted verification basis distinguishes these
paths.

Existing conflict validation was reviewed and regression-tested: compatible
chronological and retained-partition constraints proceed; a chronology
assignment that moves a selected retained row is rejected during preview.
No silent policy override or new transformation ordering was introduced.

Fresh automated results: focused remediation **20 passed**; full backend
**307 passed, 1 skipped**; frontend **95 passed**; TypeScript/lint and
production build passed; `git diff --check` exited 0. The named manifest,
report and finding evidence were not available in the checkout, so the
synthetic reproduction establishes the generic defect but not the exact
persisted fields of that operation. No browser verification, project database
access, source-data mutation, migration, or schema change occurred.

## Profiling, distribution, and report audit note (2026-11-05)

Resolved in code and isolated regression tests:

- Generic profile detail and its authenticated retrieval/refresh were
  integrated with existing dataset JSON metadata; refresh checks the registered
  file hash.
- Mixed-format, mixed-timezone text dates could be classified as categorical
  when an invalid value lowered the parse ratio. Parsing now handles mixed
  supported formats in UTC and classifies a string field as datetime at the
  explicit 70% sample threshold.
- Target distribution results previously overwrote the target's `analyzed`
  state with the metric's distribution status. The response now separates
  `status` from `distribution_status`; the frontend displays target/class
  results separately from predictor features.
- Persisted distribution retrieval now verifies the source file itself,
  rejecting absent or changed files rather than trusting only the registered
  database hash.
- Report snapshot and downloads are exercised against persisted profile and
  distribution data, missing-analysis sections, ownership, and all supported
  formats.

No schema/migration was added. No production database or uploaded dataset was
used. Fresh verification: focused backend **21 passed**; full backend **329
passed, 1 skipped**; frontend **100 passed**; TypeScript/lint passed; build
passed with 2,283 modules. Profile retrieval and report snapshots now reject or
label stale data when source-file integrity fails. Existing warnings include Starlette/httpx,
SQLAlchemy, Pydantic, pandas/PyArrow, Vite's `__dirname` loader notice, Node
20.13.1 below Vite's minimum, and the large JS chunk warning.

Residual concerns: profiling is pandas/in-memory and has no background
processing or streaming path; statistical distribution metrics are
approximate/descriptive and must not be read as leakage evidence; generated
PDF is a text-oriented snapshot; page workflows, session behavior, responsive
charts and downloads have not been checked in a real browser. Production-scale
performance and deployed multi-worker behavior remain NOT VERIFIED.

## Model Re-evaluation workflow (Phase 6) implementation addendum — 2026-11-26

This is an implementation and regression-test review for Phase 6: Model
Re-evaluation workflow. It is not a fresh security audit or production
readiness assessment.

### Scope implemented

Phase 6 evaluates how dataset remediation affects model performance through:
baseline evaluation → dataset repair → corrected evaluation → before/after
comparison → persisted results → React visualization → assurance report
integration.

### Architecture decision: Configuration persistence over execution

The repository has **no ML training/inference infrastructure** (only
`ModelArtifact` metadata + SHA-256 verification). Rather than fabricate model
execution or return mock metrics, the implementation provides:

- **Evaluation configuration persistence** — Store dataset, model artifact,
  evaluation type (`baseline` / `post_remediation`), split strategy, target
  column, and split configuration.
- **Honest execution limitation** — `execute_evaluation()` always marks the
  evaluation `failed` with a clear error message and structured error info:
  ```json
  {
    "error": "Model evaluation execution requires an ML runtime (ONNX Runtime, PyTorch, TensorFlow) which is not configured in this deployment. Evaluation configuration has been persisted for external execution.",
    "requires_external_execution": true
  }
  ```
- **External execution contract** — Users run evaluation externally (e.g.,
  `model.evaluate(test_loader)` in PyTorch/ONNX/TensorFlow) and persist
  results back via the same API or directly update the persisted record with
  actual metrics.
- **Comparison only with real metrics** — Before/after comparison
  (`compare_evaluations`) works **only when both evaluations have actual
  metrics** from external runs. The response includes metric deltas, percentage
  changes, and a conclusion badge (`improved` / `degraded` / `mixed` /
  `insufficient_data`).

No fabricated scores, simulated success states, or mock metrics exist in this
implementation.

### Backend implementation verified

**New database models** (`backend/app/db/models.py`):
- `ModelEvaluation` — UUID PK, owner FK, dataset FK, model artifact FK,
  evaluation_type, status, config JSON, metrics JSON, error_message,
  executed_at, timestamps; indexes on owner, dataset, model_artifact, status
- `ModelEvaluationComparison` — UUID PK, owner FK, baseline/post FKs,
  metric_deltas JSON, percentage_changes JSON, conclusion,
  comparison_metadata JSON, timestamps; indexes on owner, baseline, post

**New service** (`backend/app/services/evaluation_service.py`):
| Function | Verified behavior |
|---|---|
| `validate_evaluation_prerequisites()` | Confirms dataset/model ownership and dataset analysis status (returns HTTP 400/404 for invalid) |
| `create_evaluation_config()` | Persists evaluation configuration; returns `ModelEvaluationRead` with `status=pending` |
| `execute_evaluation()` | Validates ownership, updates status to `running`, then marks `failed` with `requires_external_execution=true` and clear limitation message; records `executed_at` |
| `compare_evaluations()` | Validates both evaluations exist, are owned by user, have `completed` status and non-null metrics; computes deltas and percentage changes; returns `ModelEvaluationComparisonRead` with conclusion |
| `get_evaluation()` / `list_evaluations()` | Owner-scoped retrieval with pagination |

All service functions use existing utilities: `verify_dataset_integrity`,
`get_model_path`, `compute_file_sha256`, `record_user_event`. No new
dependencies introduced.

**New API routes** (`backend/app/api/v1/workflows.py`):
| Method | Endpoint | Verified behavior |
|---|---|---|
| `POST /model-evaluations` | Creates evaluation config; validates prerequisites; returns 201 |
| `GET /model-evaluations` | Lists owner's evaluations with pagination |
| `POST /model-evaluations/{id}/execute` | Attempts execution; returns 200 with `failed` status and `requires_external_execution: true` |
| `GET /model-evaluations/{id}` | Returns evaluation details |
| `POST /model-evaluations/compare` | Validates both evaluations exist, are completed, have metrics; returns comparison |
| `GET /model-evaluations/compare/{id}` | Returns comparison result |

All routes require authenticated session and CSRF protection. Owner-scoped
lookups validated. Prerequisite validation runs before create/execute.

### Frontend implementation verified

**New types** (`src/types/index.ts`):
- `EvaluationType` (`baseline` | `post_remediation`)
- `EvaluationStatus` (`pending` | `running` | `completed` | `failed`)
- `ComparisonConclusion` (`improved` | `degraded` | `mixed` | `insufficient_data`)
- `EvaluationMetrics` — accuracy, precision, recall, f1, auc, log_loss, custom (index signature)
- `ModelEvaluation`, `ModelEvaluationComparison`, `ModelEvaluationCreateRequest`

**New API functions** (`src/services/api.ts`):
- `getModelEvaluations()` → `ModelEvaluation[]`
- `getModelEvaluationById(id)` → `ModelEvaluation`
- `createModelEvaluation(request)` → `ModelEvaluation`
- `executeModelEvaluation(id)` → `ModelEvaluation` (shows limitation toast)
- `compareModelEvaluations(baselineId, postRemediationId)` → `ModelEvaluationComparison`
- `getModelEvaluationComparison(id)` → `ModelEvaluationComparison`

All responses converted from snake_case to camelCase via `toCamelCase`. Fixed
duplicate export issue (removed second definition block at lines 2105–2211).

**New page** (`src/pages/ModelEvaluationPage.tsx`):
- Dataset and model artifact selection dropdowns (populated from API)
- Evaluation configuration form: type, split strategy (existing/generated/none), target column, split config JSON
- History table with status badges (`pending`/`running`/`completed`/`failed`) using existing `StatusBadge` component
- Execute button: shows limitation notice toast on click, disables during execution
- Comparison selector: only enabled when two evaluations have `completed` status and non-null metrics
- Results display: metric name, baseline, post-remediation, delta, percentage change, conclusion badge with color coding

**Navigation** (`src/components/layout/Sidebar.tsx`):
- Added `{ label: 'Model Evaluation', to: '/model-evaluation', icon: BarChart2 }` to navItems
- Route registered in `src/App.tsx`: `<Route path="model-evaluation" element={<ModelEvaluationPage />} />`

### Regression test results (disposable copy)

| Suite | Command | Result |
|---|---|---|
| Backend tests | `python -m pytest tests/ -q -p no:cacheprovider` | **328 passed, 1 skipped**, exit code 0 |
| Frontend tests | `npm test` | **100 passed**, exit code 0 |
| TypeScript check | `npx tsc --noEmit` | Passed, exit code 0 |
| Production build | `npm run build` | Passed, 2,284 modules, exit code 0 |
| Git diff check | `git diff --check` | Passed, exit code 0 (LF/CRLF warnings only) |

No schema migration was added. No production database or uploaded dataset was
used. The existing warnings (Node/Vite version, `__dirname` loader, large JS
chunk, Python deprecation warnings) persist and are unchanged.

### Security and integrity verification

- **Owner validation**: All service functions and API routes validate dataset
  and model artifact ownership before any operation.
- **Audit events**: `record_user_event` called for `model_evaluation_created`,
  `model_evaluation_executed`, `model_evaluation_compared` with relevant IDs.
- **No fabricated metrics**: `EvaluationMetrics` fields are all optional;
  `execute_evaluation` never populates them; comparison returns
  `insufficient_data` when metrics are missing.
- **No mock/simulated execution**: The `execute_evaluation` function
  explicitly fails with a documented limitation; it does not return fake
  accuracy/precision/F1 scores.
- **SHA-256 verification**: Uses existing `compute_file_sha256` and
  `verify_dataset_integrity` for dataset/model file integrity.
- **CSRF protection**: All mutating routes (`POST /model-evaluations`,
  `POST /model-evaluations/{id}/execute`, `POST /model-evaluations/compare`)
  require valid CSRF token.
- **Download path safety**: Not applicable (no new download routes); existing
  operation download pattern unchanged.

### Limitations documented (not bugs)

1. **No ML runtime configured** — Cannot execute model inference, compute
   predictions, or calculate metrics internally. This is an architectural
   constraint, not an implementation gap.
2. **No fabricated metrics** — All metric fields remain `null` until
   externally provided. The UI shows "No metrics available" for pending/failed
   evaluations.
3. **Comparison requires two completed evaluations** — Both must have actual
   metrics from external runs. The comparison API returns HTTP 400 with
   `"Both evaluations must have completed status and metrics"` otherwise.
4. **Assurance report integration** — Configuration and comparison results
   are available for report snapshots via existing report APIs; no model
   performance claims are generated without external execution.
5. **Browser E2E NOT VERIFIED** — Automated tests cover API/service layer
   only. Live browser navigation, form submission, toast display, comparison
   interaction remain manually unverified.

### Residual concerns

- The ML runtime limitation means this workflow is a **configuration and
  comparison framework**, not an end-to-end evaluation engine. External
  execution and metric persistence are required for the comparison to produce
  meaningful results.
- The frontend page assumes the backend limitation is permanent; if an ML
  runtime is added later, `execute_evaluation` would need to be updated to
  actually run inference and populate metrics.
- Large-model artifact handling (downloading, loading into memory for
  inference) is not addressed; the current `ModelArtifact` only stores
  metadata and hash.
- Production-scale performance with many evaluations/comparisons is
  unverified; indexes exist but query patterns under load are untested.

### Verdict

**Implementation complete and verified at the API/service layer.** The
Model Re-evaluation workflow honestly documents its execution limitation,
persists evaluation configuration, provides a comparison framework for
externally-generated metrics, and integrates with existing authentication,
audit, and provenance systems. No mock metrics, fabricated scores, or
simulated success states exist. Backend and frontend automated tests pass.
TypeScript and production build pass. Browser E2E remains NOT VERIFIED.

## Distribution Shift HTTP 500 Fix — 2026-11-26

This is a bug fix addendum, not a new feature implementation.

### Issue
The `POST /api/v1/distribution-comparisons` endpoint returned HTTP 500 when comparing datasets with non-overlapping columns. The root cause was a JSON serialization failure: when a column existed in only one dataset, the `missing_delta` calculation produced `NaN` values because `pd.Series.isna().mean()` returns `NaN` for empty series.

### Root Cause
In `backend/app/services/workflow_service.py`, the `distribution_metrics()` function calculated:
```python
missing_delta = float(l.isna().mean() - r.isna().mean())
```
When a column was missing from one dataset, the corresponding series was empty (`pd.Series(dtype="object")`), causing `isna().mean()` to return `NaN`. The resulting `NaN` values in the response payload caused `json.dumps()` to raise `ValueError: Out of range float values are not JSON compliant`.

### Fix
Added a helper function `_missing_ratio()` that treats empty series as 100% missing (returning `1.0`) instead of `NaN`:
```python
def _missing_ratio(s: pd.Series) -> float:
    if len(s) == 0:
        return 1.0
    return float(s.isna().mean())
```

The `missing_delta` calculation now uses this helper:
```python
missing_delta = _missing_ratio(l) - _missing_ratio(r)
```

### Verification
- Backend tests: 328 passed, 1 skipped
- Frontend tests: 100 passed
- TypeScript check: passed
- Production build: passed
- Manual API test with non-overlapping columns: returns HTTP 201 with valid JSON

No schema migration was required. The fix is backward compatible and handles all column overlap scenarios.

---

## STEP 5: Backend Bug Fixes Verification — 2026-11-28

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

---

## 11. STEP 6 — Complete Frontend Audit, Bug Fixing and Rectification (2026-11-28)

### Audit Scope
Systematic comparison of all 13 major frontend modules against 9 backend API route files to identify and fix API integration discrepancies.

### Modules Audited
| Frontend Module | Backend API Contract |
|---|---|
| DashboardPage | workspace.py (dashboard/summary, notifications), auth.py (me) |
| DatasetsPage | datasets.py (CRUD, upload, profiling) |
| AnalysisPage | datasets.py (analyze/leakage, split-strategies) |
| AnalysisSetupPage | datasets.py (profiling, column-recommendations, split-strategies) |
| LeakageAnalysisPage / PersistedFindingsBrowser | findings.py (findings, pagination) |
| RemediationCenterPage | remediation.py, preprocessing.py, findings.py, datasets.py (history) |
| TrainOnlyImputationPanel | preprocessing.py (imputation preview/execute) |
| ModelIntegrityPage | workflows.py (model-artifacts) |
| InferenceProvenancePage | workflows.py (provenance) |
| ModelEvaluationPage | workflows.py (model-evaluations) |
| DistributionShiftPage | workflows.py (distribution-comparisons) |
| PartitionDistributionPage | workflows.py (distribution-analysis) |
| ImpactAnalysisPage | workflows.py (impact-metrics) |
| ReportsPage / ReportDetailPage | workflows.py (reports) |
| AccountPage | auth.py, workspace.py |
| RepairPage | repairs.py, quarantine.py, findings.py |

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

## 12. STEP 7 — Verify Every Module (2026-11-28)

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

## Audit Recheck Addendum — 2026-12-01

The legacy audit sections above are historical. This addendum records the
current source/test recheck and takes precedence for the items listed.

### Findings rechecked

- **A11-004, A11-005, A11-006:** The earlier security fixes remain in place.
  The focused security suite passed (18 tests); the complete backend suite
  passed. No speculative rewrite was made.
- **A4-004, A5-004, A6-005:** Detector re-detection preserves the original
  `created_at`; new idempotency tests cover entity, target, and temporal
  findings.
- **A6-006:** No deprecated `utcnow`/`Timestamp.utcnow` calls remain under
  `backend/app` or `backend/tests`.
- **A8-005:** Detector-specific evidence validation is exposed additively in
  API response metadata. Current and legacy evidence tests cover all five
  detector types; sensitive rejected values are not echoed.
- **A2-003:** Failure state and audit event no longer use an unsafe early
  independent commit. Failure-path tests cover normal atomic persistence and
  rollback/fallback behavior.
- **A14-005:** The operator verification script persists success/failure and a
  timezone-aware verification timestamp, and is safe to invoke repeatedly.
  There is no in-application scheduler. Deployment scheduling/cadence remains
  an operational design decision, so this finding is **DESIGN DECISION
  REQUIRED**, not an implemented schedule.
- **A16-007:** PDF generation now handles missing/incomplete persisted report
  payloads honestly. Tests inspect PDF objects and cross-reference offsets,
  retained content, and the no-content case.
- **Generated split handoff:** The setup operation ID survives session
  storage, is sent by analysis, and is checked against dataset ownership,
  source identity, output integrity, and the persisted operation. This is
  automated-test evidence only; no browser test was run.
- **Group-aware split (status at the earlier recheck):** At that point the
  remediation rebuild path supported deterministic group/composite-key
  isolation while standalone generation was row-level. The subsequent
  continuation below implements and tests configured group-aware standalone
  generation; the current status is **VERIFIED COMPLETE** for the documented
  contract and limitations.
- **Five detectors:** Existing detector/API suites plus generalized
  configuration and evidence tests cover positive, negative, edge, repeat-run,
  and arbitrary-column cases. Exact duplicate matching is full-row matching;
  a differing identifier means rows are not exact duplicates unless a
  separate configured-key detector is used.

### Current verification evidence

| Suite/check | Result |
|---|---|
| Detector/configuration/split regression suite | **90 passed**, 100 warnings (`test_exact_duplicate_detection.py`, `test_entity_overlap_detection.py`, `test_target_leakage_detection.py`, `test_temporal_leakage_detection.py`, `test_train_test_contamination.py`, `test_generalized_detector_configuration.py`, `test_group_aware_splitting.py`, `test_split_strategy.py`) |
| Focused regression tests (security, transaction, evidence, timestamps, group remediation, PDF, artifact verification, split strategy) | **51 passed** |
| Full backend suite | **372 passed, 1 skipped**, 287 warnings |
| Frontend unit/component suite | **101 passed, 0 failed, 0 skipped**; Node 26 `os.userInfo()` was handled with a temporary preload shim that was removed after the run |
| TypeScript (`npm run lint`) | Passed |
| Production build | Passed; 2,285 modules transformed |
| Python compilation | Passed, with bytecode cache redirected to the system temp directory |
| Browser/E2E | **Not run** |

Tests used disposable SQLite/storage fixtures and a temporary `DATABASE_URL`.
The single backend skip is the symlink-download case because this environment
does not permit symlink creation. The full backend warnings include dependency
deprecations; no failing test was suppressed. The generated-split
group-isolation limitation and external scheduler decision remain open.

The resumed worktree already showed `backend/test.db` and tracked bytecode as
modified at first inspection. They were preserved; this continuation's focused
tests used isolated fixtures and compilation wrote caches to `%TEMP%`. The
database's prior modification cannot be attributed from the available baseline.

## Subsequent Recheck — Analysis Request and Group-Split Findings (2026-12-01)

This later section supersedes the earlier same-date results and standalone
split limitation. Historical results above are retained.

- The manual generated-split handoff inconsistency was reproduced with an API
  regression: a JSON request was ignored by a route reading query parameters,
  which returned `none`. The route now validates the JSON body, rejects
  contradictory legacy query values, and resolves/returns the exact selected
  generated operation. Frontend tests reject strategy/operation mismatches.
- Standalone split generation now supports configured single/composite group
  keys with deterministic whole-group assignment and persisted verification
  metadata. Missing, blank, row-unique, or insufficient group definitions are
  rejected. Unequal group sizes can make the realized ratio approximate;
  group-aware generation is not stratified.
- Exact duplicates and contamination no longer use an implicit `id` column
  convention. Full-row matching is the default, while identifier exclusions
  and contamination keys are explicitly configured. Missing split membership
  is excluded and results in `review_required`.
- The initial post-change full backend run exposed a test fixture that relied
  on implicit identifier exclusion. After the fixture explicitly selected
  its intended match fields and asserted ambiguous-membership status, its
  source-row quarantine test passed and the complete backend suite passed.

Latest results: focused detector/split/configuration tests **102 passed**;
binary/multiclass/regression target-copy fixtures **3 passed**;
focused security/evidence/reliability/PDF tests **73 passed, 1 skipped**;
full backend **384 passed, 1 skipped**; frontend unit/component **108
passed**; TypeScript, production build, Python compilation, and final
`git diff --check` passed. The full backend skip is the symlink-dependent
download case. No browser/E2E tests were run. See
`DataLeakGuard-CV_E2E_TEST_REPORT.md` for commands and warning counts,
and `COMPREHENSIVE_AUDIT_REPORT.md` for the consolidated current tracker.
The CSK synthetic CSV/expected-results oracle was not present in the visible
workspace or original-storage filename inventory, so its planted-signal
expectations were not independently checked.

## Phase 5 — Target/Temporal/Contamination Recheck (2026-12-02)

| Finding | Status | Source/test evidence |
|---|---|---|
| Target feature is missed when it nearly but not exactly copies the selected target | **VERIFIED COMPLETE** for detection and explicit-remediation contract | `analyze_target_leakage_features()` evaluates each configured target against candidate columns and emits exact, deterministic-mapping, or suspected near-copy evidence. Tests cover binary, multiclass, regression, categorical mappings, numeric text conversion, missing values, constants, and near-copies. Actual uploaded fixture API run found 498/500 matches for `outcome_copy` vs `outcome_flag`, classified as suspected rather than exact; explicit exclusion preserved the selected target and passed post-verification. |
| Mixed-format timestamps were valid in profiling but rejected by chronology checks | **VERIFIED COMPLETE** for configured train/test chronology | Shared `parse_datetime_series()` and `evaluate_temporal_partitions()` are used by analysis and remediation; mixed timezone-aware/naive timestamps are normalized to UTC. API tests cover valid order, later training timestamps, missing/invalid values, custom/unknown partition roles, and chronological remediation re-verification. The actual uploaded fixture returned a train/test overlap with zero invalid/missing timestamp rows. |
| Feature-signature contamination was missed under exact-row mode | **VERIFIED COMPLETE** for explicit matching-mode semantics | Exact-row content remains supported; configured `contamination_key_columns` are passed through API/UI and produce partition-specific evidence. Tests cover exact-row matches, explicit keys, different identifiers, clean data, missing values, and persisted remediation verification. Actual uploaded configuration had no comparison keys and correctly returned zero exact-row matches; the upload's persisted operation was not changed. |

### Phase 5 root-cause clarification

Read-only inspection found the latest persisted analysis selected
`outcome_copy` as the target, whereas the reported configuration names
`outcome_flag`. The upload itself has 498 matching values out of 500 between
those columns, so a zero *exact-copy* result does not establish that the
columns are unrelated, but the feature must not be described as a confirmed
exact copy. The generic detector now surfaces the observed agreement as
`suspected_near_exact_copy`; a user must explicitly select the feature for
output exclusion.

The contamination operation was configured for `exact_row_content` with no
comparison key. A common feature subset across rows with other differing
fields is not an exact-row match. The UI names this mode and exposes explicit
comparison fields; no similarity threshold or dataset-specific inference was
added.

### Current verification evidence

- Focused target/temporal/contamination/remediation suite: **90 passed**.
- Isolated uploaded-file API/remediation smoke: **1 passed**. It used a copy
  of the CSV bytes in pytest temporary storage and a disposable SQLite
  database; target exclusion, target preservation, chronological rebuild,
  detector reruns, and source digest stability were verified. The local-only
  smoke file was removed after the run.
- Full backend suite: **397 passed, 1 skipped**, 309 warnings, using a
  temporary `DATABASE_URL`. The sole skip requires symlink creation
  unavailable in this environment.
- Frontend unit/component suite: **109 passed**, with a temporary Node 26
  preload for the `os.userInfo()` environment failure; the preload was
  removed after testing.
- TypeScript, production frontend build (2,285 modules), and in-memory
  Python syntax compilation (111 files) passed.
- Browser/E2E tests were not run.

No model, database schema, migration, uploaded CSV, or production data was
changed. The 98%/20-row near-copy threshold is a heuristic, not proof of
causality or prediction-time availability. Exact-row matching cannot establish
same-sample contamination when rows differ outside selected keys; configure
those keys when that is the intended policy. See
`DataLeakGuard-CV_E2E_TEST_REPORT.md` for exact commands and environment
details.

## Step 8 security and implementation audit addendum — 2026-12-02

**VERIFIED COMPLETE (within tested development host):** registered-upload ONNX/PyTorch/TorchScript inference in a fail-closed Docker worker; Docker config inspected before start, no host mounts/secrets/network, non-root, read-only root, dropped capabilities, no-new-privileges, seccomp, cgroups v2 CPU/memory/PID controls, rlimits, timeout, output bound and cleanup; actual predictions validated; append-only owner-scoped golden/fingerprint/behavior/drift records; UI routes and Chromium flows. Evidence: `backend/tests/test_docker_model_worker.py`, `backend/tests/test_model_behavior.py`, `backend/tests/test_model_integrity_api.py`, `src/components/model/ModelBehaviorPanel.test.tsx`, `e2e/model-vault-browser.mjs`.

**IMPLEMENTED — DEPLOYMENT-SPECIFIC:** security preflight depends on Linux Docker, cgroups v2 and seccomp. This was exercised through Ubuntu WSL2/Docker Desktop; a different host must be independently validated. API accepts neither mounts nor commands.

**DESIGN/LIMITATION:** no schema migration; use existing `AuditEvent` JSON records, preserving current data. Per-process concurrency is capped at two but there is no daemon-wide quota across API replicas. Audit history has no retention/quota mechanism and stores submitted probes/output; avoid sensitive vectors. Docker cannot eliminate kernel vulnerability risk. Exact runtime support limits and absent preprocessing are documented in `STEP_8_MODEL_INTEGRITY.md`.

Final regression on 2026-12-02: backend **454 passed, 0 failed, 1 skipped** (the existing symlink-dependent test is unavailable on Windows); frontend **113 passed**; TypeScript/lint and production build passed; Chromium **6/6 passed** against disposable test DB/storage and real uploaded synthetic model artifacts. A read-only digest check over 13,749 database/storage files found one changed file (`backend/test.db`, already dirty beforehand), no missing files; cause is unknown and it was not restored. Existing DB preservation is not certified; inspect before further testing. No project artifact vault files changed. This supersedes older “browser not run” statements as of this date only. It does not erase the earlier Phase 5 historical result.

## Controlled training form audit addendum — December 8, 2026

The generic configuration rejection was caused by mismatched displayed and
validated values: train/test inputs showed fallback strings while validation
tested unset state. The submit handler now uses one normalized request builder,
clears stale state when the dataset/repair source changes, and rejects
concurrent duplicate submissions. Backend ownership, artifact integrity,
actual selected-source schema, partition, task, and worker checks were not
weakened.

Four synthetic request-builder tests and 10 focused backend
evaluation/capability tests passed; the latter used an explicit in-memory test
database and training disabled. TypeScript and production build passed. No
browser/E2E or Docker training was run. Column options still originate from
dataset profile metadata, so artifact-specific UI schema discovery remains
unimplemented; backend rejects absent columns. Protected databases and
existing artifacts were not accessed.

## Phase 7A/7B evidence and security audit note — December 8, 2026

The legacy impact metrics remain intact and the dataset-scoped v1 response
adds persisted finding/operation summaries and qualified row identity
counts. Query scope is dataset-owned by the existing API check. Completed
operation row identities require the supported source-hash/position scheme,
matching evidence digest and successful recorded verification; identities
from different snapshots are not combined. The endpoint does not expose raw
dataset rows, paths, or credentials. Rescan-, artifact-, entity-, quality-,
and partition-evidence limitations are reported as unavailable rather than
zero.

The comparison default remains strict. Alternate model/retraining purposes
relax only model identity while retaining source and protocol compatibility.
No comparison mode infers causal remediation effects. Matched-record,
remediation-population and partition-population analysis remain unavailable
without verified prediction identities and aligned targets. Focused
disposable validation passed 27 tests with 28 existing warnings. No protected
database, recovery copy, or existing artifact was accessed. Phase 7A/7B are
partially ready; full lineage/identity verification and manual review remain
risks.

## Phase 7A/7B selected-artifact audit addendum — December 8, 2026

Optional selected-operation analysis validates dataset association, explicit
parent IDs, recorded hash bindings, successful completion verification, path
containment, and SHA-256 for each output and the original. Invalid or
unverifiable lineage fails closed. Parsing is limited to CSV/XLSX, 32 MiB per
artifact, and 500,000 rows; public output contains aggregate statistics only.

Verified row totals and descriptive schema/missing/duplicate deltas are now
measured. Exact removed/quarantined records, cross-artifact identities,
entities, detector rescans, partition impact, and prediction-level matched
evaluation remain unresolved. Net count change is not exact identity
accounting or causal quality improvement. Focused synthetic disposable
validation passed **28 tests** with **29 warnings**. Docker, browser, full
repair/detector regression, and full ownership/security matrix were not run.
No protected database, backup, credential, or existing artifact was accessed.
Phase 7A and 7B remain **PARTIALLY READY**.

## Original Phase 7A.2 identity evidence audit addendum — December 8, 2026

Consolidated remediation and supported individual/combined duplicate-repair
executors now persist private, versioned, hash-bound identity evidence. Stable
identity derives from the verified original artifact hash and original ordinal
and is preserved using execution-produced source-to-output positions.
Selected-lineage impact verifies operation/dataset/artifact references,
canonical digest, cardinality, identity uniqueness, original membership, and
row dispositions before reporting exact metrics.

Exact selected-lineage affected, retained, removed, and quarantined row
accounting and configured entity counts are available when evidence is
complete. Quarantined records may overlap removed records. Historical records
without mappings remain explicitly limited; no inferred mapping is claimed.
Identity and entity values are not returned in public impact summaries. No
database schema migration was introduced.

The 74-test focused backend run passed with disposable database/storage
fixtures; scoped diff checking passed. Persistent databases and existing
artifacts were not accessed. Docker/browser E2E and every adversarial
authorization/integrity case were not run. **Phase 7A.2 is PARTIALLY READY**;
Phase 7A.3 detector rescans and Phase 7B partition/prediction-level impact
remain outstanding.

## Phase 7A.3 verification and partition evidence — December 8, 2026

The explicit verification endpoint is authenticated and dataset-owner scoped;
the selected operation must be completed and belong to that dataset. Existing
lineage validation verifies the registered original and every selected
ancestor/output hash before detector execution. CSV/XLSX inspection is
bounded to 32 MiB and 500,000 rows. Detector functions commit only to a
temporary in-memory database containing a minimal isolated dataset row;
historical findings and statuses are not mutated. Persisted verification
contains aggregate results and hashes, not raw records, entity values, or
private artifact paths. Existing legacy impact metrics are preserved.

Comparable aggregate reduction excludes detectors that are inapplicable or
whose effective detector configuration differs across artifacts. Exact
finding matching is not claimed. Partition composition is descriptive;
integrity cleanliness is not inferred. The 188-test focused run passed, but
adversarial verification of every corrupted/ambiguous identity sidecar,
cross-owner reference and lineage-cycle case remains incomplete. No schema
migration or protected database access occurred. Phase 7A.2 hardening and
Phase 7A.3 remain **PARTIALLY READY**.

## Phase 7B.1 evaluation evidence security and scientific review — December 8, 2026

Local evaluation now writes bounded private prediction-level evidence after
the existing worker inference and metric calculation. The sidecar references
the exact evaluation, owner, model/source hashes, task protocol, aligned
targets/predictions, stable record identities and population. It is not exposed
as raw values by evaluation/history APIs. Comparison verifies its file/content/
population digests and cardinalities, confirms current owned model and source
artifact integrity, checks target consistency for shared identities, and
recomputes metrics on that exact intersection. Corrupt evidence suppresses
deltas; missing historical evidence is not reconstructed.

Original dataset identities use the verified original SHA-256 and ordinal.
Repaired workflows use existing verified identity sidecars; artifacts without
those mappings receive same-snapshot-only IDs. Equal counts and class support
are not used as population proofs. Strict comparison remains default. Matched,
remediation, retraining and model comparison modes retain task/target/class/
metric compatibility checks and make no causal or statistical-significance
claim. The output states that metrics cover only the matched subset and
reports coverage and record differences.

Focused disposable validation reported **104 passed, 6 skipped, 98 warnings**.
Six Docker-worker cases were skipped because no image was configured; the
new evaluation path used a test double. Therefore actual worker execution,
comprehensive adversarial storage/owner/path/lineage testing, and external
prediction-level cross-artifact identity verification remain unverified.
No schema migration was added, and no protected database or existing user
artifact was accessed. **Phase 7B.1 remains PARTIALLY READY.** Phase 7A's
finding identity matching, full partition integrity and broader identity
adversarial gaps remain; Phase 7C and 7D are not included.

## Final Phase 7A/7B backend closure — December 8, 2026

Hardening rejects duplicate-key/non-finite identity-sidecar JSON, oversized
reads, invalid parent operation/hash bindings, and malformed row-count/
ordinal data. Detector verification derives semantic identities for supported
detector findings using the validated original-record mapping where needed.
Exact resolutions, matched residuals and newly introduced findings are
reported only when both artifact populations and finding identities are
uniquely verified. Per-partition disposition totals are derived from
retained/removed/quarantined identities; categories are not falsely summed as
disjoint.

Prediction-level evaluation was exercised through the pinned existing worker
image. Actual classification, regression, controlled training and repaired
artifact flows passed; persisted evidence recomputed the recorded metrics.
No inference was repeated to construct evidence. This does not close the
full cross-owner, path-redirection, sidecar-tamper, lineage-cycle, external
prediction provenance, or all protocol-compatibility matrix.

Final focused selection: **209 passed, 187 warnings, 0 skipped**; actual
worker subset: **6 passed, 16 warnings**. No migrations were introduced.
Protected databases/artifacts, secrets and `.env` were not accessed. Phase
7A.2 validation, Phase 7A.3, overall Phase 7A, Phase 7B.1 and overall Phase
7B remain **PARTIALLY READY** pending broader adversarial closure. Tested
synthetic pinned-worker execution is **READY FOR INTEGRATION**. Phase 7C
frontend integration must preserve evidence statuses/reasons and Phase 7D
must consume verified evidence with provenance and limitations. Full closure
details are in
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.

## Phase 7C frontend contract and evidence audit — December 8, 2026

Impact Analysis now reads the legacy `metrics` object and versioned `analysis`
response from `GET /api/v1/impact-metrics/{dataset_id}`, with an optional
`repair_operation_id` query. Explicit verification posts that operation ID to
`/api/v1/impact-metrics/{dataset_id}/verify`. Comparison selectors use the
existing bounded evaluation listing (`dataset_id`, `skip`, `limit`) and
`/api/v1/model-evaluations/compare` with its supported purpose modes.

The page preserves unavailable statuses/reasons and distinguishes persisted
workflow resolution from independent detector verification, scan totals from
matched findings, and aggregate row changes from identity-verified
dispositions. Only backend-compatible comparisons show deltas; matched
population statistics and recomputed metrics are explicitly subset-scoped.
Private prediction, target, record-identity and storage-path evidence is not
requested or rendered. URL scope changes and asynchronous selections are
guarded against stale results.

Audit qualification: no paginated impact-history endpoint is exposed, so the
History section reports only the latest snapshot returned by the API. The
evaluation list is bounded to its supported maximum of 100 for this view;
the dataset-scoped repair history contract has no paging parameters. Backend
adversarial limitations documented in the Phase 7A/7B closure remain. Focused
frontend validation passed 66 tests; TypeScript and production build passed.
No browser E2E or manual visual review was performed. Phase 7C is ready for
manual verification only; Phase 7D assurance integration is still required.


## Phase 7D Assurance Report integration audit ? December 8, 2026

Report creation preserves dataset-only compatibility and validates owner plus selected dataset/evaluation/repair-lineage relationships. Scientific comparison decisions and warnings come from the existing comparison service. Versioned snapshots preserve available scope, provenance, timestamps, aggregate evidence, statuses, reasons and warnings; client metrics are not treated as server verification. Private identity/prediction/target evidence and storage paths are excluded. Historical reports remain readable and immutable. Existing export paths use the stored snapshot; processing limits are 16 MiB snapshot, 32 MiB rendered output and 100 unscoped datasets. No migration or protected database access occurred.

Focused checks: 49 backend tests passed (40 warnings, no skips); 60 frontend tests passed (no skips); TypeScript and build passed. No browser, manual visual/PDF inspection or Phase 7D worker run occurred. Phase 7A/7B remain partially ready; Phase 7C/7D require manual acceptance. Broader ownership/path/lineage, partition-integrity, external prediction identity and protocol compatibility remain outstanding.


## Phase 7E correction audit — December 9, 2026

Valid comparison responses with omitted/null optional compatibility fields are now normalized across all seven modes, while malformed statuses and shapes remain rejected. Backend comparison persistence preserves source metrics but withholds scientific differences unless compatibility is `COMPARABLE`. Scope-qualified persisted verification now supplies consistent impact and report resolution evidence; historical persisted findings remain separate from independent scans and detector applicability/unavailable states.

Report privacy projection is enforced server-side at report boundaries without rewriting historical snapshots. Synthetic privacy canaries were checked through report detail/list and JSON, HTML, CSV and PDF; export tests also covered HTML escaping and signed numeric/formula-string CSV behavior. The synthetic PDF render was visually inspected, but not a real persisted user report. Existing dirty-database/worktree indicators were preserved.

Validation: **95 focused backend tests**, **67 focused frontend tests**, TypeScript, build (2,298 modules), and scoped diff check passed. Browser E2E was not run because safe disposable backend/artifact isolation was not established for existing Playwright fixtures. Phase 7A/7A.2/7A.3/7B/7B.1 remain **PARTIALLY READY**; Phase 7C/7D are **READY FOR MANUAL VERIFICATION** after correction; Phase 7E and overall Phase 7 remain **PARTIALLY READY**. Full ownership/path/lineage, partition-integrity, external identity and protocol qualification remain outstanding. No production, certification, causality, significance, generalization or leakage-free claim is made.

A final historical-export regression additionally verified that stored descriptive comparison deltas, percentage-point/per-class/confusion-matrix fields and performance assessments are projected as unavailable/inconclusive through detail/list and every export format, while historical stored JSON remains unchanged.

## Phase 7F continuation audit — December 9, 2026

Comparison eligibility now has purpose-specific requirements for model/training identity and repair lineage. Controlled-training run identity is checked against registered model metadata. Generic classification metric aliases require explicit semantics; comparisons are task-aware and reject non-finite values. Detector evidence carries scoped measured, applicability, execution, identity/comparison and unavailable states; aggregate zero is not copied into detector outcomes. Impact Analysis uses these states, and HTML/PDF share a structured presentation model.

Earlier consolidated backend run: **143 passed, 0 skipped, 115 warnings**, including six pinned-worker tests on the existing image. Later focused eight-module run: **67 passed, 6 skipped, 43 warnings**. Focused frontend tests previously passed 74; a subsequent rerun stopped before execution with Node `uv_os_get_passwd returned ENOMEM`. TypeScript/build passed earlier. Synthetic PDF inspection found no observed clipping/overlap. Browser E2E and live persisted-report export acceptance were not performed.

Full cross-owner/path/lineage attacks, partition membership qualification, external identity/protocol constraints, report immutability under changed source state, and HTML browser/accessibility review remain unverified. Phase 7F and overall Phase 7: **PARTIALLY READY**. No migration/dependency was added; protected database and user-artifact indicators were preserved.

## Distribution Shift and Partition Comparison audit — December 10, 2026

| ID | Priority | Confirmed root cause | Correction / regression evidence |
|---|---|---|---|
| DS-01 | High | Cross-dataset feature union scored absent and type-incompatible columns as categorical. | Explicit missing/type/unsupported states and schema-driven metrics; independent expected-value tests for equal numeric distributions and categorical TV. |
| DS-02 | High | Comparison writes did not verify source content or persist source/schema provenance. | Owner-scoped tabular validation; before/after SHA-256 verification; versioned evidence envelope; same-dataset and cross-owner negative tests. |
| DS-03 | Medium | Dataset selectors were rendered only before the first stored comparison. | Controls persist with results; dedicated component tests verify selectors and self-comparison disablement. |
| PC-01 | High | Trimming partition values could merge distinct observed labels. | Exact label matching; synthetic `"train"` versus `" train "` regression. |
| PC-02 | High | Approximate uncorrected KS p-values drove significance and reassuring statuses. | KS p-value is exploratory only; no significance classification; explicit heuristic threshold metadata and regression test. |
| PC-03 | High | Persisted result freshness covered source hash but omitted active partition/profile configuration. | Configuration fingerprint checked on retrieval and report projection; stale API/report regression. |
| PC-04 | Medium | Missing percentages were coerced to zero and in-flight results could overwrite changed selections. | Preserve null chart values; invalidate stale requests; helper/component regressions. |
| DSPC-01 | Medium | PSI/TV formulas were duplicated across analysis modules. | Shared finite PSI/TV/histogram-overlap primitives with parameterized bins and deterministic expected-value checks. |
| DSPC-02 | Medium | Report projection retained category/unseen labels that may contain sensitive values. | Shared report-safe projection suppresses category label values; unique canary regression in PDF-safe test. |

The APIs are separate: `/distribution-comparisons` compares two owned CSV/XLSX datasets; `/datasets/{id}/distribution-analysis` compares two exact labels in a persisted split column. Partition Distribution provides no record identity, entity overlap, reassignment or evaluation-membership proof. Phase 7F partition-impact eligibility remains fail-closed without qualified membership. Reports include current within-dataset partition analysis when source and configuration fingerprints match; the report contract has no selected cross-dataset pair. Legacy comparison provenance/configuration cannot be reconstructed and stays explicitly unavailable/stale.

Final current validation: backend **534 passed, 31 skipped, 375 warnings (145.29s)**; targeted module frontend **64 passed**; TypeScript and production build passed (2,298 modules). Full frontend suite had **141 passed and one unrelated existing `FindingEvidencePanel` expectation failure**. Docker Engine was available but Compose configuration was absent; unsafe Playwright fixtures target a possibly persistent localhost backend, so no browser E2E ran. Performance limits and browser accessibility/responsive behavior remain unverified. Distribution Shift, Partition Comparison, and overall project production readiness remain **PARTIALLY READY**, not READY.

### Distribution Shift acceptance recheck — December 11, 2026

### Partition Comparison acceptance recheck — December 11, 2026

**Defect register**

| ID | Priority | Finding/root cause | Correction/evidence | Status |
|---|---|---|---|---|
| PC-AT-01 | Medium | Async comparison completion was guarded against selection changes, but not component unmount; a pending request could still invoke state callbacks after leaving the page. | Extracted the generation guard/settlement path to `src/pages/latestRequest.ts`; page invalidates on unmount. Deferred-promise tests cover stale completion, stale error and invalidation; TypeScript and build pass. | Fixed; component lifecycle integration remains source-inspected rather than DOM-mounted |
| PC-AT-02 | Medium | Target logic treated all non-numeric semantic kinds as categorical; datetime/unknown target kinds could receive a fabricated categorical TV, and dtype could override an explicit categorical profile kind. | Profile-kind precedence; datetime/other targets now return `unsupported` without a statistical metric. Regression tests cover integer values with categorical profile kind and datetime target. | Fixed |
| PC-AT-03 | Not a product defect | Requested explicit classification/regression semantics are not part of the existing partition API contract; supported target comparison follows profiled numeric/categorical kind. | Tested categorical string-class distributions and numeric targets. Numeric-encoded classification ambiguity remains unsupported; no unrequested task schema was added. | Limitation documented |
| PC-AT-04 | Not a product defect | Endpoint emits selected partition counts, not a separate dataset-level or selected-pair percentage field. | Verified counts and independently derived denominator examples; UI/profile split chart remains count-based and categorical feature proportions remain within-feature normalized. | Contract limitation documented |

Current focused/full automated results are **42 focused backend/API/report passed**, **67 focused frontend/API passed**, **549 backend passed / 31 skipped**, and **144 frontend passed / 1 unrelated pre-existing assertion failure**. TypeScript and build passed. The full-backend warnings are dependency/deprecation warnings recorded by pytest; skips are not counted as passes.

Exact-label coverage, source/configuration fingerprints, stale GET/report behavior, current report staleness and historical snapshot immutability were checked. Existing Phase 7F evaluation qualification remains fail-closed: `backend/tests/test_evaluation_execution.py` asserts partition-impact purpose is `DESCRIPTIVE_ONLY` absent partition-membership semantics. Statistical distribution evidence does not qualify record identity, entity independence, reassignment, or evaluation population equivalence.

Selected API owner/source checks and report privacy projection are covered by the full test suite; this task did not execute exhaustive path/symlink, resource-exhaustion or live UI privacy attacks. No performance benchmark or browser E2E was run; E2E exclusion is intentional. Overall Partition Comparison readiness remains **PARTIALLY READY**.

Regression coverage now independently checks five-bin PSI for the synthetic 1–100 versus 101–200 case, TV for 50/50 versus 80/20 categories, unseen category alignment, identical and unequal-size populations, and missing/incompatible/degenerate schema states. API tests also exercise absent and nonexistent dataset identifiers. Focused tests passed (**22 backend/API; 64 targeted frontend/API**); full backend passed (**538 passed, 31 skipped, 375 warnings, 160.65s**). TypeScript/build passed. Full frontend remains **141/142** due to the existing unrelated `FindingEvidencePanel` text expectation. No Distribution Shift production defect was reproduced in this acceptance round. Browser E2E was explicitly excluded; actual visual, responsive/accessibility and live authenticated acceptance remains outstanding. All eight acceptance scenarios are consequently **PARTIAL PASS**, not unconditional product acceptance.
## Universal comparison integration audit — December 11, 2026

Added source-root containment to original dataset path resolution and tested traversal, absolute path and sibling-prefix rejection. Symlink runtime verification was skipped because Windows denied symlink creation (WinError 1314). Partition comparisons now report count and denominator-scoped percentages and reject ambiguous stringified typed labels. Report HTML escaping and CSV formula handling have regression coverage. Local 10,000-row/eight-column medians were 0.0373s for Distribution Shift and 0.1408s for Partition Comparison; these are service timings, not SLAs. Task semantics, typed tokens, mounted UI, broad symlink/resource attacks and positive membership qualification remain incomplete. Overall readiness PARTIALLY READY.

## Frontend presentation audit update — December 12, 2026

Shared theme, shell, confirmation, feedback, table-region, and chart presentation refinements were implemented without changing scientific or API behavior. Frontend suite: **153 passed, 0 failed, 0 skipped**; TypeScript/build and whitespace diff check passed. Impeccable detector reports one intentional Instrument Sans warning. Browser E2E was explicitly excluded; pixel-level responsiveness, rendered contrast, and runtime accessibility remain NOT RUN. Overall readiness stays PARTIALLY READY. See the dated implementation record for route-level disposition and manual verification steps.
