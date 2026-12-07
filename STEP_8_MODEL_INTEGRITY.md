# Step 8: model integrity — December 2, 2026

**December 3, 2026:** Feature-page UI follow-up: the existing model workflow groups inference, approved golden tests and fingerprint creation, and behavior/drift checks. The Provenance page reads the existing verification history route and shows individual check outcomes; neither workflow changes the execution or signing implementation.

### Phase 3 replay regression — December 7, 2026

A focused concurrent replay regression submitted the same valid nonce challenge through two actual API requests using the fixture-owned SQLite persistence path. Exactly one signed inference was accepted and one replay returned HTTP 409; one provenance record and a consumed challenge remained. Expiry, request binding, sequential replay, ownership and historical-key verification have separate existing coverage. This validates only the exercised SQLite configuration; production database concurrency, KMS/HSM integration, key rotation operations and operational stress remain unverified. No signing defaults or key handling were changed.

## Database configuration safety follow-up — December 3, 2026

Application settings now require an explicit `DATABASE_URL`; the former
implicit `sqlite:///./test.db` default has been removed. Backend tests still
require `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` before importing the app,
and their API fixtures bind both session-factory names to per-test temporary
databases. The browser harness sets its temporary database URL before importing
application modules and owns a temporary vault.

The earlier note below attributed the historical DB exposure to test import
order. Subsequent read-only inspection did not establish that attribution:
the current test bootstrap configures the in-memory URL before importing
`app.db.session`. The historical writer remains unknown. This change prevents
the identified missing-configuration fallback risk going forward, but does not
prove that the pre-existing tracked database was preserved. Narrow
configuration/isolation checks passed **15 tests**; the missing-URL bootstrap
failed closed as expected. The full backend and browser suites were not run
for this configuration change.

**Historical status before Docker continuation:** blocked/partially complete. That earlier snapshot correctly stated that registration/hash verification did not execute uploaded models; it is superseded by the dated Docker implementation addendum and current verification below. Model behavioral checks still do not prove model safety or accuracy.

**Historical environment finding:** at that earlier point no Docker/Podman runtime or installed WSL distribution was available, so uploaded artifacts were not run. Docker has since been installed and verified through Ubuntu WSL2; the current worker, endpoint and browser evidence are recorded in the addendum.

## Historical audit and implementation boundary (before Docker worker)

| Capability | Before this change | Current evidence |
|---|---|---|
| Registration and owner isolation | Real multipart upload, UUID storage name and SHA-256; unsupported suffixes and unbounded reads accepted | Only `.onnx`, `.pt`, `.pth`, `.torchscript` (case-insensitive). Empty files and oversized payloads rejected; JSON object and optional digest checked before storage. Exclusive file creation. Ownership and invalid registration tested. |
| Hash verification | Real GET digest check; page also displayed success by comparing two copies of the registered digest | Explicit persisted byte checks; table and detail use server results. No pre-check success, fake parameter count, default ONNX for unknown files, synthetic drift score or behavioral pass in the live model mapper. |
| Traceability | Operational CLI could update metadata. Interactive UI verification had no append-only run history. | Existing `audit_events` stores registration and interactive hash checks. Older operational metadata is not backfilled or interpreted as a behavioral pass. |
| ONNX | Format inferred by suffix; no inference | Controlled fixture: ONNX Runtime **1.32.0**, explicitly `CPUExecutionProvider`, named inputs, dynamic batch dimension, graph output names and values tested. |
| PyTorch | Format inferred by suffix; no inference | Controlled fixture: PyTorch **2.10.0+cpu**, `weights_only=True`, CPU, strict bare Linear state dict (`weight`, optional `bias`), explicit `linear-f32-v1`, evaluation and inference modes. No user-supplied Python or guessed architecture. |
| TorchScript | Format inferred by suffix; no inference | Controlled fixture: CPU JIT loader, forward-schema tensor argument names, actual traced graph execution. Unknown tensor shapes are not invented. |
| Behavioral fingerprint, golden vectors, baseline approval/history, drift | Missing | Still missing. No request may execute uploaded bytes in FastAPI. No UI action or digest substitutes for execution. |
| Model evaluation | Separate configuration service records unavailable runtime | Unchanged. Adapter results are not evaluation metrics. |

## Interactive API

Paths below are relative to `/api/v1`. All require a session. Mutations also require the session CSRF token. Artifact ownership is resolved server-side.

| Request | Contract |
|---|---|
| `POST /model-artifacts` | Multipart: `file`, `name`, optional `version`, `expected_sha256`, `metadata` (JSON object). `201` means opaque bytes were registered, **not** that contents are valid model code. Server read bound uses `MAX_UPLOAD_SIZE_MB` (default 100 MiB); enforce a request-size cap at ingress too, before multipart spooling. |
| `GET /model-artifacts` and `GET /model-artifacts/{id}` | Return persisted registration date, declared format, registered digest, `last_checked_at`, last `artifact_integrity`, and `overall`. No prior check: `NOT_CHECKED` and `NOT_CONFIGURED`. |
| `GET /model-artifacts/{id}/verify` | Compatible read-only byte probe, not a recorded run. Historical `verified` boolean means **bytes match only**. |
| `POST /model-artifacts/{id}/verify` | Rehash stored file in chunks. Append an owner-scoped audit event with checked and registered digest where available, result, duration, and per-check scope. Return event ID and timestamp. |
| `GET /model-artifacts/{id}/checks` | Descending interactive run history, `limit` 1–200 (default 50), optional `offset`. UI shows latest 50. |
| `GET /model-artifacts/{id}/download` | Owner-scoped byte download. Filename is encoded in `Content-Disposition`; the registered digest header is not a fresh verification. |

**Status rule for this deployment:** byte agreement → `artifact_integrity=PASS`, `overall=PARTIAL`; mismatch → `FAIL`, `overall=FAILED` (behavior remains unverified); missing or unreadable artifact → `ERROR`, `overall=ERROR`. Runtime `UNAVAILABLE`; inference, golden vectors, fingerprint and drift `NOT_CONFIGURED`. No path returns overall `VERIFIED`. The UI displays both the file and overall states. Check dates are not registration dates.

No schema migration: registration uses `ModelArtifact`; checks use `AuditEvent.user_id`, `operation_id` (artifact ID), `event_type`, `outcome`, `created_at`, and `details`. No existing artifact, record or DB was migrated. `operation_id` is a logical reference, not a new foreign key. If per-vector results are introduced, use dedicated versioned records, not user-controlled artifact metadata.

## Adapter input/output contract (trusted-fixture tests only)

`backend/model_worker/adapters.py` is intentionally **not imported by the web app**. `load_adapter(format, bytes, architecture)` loads one model. `metadata` describes runtime and known I/O; `predict(named_inputs)` invokes it; `close()` releases the reference. No preprocessing is applied. A representative two-row tensor is `{"dtype":"float32","shape":[2,1],"values":[2,-1]}`. Values are in row-major order. Supported input types: float32, float64, int32, int64 and bool. Each tensor is bounded to 65,536 elements. Bool is not an integer input. Zero-sized dimensions are not supported.

The controlled models returned `[4,-2]` and `[9]` for a second batch containing `4.5`. Tensor output normalization retains dtype, shape, flat scalar values, and nested dict/list/tuple structure. Special float outputs are tagged as string values (`nan`, `inf`, `-inf`) rather than mapped to zero. This representation is **not** a fingerprint baseline or tolerance policy.

Setup for adapter testing: use a separate Python 3.11 environment with backend/test dependencies, ONNX tooling and the optional packages in `backend/model_worker/requirements-test.txt` (use the CPU PyTorch wheel). Keep runtime packages out of the API requirements. In this run only ONNX Runtime had to be installed into the temporary Python path. Missing optional packages skip adapter tests; a skip is not proof of runtime support.

## Historical security gate and next implementation (superseded by the Docker addendum below)

No validated isolated model executor was present on the tested Windows host. No Docker/Podman executable was discovered and WSL listed no installed distribution. A Python child process, `weights_only=True`, a CPU provider, or a timeout alone is not a sandbox. **Do not wire `load_adapter` into the upload, evaluation or verification handler.**

The next acceptance gate is to provision a disposable, nonprivileged worker with no network, API/DB credentials, host sockets or access to the vault; expose only the one verified immutable input snapshot. Enforce memory, CPU, process count, wall time and total output limits outside the interpreter; verify cleanup after timeout/OOM. Test denied filesystem and network access on the actual deployment. Until then, registration does not attest to internal file format, loadability or compatibility. Model upload progress is not measured; the UI shows only registration in progress.

After that gate, connect owner-scoped inference to the worker; store its contract, runtime version, digest and errors; build approved versioned baselines and golden sets from fixed inputs. Compare shapes/types and exact integer outputs before float tolerances. Persist per-vector differences and use separately approved thresholds for drift. Those are next steps, not delivered functionality.

## Historical verification and reproduction (before Docker behavioral tests)

On Windows, the tested commands used `rtk proxy` before each program. From `backend`, set `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and `PYTHONDONTWRITEBYTECODE=1` before running pytest. The pytest bootstrap now refuses to import the application unless this explicit in-memory test URL is present; per-test API fixtures use private SQLite files and temporary vaults. The browser harness uses a separately created temporary database and vault and removes only its own temporary root at server shutdown.

```
python -m pytest -q -p no:cacheprovider tests/test_model_worker.py tests/test_model_integrity_api.py tests/test_periodic_model_artifact_verification.py --disable-warnings
python -m pytest -q -p no:cacheprovider tests --disable-warnings -rs
```

From project root (PowerShell):

```
npm test
npm run lint
npm run build -- --outDir "$env:TEMP\dlcv-step8-build-20261202-r1"
node e2e/model-vault-browser.mjs "$env:TEMP\dlcv-step8-build-20261202-r1"
```

The browser harness uses real Chromium and a fresh private backend, SQLite file and vault on a dynamically assigned loopback port. It creates synthetic models locally and uses real UI file inputs and verification buttons. It does not reuse a running application or touch project uploads.

| Final run | Passed | Failed | Skipped |
|---|---:|---:|---:|
| Targeted adapters / artifact API / existing operational verifier | 24 | 0 | 0 |
| Full backend (includes targeted tests; do not add totals) | 418 | 0 | 1 |
| Frontend unit/component | 109 | 0 | 0 |
| Chromium isolated vault scenarios (four suffixes plus unsupported upload) | 5 | 0 | 0 |

TypeScript and production build both exited 0. The backend skip was `test_operation_downloads.py:230` (Windows symlink creation unavailable). There were 325 warnings in the full Python run, including existing framework deprecations and PyTorch JIT deprecations. In an early targeted run, pytest expanded a 1 MiB fixture parameter into a Windows temporary path; concise parameter IDs fixed the test setup without changing assertions. The first sandboxed `npm test` failed before test execution (`uv_os_get_passwd`/`ENOMEM`); the rerun outside that restriction succeeded. Behavioral browser workflows and isolation timeout/OOM tests were **not run**.

## Historical manual check (hash-only UI before Docker integration)

1. Sign in to a disposable installation and open **Model Integrity**.
2. Choose **Upload Model Artifact**, enter a name/version and select a test artifact. Registration alone should show `NOT_CHECKED`, not a green hash match.
3. Choose **Verify** for that row. With unchanged bytes, expect file `PASS`, overall `PARTIAL`. Reload, select the same model and inspect the persisted history and check time. Repeat a check to append a second record.
4. Try an empty file or an unsupported suffix; the request should be rejected without adding a model. Do not tamper with user artifacts to test a mismatch; the API regression test does so only inside its temporary vault.
5. Do not expect browser predictions, fingerprints, golden-vector runs or drift scores in this deployment.

## Step 8.8–8.15 Docker implementation addendum (2026-12-02)

This addendum supersedes the previous “next steps” and “not configured” conclusions above for the current Docker-capable development environment. Earlier results remain historical and describe the earlier code state.

### Runtime boundary and deployment

`backend/app/services/docker_model_worker.py` is the only upload-inference execution boundary. FastAPI does not import worker runtime adapters. It reads the owner-checked, generated-name vault object once, bounds it, verifies stored size and SHA-256, and sends immutable bytes plus bounded, validated tensor JSON through container stdin. There are **no bind mounts**, no project/vault/database/socket mounts, and no host environment is forwarded. Worker output is size-bounded, schema-checked and normalized again in the API. Every worker container is removed after success, error, timeout or overflow; inability to verify cleanup is an error.

On the verified Windows/WSL2 development host, configure:

```
MODEL_WORKER_WSL_DISTRO=Ubuntu
MODEL_WORKER_IMAGE=sha256:931a71f0a612f712b132d47473b5a7c5c2bff8fb94283ce9172cc05a36aa8ac0
```

`MODEL_WORKER_IMAGE` must be an immutable image ID; tags fail closed. The tested image is `dlcv-model-worker:step8`, built from the digest-pinned Python 3.11 slim Bookworm base. Runtime packages are pinned in `backend/model_worker/requirements-runtime.txt`; image runtime versions are PyTorch 2.10.0+cpu, ONNX Runtime 1.32.0 and NumPy 2.2.6. Rebuild/review the image and update the configured immutable ID together whenever worker code or dependencies change. Native Linux Docker installations omit `MODEL_WORKER_WSL_DISTRO`.

The supervisor verifies Linux, cgroups v2, Docker seccomp availability and exact image identity before create; it inspects effective container controls before execution. Controls include UID/GID 65532, `--network none`, read-only root, all capabilities dropped, no-new-privileges, 1 CPU, 1 GiB memory with equal swap, 64 PIDs, 30-second CPU rlimit, bounded file descriptors/file size, 16 MiB noexec/nosuid/nodev `/tmp`, no IPC namespace sharing, no container logs, 45-second wall timeout, 2 MiB response cap, and a process-local two-worker semaphore. Tests inspect actual `/proc`, `/sys/fs/cgroup`, interfaces and mount visibility; exercise network, filesystem, tmpfs, CPU, memory, PID, timeout, output and cleanup controls. Docker/host-kernel vulnerabilities and privileged control-plane compromise remain outside this boundary. The in-process semaphore is not a cross-API-replica/global quota.

### Implemented API and supported model contract

All routes require authenticated owner access; mutations use the existing CSRF/session convention:

| Method and path (relative to `/api/v1`) | Behavior |
|---|---|
| `POST /model-artifacts/{id}/inference` | Real inference for up to 8 named vectors; only registered ONNX, PyTorch `.pt/.pth`, and TorchScript. |
| `POST/GET /model-artifacts/{id}/golden-sets` | Append an explicitly approved named/versioned vector set; GET is owner-scoped history. |
| `POST/GET /model-artifacts/{id}/fingerprints` | Execute the selected fixed vector set, then append an explicitly approved baseline; GET preserves baseline history. |
| `POST /model-artifacts/{id}/behavior/verify` | Rerun golden vectors and compare expected outputs and approved behavioral reference. |
| `POST /model-artifacts/{id}/drift` | Same persisted-vector execution with separately configured drift thresholds. |
| `GET /model-artifacts/{id}/behavior/history` | Paginated-by-limit/offset persisted worker, vector, baseline, verification and drift events. |

Input vectors are explicitly named tensors (`dtype`, `shape`, row-major flat `values`); up to 8 vectors, 8 inputs/vector, 65,536 elements/tensor, 2 MiB request. No automatic preprocessing or architecture guessing. ONNX uses CPUExecutionProvider and graph names/types/shapes. PyTorch is restricted to `linear-f32-v1` bare float32 Linear state dictionaries and `weights_only=True`; custom Python/state-dict architecture inference is unsupported. TorchScript supports positional Tensor forward arguments. Outputs preserve tree structure, names, dtype and shape; API validates the returned tree and rejects unsupported/malformed structures.

Records are append-only JSON details in the existing owner-scoped `AuditEvent` store. No migration or database reset was performed. Inputs, outputs and artifact digests are retained in event history; do not submit sensitive probes. History is durable but has no retention/quota policy yet.

### Fingerprint, tolerances and statuses

Fingerprint v1 is SHA-256 over canonical sorted JSON containing normalization version `tensor-tree-v1` and actual normalized fixed-vector outputs. Digest equality is deliberately separate from numeric comparison. Golden comparison requires matching output structure/dtype/shape; integer and bool values compare exactly; floats use the explicitly registered `absolute + relative * abs(expected)` rule and explicit nonfinite policy. Drift thresholds are supplied per vector set, unique by metric; schema changes are drift, threshold exceedance is detected drift, below-threshold-but-outside-tolerance is WARNING, no configured thresholds is NOT_CONFIGURED. Metrics include absolute/relative maxima and means, sorted-value distribution distance and discrete change fraction; they are per-vector macro summaries. Execution errors are not comparisons and never pass.

The upload UI exposes actual inference, explicit vector-set and baseline approvals with reason, behavioral verification, drift, runtime metadata, output details, and persisted history. It starts `NOT_CHECKED`; absent Docker configuration remains visibly unconfigured/partial. Hash agreement alone is not behavioral `VERIFIED`. Hash failure blocks execution and is never described as drift. Cross-version checking requires explicitly selecting a same-format reference artifact; mismatched artifact hash still fails integrity before runtime.

### Verification evidence

On 2026-12-02, the final complete backend suite passed **454**, failed **0**, skipped **1** (symlink creation unavailable); it included the registered upload tests for ONNX, PyTorch `.pt/.pth`, TorchScript, unsafe pickle rejection, ownership/CSRF, failure and transaction paths, and actual Docker restrictions. Frontend suite: **113 passed**; TypeScript/lint and production Vite build passed. Chromium against the production bundle and a disposable API/SQLite/vault completed **6 scenarios, 0 failed, 0 skipped**: four actual formats through inference → approved vector set → approved baseline → behavioral verification → drift → reload/history; incompatible tensor error; unsupported upload rejection. These are current verified results, distinct from historical counts above.

**Historical data-integrity audit alert:** A read-only audit on 2026-12-02 found `backend/test.db` already modified in the worktree. Its prior/original hash is unavailable, so historical preservation cannot be certified and the exact process that changed it cannot be proven. An earlier report attributed possible exposure to test import order, but that was not confirmed by subsequent source inspection. Current tests configure the in-memory bootstrap URL before importing `app.db.session`; normal application startup now also requires an explicit `DATABASE_URL`. Test bootstrap still fails closed without explicit `DLCV_TEST_DATABASE_URL=sqlite:///:memory:`, and the browser harness binds its database and model vault inside an owned temporary directory. These protections do not identify the historical writer or certify the existing database's prior contents.

Reproduce the isolated integration/browser path on the configured host from `backend`:

```
$env:MODEL_WORKER_WSL_DISTRO='Ubuntu'
$env:MODEL_WORKER_IMAGE='sha256:931a71f0a612f712b132d47473b5a7c5c2bff8fb94283ce9172cc05a36aa8ac0'
$env:DATABASE_URL='sqlite:///:memory:'
$env:PYTHONDONTWRITEBYTECODE='1'
rtk proxy python -m pytest -q -p no:cacheprovider tests/test_docker_model_worker.py tests/test_model_behavior.py tests/test_model_integrity_api.py --disable-warnings
```

From project root, use `rtk proxy npm test`, `rtk proxy npm run lint`, `rtk proxy npm run build -- --outDir "$env:TEMP\dlcv-step8-build"`, then `rtk proxy node e2e/model-vault-browser.mjs "$env:TEMP\dlcv-step8-build"` with Docker variables inherited. The browser harness makes a private DB/vault and synthetic model files; it does not use existing project records or uploads.

### Remaining limits

The test result verifies this Windows/WSL2 Docker Desktop development host and image, not every deployment. Production requires Linux Docker with the tested cgroup-v2/seccomp controls and a pinned, reviewed image; unsafe fallback is not available. Containerization does not promise protection against kernel/runtime vulnerabilities. Worker concurrency is capped at two per backend process, not globally across replicas. History stores submitted inputs and outputs without retention quotas. Only the stated input/runtime contracts are supported; inference does not assess model accuracy, fairness or general safety. Full regression and security status must be read from the final run report; prior historical counts above are not substituted for it.

## Inference Provenance implementation addendum — 2026-12-03

The metadata-only `POST /provenance` API remains backward compatible. New owner-authenticated routes are `POST /provenance/challenges`, `POST /provenance/infer`, `POST /provenance/{id}/verify`, and `GET /provenance/{id}/checks`. The new path validates owned dataset/model IDs and `VectorInput` tensors, then calls the existing `model_behavior_service.infer`; uploaded models still execute only through the Docker worker. A selected dataset is contextual metadata (`used_as_model_input: false`), not a source of tensors.

Canonical evidence uses sorted compact UTF-8 JSON (`dlcv-canonical-json-v1`, non-finite JSON rejected). SHA-256 covers validated named tensor inputs, normalized actual outputs, configuration, artifact bytes, and the canonical signed payload. Ed25519 signs a versioned payload containing model/version/format, inference audit-run ID, owner/dataset IDs, hashes, configuration, timestamps, signature algorithm/key ID, and a server-generated nonce. Challenges are `secrets.token_urlsafe(32)`, expire after five minutes, bind owner/artifact/request, and are atomically consumed using an `AuditEvent` state update plus the existing unique `deduplication_key`; reuse fails. No migration or database model change was introduced. Verification appends independent owner-scoped audit history and reports execution, artifact, signature, and replay checks separately. Legacy records remain `LEGACY_METADATA_ONLY`.

Signing is disabled by default. `local_file` explicitly loads an external PEM Ed25519 key by configured path and key ID; historical public keys may be configured through the public-only JSON registry. Private keys are not stored in source, database, or API responses. A production KMS/secret-manager provider is not implemented; production deployments must not enable the local file provider and must supply a reviewed managed provider before claiming production signing.

Focused verification on 2026-12-03: provenance backend/API suite **14 passed**, including real Docker inference for ONNX, PyTorch `linear-f32-v1`, and TorchScript; database isolation plus provenance without Docker **21 passed, 3 skipped**; frontend suite **115 passed**; TypeScript check and production build passed. The existing Model Integrity/Docker regression selection had **43 passed and 2 test-fixture failures**; the five tamper cases were corrected and rerun (**5 passed**). The full backend suite and browser workflow were not run for this provenance change.

**Database integrity limitation:** the user database `backend/test.db` changed during test activity. No initial hash for this task was recorded, so preservation relative to task start cannot be certified. A later observed hash changed across test runs despite the disposable-database configuration; the exact writer/cause is unresolved. The DB was not restored, reset, migrated, or intentionally edited. The most recent read-only integrity check returned `ok`; the current SHA-256 is recorded in the task report. Further backend tests must stop until this isolation anomaly is understood. Test bootstrap was additionally hardened to require in-memory SQLite and to route both database session factories to each test's private temporary DB, but the observed file change means isolation is not yet demonstrated end-to-end.

No browser E2E was run. Production KMS integration, production key ACL/rotation operations, concurrent replay stress under a production DB, and a complete project regression remain unverified.
