# Distribution Shift and Partition Comparison audit and correction

**Date:** December 10, 2026  
**Scope:** Existing Distribution Shift and within-dataset Partition Distribution modules only. Phase 8 was not started.

## Objective

Independently trace the two existing distribution workflows, identify evidence/scientific/integration defects, apply reusable corrections, run deterministic tests, and synchronize current documentation without modifying protected application data.

## Documentation and worktree review

At the documentation gate, the repository contained **42 project-owned Markdown documents** after excluding dependency/build/test-generated content. The required project master context, implementation report, E2E report, audit report, README, project analysis, frontend audit, and backend audit existed. Relevant Phase 3, Phase 7A.3, Phase 7A–7F records and the December 9 Phase 7F limitations were reviewed. A new dated record brings the current project Markdown inventory to 43.

The existing worktree was already dirty before this task, including prior Phase 7F changes to API/service/frontend/report code, reports, tests, migration notes, worker code, and `backend/test.db`. These changes were preserved; no reset, checkout, deletion, database read/reset, Docker-volume operation, migration, dependency installation, or worker-image rebuild was performed. All automated backend tests explicitly selected `sqlite:///:memory:` and used per-test temporary DB/storage fixtures.

## Existing implementation verified

| Workflow | Implementation and contract | Verified scope |
|---|---|---|
| Cross-dataset Distribution Shift | `src/pages/DistributionShiftPage.tsx`; `src/services/api.ts`; `POST/GET /api/v1/distribution-comparisons`; `workflow_service.py`; `DistributionComparison.metrics_json` | Owner-scoped CSV/XLSX dataset-pair comparison and paginated persisted history. It did not compare original/repaired artifacts or provide selected-pair report integration. |
| Within-dataset Partition Distribution | `src/pages/PartitionDistributionPage.tsx`; `partition_distribution_service.py`; `POST/GET /api/v1/datasets/{dataset_id}/distribution-analysis`; `AuditEvent.details` | User-selected labels from the persisted `analysis_columns.split_column`, with feature and configured-target descriptive summaries. It did not establish identity, entity overlap, reassignment, or evaluation membership. |

The two workflows are separate from Phase 7A.3 artifact-aware partition impact and from the Phase 7F model-evaluation comparison purpose. A split-column analysis cannot qualify those model comparisons.

## Defect register and corrections

| ID | Priority | Root cause | Correction |
|---|---|---|---|
| DS-01 | High | Cross-dataset feature union treated missing columns and numeric/categorical mismatches as categorical measurements. | Align by column name and profiled kind; mark missing, incompatible, datetime-unsupported and insufficient evidence explicitly unavailable. |
| DS-02 | High | Comparison creation did not verify source integrity or persist source/schema provenance. | Restrict to owned tabular CSV/XLSX, reject identical dataset, verify hashes before/after reads, record population sizes/source hashes/schema kinds in a versioned JSON envelope. Preserve legacy API metrics shape and flat historical rows. |
| DS-03 | Medium | Dataset comparison selectors were hidden once any result was available. | Keep controls visible in both empty and recorded-result views; protect creation/history responses against stale async state. |
| PC-01 | High | `.strip()` normalized split values and could merge distinct partition labels. | Match exact selected strings; whitespace-distinct label regression added. |
| PC-02 | High | An approximate asymptotic KS p-value, uncorrected for ties/multiple testing, produced “significant” and “no significant” statuses. | Keep the p-value exploratory; no significance classification; expose existing PSI/TV cutoffs as descriptive review heuristics. |
| PC-03 | High | Latest persisted comparison and report projection checked only source hash, not current split/profile semantics. | Persist and validate a deterministic configuration fingerprint alongside source SHA-256; report stale state when evidence does not qualify. |
| PC-04 | Medium | Missing chart percentages became zero; an in-flight comparison could overwrite a changed selection. | Preserve null chart fields; invalidate stale requests on selection changes. |
| DSPC-01 | Medium | PSI and TV calculations were duplicated. | Consolidate finite PSI, total variation and histogram overlap in `backend/app/services/distribution_statistics.py`; use explicit bin counts in both services. |
| DSPC-02 | Medium | Category/unseen labels could carry arbitrary sensitive values into report output. | Shared report-safe projection omits category labels and unseen category values while retaining aggregate counts; unique synthetic canaries added to privacy regression. |

## Scientific decisions and limitations

- Numeric PSI uses pooled empirical-quantile bins and normalized `1e-6` smoothing. Cross-dataset comparisons use five bins; within-dataset partition comparisons use ten. Equal proportions with differing row counts remain zero. Empty or invalid numeric populations are not reported as zero.
- Categorical shift uses total variation over the union of observed category counts. Missing/incompatible columns do not produce distributions.
- Numeric invalid/non-finite values are excluded from numeric metrics and reflected in missing/invalid-rate evidence.
- The within-dataset module retains approximate KS p-values but explicitly labels them exploratory, tie-uncorrected, unadjusted for multiple testing, and does not use them for significance claims.
- Built-in PSI and TV cutoffs are descriptive heuristics, not configurable universal scientific boundaries. A below-threshold result is not proof of distribution equivalence.
- Cross-dataset datetime metrics remain unsupported and explicit. Within-dataset datetime results remain range descriptions where parseable.
- Neither workflow proves leakage, causality, model performance, entity/group overlap, record identity, partition reassignment, temporal integrity, or leakage-free status. No sampling/performance claim is made; existing analysis loads the full tabular frame in memory.
- Historical flat comparison records cannot acquire source hashes retroactively. Historical partition snapshots without a configuration fingerprint are not silently certified current.
- Report snapshots include latest within-dataset partition evidence only when current source and configuration fingerprints match. No selected cross-dataset comparison-pair report contract exists; none was invented.

## Files changed by this task

New:

- `backend/app/services/distribution_statistics.py` — common PSI, histogram-overlap and total-variation primitives.
- `backend/tests/test_distribution_comparison_service.py` — independent expected-value and unavailable/non-finite regressions.
- `src/pages/DistributionShiftPage.test.tsx` — comparison-control component regressions.
- `update.d/2026-12-10-distribution-shift-and-partition-comparison-audit.md` — this record.

Modified by this task (some were already dirty before the audit):

- `backend/app/services/workflow_service.py` — typed feature alignment, explicit states, shared metrics, report config freshness and category privacy projection.
- `backend/app/services/partition_distribution_service.py` — shared statistics, exact labels, configuration fingerprint, non-significance semantics and explicit partition provenance limitations.
- `backend/app/api/v1/workflows.py` — source checks/evidence envelope, backward-compatible history response, configuration-stale checks, generic activity message.
- `backend/tests/test_partition_distribution_service.py`
- `backend/tests/test_profiling_distribution_reports_api.py`
- `backend/tests/test_report_pdf.py`
- `src/pages/DistributionShiftPage.tsx`
- `src/pages/PartitionDistributionPage.tsx`
- `src/services/api.ts`
- `src/services/api.test.ts`
- `src/types/index.ts`
- `src/pages/PartitionDistributionPage.test.ts`
- `package.json` — add the Distribution Shift control test to the existing frontend test command.
- `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md`
- `DataLeakGuard-CV_IMPLEMENTATION_REPORT.md`
- `DataLeakGuard-CV_E2E_TEST_REPORT.md`
- `DataLeakGuard-CV_Audit_Report.md`
- `README.md`
- `PROJECT_ANALYSIS_REPORT.md`
- `FRONTEND_AUDIT_REPORT.md`
- `backend/BACKEND_AUDIT.md`

Pre-existing dirty files outside the above task scope were preserved. No model/schema migration or package dependency was introduced.

## Security and privacy validation

- Existing `_owned_dataset` authorization remains authoritative; tests reject a foreign dataset reference.
- Same-dataset request is rejected; modified source bytes are rejected before analysis.
- Partition results are source/configuration-bound and stale reads return controlled conflict responses.
- Partition activity messages no longer echo user-selected labels or dataset names.
- Category/unseen-value canaries are removed by the shared report projection and do not appear in the PDF-safe projection regression.
- Full arbitrary nested-canary validation across JSON/HTML/CSV/PDF, file symlink/path attacks, memory-exhaustion testing, and live browser authorization were not performed. Do not treat this focused audit as complete application security closure.

## Automated validation

Final backend:

`$env:DLCV_TEST_DATABASE_URL='sqlite:///:memory:'; rtk proxy pytest -q backend/tests`

Initial full run before the final test-only regression: **533 passed, 31 skipped, 375 warnings** (143.78s). The added test_partition_comparison_preserves_numeric_target_semantics passed independently (**1 passed, 7 deselected**); final full rerun: **534 passed, 31 skipped, 375 warnings** (145.29s). Skips are not passes. Warnings include existing Starlette/SQLAlchemy/Pydantic/httpx deprecations, pandas optional-pyarrow warning, and TorchScript deprecations.

Focused backend:

`$env:DLCV_TEST_DATABASE_URL='sqlite:///:memory:'; rtk proxy pytest -q backend/tests/test_partition_distribution_service.py backend/tests/test_distribution_comparison_service.py backend/tests/test_profiling_distribution_reports_api.py backend/tests/test_report_pdf.py`

**33 passed, 25 warnings**.

Targeted frontend:

`rtk proxy node --import tsx --test src/services/api.test.ts src/pages/DistributionShiftPage.test.tsx src/pages/PartitionDistributionPage.test.ts`

**64 passed, 0 failed, 0 skipped**.

TypeScript:

`rtk proxy npm run lint` — passed (`tsc --noEmit`).

Full frontend suite:

`rtk proxy npm test` — 142 executed, **141 passed, 1 failed, 0 skipped**. One unrelated existing assertion in `src/components/leakage/FindingEvidencePanel.test.tsx` expects “Not provided by backend”; unchanged component output says “No evidence object was returned by the backend.” The assertion/component were not changed or skipped.

Build:

`rtk proxy npm run build -- --outDir C:\Users\sanja\AppData\Local\Temp\DLCV-distribution-partition-audit-final-build-20261210` — passed; Vite transformed 2,298 modules. The output directory was outside the repository.

An earlier full backend attempt during the shared-statistics refactor produced eight `NameError` failures because the partition service still referenced the removed local histogram shares. The shared `histogram_overlap` primitive fixed the defect; final backend suite passed.

## Runtime and browser validation

Docker Engine responded as Linux/cgroup v2. `rtk proxy docker compose ps` returned `no configuration file provided: not found`; repository discovery found no Compose YAML. Checked-in Playwright configuration starts the frontend but uses/reuses an existing API at `localhost:8001`; fixtures reset authentication limits, register users and persist uploaded datasets without proving database/artifact isolation. Browser E2E was deliberately not run to avoid modifying a possibly persistent backend. No live worker, app runtime, PDF-page inspection, standalone HTML browser review, responsive viewport or manual visual/accessibility validation is claimed.

## Readiness

Distribution Shift and Partition Comparison: **PARTIALLY READY**. Backend/API and targeted frontend tests pass, TypeScript/build pass, and the full backend suite passes. The full frontend suite has one unrelated existing assertion failure. Browser/runtime, responsive/accessibility, performance, extensive adversarial privacy/path validation, and owner manual acceptance remain outstanding. Overall Phase 7/production readiness is not claimed by this module audit.
