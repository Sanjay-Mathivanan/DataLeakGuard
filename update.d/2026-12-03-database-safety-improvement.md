# Database Safety Improvement

- **Date:** December 3, 2026
- **Version:** unchanged; repository version remains `0.0.0`.
- **Previous behavior:** `Settings` silently defaulted `DATABASE_URL` to
  `sqlite:///./test.db`, making the selected file depend on the process working
  directory. A backend launched from `backend/` could therefore use the tracked
  `backend/test.db`.
- **Changes:** made `DATABASE_URL` required and added an actionable validation
  error for a missing or blank value. The example application URL is now the
  separate development file `sqlite:///./dataleakguard_dev.sqlite`.
- **Test isolation preserved:** `DLCV_TEST_DATABASE_URL` remains mandatory and
  accepts only in-memory SQLite for the bootstrap engine. API fixtures continue
  using private per-test temporary SQLite databases and patch both
  `SessionLocal` and `TestingSessionLocal`; `get_db()` resolves through that
  patched factory. E2E continues to bind a temporary database and vault before
  importing application settings/session modules.
- **Other session paths:** application request routes use `get_db()`. The
  standalone `verify_model_artifacts.py` uses the explicitly configured
  application `SessionLocal`; it now fails during settings import rather than
  silently selecting `test.db` when `DATABASE_URL` is missing.
- **Files changed:** `backend/app/core/config.py`,
  `backend/.env.example`, `backend/tests/test_database_isolation.py`,
  `backend/tests/test_auth_rate_limit.py`, `README.md`,
  `backend/migrations/README.md`,
  `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md`,
  `DataLeakGuard-CV_IMPLEMENTATION_REPORT.md`,
  `DataLeakGuard-CV_E2E_TEST_REPORT.md`, `STEP_8_MODEL_INTEGRITY.md`, and this
  update entry. No source changes were made to Model Integrity, Inference
  Provenance, APIs, schemas, session creation, or database models.
- **Database/schema:** no migration or schema change. No test or application
  connection was made to `backend/test.db`; existing database records and
  artifacts were not used for validation.
- **Validation:** with `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and
  `PYTHONDONTWRITEBYTECODE=1`,
  `python -m pytest -q -p no:cacheprovider tests/test_database_isolation.py tests/test_auth_rate_limit.py -k "application_database_url or missing_disposable_database_configuration or file_backed_or_non_sqlite_test_database_is_rejected or test_application_engine_cannot_resolve_to_project_database or test_api_database_fixture_uses_only_its_owned_tmp_path or test_unoverridden_database_dependency_still_uses_disposable_fixture or rate_limit_storage_configuration or configured_limiter_enforces"`
  passed **15**, failed **0**, deselected **2**. Test fixture databases were
  in-memory or pytest-owned temporary files.
- **Missing test URL:** with `DLCV_TEST_DATABASE_URL` unset,
  `python -m pytest -q -p no:cacheprovider tests/test_database_isolation.py`
  exited **4** during conftest import with the expected fail-closed
  `RuntimeError`; application database/session modules were not imported.
- **Not run:** full backend suite, browser E2E, app startup, migrations,
  frontend tests, and standalone scripts. No database URL for a persistent
  project database was used.
- **Historical anomaly:** the original writer/cause of the tracked
  `backend/test.db` change remains unknown. No task-start hash exists, so
  historical preservation cannot be certified. The new required setting
  prevents the identified implicit-default risk going forward; it does not
  resolve or explain the historical modification.
- **Deployment/configuration:** configure a real `DATABASE_URL` explicitly in
  a protected backend `.env` or deployment environment. Set
  `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` only in a test process. Never use
  tracked `backend/test.db` as a test database.
- **Status:** targeted configuration and isolation validation passed;
  historical database anomaly remains unresolved.
