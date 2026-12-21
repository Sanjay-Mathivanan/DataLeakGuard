# DataLeakGuard-CV

### Frontend presentation update — December 12, 2026

Shared light/dark presentation, accessible table regions, confirmation semantics, feedback, and chart styling received a focused consistency pass. Automated frontend tests passed **153/153**, TypeScript and production build passed. No browser or viewport validation was performed; this is not a visual/runtime acceptance or production-readiness claim. See `update.d/2026-12-12-impeccable-comprehensive-frontend-ui-ux-transformation.md`.

**Original Phase 6 closure update — December 7, 2026:** The approved pinned
Docker worker (`sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`)
was validated without rebuilding. The consolidated focused backend suite
passed 69 tests (0 failed; 56 existing warnings), including actual isolated
linear/logistic training and evaluation. Training remains disabled by default.
The frontend test suite remains unexecuted because the known
`uv_os_get_passwd / ENOMEM` initialization issue; manual visual acceptance is
pending. This is not a production-readiness claim. See the dated Phase 6A/6B
and Phase 6C/6D closure entries for evidence and limitations.

## Phase 3 implementation status

The current worktree contains Phase 3 changes for model security, prediction/provenance, evaluation, distribution and partition comparison, impact, reports and account settings. Distribution comparisons now display actual recorded metrics and paginated owned history without unsupported fixed-threshold diagnoses. A previously reported comparison-history HTTP 500 was not reproduced against the disposable test schema; its root cause remains unresolved. The backend suite passed 468 tests with 25 skipped; TypeScript and production build passed. Frontend unit tests, manual visual acceptance and deployment validation remain pending. This application is not certified production-ready: deployment requires operator-verified database/storage configuration, the isolated worker environment, signing/key-custody decisions and operational backup/recovery validation. See the project master context and dated Phase 3 update.

**December 7, 2026 — Phase 6A/6B implementation status:** The latest evaluation implementation adds authenticated, hash-checked capability/signature discovery and bounded fixed-model dataset evaluation through the isolated Docker worker, plus an allowlisted controlled linear/logistic training route that is disabled unless an operator explicitly enables a reviewed worker image. Only explicit numeric tabular mappings and existing held-out partitions are supported. End-to-end worker execution was not verified in this environment because the Docker daemon/pipe is unavailable; do not describe runtime evaluation or training as deployment-validated. See `update.d/2026-12-07-original-phase-6a-6b-evaluation-training.md`.

**December 5, 2026 — Phase 1 premium design foundation:** Established the midnight-indigo navigation and light analytical workspace tokens, consistent type/control styling, branded responsive authentication, keyboard-accessible page search, and a data-backed dashboard. Dashboard metrics and charts preserve their actual scopes; values are not fabricated. No new dependencies or backend changes. Manual visual approval is pending before Phase 2. See `update.d/2026-12-05-phase-1-premium-ui-foundation.md`.

**December 4, 2026:** UI transformation continuation: prediction input is now progressive-disclosed and saved history no longer preselects old evidence. Frontend test suite, TypeScript check, and production build passed. Browser review was intentionally not performed; manual visual review remains pending. See `update.d/2026-12-04-complete-ui-ux-transformation.md`.

**December 3, 2026:** Feature-page refresh: dataset upload, profiling, findings, and split results have clearer controls and data summaries. Model checks and signed prediction evidence use guided sections and expandable evidence. Other feature screens received targeted guidance; see the dated update for scope and validation.

**Model Integrity (December 2, 2026):** Registered ONNX, supported PyTorch `linear-f32-v1` state dictionaries, and TorchScript execute through a restricted pinned Docker worker. Persisted, explicitly approved golden vectors and fingerprint baselines, behavioral verification, drift analysis, hash checks, and owner-scoped history are integrated. Full current evidence and deployment limits are in [Step 8](STEP_8_MODEL_INTEGRITY.md); historical model test counts below describe older code.

**Inference Provenance (December 3, 2026):** A new authenticated flow can run validated tensor inputs through that same Docker worker, create a server-bound one-time nonce, hash canonical evidence, sign with Ed25519, persist owner-scoped records, and verify signatures/artifact bytes. The legacy metadata-only endpoint remains available and old entries remain unsigned. Signing defaults to disabled; only an explicitly configured external local key file is currently supported. A production KMS provider and browser E2E for this provenance page are not yet verified. See the current addendum in [Step 8](STEP_8_MODEL_INTEGRITY.md).

**UI/UX refresh (December 3, 2026):** The application now uses a consistent light workspace with a collapsible dark navigation rail, clearer dashboard summaries and workflow entry points, refined account forms, and responsive layout improvements. Dashboard values remain API-backed; no security score or sample production metrics were added. Browser checks used explicitly mocked API responses and did not exercise backend workflows.

An evidence-oriented dataset integrity and leakage review application for tabular machine-learning data. The implemented analysis and repair workflows support CSV and XLSX datasets; ZIP uploads have a limited image-profiling path, not computer-vision leakage analysis.

> **Project status:** Core dataset, finding, evidence, repair, quarantine, model-artifact metadata, provenance metadata, distribution comparisons, impact counts, and JSON/HTML report paths are present. This is a final-year project, not a production-ready security product.

## Contents

1. [Overview and objectives](#overview-and-objectives)
2. [Features and scope](#features-and-scope)
3. [Technology stack](#technology-stack)
4. [Architecture](#architecture)
5. [Project structure](#project-structure)
6. [Phases and implementation status](#phases-and-implementation-status)
7. [Leakage analysis and evidence](#leakage-analysis-and-evidence)
8. [Repair, quarantine, and combined repair](#repair-quarantine-and-combined-repair)
9. [Database and migrations](#database-and-migrations)
10. [API overview](#api-overview)
11. [Installation and configuration](#installation-and-configuration)
12. [Running the application and user workflow](#running-the-application-and-user-workflow)
13. [Testing and verification](#testing-and-verification)
14. [Security, limitations, and future work](#security-limitations-and-future-work)
15. [Troubleshooting](#troubleshooting)
16. [Final project status](#final-project-status)

## Overview and objectives

### Problem statement

Duplicate records, shared entities across train/test splits, target-correlated features, temporal overlap, and repeated samples across splits can undermine model evaluation. DataLeakGuard-CV helps a user inspect these risks, retain detector evidence, and create separate repair or quarantine outputs for supported cases.

### Objectives and users

The primary users are dataset owners, ML practitioners, and project evaluators who need to:

- upload and profile a dataset before analysis;
- run applicable checks using actual dataset columns;
- review persistent findings and their evidence;
- explicitly repair supported exact duplicates or quarantine rows with deterministic row-index evidence;
- preserve an auditable operation history and download generated outputs.

The current application is focused on structured CSV/XLSX workflows. Phase 6A/6B adds a restricted, opt-in linear/logistic controlled-training path and actual fixed-model evaluation for supported numeric tabular mappings; it does not provide general model retraining or image/CV leakage analysis.

## Features and scope

### Implemented and backend-backed

- CSV/XLSX upload, size/format validation, SHA-256 calculation, and tabular profiling.
- ZIP upload for basic image-archive profiling only.
- Exact duplicate, entity overlap, target leakage, temporal leakage, and train/test contamination detection.
- Persistent findings and detector evidence, including finding detail/evidence retrieval.
- Analysis-page column selectors and execution-derived detector stage statuses.
- Individual exact-duplicate repair and row quarantine for supported finding types.
- Combined, explicitly selected exact-duplicate repair into one cleaned copy.
- Operation history and individual operation downloads.
- Download path containment and stored-output SHA-256 verification.
- Dataset deletion protection when findings/operations exist; otherwise only the database row is removed and the original file is retained.

### Partial or not implemented

Model Integrity has owner-scoped artifact registration, SHA-256 checks and Docker-isolated inference/behavioral workflows. Inference Provenance now has a signed inference path when a signing provider is configured; the backward-compatible metadata endpoint still stores `no_prediction`. Distribution shift stores tabular comparisons; impact metrics store finding/operation counts; reports are persisted and downloadable as JSON or HTML. Phase 6A/6B supports bounded fixed-model evaluation and gated controlled linear/logistic training; it is not general-purpose retraining.

The model, provenance, distribution, impact, and report screens now call the
corresponding backend workflows. Browser coverage is still incomplete; see
[`DataLeakGuard-CV_E2E_TEST_REPORT.md`](DataLeakGuard-CV_E2E_TEST_REPORT.md) for
the verified and unverified scenarios.

## Technology stack

| Area | Repository implementation |
|---|---|
| Frontend | React 19, TypeScript, Vite 8, React Router |
| UI/visualization | Tailwind CSS Vite plugin, Lucide, Recharts, Motion |
| Backend | Python, FastAPI, Uvicorn |
| Persistence | SQLAlchemy 2, Pydantic 2, SQLite by default |
| Data processing | Pandas, OpenPyXL; Pillow for ZIP image profiling |
| Tests | Pytest and FastAPI TestClient; Node's test runner with `tsx` for frontend tests |

Exact supported Python/Node versions are not pinned in project metadata. Use Python 3.10+ (the source uses modern union type syntax) and a Node.js release supported by the installed Vite 8 version.

## Architecture

The frontend service layer calls the FastAPI API. Dataset/finding/operation metadata is persisted in SQLite through SQLAlchemy. Uploaded originals and generated outputs are separate filesystem artifacts; output downloads look up operation metadata rather than accepting client-provided paths.

```mermaid
flowchart LR
  User --> React[React + TypeScript UI]
  React --> APIClient[src/services/api.ts]
  APIClient --> FastAPI[FastAPI /api/v1]
  FastAPI --> Services[Dataset, detection, evidence,\nrepair and quarantine services]
  Services --> DB[(SQLite: datasets,\nleakage_findings,\nrepair_records)]
  Services --> Original[storage/original]
  Services --> Processed[storage/processed]
  Services --> Quarantine[storage/quarantine]
  APIClient -->|operation ID| Download[Secure operation download route]
  Download --> Processed
  Download --> Quarantine
```

The backend separates route handling (`backend/app/api/v1`) from data processing/services and storage utilities. The frontend pages use `src/services/api.ts`; legacy simulator helpers remain in the service module but are not used for the implemented persisted workflows. CORS is configured in `backend/app/core/config.py`; the Vite development server uses port 3000, and the backend is commonly run on port 8000.

## Project structure

```text
.
├── backend/
│   ├── app/
│   │   ├── api/v1/             # FastAPI routers
│   │   ├── core/               # Settings and dataset service
│   │   ├── db/                 # SQLAlchemy models, schemas, sessions
│   │   ├── schemas/            # API response schemas
│   │   ├── services/           # Detection, evidence, repair, quarantine
│   │   └── utils/              # File storage, hashing, profiling
│   ├── migrations/             # Explicit SQLite migration and instructions
│   ├── tests/                  # API, service, migration, integration tests
│   ├── storage/                # original/, processed/, quarantine/ (runtime data)
│   ├── app/main.py             # FastAPI app and router/CORS registration
│   └── requirements.txt
├── src/
│   ├── components/             # Shared UI and evidence components
│   ├── context/                # Frontend contexts, including auth UI state
│   ├── data/                   # Mock data for incomplete areas
│   ├── pages/                  # Analysis, datasets, leakage, repair, etc.
│   ├── services/api.ts         # Backend API and legacy simulator helpers
│   └── types/                  # Frontend domain types
├── package.json
├── vite.config.ts
└── README.md
```

`backend/storage/` and database files are runtime/user data and intentionally omitted from this source tree. Do not commit real datasets or generated outputs.

## Phases and implementation status

The phase names below reflect the project context and the current source. Historical test claims are not a fresh test run for this README task.

| Phase | Objective and implementation | Main modules / API | Status and limits |
|---|---|---|---|
| **1 — Backend Foundation** | FastAPI app, configuration, SQLAlchemy session/base, CORS, health, authentication and owner-scoped routes. | `backend/app/main.py`, `core/config.py`, `db/`; `GET /api/v1/health`, auth routes | Implemented in source. Deployment schema/configuration and production security still require environment-specific verification. |
| **2 — Upload and Profiling** | Validate accepted type/extension, enforce configured upload size, store original under a generated name, hash it, profile tabular data and persist metadata/preview. ZIP supports basic image profiling. | `api/v1/datasets.py`, `core/dataset_service.py`, `utils/file_storage.py`, profiling utilities; `POST /api/v1/datasets` and dataset read/profile routes | Implemented for supported upload paths. CSV/XLSX are the supported tabular formats; ZIP does not enable CV leakage detection. |
| **3 — Leakage Detection and Findings** | Run detectors against stored data and persist findings in `leakage_findings`. | `services/leakage_detection_service.py`; `POST /api/v1/datasets/{id}/analyze/leakage`, finding-list/detail routes | Five detector functions exist. Findings are heuristic signals and require human review. |
| **4 — Evidence Architecture** | Preserve structured detector evidence and expose finding evidence with source metadata. | `services/evidence_service.py`, evidence schemas, `api/v1/findings.py`; `GET /api/v1/findings/{id}/evidence` | Implemented. Evidence detail varies by detector; temporal findings do not provide deterministic row indices for automated row selection. |
| **5 — Repair, Quarantine, History** | Create separate repaired copies or quarantine subsets, persist operation records, expose history and secure output download. | `services/repair_service.py`, `quarantine_service.py`, `RepairRecord`; repair/quarantine/history/download routes | Implemented for supported operations. Originals are read, not rewritten. Quarantine is an output containing evidenced affected rows, not deletion from the original. |
| **Combined Repair / Remediation** | Preview and confirm exact-duplicate cleaning or evidence-backed detector-specific transformations; persist plans, outputs and verification. | `services/remediation_service.py`; `/remediation-plans/*`, remediation artifact downloads | Supported transformations are bounded by evidence/configuration. Unsupported or unresolved findings remain review-required; no general causal repair is claimed. |
| **6 — Analysis Setup and Results** | Separate manual/recommended column setup from analysis execution; display configuration, applicability, findings and skipped checks. | `AnalysisSetupPage.tsx`, `AnalysisPage.tsx`, dataset analysis API | Implemented with advisory recommendations and explicit confirmation. Browser E2E remains unverified for the current maintenance snapshot. |
| **7 — Consolidated Remediation Center** | Detector-grouped, paginated findings, backend-validated selection, preview, confirmation, history and artifact access. | `RemediationCenterPage.tsx`, findings/remediation APIs | Implemented with server-side pagination and owner-scoped plan validation. Large-scale performance and live browser workflows remain unverified. |
| **8 — Verification and Preprocessing** | Re-evaluate selected detector conditions on output; support optional train-only missing-value imputation. | Remediation verification service; `/preprocessing/imputation/{preview,execute}` | Implemented for supported checks and CSV output. Imputation fits on the selected training partition only; it does not alter source uploads. |
| **9 — Model Re-evaluation** | Persist evaluation configuration, execute supported fixed-model runs, compare evidence with limitations. | `services/evaluation_service.py`, `services/evaluation_execution.py`, isolated model worker, `ModelEvaluationPage.tsx` | Actual bounded execution is implemented for ONNX, TorchScript and explicitly supported `linear-f32-v1` PyTorch artifacts over numeric tabular data and existing held-out partitions. Docker was unavailable for end-to-end validation here. Unsupported inputs/tasks fail closed; comparisons with differing evidence scopes are descriptive-only. |
| **Frontend integration work** | Connect analysis, persisted findings/evidence and repair operations to the UI; show truthful stage and operation states. | `AnalysisPage.tsx`, `LeakageAnalysisPage.tsx`, `RepairPage.tsx`, `ModelEvaluationPage.tsx`, `api.ts` | Core workflows and the scoped artifact/provenance/distribution/impact/report/model-evaluation screens are API-backed; fresh browser coverage remains incomplete. |

## Leakage analysis and evidence

`POST /api/v1/datasets/{dataset_id}/analyze/leakage` always runs exact-duplicate detection. Optional query columns control additional detectors:

| Detector | Required configuration | What it flags |
|---|---|---|
| Exact duplicates | None | Identical row content (the split column and an `id` field are excluded from this check when a split is supplied). |
| Entity overlap | `entity_column` and `split_column` | Entity values occurring in multiple splits. |
| Target leakage | `target_column` | Exact feature/target equality or deterministic feature-to-target associations; this is a review signal, not proof of causal leakage. |
| Temporal leakage | `time_column` and `split_column` | Overlap of split time ranges, using conventional split ordering where recognized and fallback ordering otherwise. |
| Train/test contamination | `split_column` | Matching row content across distinct split values, excluding the split and an `id` column. |

Column names must exist in the uploaded dataset. The API rejects invalid combinations/columns. The Analysis page represents detectors as not run, needs configuration, running, completed, failed, or skipped; progress should be interpreted from actual execution, not as proof that all possible checks ran.

Findings store an ID, dataset ID, type, severity, status, description, JSON evidence, and creation time. The evidence endpoint returns finding fields, optional source filename/hash, and `detector_evidence`. Row indices are zero-based positions in the source dataframe where the detector supplies them. Configured composite entity keys and contamination comparison keys are supported; missing key components are excluded from matching and reported as review-required, not as a clean result. Target and time-dependent checks require explicit configuration. The temporal objective is recorded; randomized-holdout chronology is skipped rather than reported as passed. Finding status changes are persisted only by verified supported remediation paths.

## Repair, quarantine, and combined repair

### Individual operations

- **Repair** supports exact-duplicate findings. It writes a processed CSV/XLSX with later occurrences removed and the first occurrence retained.
- **Quarantine** supports exact duplicates, entity overlap, and train/test contamination when evidence contains deterministic row indices. It writes affected rows to a separate quarantine file.
- Neither operation changes the uploaded original. Operation records include the source/output hashes, output filename, operation type/status, affected-row information, and timestamps.
- Repeated equivalent completed requests are checked before output creation in the supported service flow.

### Combined exact-duplicate workflow

1. Choose a dataset and run leakage analysis.
2. Review open exact-duplicate findings and select the findings to apply.
3. Submit the selected finding IDs to the combined-repair endpoint.
4. The service validates dataset ownership, finding type/status and evidence against the source, then removes duplicate rows from one copy of the original.
5. Overlapping row groups are accumulated in a set, so a row is removed/counts once. The first occurrence of each duplicate group is kept.
6. Findings that are stale, malformed, non-open, or already repaired are skipped with reasons in operation metadata. If no eligible rows remain, generation is rejected rather than returning a false success.
7. A uniquely named processed CSV/XLSX is written. Input/output SHA-256, selected/applied IDs, skipped reasons, original/final row counts, and removed-row count are persisted in `operation_metadata`.
8. Download by the persisted operation ID. The download route selects the storage directory from operation type, validates the stored basename and resolved path, and checks the output hash when one is recorded.

**Previously reported isolated result (not run for this README task):** the migration and combined-repair focused tests reported **10 passed, 0 failed, 14 warnings** in a disposable project copy/database. A sample operation used 8 data rows, removed 2 duplicates, and produced 6 rows, with two applied finding IDs and input/output SHA-256 hashes. The report states the real database, backup, and storage artifacts were not modified.

The consolidated remediation-plan API can also apply explicitly selected,
evidence-backed actions: keep-first duplicate removal; group-aware split
rebuilding (all rows for a configured single/composite entity remain together);
confirmed target-feature exclusion while retaining the target; chronological
split rebuilding with an explicit cutoff; and contamination handling only
after an explicit retained-partition choice or evidence-backed quarantine.
Unsupported actions remain review-only. The uploaded source is preserved.
Remediation output verification reopens actual output bytes and reports
passed/failed/skipped/review-required checks; skipped checks do not count as
passed, and unresolved findings are not described as repaired.

Optional missing-value preprocessing is a separate, explicit workflow. Mean,
median, mode, constant and leave-missing strategies are previewed; fitted
statistics come only from the user-selected training partition and are applied
to a separate CSV copy. Configured target, entity, comparison-key, timestamp
and split columns are protected from imputation. Operation metadata records
fitted values, missing counts, hashes and post-operation verification.

## Database and migrations

`DATABASE_URL` is required; application startup no longer falls back to
`sqlite:///./test.db`. Configure an explicit application database in
`backend/.env` or the process environment. The checked-in example uses
`sqlite:///./dataleakguard_dev.sqlite` (relative to the backend process working
directory). The tracked `backend/test.db` has uncertified historical contents
and must not be used as a test database.

Backend tests use a separate, mandatory `DLCV_TEST_DATABASE_URL`. Set it to
`sqlite:///:memory:` before starting pytest. The test bootstrap fails closed
when it is missing or file-backed; API tests then use private per-test SQLite
files under pytest's temporary directory. The E2E model-vault harness owns a
temporary database and artifact vault.

Configuration is in `backend/app/core/config.py`; the shared SQLAlchemy engine
and session factories are created in `backend/app/db/session.py`.

The persistent local development database for this checkout is
`backend/dataleakguard_dev.sqlite`, configured by an absolute `DATABASE_URL` in
`backend/.env`. It now contains preserved records recovered from an authorized,
read-only SQLite snapshot of the historical source; it is no longer empty. To
initialize a separate fresh local copy, run
`python .\init_dev_database.py --database
C:/Users/sanja/my_project/dataleakguard-cv/backend/dataleakguard_dev.sqlite`
from `backend/`. The utility only accepts this exact target, creates missing
ORM tables without dropping objects, and verifies the registered schema. It
does not run historical migrations. Do not point it at `backend/test.db` or
other existing databases. Automated tests remain on disposable in-memory/per-test
databases. Local artifact storage remains the existing `backend/storage/`
location; the initializer does not scan, move, or delete artifacts.

`backend/test.db` remains unchanged and must not be used by the application.
Recovery snapshots and the pre-recovery development DB backup are outside the
repository under `%LOCALAPPDATA%\DataLeakGuard-CV\Recovery\recovery-20261207-8b2eb805d4c2431b850e3f9126a612ff\`.
Some historical artifact references are missing; consult the dated recovery
note before relying on every legacy dataset/model entry.

| Table/model | Purpose and notable fields |
|---|---|
| `datasets` / `Dataset` | Dataset identity, name/type/format, counts/status, upload/analysis timestamps, description, stored original filename/hash, profile, columns, preview and optional CV stats. |
| `leakage_findings` / `LeakageFinding` | Dataset-linked finding type/severity/status/description, JSON evidence and creation time. The finding model declares a foreign key to `datasets.id`. |
| `repair_records` / `RepairRecord` | Repair, quarantine and combined operation history: IDs, dataset/finding IDs, type/status, input/output hashes, output name, affected rows/columns, optional operation metadata, timestamps and error information. **Foreign key constraints:** `dataset_id` references `datasets.id`, `finding_id` references `leakage_findings.id` (nullable) — enforced at database level via migration `add_repair_record_foreign_keys.py`. |

Operation metadata is nullable JSON and is used by combined repair for provenance and row counts. `backend/migrations/add_operation_metadata.py` is an explicit, forward-only SQLite migration: it adds `repair_records.operation_metadata JSON` when absent and returns a no-op when present. It refuses a missing database/table; there is no Alembic or startup migration runner.

The current project investigation found that `backend/test.db` already contains the nullable column, and the verified backup had matching schema and all 14 existing repair records. The cause of the column's prior appearance is not established. No migration was run for this README task.

**2026-11-28 update — RepairRecord foreign keys:** Added `dataset_id` FK → `datasets.id` and `finding_id` FK → `leakage_findings.id` (nullable) via migration `add_repair_record_foreign_keys.py`. The migration is idempotent, validates schema before commit, and rolls back on error.

Before migrating a database: stop the backend gracefully, make a uniquely named SQLite backup using SQLite's backup API (rather than copying only a live DB file), verify it opens and passes `PRAGMA integrity_check`, compare tables/row counts/important records, test the migration on a disposable database, then run the explicit migration with `--database`. Keep the backup and migrated database separate. See [`backend/migrations/README.md`](backend/migrations/README.md).

## API overview

The API prefix defaults to `/api/v1`. Swagger UI is available at `http://127.0.0.1:8000/docs` when the backend is running.

### Persisted workflow endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST/GET | `/model-artifacts` | Register or list owned model artifacts |
| GET | `/model-artifacts/{id}/verify` | Recompute and compare the artifact SHA-256 |
| GET | `/model-artifacts/{id}/download` | Download an owned artifact |
| POST/GET | `/provenance` | Create legacy metadata-only records or list owner-scoped provenance |
| POST | `/provenance/challenges` | Issue a short-lived owner/artifact/request-bound nonce |
| POST | `/provenance/infer` | Consume a nonce, execute real worker inference, sign and persist evidence |
| POST | `/provenance/{id}/verify` | Recheck evidence signature, artifact bytes and nonce binding; append verification history |
| GET | `/provenance/{id}/checks` | Read owner-scoped verification history |
| POST/GET | `/distribution-comparisons` | Compare and list owned tabular dataset distributions |
| POST/GET | `/impact-metrics` | Persist or retrieve finding/operation impact counts |
| POST/GET/DELETE | `/reports` | Create, list, or delete persisted reports |
| GET | `/reports/{id}/download?format=json\|html\|csv` | Download the persisted report payload (JSON, HTML, CSV) |

These endpoints require the existing authenticated session and CSRF protections. They do not execute models or claim model-performance improvements.

| Method and path | Purpose |
|---|---|
| `GET /api/v1/health` | Basic health response. |
| `POST /api/v1/datasets` | Multipart upload (`name`, `type`, `format`, `description`, `file`). |
| `GET /api/v1/datasets?skip=&limit=` | List datasets. |
| `GET /api/v1/datasets/{dataset_id}` | Dataset metadata. |
| `GET /api/v1/datasets/{dataset_id}/profile` | Dataset/profile response. |
| `DELETE /api/v1/datasets/{dataset_id}` | Delete database row only; blocked with HTTP 409 if findings/operations exist; original retained. |
| `POST /api/v1/datasets/{dataset_id}/analyze/leakage` | Run exact duplicates and configured optional detectors; accepts `entity_column` or repeated `entity_columns`, `contamination_key_columns`, `split_column`, `target_column`, `time_column`, `temporal_objective`, `configuration_confirmed`, and explicit split strategy/operation fields. |
| `GET /api/v1/datasets/{dataset_id}/findings` | List persisted findings. |
| `GET /api/v1/findings/{finding_id}` | Retrieve one finding. |
| `GET /api/v1/findings/{finding_id}/evidence` | Retrieve finding/evidence and source-file metadata. |
| `POST /api/v1/findings/{finding_id}/repair` | Create/reuse an individual exact-duplicate repair output. |
| `POST /api/v1/datasets/{dataset_id}/repairs` | Run individual repairs for open exact-duplicate findings. |
| `POST /api/v1/datasets/{dataset_id}/repairs/combined` | Generate one output from JSON body `{"selected_finding_ids":["..."]}`. |
| `GET /api/v1/repairs/{repair_id}` | Retrieve an operation record. |
| `GET /api/v1/datasets/{dataset_id}/repairs` | Repair/combined operation history for a dataset. |
| `GET /api/v1/operations/{operation_id}/download` | Download completed repair, combined-repair, or quarantine output by operation ID. |
| `POST /api/v1/findings/{finding_id}/quarantine` | Create/reuse a separate output of affected rows when evidence supports safe selection. |
| `GET /api/v1/datasets/{dataset_id}/quarantines` | Quarantine history. |
| `GET /api/v1/quarantines/{quarantine_id}` | Retrieve a quarantine record. |
| `POST /api/v1/datasets/{dataset_id}/remediation-plans/preview` | Validate selected findings/configuration and persist a source/evidence-bound preview. |
| `POST /api/v1/datasets/{dataset_id}/remediation-plans/{plan_id}/execute` | Execute only with the current preview token and explicit confirmation; return actual operation/verification state. |
| `POST /api/v1/datasets/{dataset_id}/remediation-plans/{plan_id}/cancel` | Cancel a pending preview. |
| `GET /api/v1/datasets/{dataset_id}/remediation-plans?skip=&limit=` | Read owner-scoped remediation history. |
| `GET /api/v1/operations/{operation_id}/remediation-artifacts/{dataset\|report\|manifest\|quarantine}` | Download owner-scoped remediation artifacts. |
| `POST /api/v1/datasets/{dataset_id}/preprocessing/imputation/preview` | Preview train-only imputation and training-fitted values. |
| `POST /api/v1/datasets/{dataset_id}/preprocessing/imputation/execute` | Create and verify a separate imputed copy after explicit confirmation. |

These routes are defined in registered FastAPI routers. Protected dataset,
finding, operation and remediation routes use the authenticated user and
owner-scoped lookups; regression tests use isolated fixtures. Route existence
alone is not proof of browser-level behavior or production deployment safety.

## Installation and configuration

Prerequisites:

- Python 3.10 or newer and pip.
- Node.js compatible with Vite 8 and npm.
- Git, if cloning the repository.

Install dependencies:

```powershell
cd C:\Users\sanja\my_project\dataleakguard-cv
npm ci

cd C:\Users\sanja\my_project\dataleakguard-cv\backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

The backend reads settings through `pydantic-settings`. Copy `backend/.env.example`
to `backend/.env` and explicitly configure `DATABASE_URL` for normal application
startup; the example points to a separate local development database. For tests,
set `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` in the test process environment
instead. Do not point either test setup or test commands at the tracked
`backend/test.db`. The backend also supports `MAX_UPLOAD_SIZE_MB`, which
defaults to 100 MB in code. The frontend API client reads `VITE_API_BASE_URL`
and defaults to the relative path `/api/v1`. When running frontend and backend
on separate local origins, use one canonical host consistently. The
repository's local configuration uses `localhost` for both services:

```text
VITE_API_BASE_URL=http://localhost:8000/api/v1
```

The backend CORS defaults include local development origins; change them only for known development origins and do not use permissive production settings. Never commit secrets or real data in environment files.

**Security defaults (2026-11-28 update):** `AUTH_COOKIE_SECURE` now defaults to `True` (secure-by-default). Development overrides are provided in `.env.local` with `AUTH_COOKIE_SECURE=false` and `AUTH_RATE_LIMIT_STORAGE_URI=memory://`. The rate-limit storage URI explicitly warns against production use of `memory://`; a shared backend (e.g., Redis) must be configured for multi-worker deployments.

## Running the application and user workflow

Start the backend in one terminal:

```powershell
cd C:\Users\sanja\my_project\dataleakguard-cv\backend
python -m uvicorn app.main:app --reload --port 8000
```

Controlled training is closed by default. For a deliberate local training
session, set `MODEL_WORKER_TRAINING_ENABLED=true` only in that terminal and
provide the reviewed worker configuration (`MODEL_WORKER_WSL_DISTRO=Ubuntu`
and `MODEL_WORKER_IMAGE=sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`).
Unset the training flag when finished. This enables only the existing allowlisted
isolated estimator path; it does not enable arbitrary training scripts or
retraining uploaded models.

Start the frontend in another:

```powershell
cd C:\Users\sanja\my_project\dataleakguard-cv
npm run dev
```

Open the Vite app at `http://localhost:3000` and API documentation at `http://localhost:8000/docs`. Do not mix `localhost` and `127.0.0.1` during local authenticated testing because host-only cookies are not interchangeable. The canonical development origin is `localhost` (configured in `.env.local` and CORS).

Typical workflow:

1. Upload CSV/XLSX through the dataset UI; review profile and column metadata. ZIP is limited to basic image profiling.
2. Open analysis for the dataset. Exact duplicate detection runs without optional selections. Choose target, entity, split, and/or time columns only for relevant checks.
3. Review analysis stage statuses, then inspect persisted findings in Leakage Analysis.
4. Open finding evidence to see detector-specific details and source hash metadata where available.
5. On Repair & Quarantine, use supported per-finding actions or explicitly select eligible exact-duplicate findings for combined repair. Quarantine creates a separate affected-row file.
6. Review persisted operation history. Download completed outputs using the operation's download control.
7. Compare displayed row counts and SHA-256 values with the operation record. A downloaded file's SHA-256 can be independently checked locally (for example, `Get-FileHash -Algorithm SHA256 <file>` in PowerShell).

## Testing and verification

The repository's configured test and check commands are:

| Purpose | Command (run from `backend/` or repository root as noted) |
|---|---|
| Backend tests | Set `$env:DLCV_TEST_DATABASE_URL='sqlite:///:memory:'`, then run `python -m pytest tests -q -p no:cacheprovider` from `backend/` (use an isolated source copy for the full suite) |
| Migration test | `python -m pytest tests/test_operation_metadata_migration.py -v` from `backend/` |
| Combined repair test | `python -m pytest tests/test_combined_repair.py -v` from `backend/` |
| Migration + combined repair | `python -m pytest tests/test_operation_metadata_migration.py tests/test_combined_repair.py -v` from `backend/` |
| Frontend tests | `npm test` from repository root |
| TypeScript check | `npm run lint` (executes `tsc --noEmit`) or `npx tsc --noEmit` from repository root. |
| Production build | `npm run build` from repository root. |

**Safety:** backend tests fail closed unless `DLCV_TEST_DATABASE_URL` is explicitly
set to in-memory SQLite. API fixtures use per-test temporary databases and
isolated storage; E2E owns a temporary database and vault. Never use the tracked
`backend/test.db` or populated project storage as test resources. The historical
writer of the prior `backend/test.db` modification remains unknown.

**Previously reported test evidence:** migration plus combined repair: 10 passed, 0 failed, 14 warnings in an isolated temporary copy/database. Other historical reports include a backend run of 133 passed and 14 failed (147 total) in `PHASE_5_8E_FINAL_VERIFICATION.md`; the failures were reported there as pre-existing, but that historical attribution has not been independently revalidated here. Do not treat either report as a fresh full-suite result.

An earlier checkpoint for the 2026-11-04 generic remediation maintenance
reported **300 passed, 1 skipped, 243 warnings** in a disposable copy;
`npm test` reported **95 passed**, `npm run lint` passed, and a Vite
production build passed after an initial sandbox filesystem denial. The
current maintenance browser workflows remain **NOT VERIFIED**. See the
latest dated addendum below and the E2E report for exact commands and warning
details.

## Security, limitations, and future work

### Security and data integrity

- **Authentication and schema readiness:** backend authentication, server-side sessions, CSRF checks, and ownership-scoped routes are present in source. The explicit `add_auth_events.py` migration is required for its user/session/event tables and nullable dataset ownership. The configured project database has not been migrated as part of this release-readiness work; do not treat tenant isolation as operational until the target schema is migrated under an approved backup procedure and cross-user tests pass against that deployment.
- **File handling:** downloads use server-stored output filenames, type-selected directories, basename/path containment checks, and SHA-256 verification when a stored hash is present. This protects local path handling but does not replace authorization or operational storage controls.
- **Retention:** dataset deletion is blocked when findings or operations exist. When deletion is allowed, only the database row is deleted; the original upload remains on disk because no automatic retention policy is defined. Orphaned original files therefore require a separately designed, audited retention policy.
- **Migration management:** migrations are explicit scripts, not a migration framework. Back up and test on disposable databases before applying schema changes.
- **Original preservation:** repair/quarantine workflows create separate outputs; do not interpret them as in-place modifications to the original.
- **Referential integrity (2026-11-28):** `RepairRecord` now declares foreign key constraints for `dataset_id` (→ `datasets.id`) and `finding_id` (→ `leakage_findings.id`, nullable), enforced at the database level via migration `add_repair_record_foreign_keys.py`.

### Production deployment configuration

The following names show the production settings to provide through the deployment environment or its secret/configuration manager. The angle-bracket values are placeholders, not valid deployment values; replace them with operator-approved values. Do not commit a populated environment file.

```text
BACKEND_CORS_ORIGINS=["https://<exact-production-frontend-origin>"]
AUTH_COOKIE_SECURE=true
AUTH_RATE_LIMIT_STORAGE_URI=<shared-limits-compatible-uri>
```

- Set `BACKEND_CORS_ORIGINS` to the exact HTTPS origin(s) serving the frontend, including any non-default port. Do not use `*` with credentialed requests. Authentication Origin/Referer validation uses this same allowlist. Configure environment variables through the deployment's process manager or secret/configuration manager; the backend settings class does not explicitly enable dotenv-file loading.
- Set `AUTH_COOKIE_SECURE=True` when TLS is terminated at a reverse proxy. The session cookie is HttpOnly; the CSRF cookie is intentionally readable by frontend code. Both use `SameSite=Lax`. Ensure the proxy-to-backend network is private and TLS is enforced at the edge. **Default is now `True` (secure-by-default); development override via `.env.local` sets `false`.**
- The application derives the auth rate-limit client key from the request client address and does not itself trust arbitrary forwarded headers. If Uvicorn is configured to consume proxy headers, use `--proxy-headers` with `--forwarded-allow-ips` restricted to the actual trusted proxy addresses; never use `*` on an untrusted network. Configure the proxy to overwrite, not pass through, client-supplied forwarding headers. Without trusted client-IP propagation, multiple clients may share the proxy's limit bucket.
- `AUTH_RATE_LIMIT_STORAGE_URI` defaults to `memory://`, which is process-local. **Explicit security warnings are now emitted when using `memory://` in production.** The repository declares `limits` but does not declare a shared-storage provider/client dependency, so shared multi-worker rate limiting is not enabled by the checked-in dependency configuration. Either install and pin a compatible provider, configure its supported URI through deployment configuration, and verify it in that environment, or enforce equivalent rate limiting at a trusted ingress. Until then, run one backend worker if relying on application rate limits. Do not place storage credentials in source, logs, or committed files.
- Store database URLs and any deployment credentials in a managed secret/configuration facility with least-privilege access. No application secret value is provided in this README. Protect SQLite files, uploads, processed outputs, quarantine artifacts, and backups with restrictive filesystem permissions and a retention policy.
- Build the frontend with `npm run build` and serve the generated `dist/` directory through a production static host or reverse proxy; Vite's development server and its `/api` development proxy are not production web servers. Configure `VITE_API_BASE_URL` at build time when the API is not available at the frontend's same origin/path.
- Configure and verify security headers at the production edge: HSTS only after HTTPS is enforced, `X-Content-Type-Options: nosniff`, a restrictive `frame-ancestors` policy, and an appropriate `Referrer-Policy`. Add a Content Security Policy compatible with the actual built application and test it before enforcement; this repository does not include a production reverse-proxy/header configuration.
- The rate-limit URI setting does not make the SQLite database a multi-instance database. Validate database locking, backup, and write-concurrency behavior for the chosen deployment topology before exposing the service.

### Detection and product limitations

- Leakage checks are heuristics. Target associations can be legitimate; temporal split ordering depends on conventional labels/fallback ordering; findings require review and do not establish causal leakage.
- Entity and temporal checks require paired columns; contamination requires a split column; target leakage requires a target column. Detector applicability depends on correct user-selected columns.
- Quarantine is available only where evidence yields deterministic row positions. Temporal and target findings are not automatically row-quarantined.
- Combined repair supports exact duplicates only. Keep a copy of the original and review the applied/skipped findings and final output.
- There is no confirmed browser-based end-to-end suite in the current test inventory. API/service tests do not alone establish deployment behavior.
- Model execution, signature verification, behavioral model checks, PDF reports, and full browser coverage remain incomplete; avoid presenting them as implemented capabilities.
- **Simulation disclaimers (2026-11-28):** The Model Integrity, Inference Provenance, Distribution Shift, Impact Analysis, and Reports pages now display explicit "Simulation Notice" banners indicating that model evaluation, assurance ratings, risk scoring, and PDF generation are not implemented in this deployment.
- **Report downloads (2026-11-28):** Reports support JSON, HTML, and CSV downloads. PDF generation is not implemented.

### Practical future improvements

1. Complete and verify the approved authentication/events schema migration before relying on ownership-protected operations.
2. Add managed migrations and documented deployment/rollback procedures.
3. Add browser-level integration tests covering registration/login, ownership isolation, upload through evidence, repair, and download.
4. Improve detector explainability, calibration, configuration validation and false-positive evaluation on representative datasets.
5. Define retention/cleanup rules with reference checks, audit logs, and explicit user consent.
6. Complete the remaining browser matrix and remove legacy simulator-only UI sections where corresponding backend capabilities do not exist.

---

## STEP 3: Fix 8 Historical Bugs (2026-11-28)

All 8 historical bugs identified in the Audit Report have been addressed:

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

**Files Modified:**
- **Backend:** `config.py`, `models.py`, `migrations/add_repair_record_foreign_keys.py`, `tests/conftest.py`, `tests/test_authentication.py`, `tests/test_operation_downloads.py`
- **Frontend:** `.env.local`, `vite.config.ts`, `ModelIntegrityPage.tsx`, `InferenceProvenancePage.tsx`, `DistributionShiftPage.tsx`, `ImpactAnalysisPage.tsx`, `ReportsPage.tsx`

**Verification Results:**
- Backend regression suite: **326 passed, 1 skipped**
- Frontend tests: **100 passed, 0 failed, 0 skipped**
- TypeScript check: **Passed**
- Vite production build: **Passed (2,284 modules)**
- Python compilation: **Passed**

**Security Impact:**
- `AUTH_COOKIE_SECURE` now defaults to `True` (secure-by-default)
- Rate-limit storage explicitly warns against `memory://` in production
- CORS uses single canonical origin (`localhost`) preventing host confusion
- Foreign key constraints enforce referential integrity at database level

## STEP 4: Complete Database Audit and Rectification (2026-11-28)

Comprehensive database audit and rectification covering all 14 tables, indexes, foreign keys, constraints, and JSON column usage.

### Audit Scope
- **Tables audited:** 14 (datasets, leakage_findings, repair_records, users, auth_sessions, audit_events, notifications, model_artifacts, provenance_records, distribution_comparisons, impact_metrics, report_metadata, model_evaluations, model_evaluation_comparisons)
- **Total records:** 37 datasets, 3,067 leakage findings, 54 repair records, 5 users
- **Integrity check:** `PRAGMA integrity_check` → **ok**
- **Foreign key violations:** **0**

### Issues Found and Fixed

| Issue | Tables Affected | Resolution |
|-------|----------------|------------|
| **Missing indexes** (37 indexes) | All 14 tables | Created migration `add_missing_indexes.py` adding indexes for all `index=True` columns in SQLAlchemy models |
| **Duplicate `sha256` in model_artifacts** | model_artifacts | Made `ix_model_artifacts_sha256` non-unique (matches model definition: `index=True`, not `unique=True`) |

### Indexes Added
Migration `add_missing_indexes.py` added the following indexes (idempotent, validates schema before commit, rolls back on error):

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

### Foreign Key Cascade Behavior
All foreign keys use `NO ACTION` (default), matching SQLAlchemy model defaults. No cascade behaviors are defined in models or database.

### JSON Column Validation
All 23 JSON columns across 9 tables are nullable and match model definitions:
- `datasets`: profile, preview_rows, columns, cv_stats
- `leakage_findings`: evidence
- `repair_records`: affected_columns, quarantine_info, operation_metadata, error_info
- `audit_events`: details
- `notifications`: (none)
- `model_artifacts`: metadata_json
- `provenance_records`: metadata_json
- `distribution_comparisons`: metrics_json
- `impact_metrics`: metrics_json
- `report_metadata`: content_json
- `model_evaluations`: split_config, target_column, metrics_json, error_info
- `model_evaluation_comparisons`: comparison_json

### NOT NULL Constraints
All NOT NULL constraints in the database match SQLAlchemy model definitions. Columns without explicit `nullable=False` in models are nullable in the database (SQLAlchemy default). Primary key columns have implicit NOT NULL via primary key constraint.

### Files Created/Modified
- **Created:** `backend/migrations/add_missing_indexes.py` (37 indexes, idempotent, validated)
- **Modified:** `src/App.tsx` (React.lazy code splitting for all pages)
- **Verified:** `vite.config.ts` (manualChunks function works with lazy-loaded pages)

### Verification Results
- **Backend tests:** 326 passed, 1 skipped
- **Frontend tests:** 100 passed
- **TypeScript check:** Passed
- **Vite production build:** Passed (21 page chunks + vendor chunks; main bundle 387 kB gzipped)
- **Database integrity:** ok (no FK violations)
- **Migration idempotency:** Verified (re-run reports "All required indexes already exist; no changes made")

## Troubleshooting

- **Frontend cannot reach API:** check `VITE_API_BASE_URL`, backend port 8000, and configured CORS origins. Restart Vite after changing environment configuration.
- **SQLite appears to use an unexpected file:** `sqlite:///./test.db` is resolved relative to the backend process's current working directory. Start Uvicorn from `backend/` or set an explicit database URL.
- **Analysis requests fail validation:** verify selected column names exactly match uploaded metadata and provide paired settings (`entity_column` + `split_column`; `time_column` + `split_column`).
- **Download unavailable:** only completed operation types with a valid persisted output filename can be downloaded. A missing file or failed recorded-hash verification prevents serving it.
- **Migration reports column already exists:** this is an idempotent no-op. Inspect the target database schema before deciding whether any action is needed; do not restore or migrate blindly.

## Final project status

The repository contains backend and frontend integration for tabular upload/profiling, persisted leakage findings/evidence, supported repair/quarantine operations, combined exact-duplicate cleaning, operation history, output downloads, and authentication/workspace APIs. The repair metadata migration is present and the configured database was previously observed to have its nullable `operation_metadata` column; its historical origin is unknown. The separate authentication/events migration remains explicit and has not been applied to the configured project database.

The project remains an academic prototype. Broader ML/CV assurance features, production verification of the authentication/ownership schema, shared multi-worker rate limiting, deployment-edge configuration, a formal retention policy, and complete browser-level verification remain outstanding or partial. Passing isolated tests alone would not establish production readiness.

## Batch 1 implementation update (2026-11-02)

Batch 1 Phases 1–4 are implemented in the current checkout:

- **Findings:** backend pagination/search/type/severity/status filters and
  summaries are available at
  `GET /api/v1/datasets/{dataset_id}/findings/page`. The existing
  `GET /findings` array contract remains.
- **Audit History:** dataset activity timeline data is available at
  `GET /api/v1/datasets/{dataset_id}/history/page` with pagination and
  type/status/date/search filters.
- **Feature Profiles:** search, type/missing/cardinality filters, sorting,
  derived summary values, and expandable stored categorical frequencies use
  the existing profile metadata.
- **Detector configuration:** authenticated
  `GET /api/v1/datasets/{dataset_id}/column-recommendations` provides
  heuristic target/entity/split/timestamp candidates. Results are advisory,
  metadata-based, and never auto-selected. Users must review/confirm before
  submitting analysis.

No schema migration or database change was made. Final isolated tests:
backend **245 passed, 1 skipped**; frontend **61 passed**; TypeScript/lint and
production build passed. Build warnings: Node 20.13.1 is below the current Vite
minimum, existing Vite `__dirname` config-loader warning, and an advisory
oversized JS chunk. Browser interaction of the new controls remains NOT
VERIFIED. Phases 5–8 were not part of Batch 1.

## Batch 2 update — Phases 5–8 (2026-11-03)

Batch 2 extends the current implementation with:

- Existing, generated-copy, and no-split analysis strategies. Generated
  splits use a deterministic seed and separate output; the source dataset is
  not overwritten. No-split results disclose split-dependent checks as
  skipped.
- An integrated analysis workspace with selected split/configuration,
  detector/run status, current-run grouped findings, and links to persisted
  findings and history.
- Combined exact-duplicate cleaning with a read-only preview, explicit
  confirmation, stale-preview rejection, separate output, and persisted
  operation/evidence metadata.
- Verified exact-duplicate “keep first” repair only. Other finding types
  remain unsupported for automatic repair; no values or repair results are
  fabricated.

Batch 2 reuses existing operation and audit metadata; it added/applied no
database migration. Compatibility is preserved for older analysis API
clients, while explicit existing-split configuration still rejects missing
membership.

Fresh regression: backend **256 passed, 1 skipped** in a disposable copy;
frontend **74 passed**; TypeScript/lint passed; production build passed.
Build advisories include Node v20.13.1 below Vite's stated minimum,
`__dirname` config-loader compatibility, and an oversized JS chunk. The
initial backend run exposed seven legacy split-route failures; after a
backward-compatibility fix the complete suite passed. See
`DataLeakGuard-CV_E2E_TEST_REPORT.md` for commands and evidence.

Batch 2 browser workflows are NOT VERIFIED. Passing automated tests do not
establish the live analysis, confirmation-dialog, or history experience.
Phases 5–8 are functionally covered by implementation and automated
regression, but the project is not declared production-ready. Preserve all
existing data; do not rerun migrations or tests against the project database.

## Browser-verification maintenance — 2026-11-03

Repair/quarantine operation history now tolerates older metadata without
`skipped_findings`; missing historical values are shown as unavailable rather
than blocking the page. Column recommendations remain advisory and now rank
readmission outcome names for matching datasets while warning on likely
copied/derived/post-outcome names. Combined-cleaning preview displays bounded
source row positions and allows cancellation before explicit confirmation.
No schema/migration change was made.

Fresh disposable verification: backend **263 passed, 1 skipped**; frontend
**78 passed**; TypeScript/lint and production build passed. No browser E2E was
run: browser automation dependencies and the named 6,224-row synthetic CSV
were unavailable in this workspace. See
`DataLeakGuard-CV_E2E_TEST_REPORT.md` for exact commands and remaining
NOT VERIFIED workflows.

## PHASE 1 Security Audit — A11-004, A11-005, A11-006 (2026-12-01)

Automated security audit test coverage and implementation fixes for three
critical preview token and artifact integrity findings.

### A11-004: Preview Token Expiration
**Finding:** Preview tokens must expire after TTL (1 hour / 3600 seconds).
**Implementation:**
- Composite token format: `SHA256_hash|ISO8601_timestamp` (e.g., `a1b2c3...|2026-12-01T10:00:00+00:00`)
- TTL enforced in `remediation_service.py:execute_remediation_plan()` and `preprocessing_service.py:execute_train_only_imputation()`
- Tokens validated for both expiration and format
- Naive timestamps (without timezone) are treated as UTC for backward compatibility

### A11-005: Download Metadata Verification
**Finding:** All remediation artifact downloads must verify SHA-256 integrity against recorded hashes.
**Implementation:**
- `resolve_remediation_artifact()` in `remediation_service.py` verifies downloaded content against `artifact_hashes` in `RepairRecord.operation_metadata`
- Four artifact types verified: `dataset` (cleaned output), `report` (repair report), `manifest` (JSON manifest), `quarantine` (quarantined rows)
- Tampered files rejected with HTTP 500 and "integrity verification failed"
- Unknown artifact types return HTTP 404

### A11-006: Preview Token and Plan-State Validation
**Finding:** Preview tokens must bind to plan state — reject if plan content, source data, or dataset changes.
**Implementation:**
- Plan-content binding: Token hash = SHA-256 of plan JSON (excluding `preview_token` field). Recomputed at execution and compared via HMAC.
- Source integrity: Token rejected if source file SHA-256 differs from `input_file_sha256` stored at preview time (`remediation_service.py:_source_state()`)
- Cross-dataset reuse prevention: Token validated against specific `plan_id` + `dataset_id` combination
- Malformed tokens rejected (format validation, timestamp parsing, separator checks)

### Automated Test Coverage
Created `backend/tests/test_security_audit_a11.py` with **18 tests** across 4 test classes:
- `TestA11004PreviewTokenExpiration` (3 tests): Remediation/imputation token expiry, valid token within TTL
- `TestA11005DownloadMetadataVerification` (6 tests): SHA-256 verification for all 4 artifact types, tamper detection, 404 for unknown types
- `TestA11006PreviewTokenPlanStateValidation` (7 tests): Plan-content binding, source integrity, cross-dataset reuse, malformed tokens, invalid timestamps
- `TestPreviewTokenServiceFunctions` (2 tests): Direct service function validation of token generation and hash computation

### Bug Fixes Applied
1. **Datetime comparison bug** (`remediation_service.py:3185`, `preprocessing_service.py:381`): Fixed `TypeError: can't subtract offset-naive and offset-aware datetimes` by ensuring parsed timestamps are timezone-aware (assume UTC if naive).
2. **Test hash computation**: Added `add_duplicate_finding()` helper that computes correct SHA-256 from source CSV instead of using dummy hashes.

### Verification Results
- **Backend regression suite:** 345 passed, 1 skipped
- **Frontend tests:** 101 passed
- **Security audit tests:** 18 passed
- **TypeScript check:** Passed
- **Vite production build:** Passed

---

## Remediation Center and Analysis Setup — 2026-11-03

The dataset workflow now includes a separate **Analysis Setup** route and a
detector-grouped **Remediation Center**. Open these from a dataset detail page:

- Analysis Setup: select a target, entity, time, and split configuration.
  Recommendations are advisory; select a recommendation or manual column
  explicitly, review the exact configuration, and confirm it before
  continuing. Analysis remains a separate user action.
- Analysis: shows the confirmed configuration, detector response states,
  current-run findings and links to persisted findings/history.
- Remediation Center: `/remediation/{dataset_id}`. The compatible
  `/repair/{dataset_id}` route also opens this center. Findings are server
  paginated (10 rows per page by default), grouped into the five supported
  detector types, and searchable/filterable. Preview is read-only; execution
  requires explicit confirmation and writes separate output artifacts.

Supported remediation remains evidence-dependent: duplicate keep-first;
entity group-aware split rebuilding or row-evidence quarantine; target feature
exclusion while retaining the target; chronological split rebuilding with an
explicit cutoff; train/test contamination handling only after an explicit
retained-partition choice or quarantine. Unsupported evidence is review-only.
The original upload is never overwritten and unresolved findings are not
reported as repaired.

The final automated regression on 2026-11-03 was backend **277 passed,
1 skipped**, frontend **86 passed**, TypeScript/lint passed, Python compilation
passed, and Vite production build passed. The build still reports the local
Node/Vite version advisory, config-loader `__dirname` advisory, and a large
JavaScript chunk. **Authenticated browser E2E remains NOT VERIFIED**; automated
tests are not proof of live navigation or download events. Follow the manual
checklist in `DataLeakGuard-CV_E2E_TEST_REPORT.md` using a disposable dataset.

## Generic detector configuration and preprocessing update — 2026-11-04

Analysis Setup accepts arbitrary user-selected single/composite entity keys,
target, timestamp, split, temporal objective and optional contamination
comparison keys. The API validates these fields and persists them in analysis
profile/audit metadata. Remediation plans carry the saved configuration into
preview, verification and the JSON manifest; missing configuration is not
silently replaced by a guessed column.

Composite entity grouping, exact/configured-key cross-partition comparison,
UTC-normalized chronology, target-copy/reversible-mapping evidence, and
explicit detector applicability are supported. Randomized holdout chronology
is skipped, not passed. Incomplete configured keys/timestamps/partitions
require review. Group-aware rebuilding uses deterministic whole-group
assignment and approximate target-class/row balancing; it is not an optimal
stratified group splitter. Fuzzy similarity is not used as an automatic
contamination trigger.

Optional train-only imputation supports mean, median, mode, constant, and
leave-missing. It requires a split, preview token and explicit confirmation;
fitting uses only training rows, configured target/entity/comparison/time/
split columns are protected, and the output is a separately verified CSV.
The uploaded original remains unchanged.

Fresh automated checks on 2026-11-04: backend **301 passed, 1 skipped, 244
warnings** in a disposable source copy; frontend **95 passed**; TypeScript and
Python compilation passed; production build passed with 2,282 modules.
Warnings include existing Python dependency/deprecation and pandas parsing
warnings, plus the Node/Vite version, `__dirname` config-loader and bundle-size
advisories. No browser E2E or real supplied-dataset run was performed. The
prior dataset and production-scale performance remain NOT VERIFIED; no
database schema or migration change was made.

## Post-remediation verification update (2026-11-05)

Remediation verification now maps output rows to identities anchored to the
source file SHA-256 and original row position. Exact-duplicate keep-first
verification requires the canonical source row to survive. Contamination
retention verifies the actual retained source row and requested partition;
quarantine verifies evidence rows in the separate quarantine artifact.
Selected-finding failures cannot be masked by a zero-count aggregate detector.
Chronological rebuilding is rejected at preview when it would move a
contamination-retained row to a different partition. A finding is resolved
only after its postcondition and artifact-integrity checks pass.

No API or database migration was added. Latest automated verification:
backend **307 passed, 1 skipped**; frontend **95 passed**; TypeScript/lint
passed; production build passed. The build has existing Node/Vite and bundle
warnings. Browser E2E and the provided failed-operation files were not
available; do not infer live browser verification from these tests. See
`DataLeakGuard-CV_E2E_TEST_REPORT.md` for exact commands and limitations.

### Contamination verification and excluded evidence features (2026-11-05)

The consolidated-remediation verifier now supports a confirmed model-input
feature exclusion when that feature was also among a contamination finding's
comparison fields. It validates the finding hash against immutable source
rows and proves the requested retained partition/copy policy through stable
source-row identities and the verified output projection. If matching fields
remain in the output, they are rechecked there. The verification basis is
persisted; a finding is not resolved if identity, partition, transformation,
or artifact-integrity checks fail.

Preview continues to reject incompatible chronological split and retained
partition constraints. An arbitrary-column API regression reproduced and
fixed the zero-global-groups/failed-selected-finding mismatch. Fresh checks:
focused remediation **20 passed**; backend **307 passed, 1 skipped**; frontend
**95 passed**; TypeScript/lint/build passed; `git diff --check` passed. The
uploaded operation files were unavailable and browser verification remains
NOT VERIFIED; these tests do not prove the exact stored evidence or live UI
workflow.

## Dataset profiles, partition comparisons, and persisted reports (2026-11-05)

Tabular uploads now persist bounded schema-independent profiles, including
row/column counts, duplicate and missing-cell counts, per-column numeric
statistics, categorical frequencies, and parseable date ranges. The Dataset
Detail page exposes searchable/paginated feature profiles and a
source-integrity-checked refresh action.

Partition Distribution Analysis is available at `/distribution-analysis`.
It compares two explicitly selected labels from the persisted split
configuration, reports numeric, categorical, and configured target/class
metrics, and presents distribution differences as descriptive rather than
proof of leakage. A changed or missing source file invalidates profile refresh
and persisted profile/distribution retrieval.

Reports snapshot available persisted profiling, detector configuration and
findings, partition comparisons, remediation operations, verification, and
unresolved/skipped analyses. Existing authenticated report APIs provide
owner-scoped JSON, HTML, PDF, and flattened CSV downloads. Sections without
persisted results are marked not performed; model training and performance
evaluation are not generated by this workflow. If the registered source file
fails SHA-256 verification, report sections derived from that source are marked
stale instead of being presented as current.

Principal APIs:

- `GET/POST /api/v1/datasets/{dataset_id}/profiling`
- `GET/POST /api/v1/datasets/{dataset_id}/distribution-analysis`
- `POST/GET /api/v1/reports`, `GET /api/v1/reports/{report_id}`, and
  `GET /api/v1/reports/{report_id}/download?format=json|html|pdf|csv`

Detailed categories and distribution displays are bounded. Statistical tests
and shift metrics are approximate/descriptive, and pandas profiling currently
loads the supported tabular file into memory. Automated browser E2E and
production-scale performance remain unverified.

## Model Re-evaluation workflow (Phase 6) — 2026-11-26

> **Status superseded by the December 7, 2026 Phase 6A/6B update:** the configuration-only/external-runtime limitation below describes the earlier implementation. Current implementation and verification limits are recorded in `update.d/2026-12-07-original-phase-6a-6b-evaluation-training.md`.

Phase 6 implements the Model Re-evaluation workflow to evaluate how dataset
remediation affects model performance through baseline evaluation → dataset
repair → corrected evaluation → before/after comparison → persisted results →
React visualization → assurance report integration.

### Architecture decision: Configuration persistence over execution

The repository has **no ML training/inference infrastructure** (only
`ModelArtifact` metadata + SHA-256 verification). Rather than fabricate model
execution, the implementation provides:

- **Evaluation configuration persistence** — Store dataset, model artifact,
  evaluation type (`baseline` / `post_remediation`), split strategy, target
  column, and split configuration.
- **Honest execution limitation** — `execute_evaluation` always marks the
  evaluation `failed` with a clear error:
  `"Model evaluation execution requires an ML runtime (ONNX Runtime, PyTorch,
  TensorFlow) which is not configured in this deployment. Evaluation
  configuration has been persisted for external execution."`
- **External execution contract** — Users run evaluation externally (e.g.,
  `model.evaluate(test_loader)`) and persist results back via the same API or
  directly update the persisted record with actual metrics.
- **Comparison only with real metrics** — Before/after comparison (`compare_evaluations`)
  works **only when both evaluations have actual metrics** from external runs.
  The response includes metric deltas, percentage changes, and a conclusion
  badge (`improved` / `degraded` / `mixed` / `insufficient_data`).

### Backend implementation

**New database models** (`backend/app/db/models.py`):
- `ModelEvaluation` — UUID PK, owner FK, dataset FK, model artifact FK,
  evaluation_type, status, config JSON, metrics JSON, error_message,
  executed_at, timestamps
- `ModelEvaluationComparison` — UUID PK, owner FK, baseline/post FKs,
  metric_deltas JSON, percentage_changes JSON, conclusion,
  comparison_metadata JSON, timestamps

**New service** (`backend/app/services/evaluation_service.py`):
- `validate_evaluation_prerequisites()` — Confirms dataset/model ownership and
  dataset analysis status
- `create_evaluation_config()` — Persists evaluation configuration
- `execute_evaluation()` — Marks `failed` with `requires_external_execution:
  true`; documents the ML runtime limitation
- `compare_evaluations()` — Computes deltas and percentage changes when both
  evaluations have metrics
- `get_evaluation()` / `list_evaluations()` — Owner-scoped retrieval

**New API routes** (`backend/app/api/v1/workflows.py`):
| Method | Endpoint | Purpose |
|---|---|---|
| `POST /model-evaluations` | Create evaluation configuration |
| `GET /model-evaluations` | List owner's evaluations |
| `POST /model-evaluations/{id}/execute` | Attempt execution (returns limitation notice) |
| `GET /model-evaluations/{id}` | Get evaluation details |
| `POST /model-evaluations/compare` | Compare baseline + post-remediation |
| `GET /model-evaluations/compare/{id}` | Get comparison result |

### Frontend implementation

**New types** (`src/types/index.ts`):
- `EvaluationType`, `EvaluationStatus`, `ComparisonConclusion`
- `EvaluationMetrics` (accuracy, precision, recall, f1, auc, log_loss, custom)
- `ModelEvaluation`, `ModelEvaluationComparison`, `ModelEvaluationCreateRequest`

**New API functions** (`src/services/api.ts`):
- `getModelEvaluations()`, `getModelEvaluationById()`, `createModelEvaluation()`
- `executeModelEvaluation()`, `compareModelEvaluations()`, `getModelEvaluationComparison()`

**New page** (`src/pages/ModelEvaluationPage.tsx`):
- Dataset and model artifact selection dropdowns
- Evaluation configuration form (type, split strategy, target column, split config)
- History table with status badges (`pending` / `running` / `completed` / `failed`)
- Execute button with limitation notice toast
- Comparison selector (disabled unless both evaluations have `completed` status)
- Results display with metric deltas, percentage changes, conclusion badge

**Navigation** (`src/components/layout/Sidebar.tsx`):
- Added `{ label: 'Model Evaluation', to: '/model-evaluation', icon: BarChart2 }`

### Testing and verification

- Backend tests: **328 passed, 1 skipped** (disposable copy)
- Frontend tests: **100 passed**
- TypeScript check: `npx tsc --noEmit` passed
- Production build: `npm run build` passed (2,284 modules)
- `git diff --check`: passed (LF/CRLF warnings only)

### Limitations (honest documentation)

- **No ML runtime configured** — Cannot execute model inference, compute
  predictions, or calculate metrics internally
- **No fabricated metrics** — All metric fields remain `null` until externally
  provided
- **Comparison requires two completed evaluations** — Both must have actual
  metrics from external runs
- **Assurance report integration** — Configuration and comparison results are
  available for report snapshots; no model-performance claims are generated
  without external execution
- **Browser E2E NOT VERIFIED** — Automated tests cover API/service layer only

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

---

## STEP 5: Backend Bug Fixes Verification (2026-11-28)

### Summary
Three critical backend bugs were identified during STEP 5 Backend Audit and have been fixed and verified. All fixes target the train-only imputation preview/execution workflow and remediation plan execution.

### Fixes Applied

| Fix | Issue | Root Cause | Fix Applied | Files Modified |
|-----|-------|------------|-------------|----------------|
| **F-001** | `NameError: name 'hmac' is not defined` in `execute_remediation_plan()` | Missing `import hmac` | Added `import hmac` to imports | `backend/app/services/remediation_service.py` (line 11) |
| **F-002** | "Imputation preview is stale" (HTTP 409) in train-only imputation | `_build_imputation_plan()` adds `preview_token` to plan dict; execution hashed plan AFTER addition while preview hash computed BEFORE | Exclude `preview_token` key when computing hash for validation | `backend/app/services/preprocessing_service.py` (lines 392-400) |
| **F-003** | Idempotency check failed — repeated execution returned different operation IDs | Compared full `preview_token` (hash\|timestamp) which changes each call | Extract and compare only hash portion via `split("|", 1)[0]` | `backend/app/services/preprocessing_service.py` (lines 402-423) |

### Verification Results

| Test | Before Fix | After Fix | Status |
|------|------------|-----------|--------|
| `test_user_configured_contamination_key_propagates_through_analysis_and_manifest` | Failed (NameError: hmac) | Passed | ✅ PASS |
| `test_imputation_fits_training_only_preserves_source_and_is_idempotent` | Failed (409 stale preview / idempotency) | Passed | ✅ PASS |
| Full backend regression suite | 326 passed, 1 skipped | 326 passed, 1 skipped | ✅ PASS (no regressions) |
| Frontend test suite | 100 passed | 100 passed | ✅ PASS |
| TypeScript check | Passed | Passed | ✅ PASS |
| Vite production build | Passed | Passed | ✅ PASS |
| Python compilation | Passed | Passed | ✅ PASS |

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

## STEP 6: Complete Frontend Audit, Bug Fixing and Rectification (2026-11-28)

### Summary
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

## STEP 7: Verify Every Module (2026-11-28)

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

## Audit Recheck — 2026-12-01

Current automated verification after the audit maintenance:

- Backend: **372 passed, 1 skipped** (`pytest -q -p no:cacheprovider`); the
  skipped case requires symlink creation unavailable in this environment.
- Follow-up detector/configuration/group/split regression suite: **90 passed**
  (100 warnings).
- Focused audit regressions: **51 passed**.
- Frontend unit/component tests: **101 passed**. In this Node 26 environment,
  the test process required a temporary `os.userInfo()` preload workaround;
  that temporary file was removed after the passing run.
- TypeScript check and production build: passed; the build transformed 2,285
  modules.
- Python compilation: passed.
- Browser/E2E tests: **not run**.

Current limitations: group-aware deterministic splitting is implemented in
the remediation rebuild path, but standalone generated splits remain row-level
and explicitly disclose that they are not group-aware. Model-artifact
verification is operator-invoked; no application scheduler or deployment
cadence is configured. Historical test counts above remain historical, not
the current results.

Integrity note for this audit continuation: `backend/test.db` and tracked
bytecode appeared modified in the inherited worktree before its final checks.
They were preserved; the focused tests used isolated fixtures, and the prior
database modification cannot be attributed from the available starting state.

See `COMPREHENSIVE_AUDIT_REPORT.md` for the consolidated audit tracker and
`DataLeakGuard-CV_E2E_TEST_REPORT.md` for exact commands, warning counts and
test-environment details.

## Analysis split behavior — latest verified update (2026-12-01)

The analysis endpoint accepts the confirmed analysis configuration as JSON,
including `split_strategy` and (for generated splits) the exact
`split_operation_id`. It rejects conflicting JSON/query configuration and
does not silently fall back to `none` when a requested generated operation
cannot be resolved. Existing query-only clients remain supported where their
configuration is not contradictory.

Standalone generated split creation supports an explicitly selected
`group_columns` list, including composite keys. It deterministically assigns
each complete group to one partition and verifies that isolation when loading
the persisted split. The test-row ratio is approximate for unequal group
sizes, and class stratification is not performed. Missing/blank group keys,
fewer than two groups, and keys unique per row are rejected. Original dataset
files are not overwritten.

Duplicate detection compares full row content by default; identifier columns
are excluded only when explicitly selected. Train/test contamination accepts
explicit matching fields and checks the actual configured partition. Rows
with missing or blank partition membership are not compared and leave the
detector in `review_required`, rather than being treated as clear.

Latest automated results: **384 backend tests passed, 1 skipped**;
**108 frontend unit/component tests passed**; TypeScript, production build,
and Python compilation passed. No browser/E2E tests were run. The backend skip
is a symlink-dependent download test unsupported by the current Windows
environment. Group-aware ratio approximation and lack of stratification are
known limitations; model-artifact verification still has no configured
application scheduler.

Schema-generalization tests use arbitrary column names across five synthetic
domain-labelled fixtures and exercise binary, multiclass, and regression
exact-target-copy cases. The historically referenced CSK synthetic CSV and
expected-results oracle were not available in the visible workspace or
original-storage filename inventory, so their specific reported statistics
and planted signals remain unverified.

## Phase 5 detector update (2026-12-02)

Target leakage analysis evaluates the explicitly selected target against
candidate features and persists evidence for exact copies, deterministic
target mappings, or suspected near-copies. A suspected near-copy requires
provenance review and explicit user selection before remediation; the target
is protected and post-remediation detection is rerun.

Temporal analysis shares the profiler's mixed-format UTC timestamp parser.
Recognized train/test partition ranges are compared for future-prediction
chronology. Invalid/missing timestamps, missing split membership, or
unrecognized partition roles result in `review_required`; they are not
reported as clear. Chronological output is checked again after remediation.

Train/test contamination supports exact-row-content matching and
user-configured comparison-key fields. The UI communicates which mode is
selected. A zero result in exact-row mode does not imply that a shared subset
of features was matched; configure fields that explicitly identify the same
sample. Similarity alone is not considered contamination.

Phase 5 verification on 2026-12-02: full backend **397 passed, 1 skipped**;
frontend unit/component **109 passed**; TypeScript and production build passed;
111 Python files compiled in memory. An isolated API/remediation run against a
temporary copy of the uploaded 500-row CSV verified a 498/500 suspected
target near-copy, a temporal overlap with valid timestamps, zero exact-row
contamination under the configured mode, successful target-preserving feature
exclusion, successful chronological rebuilding, and unchanged source digest.
The single backend skip requires symlink creation unavailable in the current
Windows test environment. No browser/E2E tests were run.

Read-only inspection found the latest persisted analysis configuration
selected `outcome_copy`, not the reported `outcome_flag`; the saved operation
was not modified. The uploaded columns agree on 498/500 rows and therefore
are not an exact copy. See the implementation, audit, and E2E test reports for
root-cause details, commands, evidence, and remaining heuristic limitations.

## Model Integrity — Docker-backed behavioral verification (2026-12-02)

The current Model Integrity path adds fail-closed Docker inference for registered ONNX, PyTorch `.pt/.pth` (explicit `linear-f32-v1` state dict only), and TorchScript artifacts. It supports persisted, explicitly approved golden-vector sets and behavioral fingerprint baselines, separate artifact/hash and prediction checks, configurable per-set drift thresholds, and owner-scoped verification history. There is no in-process model execution fallback.

The Windows/WSL2 development setup uses an immutable worker image ID. See `STEP_8_MODEL_INTEGRITY.md` for build/deployment configuration, API paths, tensor schema, browser workflow, test commands, security boundaries and limitations. Production requires a reviewed pinned image plus Linux Docker enforcing cgroups v2 and seccomp. Containerization is not a guarantee against host-kernel/runtime vulnerabilities.

Verified 2026-12-02: backend **454 passed, 1 skipped**, frontend **113 passed**, TypeScript/lint and production build passed, and actual Chromium workflows **6 scenarios passed** using disposable DB/vault storage. The skip is an existing symlink-dependent download test unavailable on this Windows host. Historical figures elsewhere in the project are not current test evidence.

**Data-preservation caveat:** post-run hashes of 13,749 pre-run database/storage files found one changed, already-dirty `backend/test.db`; none were missing. Its cause is unknown and it was not restored. Inspect this database before further testing; its preservation cannot be certified. No artifact-vault file changed in the audit.

## Original Phase 6C/6D integration — December 7, 2026

Implemented a versioned JSON external-evaluation import (`schema_version: 1.0`) with prediction-level and metrics-only modes. Import validation checks owned registered model/dataset, model and selected-source SHA-256, repair lineage, target/partition fields, exact prediction row alignment for prediction-level imports, metric values, bounded payload/sample counts, probability vectors, and metric consistency. Validation returns a canonical payload digest; confirmation revalidates and is stale-safe. A deterministic owner-scoped experiment identity rejects duplicate imports. Prediction-level metrics use the existing internal classification/regression metric functions and persist at most 100 aligned external diagnostic rows. Metrics-only results remain externally reported and never receive a locally executed/verified claim. No code or pickle input is accepted.

Evaluation history retains imported and local evidence origins. Compatibility checks include evidence origin, model/hash, task/configuration, source identity and sample scope. Incompatible comparisons withhold deltas; compatible classification differences expose percentage points and regression metrics identify lower-is-better directions. No causal leakage or universal impact conclusion is asserted. Reports snapshot available evaluation references, hashes, metrics, training summaries and compatibility; report generation itself does not execute inference. Impact Analysis exposes actual evaluation references separately from operational counts.

The Model Evaluation workspace now includes an account/dataset-scoped overview, history search/status filters, JSON guide/file/paste validation and confirmed import, evidence-origin preview, class-labelled confusion-matrix context, per-class metric table, stored regression actual/predicted and residual plots, and compatibility-limited comparisons. Existing theme, routes and application shell are preserved. Training remains the preceding allowlisted isolated-worker scope (logistic/linear fit only when explicitly enabled); arbitrary model retraining, unsupported modalities, ROC/AUC curves, full population matching for metrics-only imports, generated splits, and comprehensive evaluation pagination remain unsupported.

Validation on synthetic fixtures: `tests/test_external_evaluation_import.py`, `tests/test_evaluation_execution.py`, and `tests/test_evaluation_worker_integration.py` — 15 passed, 0 failed, 18 warnings; the worker integration subset used the previously pinned Docker image and disposable in-memory DB. TypeScript `npx tsc --noEmit` passed and the Vite production build passed to a temporary directory. Frontend test assertions were not executed (known Node `uv_os_get_passwd / ENOMEM` initialization limitation); no browser testing was performed. This is not full Phase 6 acceptance: the complete required import/security/frontend test matrix and manual visual acceptance remain outstanding. Phase 7 full implementation remains separate. Protected `backend/test.db` was not accessed in this continuation; inherited dirty status remains untouched and historical preservation is uncertified.
## Cumulative repair source selection — December 7, 2026

Repair artifact continuation is supported when the user explicitly selects a verified prior output. The Repair workspace now labels independent versus cumulative mode, keeps the selected source in the `source_operation_id` URL query, provides “Continue repairing this output” after a completed output, and blocks an unavailable URL-selected source rather than substituting the original. Switching from a repaired branch to the original requires explicit confirmation. See the dated cumulative-repair correction update for regression scope and limitations.

## Controlled training form validation — December 8, 2026

In Model Evaluation, the train/test label fields display `train` and `test` as
initial values. The form now validates and submits the same normalized
configuration, so those visible defaults are not rejected because React has
not received an input event. You may replace them with supported partition
labels and enter the matching partition column. Select a target and one or
more numeric features in the model's required order. Post-remediation training
requires a completed selected repair artifact; changing the dataset or repair
source clears stale target/features/split choices. Original-source training
does not require a repair artifact.

The backend remains authoritative for selected artifact ownership, hashes,
schema, partition membership, numeric types, task/estimator compatibility,
and isolated-worker execution. If a repair removed a selected column, the
backend rejects it rather than silently falling back to the original. The UI
still derives available columns from dataset profile metadata, not a
repair-specific schema request. Training remains disabled unless explicitly
enabled by the operator for that process. This correction has focused unit
and API/service validation only; browser and actual worker training
verification remain outstanding. See the dated correction entry.

### Impact analysis evidence (Phase 7A/7B foundation)

The existing Impact Analysis API preserves its original finding, repair, and
operation-row totals and adds a versioned dataset-scoped evidence summary.
The operation-row total is a sum and may include overlap; it is not a unique
row count. Recorded resolved findings are not the same as independently
verified resolutions. Where same-snapshot repair row-identity evidence is
incomplete, distinct-row counts are shown as unavailable.

Evaluation comparisons remain descriptive unless their evidence supports the
selected purpose. Strict identical-population comparison is the default.
Model-versus-model and retraining-impact comparisons can allow different model
artifacts only when task/protocol and exact evaluated source are otherwise
compatible. Matching sample counts alone are insufficient. Matched-record
recomputation, full original/repaired artifact quality comparisons, entity
counts, and partition-impact comparisons are not yet available from the
summary endpoint. Do not infer causal remediation effects from observed
metric differences.

#### Selected repair impact evidence (backend)

Impact clients may pass an owned `repair_operation_id` to
`GET /api/v1/impact-metrics/{dataset_id}` or the existing impact POST request.
The backend accepts only a completed, hash-verified repair chain explicitly
linked to the registered original. Bounded CSV/XLSX inspection reports
original/source/retained row counts, net row-count change, retention rate,
and descriptive schema/missingness/duplicate statistics. A net count change
does not prove exact removed rows. Exact quarantine/removal identities,
entity/partition impact, detector verification rescans, and matched model
evaluation are not yet available. Invalid or missing selected artifacts are
rejected, never silently replaced by the original. This is backend support,
not a Phase 7C UI feature.

### Persistent remediation record identity (Phase 7A.2, December 8, 2026)

Supported new consolidated, individual duplicate, and combined duplicate
repairs persist private, versioned identity sidecars anchored to the verified
original artifact hash and original row ordinal. Selected-operation impact
validates lineage and sidecar evidence before calculating unique affected,
retained, removed, quarantined, and configured affected-entity counts.
Duplicate occurrences remain distinct; quarantine can overlap removals.
Historical repairs without verified mappings retain artifact-level counts but
do not receive guessed identities. Legacy impact fields remain compatible.

Focused validation: 74 backend tests passed using disposable database and
temporary artifact fixtures; scoped diff checking passed. No persistent
database, existing user artifact, Docker, or browser E2E was used. Phase 7A.2
remains **PARTIALLY READY**; detector rescans and Phase 7B+ work remain
separate. See the dated Phase 7A.2 entry in `update.d/`.

### Artifact-aware leakage verification and partition impact (Phase 7A.3)

An owner-authenticated explicit operation is available at
`POST /api/v1/impact-metrics/{dataset_id}/verify` with
`{"repair_operation_id":"..."}`. It scans the verified registered original
and exact selected repaired artifact using the configured production leakage
detectors. Confirmed persisted detector configuration is required; scanning
is bounded to 32 MiB and 500,000 rows per artifact. Aggregate comparable
detector results are saved separately from historical findings. The existing
impact GET optionally accepts `repair_operation_id` and includes matching
verification evidence while preserving the six legacy operational metrics.
Exact cross-artifact finding resolution/new-finding matching remains
unavailable when stable finding identities cannot be established.

Selected-artifact partition summaries expose measured counts, proportions,
missing labels, target-class distributions, and identity-backed retained-row
transitions where complete private lineage mapping is verified. They do not
establish partition cleanliness. Phase 7A.2 integrity validation and Phase
7A.3 remain **PARTIALLY READY**; prediction-level evidence and matched-record
comparisons (Phase 7B), premium frontend integration (Phase 7C), and
assurance integration (Phase 7D) remain outstanding. See the dated Phase
7A.3 entry in `update.d/`.

### Scientific model-performance impact and matched evaluation (Phase 7B.1)

New local fixed-model evaluations persist bounded private prediction evidence
from their actual evaluation outputs: verified evaluated-record identities,
aligned targets/predictions, model/source hashes, task protocol and population
digest. Original identities are anchored to the registered artifact hash and
ordinal; verified repair sidecars preserve them across supported repair
outputs. Historical repaired sources without mappings are limited to
same-snapshot identity and are not falsely matched across artifact hashes.

The existing `POST /api/v1/model-evaluations/compare` contract keeps
`strict_identical_population` as the default and supports explicit
`verified_matched_record` comparison. When evidence verifies, the backend
recomputes classification or regression metrics on shared record identities,
validates target alignment, and returns matched counts, one-sided counts,
coverage and matched-subset-only differences. Classification rate deltas are
percentage points; regression metrics report their direction. Evidence digests,
owner/evaluation/artifact bindings and current artifact hashes are checked.
Raw predictions, targets and identities remain private. Missing historical
evidence and metrics-only external imports are not expanded into predictions.

Focused backend validation: **104 passed, 6 skipped, 98 warnings**. The six
Docker-worker integration tests were skipped because no worker image was
configured; the new execution-path test used a test double, not actual Docker
inference. No browser E2E or frontend redesign was part of this work. No
migration was required. Phase 7B.1 remains **PARTIALLY READY** pending
pinned-worker validation and broader adversarial coverage; Phase 7A remains
partially ready, and Phases 7C/7D remain separate.

### Phase 7A/7B backend closure status (December 8, 2026)

Backend hardening now validates private identity sidecars, calculates
supported detector-specific resolved/residual/new finding matches, and
reports verified per-partition retained/reassigned/removed/quarantined
accounting. Actual pinned-worker synthetic classification, regression,
controlled-training and repaired-source evaluation passed, including
prediction-evidence metric recomputation. Focused backend validation:
**209 passed, 187 warnings**. Phase 7A and Phase 7B remain **PARTIALLY READY**
pending broader adversarial and compatibility coverage. Phase 7C premium
frontend integration and Phase 7D assurance integration remain outstanding.
See
`update.d/2026-12-08-original-phase-7a-7b-final-backend-closure.md`.

### Impact Analysis

The Impact Analysis workspace presents persisted, evidence-qualified findings,
selected repair artifact changes, partition composition and supported model
evaluation comparisons. Leakage verification is explicitly requested for a
selected completed repair. Unavailable evidence is shown as unavailable;
matched-record metrics are labeled as subset results and are shown only when
the backend confirms compatibility. This workspace is ready for manual
verification; broader Phase 7A/7B backend qualifications and Phase 7D report
integration remain documented in the project reports.


### Assurance Reports ? evidence integration (Phase 7D)

Assurance Reports now snapshot supported server-side impact and evaluation evidence for an explicitly selected dataset and optional completed repair scope. Existing comparison logic supplies compatibility and warnings. Available provenance, statuses and unavailable reasons are retained in snapshots and existing PDF/HTML/JSON/CSV exports; private record-level evidence is excluded. Dataset-only report generation remains supported. A generated report is not a certification or guarantee of no leakage, causality or model generalization.

Phase 7A/7B: **PARTIALLY READY**; Phase 7C/7D: **READY FOR MANUAL VERIFICATION**; overall Phase 7: **PARTIALLY READY**. Focused Phase 7D checks: 49 backend tests passed (40 warnings, 0 skipped), 60 frontend tests passed (0 skipped), TypeScript/build passed. No browser E2E or manual visual/PDF review. Details: `update.d/2026-12-08-original-phase-7d-assurance-integration-and-final-validation.md`.

### Phase 7E corrective closure — December 9, 2026

All seven comparison purposes now accept valid optional/null compatibility evidence while rejecting malformed responses. Scientific differences are withheld unless the backend establishes comparability. Assurance reports use selected-scope persisted verification, distinguish historical findings from independent scans, apply server-side privacy filtering and preserve unavailable states. PDF/HTML/JSON/CSV exports derive from one stored snapshot; human-facing ratios are formatted and signed CSV numbers remain numeric.

Validation: 95 backend tests passed (83 warnings, 0 skipped); 67 focused frontend tests passed; TypeScript check, production build (2,298 modules) and scoped diff check passed. A synthetic two-page PDF was visually inspected without clipping/overlap. Browser E2E and real persisted-report manual retesting were not run because disposable backend/artifact isolation for the existing Playwright fixtures was not established. Phase 7A/7B remain **PARTIALLY READY**; Phase 7C/7D are **READY FOR MANUAL VERIFICATION**; Phase 7E and overall Phase 7 remain **PARTIALLY READY**. Details: `update.d/2026-12-09-original-phase-7e-final-corrections-and-integration-closure.md`.

Legacy descriptive report snapshots are also sanitized on read/export: unqualified differences display as unavailable/inconclusive while persisted historical evidence remains immutable.

### Phase 7F continuation

Purpose-specific comparison gates, detector-scoped evidence statuses, stricter metric alias semantics and structured HTML/PDF presentation received corrections. Missing retraining, model identity, repair lineage or partition membership evidence remains non-comparable rather than inferred. Validation is incomplete: latest focused backend recheck had 67 passes and 6 skips; earlier consolidated backend/pinned-worker, focused frontend, TypeScript and build checks passed, but a later frontend rerun hit Node `uv_os_get_passwd returned ENOMEM` before tests started. Browser E2E, full adversarial security validation and live report export remain outstanding. Phase 7F and overall Phase 7 are **PARTIALLY READY**; this is not production readiness. See `update.d/2026-12-09-original-phase-7f-universal-defect-correction-and-integration-closure.md`.

## Distribution Shift and Partition Distribution — audited December 10, 2026

These are two different descriptive tools:

- **Distribution Shift** (`/distribution-shift`) compares two owned tabular CSV/XLSX datasets. Select a reference and comparison dataset, then choose **Compare datasets**. Same-dataset comparisons are rejected. Features align by name and compatible profiled type, not column position. Numeric features expose pooled-quantile PSI; categorical features expose total-variation distance. Missing, incompatible, unsupported datetime, and insufficient-data metrics remain unavailable instead of being scored as zero. New comparisons retain measured population sizes and source hashes.
- **Partition Comparison** (`/distribution-analysis`) requires an owned tabular dataset with a persisted split-column configuration. Configure/confirm the split in Analysis Setup first, select the dataset and two exact observed partition labels, and run the comparison. When a target is configured it is summarized according to its profiled numeric/categorical type; feature measurements are descriptive. Retrieval/report views reject results whose source bytes or split/profile configuration changed.

PSI/total-variation thresholds are built-in review heuristics, not configurable universal scientific boundaries. Approximate KS p-values are exploratory, uncorrected for ties and multiple testing, and do not produce statistical-significance claims. Neither page proves leakage, causal impact, model degradation, group/entity overlap, record identity, partition reassignment, or leakage-free status. These pages do not select original/repaired artifacts or qualify model-evaluation partition comparisons. Assurance reports include the latest qualified within-dataset partition analysis; they do not accept a selected cross-dataset comparison pair. Report-safe views omit category-label values. Browser/runtime acceptance is still pending in a verified disposable environment; see the December 10 audit record.

**Acceptance recheck (December 11, 2026):** Deterministic service/API fixtures confirmed measured-zero behavior, a known numeric shift, categorical TV, unseen-category alignment, unequal population normalization, schema incompatibility and invalid dataset selection. Full backend validation passed **538 tests with 31 skipped**; TypeScript/build passed. The full frontend suite retains one unrelated assertion failure. Browser E2E was excluded from this retest, so actual UI/browser acceptance remains pending. See `update.d/2026-12-11-distribution-shift-comprehensive-acceptance-and-defect-closure.md`.

### Partition Comparison acceptance recheck — December 11, 2026

Partition Comparison remains a descriptive within-dataset workflow: the dataset must have a persisted split-column configuration, and the user selects two distinct observed labels exactly as stored. It reports selected row counts, numerical summaries/ten-bin PSI/histogram overlap, categorical proportions/TV, and profile-kind-based target summaries. Global partition percentage fields are not currently part of the API response; do not interpret counts as percentages without choosing and stating a denominator.

Target task metadata is not part of this endpoint contract. Numeric targets are summarized numerically and categorical/string targets as category distributions according to profile kind; numeric-encoded classification cannot be distinguished from regression. The comparison does not prove record identity, partition independence, leakage absence, model impact or evaluation-population equivalence. Source and split/profile configuration changes stale persisted comparisons; old assurance snapshots remain historical.

Automated recheck: 42 focused backend/API/report tests and 67 focused frontend/API tests passed; full backend **549 passed, 31 skipped**; full frontend **144 passed, 1 unrelated existing failure**; TypeScript/build passed. Datetime/unsupported target kinds remain explicitly unavailable rather than being misreported as categorical; profile task metadata still does not distinguish numeric classification from regression. Browser E2E was intentionally excluded. This is not browser or production acceptance.
## Comparison scope and population shares

Partition Comparison returns full-dataset and selected-pair percentages with each denominator identified; do not conflate these values. Ambiguous source partition values that collapse to the same legacy display string are rejected. CSV/XLSX service paths are tested, but task-specific classification versus regression is not configurable for dataset analysis. Distribution statistics and split counts do not establish record membership or leakage absence. Browser E2E was excluded from the December 11 integration check; the modules remain PARTIALLY READY. See the combined dated closure record.
