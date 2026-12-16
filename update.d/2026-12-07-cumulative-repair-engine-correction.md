# Cumulative repair engine correction — December 7, 2026

## Confirmed root cause

The manual duplicate-removal → target-feature-exclusion sequence restarted from the original because the Remediation Center did not carry the completed repair operation into the next preview:

- `src/pages/RemediationCenterPage.tsx`: `repairSourceOperationId` defaulted to the empty string, which represents the original upload.
- `handlePreview` called `previewRemediationPlan` with `repairSourceOperationId || undefined`; an empty value therefore omitted `source_operation_id`.
- `handleExecute` refreshed history but did not select the completed output for continuation.
- The source selector explicitly defaulted to “Original upload,” and the preview confirmation copy incorrectly claimed every output used the original.

The backend was not silently falling back after receiving an explicit artifact ID. Existing `remediation_service._repair_source_state`, `preview_remediation_plan`, and `execute_remediation_plan` resolve the owner/dataset-scoped completed source, verify its hash and successful state, bind the preview to that source, and revalidate it at execution. `artifact_lineage` records parent and output hashes; `resolve_remediation_artifact` serves the exact persisted output. These capabilities were reused.

## Correction

- Repair mode now visibly distinguishes cumulative continuation from independent repair against the immutable upload.
- Selecting a source writes `source_operation_id` into the URL. Reload and browser history therefore retain the chosen branch.
- A completed output exposes **Continue repairing this output**. It selects that exact operation, clears the previous preview and finding selections, and returns the user to repair configuration.
- Switching from a repaired branch to the original requires explicit confirmation.
- An explicit URL-selected source missing from the loaded verified history is shown as unavailable and preview is blocked; it is never silently replaced with the original. The user can load older history or make an explicit different selection.
- Preview confirmation now identifies the actual source.
- The original upload and previous repair outputs are unchanged.

No source-selection default, dependency order, detector behavior, or artifact integrity check was changed in the backend.

## Regression evidence

`backend/tests/test_remediation_plans.py::test_cumulative_duplicate_then_target_repair_preserves_prior_output` creates a deterministic 105-row/eight-column synthetic upload with five cross-partition duplicate copies and an exact target-copy feature. It executes duplicate removal, then explicitly uses that output as the source for target-feature exclusion:

- First output: **100 rows, 8 columns**, partition counts **80 train / 20 test**.
- Cumulative final output: **100 rows, 7 columns**, same partition counts; `outcome_copy` is absent.
- Independent target exclusion from the original: **105 rows, 7 columns**.
- Assertions verify source/output SHA-256, parent lineage, exact downloaded bytes, and original/intermediate immutability.

The same test module also exercises artifact continuation, stale preview/source integrity, ownership and dataset scoping, quarantine, and joint split constraints.

Consolidated relevant backend command:

```powershell
$env:DLCV_TEST_DATABASE_URL = 'sqlite:///:memory:'
$env:PYTHONDONTWRITEBYTECODE = '1'
Set-Location .\backend
python -m pytest tests/test_remediation_plans.py tests/test_evaluation_execution.py tests/test_evaluation_worker_integration.py -q
```

Result: **35 passed, 6 skipped, 0 failed; 36 warnings**. Skips were worker/image-dependent cases, not passes. Warnings were existing framework/dependency deprecations and the optional pandas/PyArrow notice; none were suppressed.

Frontend `npm run lint` (TypeScript) passed. The Vite production build passed (2,296 modules transformed). `npm test` was attempted once; Node 26.13.1 failed during `tsx` initialization with `uv_os_get_passwd returned ENOMEM`, before assertions ran. The Remediation Center test addition for URL branch retention/mode distinction is therefore **not executed**. No browser, screenshot, E2E, or manual visual validation was performed.

## Boundaries and remaining limitations

- Artifact-scoped verification remains limited to the existing remediation verification checks and selected detector configuration. This correction does not add a new full detector rescan or a UI inventory of all residual/new findings after every operation.
- Persisted scan findings are historical evidence; row-index evidence may be rejected as stale by backend validation after source changes. Users may need to rescan the selected artifact before applying later row-evidence repairs. No stale row index should be treated as current evidence merely because it remains visible.
- A URL-selected artifact outside the currently loaded history page is blocked until older history is loaded. Independent repair remains available only after explicit source selection.
- Post-remediation model evaluation remains an explicit workflow and must select the final artifact. This correction does not launch evaluation or retraining automatically.
- The six skipped worker-dependent tests, blocked frontend assertions, and owner visual acceptance remain unverified. This is not production readiness.

## Manual verification

1. Open Repair for a disposable dataset and confirm the source says **Independent repair · immutable original upload**.
2. Preview and execute duplicate removal; download the output and verify its row count.
3. Click **Continue repairing this output**. Confirm the URL contains that operation’s `source_operation_id`, the source label is cumulative, and the output appears selected after refresh.
4. Configure target-feature exclusion and verify preview identifies the selected repair artifact. Confirm and download the child output; check that removed rows remain absent and the selected feature is excluded.
5. Choose the original source and accept the explicit independent-branch confirmation. Verify the resulting output is separate and the cumulative child is unchanged.
6. Manually select the final child artifact in Model Evaluation before running any post-remediation evaluation.

During this task, `backend/test.db` was not accessed. Tests used the required disposable in-memory bootstrap and fixture-owned temporary SQLite files and artifact storage. Existing dirty-worktree changes were preserved; historical database preservation remains uncertified.
