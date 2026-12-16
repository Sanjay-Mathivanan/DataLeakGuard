# Authorized historical data recovery — December 7, 2026

## Scope and safety

The project owner explicitly authorized read-only access to
`backend/test.db` solely to recover the application records. No other database
or historical backup was opened. No backend process was listening on port 8000
or matched the backend process checks before activation. The historical
database used DELETE journal mode and had no WAL/SHM/journal sidecars.

The source was opened with SQLite `mode=ro`; a consistent snapshot was created
using SQLite's online backup API. Its SHA-256 fingerprint before and after
the snapshot remained
`1cd8feec01204cdcf95b4d874d7c7048264a63cfd9cb7f60be18b1ded9154664`.
The original `backend/test.db` remains unchanged. No individual account
details, password hashes, tokens, dataset contents, or artifact contents were
printed.

## Recovery copies

All recovery files are outside the repository in a unique directory with
Windows ACL inheritance disabled; allowed access is restricted to the current
user, SYSTEM, and local Administrators:

`%LOCALAPPDATA%\DataLeakGuard-CV\Recovery\recovery-20261207-8b2eb805d4c2431b850e3f9126a612ff\`

- `historical-source-snapshot.sqlite` — SQLite backup-API snapshot;
  integrity `ok`, zero FK violations; SHA-256
  `02bcccc067f288a9878c1150c190abd6459c17386797ab6fde954d7e36b5c672`.
- `historical-staging.sqlite` — separate reconciliation/validation copy.
- `development-before-recovery.sqlite` — backup of the formerly empty local
  development database; integrity `ok`, zero FK violations; SHA-256
  `2bb06122a286921abc547335f4d11f3b0df3b389aae4e543c867eeac6eb92a4d`.

The old development database contained zero records. The active recovered DB
SHA-256 is
`cd19f3b2985bdedea8edbae0a660496e424e73b40353cc9847bd04d111131525`.

## Schema and record preservation

The historical database had all 14 current ORM tables and matching columns.
ORM validation found one missing named, non-unique index on
`repair_records.id`; that index was added only to staging before activation.
Current ORM schema validation then passed for all 14 tables. SQLite integrity
and foreign-key checks passed. Source-to-staging primary-key set differences,
password-hash mismatches, ownership mismatches, and recorded repair-parent
lineage mismatches were all zero.

| Table | Recovered rows |
|---|---:|
| `users` | 1,410 |
| `auth_sessions` | 1,464 |
| `audit_events` | 1,082 |
| `notifications` | 1,052 |
| `datasets` | 836 |
| `leakage_findings` | 3,901 |
| `repair_records` | 75 |
| `model_artifacts` | 110 |
| `model_evaluations` | 40 |
| `model_evaluation_comparisons` | 9 |
| `distribution_comparisons` | 35 |
| `impact_metrics` | 48 |
| `report_metadata` | 22 |
| `provenance_records` | 8 |

All row identifiers and stored password hashes were preserved. The 1,464
session records remain in history; 1,442 previously unrevoked sessions were
revoked in staging/destination so the owner can sign in again, while 22
already-revoked rows remain unchanged. No password was reset. Dataset/model
ownership and evaluation/comparison/report relationships passed the scoped
owner consistency checks.

## Physical artifacts and known gaps

Only references stored in the recovered database and the configured
`backend/storage/{original,processed,quarantine,models}` directories were
checked. No unrelated directories were searched, and no artifact contents
were printed.

- Dataset originals: 834 of 836 referenced files present; all present files
  matched recorded SHA-256; **2 references are missing**.
- Model artifacts: 109 of 110 present; all present files matched recorded
  SHA-256; **1 reference is missing**.
- Repair/quarantine outputs: 75 of 75 referenced outputs present and matching
  their recorded output hash.
- The three records named for the manually tested loan dataset all have
  original files matching their hashes. Linked ONNX artifact hashes match.
  The related evaluation history includes recorded baseline metrics at 25
  samples/0.96 accuracy and post-remediation metrics at 20 samples/0.95
  accuracy; one linked legacy evaluation has unavailable metrics and remains
  unavailable. No experiments were rerun or recreated.

The missing two dataset files and one model file were not found in the other
configured storage subdirectories. Their record contents were preserved, but
those specific artifacts cannot currently be opened from the application.
Accordingly, this is a **partial recovery**, not a claim that every historical
asset is available.

## Activation and validation

The previous development DB was backed up and verified empty before replacing
it. The recovered staging copy was activated as
`backend/dataleakguard_dev.sqlite`; `backend/.env` continues to use the
explicit absolute development URL. The historical source was fingerprinted
again after activation and remained unchanged. The development DB validates
against all 14 ORM tables; zero active sessions remain.

Focused validation:

- Existing isolated authentication register/login/CSRF/logout test:
  **1 passed, 13 existing deprecation/compatibility warnings**. It used its
  in-memory `StaticPool` test schema; it did not access either persistent DB.
- Actual temporary Uvicorn process configured to the recovered development
  URL: `/api/v1/health` returned HTTP 200; the process was stopped afterward.
- The application's explicit DB URL resolved to the intended development
  file. No frontend source changed, so frontend tests/build were not run.
- The owner must still manually sign in with the original email/password;
  this was not tested because credentials were not requested or accessed.

## Rollback

Stop the backend and verify there are no SQLite sidecars. Preserve the current
active database under a new, non-existing filename in the protected recovery
directory. Copy `development-before-recovery.sqlite` to a unique temporary
file beside `backend/dataleakguard_dev.sqlite`, verify its SHA-256 against
`2bb06122a286921abc547335f4d11f3b0df3b389aae4e543c867eeac6eb92a4d` and run
SQLite integrity validation. Only then replace the active development DB with
that verified copy using an atomic same-volume rename. This rolls back to the
previous empty development database; it does not change `backend/test.db` or
the retained historical snapshot/staging files.

## Remaining limitations

The historical source appears to contain many accounts and application
records; all were restored as requested, without attempting to identify one
account by reading personal fields. Two dataset artifacts and one model
artifact are missing. Manual original-account login and manual inspection of
recovered pages remain required. Controlled training and external import were
not run during this recovery. The original database's broader history and
origin were not investigated.
