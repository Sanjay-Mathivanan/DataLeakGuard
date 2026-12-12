# Partition Comparison comprehensive acceptance and defect closure

**Date:** December 11, 2026  
**Scope:** Automated acceptance and scientific validation of the existing within-dataset Partition Comparison workflow. Browser E2E was expressly excluded; no Phase 8 work was started.

## Documentation and worktree gate

The repository was already substantially dirty, including modified application code, tests, reports, `backend/test.db`, and untracked Phase 6/7 work. No reset/clean operation was used. Backend tests require `DLCV_TEST_DATABASE_URL`; the test bootstrap rejected non-disposable databases, each API test used a temporary SQLite database under pytest `tmp_path`, and storage was redirected to each test's private temporary directories. The project `backend/test.db` and any live app were not accessed. No worker image, migration, dependency or database schema was changed.

The current inventory contained **47 Markdown files** when generated pytest-cache README files were included. Excluding the three `.pytest_cache/README.md` files leaves **44 project-owned Markdown documents**:

- Root/current documentation: `COMPREHENSIVE_AUDIT_REPORT.md`; `DataLeakGuard-CV_Audit_Report.md`; `DataLeakGuard-CV_E2E_TEST_REPORT.md`; `DataLeakGuard-CV_IMPLEMENTATION_REPORT.md`; `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md`; `FRONTEND_AUDIT_REPORT.md`; `PHASE_5_8D_REPORT.md`; `PHASE_5_8E_FINAL_VERIFICATION.md`; `PHASE_5_8G_REPORT.md`; `PROJECT_ANALYSIS_REPORT.md`; `README.md`; `STEP_3_2_SUMMARY.md`; `STEP_3_3_SUMMARY.md`; `STEP_8_MODEL_INTEGRITY.md`.
- Backend documentation: `backend/BACKEND_AUDIT.md`; `backend/migrations/README.md`.
- Historical records: all Markdown records in `update.d/` from December 3 through December 11, 2026, including the December 8 Phase 7A/7B, 7A.2, 7A.3, 7B.1, 7C, and 7D records; the December 9 Phase 7E and 7F records; `2026-12-10-distribution-shift-and-partition-comparison-audit.md`; and `2026-12-11-distribution-shift-comprehensive-acceptance-and-defect-closure.md`.

The eight required current documents were reviewed. Relevant history and architectural constraints were also checked in the dataset split/profiling/leakage summaries and Phase 7 implementation records.

## Existing implementation and boundaries

The actual workflow is:

`PartitionDistributionPage` → `create/getPartitionDistributionAnalysis` (`src/services/api.ts`) → owner-scoped `POST/GET /api/v1/datasets/{dataset_id}/distribution-analysis` (`backend/app/api/v1/workflows.py`) → `compare_dataset_partitions` (`backend/app/services/partition_distribution_service.py`) → source/profile validation and shared `distribution_statistics.py` → audit-event persistence → response mapping/page charts and optional report projection (`backend/app/services/workflow_service.py`).

The API request accepts the exact reference/comparison label strings. It requires a persisted `analysis_columns.split_column`, distinct labels present in the source and a tabular CSV/XLSX dataset. The service returns selected row counts, a count of rows outside the selected pair, feature summaries, configured-target summary, methodology, heuristic thresholds and source/configuration provenance. It does **not** emit dataset-level or selected-pair population-percentage fields. Category proportions are normalized within each feature and partition after excluding missing values.

Numeric features use shared pooled empirical-quantile PSI with ten bins and normalized `1e-6` smoothing; histogram overlap uses the same shared bins. Descriptive summaries include mean, median, standard deviation, extrema and quartiles, plus an approximate quantile Wasserstein distance and exploratory asymptotic KS statistic/p-value. The KS approximation is uncorrected for ties and multiple testing and does not drive significance. Categorical metrics align the union of observed categories and calculate total variation; all categories are included in TV, while presentation lists up to 50 per partition. Datetime feature handling is descriptive coverage/range only. Thresholds are review heuristics, not scientific or safety boundaries.

This is not record/entity overlap or partition-integrity verification. The service does not establish record identity, entity independence, reassignment, temporal independence, train/test contamination absence, or evaluation-population identity. Phase 7F comparison eligibility remains fail-closed without purpose-qualified membership semantics.

The target API has no explicit classification/regression `task_type` field. The existing supported rule is profiled semantic kind: numeric targets receive numeric summaries; categorical/string targets receive category counts/proportions/TV. Numeric-encoded classification cannot be distinguished from regression without task metadata and is therefore a documented limitation, not silently certified task semantics.

## Synthetic fixtures and independent expectations

Fixtures use synthetic data and generic column names; no existing user dataset was used as the oracle.

| Fixture | Schema/configuration | Size and expected evidence |
|---|---|---|
| PC-A uneven partitions | `measurement` numeric, custom split label column; `development`, `calibration`, `holdout` | 100 rows: 60/20/20; train-vs-test response counts 60/20 and 20 other rows; dataset shares 60/20/20 and selected-pair shares 75/25 independently derived |
| PC-B equivalent unequal sizes | Numeric 1–100 repeated; categorical A/B at 50/50; `train`/`test` | 100 vs. 200 rows; numeric PSI 0, overlap 1; categorical TV 0 and 50/50 proportions |
| PC-C numeric shift | Numeric values 1–100 vs. 101–200 | 100 rows per partition; means 50.5/150.5; comparison-minus-reference mean difference 100; 10-bin PSI independently derived |
| PC-D categorical shift | A/B 50/50 vs. A/B 80/20; second pair A/B vs. A/C at 50/50 | 100 rows per partition; TV 0.30, and TV 0.50 for the new/absent category case |
| PC-E binary/multiclass class labels | String labels, configured target column | Binary 70/30 vs. 40/60 TV 0.30; multiclass 50/30/20 vs. 20/50/30 TV 0.30 |
| PC-F numeric target | Continuous regression-style values 1–100 vs. 101–200 | Profile kind numeric; means 50.5/150.5 and difference 100 |
| PC-G low-cardinality numeric | Integer values 0/1 in numeric profile | Remains numerical by existing profile contract; no task label is inferred |
| PC-H exact labels | `train`, `Train`, `TRAIN`, `train `, `développement`, `holdout/β` | Exact selected rows remain separate; two rows per label |
| PC-I configuration/degenerate features | Missing split configuration/column, all-null split; constant, nullable and all-null features | Invalid/missing labels reject; constant equivalent PSI 0 and overlap 1; all-null feature is insufficient with null metric; nullable values retain measured counts |
| PC-J freshness | Source hash plus persisted profile/split configuration | Split/target/profile-kind changes alter the fingerprint; old result rejects as stale; old report snapshot remains unchanged |

Independent numerical oracle: pooled values determine ten quantile bins; bin proportions are smoothed by adding `1e-6` to each bin and renormalizing; PSI is `sum((q-p) * ln(q/p))`. For 1–100 vs. 101–200, pooled bins contain reference counts `[20,20,20,20,20,0,0,0,0,0]` and comparison counts `[0,0,0,0,0,20,20,20,20,20]`. TV is `0.5 * sum(abs(p_ref - p_cmp))` over the category union. Tests used `1e-12` PSI tolerance and `1e-15` TV tolerance.

## Seven acceptance tests

| ID | Automated conclusion | Evidence / limitation |
|---|---|---|
| PC-T01 | PASS | Service, API create/retrieve/persistence/ownership and frontend API/component mapping tested. No browser run. |
| PC-T02 | PASS | Selected row counts and remainder count checked; independent full-dataset and selected-pair denominators derived. No ambiguous percentage field is returned. |
| PC-T03 | PASS | Independent numeric PSI and means, categorical TV and reverse-direction behavior, unequal population normalization, category union and zero evidence checked. |
| PC-T04 | PARTIAL PASS | String binary/multiclass target summaries and numeric target summaries verified. The API has no task field; numeric-encoded classification cannot be separated from regression. Datetime/unknown target kinds now fail closed as unsupported rather than being mislabeled categorical. |
| PC-T05 | PASS | Case-, whitespace-, custom-, punctuation- and Unicode-distinct strings selected exactly. API carries labels as strings; mixed typed values with identical string forms are not guaranteed distinct by this contract. |
| PC-T06 | PARTIAL PASS | Missing configuration, missing split column, all-null split, absent/same labels, nonexistent/foreign-owned datasets, and source mismatch are covered. Exhaustive malformed payload/path/size attack matrix was not run. |
| PC-T07 | PASS | Source/configuration fingerprint changes, stale GET/report state, immutable historical report retrieval, and deterministic deferred-promise ordering/error/invalidation tests pass. No browser mount test. |

Browser E2E was **NOT RUN — intentionally excluded**. This is not a technical blocker and is not represented as a pass.

## Independent expected-versus-actual results

| Fixture / feature | Metric | Expected | Actual | Tolerance | Result |
|---|---|---:|---:|---:|---|
| PC-A full dataset | Train/validation/test counts | 60 / 20 / 20 | 60 / 20 / 20 from fixture; selected response 60 / 20, other 20 | exact | Pass |
| PC-A | Dataset shares / selected-pair shares | 60/20/20%; 75/25% for selected pair | Derived independently; not API fields | exact arithmetic | Pass; API exposes counts only |
| PC-B numeric | PSI / overlap | 0 / 1 | 0 / 1 | exact | Pass |
| PC-B categorical | TV, A and B proportions | 0; each 50% in both | 0; 50%/50% | exact | Pass |
| PC-C numeric | Mean train / test / signed difference | 50.5 / 150.5 / +100 | 50.5 / 150.5 / +100 | `1e-12` | Pass |
| PC-C numeric | Ten-bin PSI | 24.41191117192363 | Matched independent oracle | `1e-12` | Pass |
| PC-C reversed | Signed mean difference / PSI | -100 / same symmetric PSI | -100 / same | `1e-12` | Pass |
| PC-D categorical | TV 50/50 vs. 80/20; reversed | 0.30; 0.30 | 0.30000000000000004 both directions | `1e-15` | Pass |
| PC-D new category | TV A/B vs. A/C, both 50/50 | 0.50 | 0.50; unseen union count 2 | `1e-15` | Pass |
| PC-E binary strings | Target TV | 0.30 | 0.30 | `1e-15` | Pass |
| PC-E multiclass strings | Target TV | 0.30 | 0.30 | `1e-15` | Pass |
| PC-F regression-style numeric | Means / difference | 50.5 / 150.5 / +100 | 50.5 / 150.5 / +100 | `1e-12` | Pass; semantics still profile-kind only |
| PC-G numeric profile, 0/1 | Target treatment | Numeric | Numeric mean 0.5 vs. 0.7 | exact/`1e-12` | Pass; cannot infer classification |
| Explicit categorical profile on integer values | Target TV | 0.25 | 0.25 | `1e-15` | Pass; semantic profile kind wins over dtype |
| Constant numeric | PSI / overlap | 0 / 1 | 0 / 1 | exact | Pass |
| Nullable numeric | Missing counts per partition | 1 / 1 | 1 / 1 | exact | Pass |
| All-null feature | State/value | insufficient / null | `insufficient_data` / no metric | n/a | Pass |
| Missing split configuration/column | State | validation error, no result | `ValueError` in service / 422 at route contract | n/a | Pass |
| Datetime target | State | unsupported, not categorical | `unsupported`, kind `datetime`, metric absent | n/a | Pass after correction |
| Unsupported population percentage metric | State | not applicable to API contract | No global percentage field | n/a | Not applicable |
| Approximate KS significance | Claim | no significance classification | Exploratory p-value only; significant count 0 | n/a | Pass |

## Target semantics matrix

| Scenario | Task field supported? | Profile representation | Actual behavior | Status |
|---|---|---|---|---|
| Binary classification, integer labels | No | Numeric | Numerical distribution; cannot certify classification semantics | Limitation |
| Binary classification, string labels | No | Categorical | Category counts/proportions and TV | Verified descriptive behavior |
| Multiclass classification, integer labels | No | Numeric | Numerical distribution; no class semantics | Limitation |
| Multiclass classification, string labels | No | Categorical | Category union and TV | Verified descriptive behavior |
| Continuous regression | No | Numeric | Numerical distribution | Verified profile-kind behavior |
| Integer-valued/low-cardinality regression | No | Numeric | Remains numerical; no unique-count heuristic | Verified |
| Missing target configuration | No | No target | Explicit `skipped` state | Verified |
| Datetime/unknown target kind | No | Datetime/unsupported | `unsupported`, no categorical score | Verified after correction |

## Partition-label identity matrix

| Source label | Parsed/selected contract | Expected / actual selected population | Result |
|---|---|---:|---|
| `train` | exact string | 2 / 2 | Pass |
| `Train` | distinct exact string | 2 / 2 | Pass |
| `TRAIN` | distinct exact string | 2 / 2 | Pass |
| `train ` | trailing whitespace preserved | 2 / 2 | Pass |
| `développement` | Unicode exact string | 2 / 2 | Pass |
| `holdout/β` | punctuation and Unicode exact string | 2 / 2 | Pass |
| Numeric/boolean typed labels | Request schema is string; source values are converted to pandas nullable string representation | Not separately verified as typed identities | Limitation |
| Empty/whitespace-only selected value | Rejected by service/request validation | No comparison | Pass for rejection |

## Freshness/history matrix

| Scenario | Expected | Actual | Result |
|---|---|---|---|
| Unchanged source/config | Latest evidence retrievable | API create/retrieve returns same recorded result | Pass |
| Split-column change | Old comparison stale | GET returns 409; new report marks distribution stale | Pass |
| Target-column change | Old target comparison stale; old report immutable | GET returns 409; historical report content unchanged; new report stale | Pass |
| Profile kind change | Fingerprint changes | Fingerprint regression passes | Pass |
| Source bytes change | Old result not current | GET returns 409 based on registered SHA-256 | Pass |
| Schema change | Source hash/config/profile provenance must change or evidence stale | Source/config guards tested; exhaustive schema migration cases not run | Partial |
| Historical report retrieval | Snapshot unchanged | Retrieved content equals pre-mutation snapshot | Pass |
| Delayed older response | Cannot overwrite newer result/error/loading | Deferred-promise tests exercise actual guard used by page | Pass in helper/component contract |
| Component unmount | Pending callbacks invalidated | Page unmount cleanup invalidates generation; helper test verifies no callbacks | Source + helper test; no DOM-mounted test |

## Defect register and corrections

| ID | Severity | Root cause | Correction/test | Status |
|---|---|---|---|---|
| PC-AT-01 | Medium | Page had generation invalidation on dataset/partition changes, but no unmount invalidation; pending request callbacks could outlive the page. | Added shared `LatestRequestGeneration`/`settleLatestRequest` in `src/pages/latestRequest.ts`, used by page; cleanup invalidates; deterministic deferred-promise tests. | Fixed |
| PC-AT-02 | Medium | Target branch treated every non-numeric profile kind as categorical, so profiled datetime/unknown target semantics could receive category TV. It also allowed dtype to override an explicit categorical profile kind. | Profile kind now has precedence. Only numeric/categorical kinds are measured; datetime/other kinds return `status: unsupported`, with no fabricated metric. Tests cover integer values with categorical profile kind and datetime target. | Fixed |
| PC-AT-03 | None | First draft of report immutability test expected private target details in an export projection. | Inspected `privacy_safe_report_copy`; corrected the test to assert historical scope/counts while preserving field suppression. | Test-oracle correction, no product defect |
| PC-AT-04 | Not a defect | Explicit task-type metadata and global partition percentages are absent from existing contract. | Documented; no schema expansion or arbitrary denominator was introduced. | Limitation |

Prior regression gates: PC-01 exact labels, PC-02 exploratory/no-significance KS semantics, PC-03 source/config fingerprint freshness, PC-04 null chart values and stale request suppression remain covered. DSPC-01 continues to use shared statistics; DSPC-02 is protected by report privacy projection/canary coverage. Distribution Shift focused regressions and full backend tests passed.

## Phase 7F, reporting, security, and performance

Assurance report construction includes the latest within-dataset result only when source and configuration fingerprints match. Category labels are removed from privacy-safe report projections. Historical snapshots remain unchanged; JSON/HTML/CSV/PDF paths are tested in the existing report suites. The new API test confirms a historical report stays identical after changing current target configuration and a newly generated report marks old partition evidence stale.

P7F-04 remains fail-closed: `backend/tests/test_evaluation_execution.py` verifies `partition_impact` returns `DESCRIPTIVE_ONLY` when `partition_membership_semantics` is missing. P7F-07 evaluation provenance was not weakened. A split-column label distribution is not treated as evaluation record-membership evidence.

Security coverage in automated tests: owner-scoped API access/history, foreign dataset rejection, source hash mismatch, invalid labels/configuration, report privacy canaries and historical snapshots. Not executed: full path/symlink substitution, high-cardinality/oversized resource exhaustion, broad cross-workspace adversarial tests, or live log/browser privacy review. The route has no user-supplied artifact path field. No dedicated timing/memory benchmark was run; no scalability claim is made.

## Validation commands

Working directory: repository root `dataleakguard-cv`.

- Focused backend/API/report: `$env:DLCV_TEST_DATABASE_URL='sqlite:///:memory:'; rtk proxy pytest -q backend/tests/test_partition_distribution_service.py backend/tests/test_profiling_distribution_reports_api.py backend/tests/test_report_pdf.py` — **42 passed, 26 warnings** after final target correction.
- Focused frontend/API: `rtk proxy node --import tsx --test src/pages/PartitionDistributionPage.test.ts src/services/api.test.ts src/pages/DistributionShiftPage.test.tsx` — **67 passed, 0 failed, 0 skipped**.
- Full frontend: `rtk proxy npm test` — **145 executed, 144 passed, 1 failed, 0 skipped**. Existing unrelated `FindingEvidencePanel.test.tsx` wording assertion remains unresolved: expected “Not provided by backend”; actual unchanged component text “No evidence object was returned by the backend.”
- TypeScript: `rtk proxy npm run lint` — passed (`tsc --noEmit`).
- Build: `rtk proxy npm run build -- --outDir C:\Users\sanja\AppData\Local\Temp\DLCV-partition-acceptance-build-20261211` — passed, 2,299 modules transformed.
- Full backend: `$env:DLCV_TEST_DATABASE_URL='sqlite:///:memory:'; rtk proxy pytest -q backend/tests` — **549 passed, 31 skipped, 376 warnings, 148.65s**. An earlier run was intentionally interrupted at 37% when an additional edge-case test and production correction were identified; it is not counted as a completed run.
- Git whitespace/diff validation recorded after documentation reconciliation.

## Readiness

Automated service/API/scientific evidence is strong for the supported descriptive workflow. Classification/regression task qualification, population percentage presentation, actual DOM-mounted lifecycle behavior, browser visuals/accessibility, full adversarial security and performance remain incomplete or outside the current contract. Browser E2E is intentionally not run. Partition Comparison remains **PARTIALLY READY**, not production-ready.
