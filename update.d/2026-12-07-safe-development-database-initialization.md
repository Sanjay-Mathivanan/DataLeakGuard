# Safe development database initialization — December 7, 2026

## Confirmed configuration issue

The backend requires an explicit `DATABASE_URL`, and process environment
variables override the backend `.env`. The local `.env` had selected the
protected historical `test.db`; the earlier `browser-check.db` attempt was
empty and had no initialized application schema. Application startup does not
create tables. Existing migration scripts are forward-only, assume existing
schema objects, and some examples explicitly target historical database names;
none were run for this setup.

## Initialization and configuration

The new persistent local database is:

`C:\Users\sanja\my_project\dataleakguard-cv\backend\dataleakguard_dev.sqlite`

Only the `DATABASE_URL` assignment in `backend/.env` was changed, to the
explicit absolute SQLite URL for this target. The existing setting still has
no source-code default. `.gitignore` already excludes SQLite files, sidecars,
and `backend/storage`, so no broad ignore changes were needed.

The existing SQLAlchemy declarative metadata was reused. The new
`backend/init_dev_database.py` imports both current ORM model modules, accepts
only the designated absolute development path, refuses symbolic-link targets,
creates missing schema objects without dropping tables, and validates tables,
columns, primary keys, foreign keys, unique constraints, indexes, and
foreign-key integrity. It refuses unrelated DB paths and does not run legacy
migrations. No Alembic, dependency, or production initialization hook was
added.

The first initialization created and validated 14 registered tables with
zero records. A second invocation completed successfully and confirmed the
same complete schema without replacing it. The registered schema includes
`users`, `auth_sessions`, `audit_events`, `notifications`, `datasets`,
`leakage_findings`, `repair_records`, `model_artifacts`,
`model_evaluations`, `model_evaluation_comparisons`, `provenance_records`,
`distribution_comparisons`, `impact_metrics`, and `report_metadata`.

## Isolation and training

Automated tests were run with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:`;
the existing test bootstrap uses fixture-owned per-test SQLite files and
temporary artifact storage. Local development artifacts continue to use the
existing UUID-named `backend/storage/{original,processed,quarantine}` paths;
no historical artifacts were scanned, moved, or deleted. Production database
configuration is unchanged.

The controlled-training endpoint test confirmed the feature is reported
disabled for a false gate and enabled only when explicitly set to `true`.
Supported estimator names remain the existing logistic and linear regression
allowlist. No training run was initiated. The requested immutable worker image
ID remains
`sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597`;
this session could not inspect the local Docker image because access to the
Docker engine named pipe was denied. No image rebuild or isolation change was
attempted.

## Validation

- Safe initialization, repeated initialization, and registered-schema
  verification: passed; 14 tables, initially zero records.
- Focused backend authentication and evaluation tests:
  **26 passed, 0 failed, 30 warnings**.
- Development DB URL resolution and read-only `SELECT 1`: passed against the
  designated absolute path.
- FastAPI `/api/v1/health` against that configured engine: HTTP 200.
- Training capability gate: false/true configuration assertions passed.
- Warnings were existing Starlette/HTTPX, SQLAlchemy, Pydantic, and optional
  pandas/PyArrow deprecation or compatibility notices; none were suppressed.
- No actual model training, Docker worker execution, frontend tests, or build
  was necessary or performed for this database/configuration correction.

`backend/test.db` and historical backups were not opened or accessed.
Historical database preservation remains uncertified. The application health
check does not create an account; authentication registration and login
coverage ran only against disposable test databases.

## Manual startup

In a new PowerShell terminal:

```powershell
Set-Location 'C:\Users\sanja\my_project\dataleakguard-cv\backend'
$env:DATABASE_URL = 'sqlite+pysqlite:///C:/Users/sanja/my_project/dataleakguard-cv/backend/dataleakguard_dev.sqlite'
$env:MODEL_WORKER_WSL_DISTRO = 'Ubuntu'
$env:MODEL_WORKER_IMAGE = 'sha256:2a21617a90746582f62561b676c9f91f2ce6ed5417eeebfa930d5588013f6597'
$env:MODEL_WORKER_TRAINING_ENABLED = 'true'
python -m uvicorn app.main:app --reload --port 8000
```

Run the frontend in a separate terminal:

```powershell
Set-Location 'C:\Users\sanja\my_project\dataleakguard-cv'
npm run dev
```

After local controlled-training testing, disable it in that backend session
with:

```powershell
$env:MODEL_WORKER_TRAINING_ENABLED = 'false'
```

Stopping the process also discards its session-only environment changes.
Verify Docker/WSL worker availability before attempting actual training.
