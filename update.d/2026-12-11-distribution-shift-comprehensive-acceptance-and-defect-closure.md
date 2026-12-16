# Distribution Shift comprehensive acceptance and defect closure

**Date:** December 11, 2026  
**Scope:** Acceptance testing of the existing cross-dataset Distribution Shift workflow. Browser E2E was intentionally excluded per task instruction; no Phase 8 or unrelated partition-feature work was started.

## Documentation and safety review

Reviewed the eight required project documents, the December 10 Distribution Shift/Partition Comparison audit, the December 9 Phase 7F record, the December 7 Phase 3 record, and the November 5 dataset analysis/reporting architecture section. The project-owned Markdown inventory was 43 before this record; it is now 44, excluding generated Playwright output/results, dependencies, and build/cache folders. Required documents were present.

The worktree was already substantially dirty. Existing changes and `backend/test.db` were preserved; the application database was not accessed. Backend tests explicitly required `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and used disposable test database/storage fixtures. No live app/browser workflow was run.

## Supported implementation and acceptance fixtures

The actual scope remains two owned tabular CSV/XLSX datasets through `POST/GET /api/v1/distribution-comparisons`. Numeric features expose five-bin pooled-quantile PSI; categorical features expose total variation over the observed category union. Population sizes, schema kinds and source SHA-256 values are recorded for new comparisons. Legacy flat history remains readable without invented provenance. The endpoint does not report means, signed mean deltas, KS, or histogram-overlap measurements.

Added deterministic service fixtures (synthetic, not production-specific):

- 100-row reference: numeric values 1–100; categorical levels A/B at 50/50; a constant numeric field; one numeric field with 10% nulls; synthetic record keys.
- Identical-distribution peer: same measured distributions, reverse row ordering and independent synthetic keys.
- Numerical shift peer: values 101–200.
- Categorical shift peer: A/B proportions 80/20 with the numeric values unchanged.
- New-category peer: A/C at 50/50 against reference A/B at 50/50.
- Unequal-size peer: duplicate the 100-row distribution to 200 rows.
- Schema-mismatch peers: reordered columns, one-sided features, numeric/string type conflict, all-null field and constant field.

The API fixture additionally uploads synthetic CSVs and tests persistence, population/source provenance, same-dataset rejection, missing/nonexistent IDs, cross-owner rejection, and changed-source rejection. Fixtures are test-only; no dataset-specific production branches were added.

## Eight acceptance results

| ID | Backend | API | Frontend automated | Browser E2E | Final |
|---|---|---|---|---|---|
| DS-T01 Basic comparison | Pass | Pass: create/read/persistence | Partial: selectors and response mapping tested | Not run | PARTIAL PASS |
| DS-T02 Identical distributions/zero | Pass: independent synthetic values | Pass: persisted zero in API coverage | Pass for zero-preserving mapper/control contract | Not run | PARTIAL PASS |
| DS-T03 Known numerical shift | Pass: independent PSI oracle and reverse direction | Not separately exercised with the shifted fixture | Generic result mapper tested, not browser-rendered | Not run | PARTIAL PASS |
| DS-T04 Known categorical shift | Pass: independent TV oracle, reverse direction and new category | Not separately exercised with the shifted fixture | Generic result mapper tested, not browser-rendered | Not run | PARTIAL PASS |
| DS-T05 Missing/incompatible features | Pass: missing, type mismatch, all-null, constant, reorder | Pass: missing feature and stale source API checks | Unavailable-state mapping covered; no live page inspection | Not run | PARTIAL PASS |
| DS-T06 Different population sizes | Pass: 100 vs 200 normalized equality | Population provenance is API-tested, but not this exact unequal pair | Population summary mapping exists; visual check not run | Not run | PARTIAL PASS |
| DS-T07 History/stale response | Pass: persistence, ordering, pagination and owner scope | Pass for history and ownership | Source implements generation guards; no deterministic delayed-response component test | Not run | PARTIAL PASS |
| DS-T08 Invalid selection | Pass | Pass: missing field, nonexistent ID, same dataset, foreign owner and stale hash | Same-dataset Compare button disablement tested | Not run | PARTIAL PASS |

Browser E2E is not claimed. These statuses remain partial because the requested actual authenticated application/browser workflow and visual acceptance were not performed.

## Independent expected-versus-actual calculations

PSI uses five pooled empirical-quantile bins and smoothing `1e-6` added to each bin proportion followed by renormalization. The numeric-shift oracle independently computes those bins/counts and applies the published PSI equation; it does not call the application statistic function. TV is one half of the sum of absolute differences in category proportions. Tolerance is absolute `1e-15` for TV floating-point representation and `1e-12` for PSI.

| Fixture | Feature | Metric | Expected | Actual | Tolerance | Result |
|---|---|---|---:|---:|---:|---|
| Identical 100/100 | measurement | PSI | 0 | 0 | exact | Pass |
| Identical 100/100 | segment | TV | 0 | 0 | exact | Pass |
| Identical 100/100 | constant_signal | PSI | 0 | 0 | exact | Pass |
| Identical 100/100, 10% nulls | nullable_signal | PSI / missing delta | 0 / 0 | 0 / 0 | exact | Pass |
| Numeric 1–100 vs 101–200 | measurement | five-bin PSI | 20.638652528476545 | 20.638652528476545 (within tolerance) | 1e-12 | Pass |
| Reversed numeric pair | measurement | PSI | 20.638652528476545 | same within tolerance | 1e-12 | Pass; PSI is symmetric |
| Categorical 50/50 vs 80/20 | segment | TV | 0.30 | 0.30000000000000004 | 1e-15 | Pass |
| Reversed categorical pair | segment | TV | 0.30 | 0.30000000000000004 | 1e-15 | Pass; TV is symmetric |
| A/B 50/50 vs A/C 50/50 | segment | TV | 0.50 | 0.50 | 1e-15 | Pass |
| Equivalent distributions, 100 vs 200 | segment / measurement | TV / PSI | 0 / 0 | 0 / 0 | exact | Pass |
| Schema mismatch | reference-only/comparison-only | metric state | unavailable | `not_comparable`, value `null` | n/a | Pass |
| Numeric/string same-name | type_conflict | metric state | incompatible | `incompatible_types`, value `null` | n/a | Pass |
| All-null numeric | all_null | metric state | insufficient | `insufficient_data`, PSI `null` | n/a | Pass |
| Constant same distribution | constant | PSI | 0 | 0 | exact | Pass |

Mean values (50.5 and 150.5), signed mean differences, and histogram overlap are not supported fields in this endpoint contract and were not asserted as product outputs. The service test notes that limitation; it does not infer additional metrics.

## Defects and changes

No new production defect was confirmed by the eight acceptance tests. Previous corrections DS-01/DS-02/DS-03 and DSPC-01/DSPC-02 were rechecked against current source and targeted automated evidence. No production source changes were needed.

The initial new categorical test used exact binary-float equality (`0.30000000000000004 == 0.3`) and failed. This was a test-oracle tolerance defect, not an application defect. The assertion was corrected to use justified `atol=1e-15`, and the affected suite passed. No application assertion was weakened.

## Files changed for this acceptance task

- `backend/tests/test_distribution_comparison_service.py` — deterministic identical, numeric-shift, categorical-shift, unequal-size, schema-mismatch and degenerate-feature coverage with an independent PSI oracle.
- `backend/tests/test_profiling_distribution_reports_api.py` — missing and nonexistent dataset ID cases.
- The eight required project documents — current acceptance evidence and limitations.
- This dated record.

Existing unrelated dirty files were preserved. No migration or dependency change was made.

## Validation

Working directory: `dataleakguard-cv`. Tests used the guarded in-memory database.

- `rtk proxy pytest -q backend/tests/test_distribution_comparison_service.py backend/tests/test_profiling_distribution_reports_api.py`: **22 passed, 25 warnings**.
- `rtk proxy node --import tsx --test src/services/api.test.ts src/pages/DistributionShiftPage.test.tsx src/pages/PartitionDistributionPage.test.ts`: **64 passed, 0 failed, 0 skipped**.
- `DLCV_TEST_DATABASE_URL=sqlite:///:memory: rtk proxy pytest -q backend/tests`: **538 passed, 31 skipped, 375 warnings**, 160.65s. Skips are not passes.
- `rtk proxy npm test`: **142 executed, 141 passed, 1 failed, 0 skipped**. The failure is the existing unchanged `FindingEvidencePanel.test.tsx` expectation for “Not provided by backend” versus unchanged component text “No evidence object was returned by the backend.” It is unrelated to Distribution Shift and remains unresolved.
- `rtk proxy npm run lint`: passed (`tsc --noEmit`).
- `rtk proxy npm run build -- --outDir C:\Users\sanja\AppData\Local\Temp\DLCV-distribution-acceptance-build-20261211`: passed; 2,298 modules transformed.
- Browser E2E, responsive/accessibility inspection, direct 1k/10k performance measurements, and live report/browser export inspection were not run. Existing test infrastructure does not prove persistent backend/artifact isolation; user instruction also excluded E2E.

## Security, performance, and remaining limitations

Automated API tests verify owner-scoped dataset selection/history, reject foreign dataset access, reject same-dataset pairs and reject changed source bytes. Existing report-safe canary tests were not rerun as part of this acceptance command. Comprehensive path/symlink substitution, oversized input/resource exhaustion, high-cardinality load, and end-to-end output privacy were not tested here.

No timing or memory benchmark was run beyond the test suite duration; no scalability claim is made. Distribution Shift remains in-memory/full-frame. Cross-dataset report-pair selection, original/repaired artifact comparisons, model-performance comparisons, identity overlap, leakage causality, and leakage-free certification remain unsupported.

## Readiness

Distribution Shift is **PARTIALLY READY**. The tested service/API calculations, scope/ownership handling, persisted history, TypeScript check and production build pass. The full frontend suite retains one unrelated failure. All eight acceptance tests are partial at the product-acceptance level because browser E2E and visual/manual validation were not run; DS-T07 also lacks a deterministic delayed-response component test. Production readiness is not established.
