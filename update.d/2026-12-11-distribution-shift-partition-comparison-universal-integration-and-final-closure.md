# Distribution Shift and Partition Comparison universal integration closure

**Date:** December 11, 2026  
**Scope:** Shared statistical comparison modules and their justified integration boundaries. Browser E2E was intentionally excluded. No deployment, migration, dependency installation, protected-database access, or Phase 8 work was performed.

## Worktree and documentation gate

The repository was already dirty before this continuation, with unrelated evaluation, remediation, worker, database, report, and documentation changes. The branch was `main`. All existing modifications and untracked files were preserved; `backend/test.db` was not opened or reset. Backend testing used the guarded in-memory bootstrap, per-test temporary SQLite databases, and pytest temporary storage.

The current Markdown scan found 53 Markdown files when generated Playwright/test-result documents were included. Excluding those eight generated artifacts and pytest cache documentation gives **45 project-owned Markdown files before this record** and **46 after it**. Dependency documentation and research drafts were excluded. The current required context, implementation, E2E, audit, README, project analysis, frontend audit, and backend audit documents were reviewed, together with Phase 7A–7F, the December 10 comparison audit, and both December 11 acceptance records.

## Existing contracts confirmed

Distribution Shift uses `POST/GET /api/v1/distribution-comparisons`, owner-scoped registered CSV/XLSX sources, shared statistics, persisted comparison history, source hashes, and schema provenance. Its numeric PSI uses five pooled empirical-quantile bins; categorical TV is calculated over aligned observed categories.

Partition Comparison uses `POST/GET /api/v1/datasets/{dataset_id}/distribution-analysis`, the persisted split-column configuration, user-selected labels, and the same statistics module with ten-bin numeric PSI, overlap, descriptive summaries, and categorical TV. Results are persisted as owner-scoped audit events and projected into assurance reports when source/configuration fingerprints qualify.

The model-evaluation workflow has its own task values (`binary_classification`, `multiclass_classification`, `regression`), and evaluation evidence can carry source-hash/row-position-scoped prediction identities. Those contracts are evaluation-specific; they are not automatically authoritative dataset-level target semantics or independent partition membership certificates for the statistical comparison pages.

Neither statistical module establishes record/entity independence, temporal leakage absence, or model-comparison estimands. Phase 7F partition-impact qualification remains fail-closed where purpose-specific membership/protocol evidence is missing.

## Thirteen-item closure register

| Tracking ID | Classification | Work/evidence | Final status |
|---|---|---|---|
| DSPC-R01 | Coverage gap | Distribution Shift now uses the shared request-generation guard for comparison completion; deterministic deferred-promise tests cover stale success, stale failure, newer failure, and invalidation. No DOM-mounted page test was possible with the installed Node test stack. | PARTIALLY CLOSED |
| DSPC-R02 | Coverage gap | Added API-level shifted fixture through `POST /api/v1/distribution-comparisons`; independently expected five-bin PSI and TV are checked, then persisted history is compared to the create response. | CLOSED for CSV API/service/history scope |
| DSPC-R03 | Contract enhancement / limitation | Task enums exist in evaluation schemas, not in dataset analysis configuration. Reusing an unrelated model evaluation as dataset task metadata would mis-scope evidence. No optional task field, UI control, migration, or invented historical semantics was added. | OPEN |
| DSPC-R04 | Contract/parser limitation | Legacy string selection now rejects source columns whose distinct parsed values collide after string display conversion. Exact strings remain intact. Stable typed tokens are not available in the current configuration summary/API selector contract, and parser type fidelity differs by format. | PARTIALLY CLOSED |
| DSPC-R05 | Contract enhancement | Added additive `population_summary` with full-dataset counts/shares, selected-pair counts/shares, assigned/unassigned counts, outside-selected rows, and explicit percentage units; page labels each denominator. | CLOSED for current source-derived results |
| DSPC-R06 | Test defect | Updated `FindingEvidencePanel.test.tsx` to test the actual “no evidence object” state and distinguish it from an object with absent fields. Full frontend suite is green. | CLOSED |
| DSPC-R07 | Confirmed shared security defect / coverage gap | `get_file_path` now resolves and enforces canonical containment beneath `ORIGINAL_DIR`, rejecting traversal, absolute external paths, sibling-prefix escapes, and out-of-root symlinks. Traversal/absolute/sibling/valid paths tested. Symlink creation was denied by Windows privilege policy, so symlink runtime test skipped. | PARTIALLY CLOSED |
| DSPC-R08 | Coverage gap | Added HTML escaping and CSV formula-safety regression coverage, preserving negative numeric values. Existing report privacy-safe projection and synthetic canary tests remain in the focused report/API suite. No live log inspection or broad export canary matrix. | PARTIALLY CLOSED |
| DSPC-R09 | Validation gap | Added a bounded reusable benchmark script and measured both services at 100, 1,000, and 10,000 CSV rows, eight columns, three warm repetitions. No production SLA is asserted; native allocator RSS is not measured. | PARTIALLY CLOSED |
| DSPC-R10 | Coverage gap | Added CSV/XLSX service-level equivalence tests for both modules, including Unicode category/column names. Existing API paths are covered for CSV. XLSX full API upload-and-history equivalence and all spreadsheet edge cases were not run. | PARTIALLY CLOSED |
| DSPC-R11 | Coverage gap | Existing source hashes, configuration fingerprints, stale 409 behavior, history, and immutable report tests were retained. Task semantics are not part of the contract; schema/column mutation matrix and concurrent source mutation were not exhaustively exercised. | PARTIALLY CLOSED |
| DSPC-R12 | Environment/test-infrastructure limitation | Helper and wired-page deferred-promise tests run under Node. No jsdom/happy-dom/linkedom/react-test-renderer is installed; no dependency was added, and browser E2E was expressly excluded. Actual DOM-mounted lifecycle/Strict Mode behavior remains unverified. | PARTIALLY CLOSED |
| DSPC-R13 | Architectural limitation | Evaluation evidence has source-hash/ordinal identities for locally executed evaluations, and remediation has verified lineage identities. These do not alone certify partition semantics or a comparison estimand; `partition_impact` remains fail-closed as `DESCRIPTIVE_ONLY` absent complete purpose-specific evidence. No false certificate or positive qualification was added. | PARTIALLY CLOSED; positive qualification remains open |

## Changes and compatibility

- `backend/app/utils/file_storage.py`: common original-artifact path containment check.
- `backend/app/services/partition_distribution_service.py`: fail-closed collision detection for ambiguous legacy string labels and additive population denominator summary.
- `src/pages/PartitionDistributionPage.tsx`: explicit dataset-versus-selected-pair percentage presentation.
- `src/pages/DistributionShiftPage.tsx`: common generation helper owns async comparison completion; selection changes and unmount invalidate outstanding work.
- `src/pages/latestRequest.ts`: existing shared helper reused; no duplicate request controller added.
- Tests: service/API/history, CSV/XLSX equivalence, path containment, report escaping/formula safety, request-generation cases, population percentage formatting, and evidence-state distinction.
- No database migration, dependency, API breaking change, worker-image change, or historical snapshot rewrite was introduced. New result fields are additive; historical comparisons lacking the fields remain readable and percentages are unavailable unless source-derived in a new result.

Typed partition IDs, explicit target-task configuration, and a purpose-qualified membership certificate would require additional contract/configuration work. No claim is made that those capabilities were implemented.

## Statistical validation

| Module | Fixture | Metric | Expected | Actual | Tolerance | Result |
|---|---|---|---:|---:|---:|---|
| Distribution Shift | Identical numeric, 100 vs 200 | PSI | 0 | 0 | exact | PASS |
| Distribution Shift | Values 1–100 vs 101–200 | Five-bin PSI | 20.638652528476545 | 20.638652528476545 in API assertion | `1e-12` | PASS |
| Distribution Shift | 50/50 vs 80/20 categories | TV | 0.30 | 0.30 in API assertion | `1e-15` | PASS |
| Distribution Shift | 50/50 A/B vs 50/50 A/C | TV | 0.50 | 0.50 in service regression | `1e-15` | PASS |
| Distribution Shift | Equivalent unequal populations | PSI / TV | 0 / 0 | 0 / 0 | exact | PASS |
| Partition Comparison | Equivalent unequal populations | PSI / TV / overlap | 0 / 0 / 1 | 0 / 0 / 1 | exact | PASS |
| Partition Comparison | Values 1–100 vs 101–200 | Ten-bin PSI | 24.41191117192363 | 24.41191117192363 | `1e-12` | PASS |
| Partition Comparison | 50/50 vs 80/20 categories | TV | 0.30 | 0.30000000000000004 | `1e-15` | PASS |
| Partition Comparison | New/absent category | TV | 0.50 | 0.50 | `1e-15` | PASS |
| Partition Comparison | Numeric shift | Signed mean delta | +100 / reversed −100 | +100 / −100 | `1e-12` | PASS |
| Partition Comparison | 60/20/20, 100 rows | Full dataset percentages | 60%/20%/20% | API/service summary fields | exact arithmetic | PASS |
| Partition Comparison | 60 vs 20 selected rows | Selected-pair percentages | 75%/25% | API/service summary fields | exact arithmetic | PASS |
| Partition Comparison | 50/20/20 plus 10 unassigned | Full shares / selected shares | 50/20/20/10; 71.4286/28.5714 | 50/20/20; unassigned 10; selected derived | rounding `0.01 pp` | PASS |
| Both | All-null/incompatible feature | State/value | qualified state / null metric | Existing explicit states retained | n/a | PASS |

Metric methods remain intentionally different between modules (five-bin versus ten-bin PSI). Numerical classification targets remain ambiguous in Partition Comparison because no dataset-scoped task contract exists.

## Benchmark observations

Command from `backend`: `rtk proxy python scripts/benchmark_distribution_comparisons.py`

Environment: Python 3.11.9, pandas 2.2.0, NumPy 1.26.4, temporary storage, no database, eight columns including split, three warm repeats. “Peak Python allocation” is `tracemalloc` and excludes native NumPy/pandas allocator RSS.

| Module | Format | Rows/dataset | Columns | Scenario | Cold | Warm median (range) | Python allocation peak | JSON bytes |
|---|---|---:|---:|---|---:|---:|---:|---:|
| Distribution Shift service | CSV | 100 | 8 | Mixed schema | 0.0198s | 0.0184s (0.0183–0.0197) | 320,779 | 4,458 |
| Partition Comparison service | CSV | 100 | 8 | Mixed schema | 0.0556s | 0.0534s (0.0526–0.0543) | 309,161 | 12,361 |
| Distribution Shift service | CSV | 1,000 | 8 | Mixed schema | 0.0209s | 0.0207s (0.0205–0.0212) | 467,593 | 4,493 |
| Partition Comparison service | CSV | 1,000 | 8 | Mixed schema | 0.0636s | 0.0641s (0.0636–0.0645) | 395,473 | 12,574 |
| Distribution Shift service | CSV | 10,000 | 8 | Mixed schema | 0.0369s | 0.0373s (0.0368–0.0379) | 2,762,223 | 4,527 |
| Partition Comparison service | CSV | 10,000 | 8 | Mixed schema | 0.1400s | 0.1408s (0.1393–0.1420) | 2,389,673 | 12,679 |

These are local service timings, not API/server SLAs or production-scale claims. Both implementations load whole dataframes. 50,000-row/wide/high-cardinality, concurrency, API latency, native RSS, and request resource-limit stress were not measured.

## Validation executed

- Focused backend/API/report after corrections: **56 passed, 1 skipped, 26 warnings**. The skip is symlink creation denied by Windows (`WinError 1314`).
- Full backend: **557 passed, 32 skipped, 376 warnings, 152.36s**. Skips are not passes; warnings are primarily existing dependency/framework deprecations and `httpx` test-client warnings, plus TorchScript deprecations.
- Focused frontend selection: **70 passed** at one checkpoint; subsequent targeted request/population checks: **8 passed**.
- Full frontend final rerun: **148 passed, 0 failed, 0 skipped**.
- `npm run lint` (`tsc --noEmit`): passed after request-generation and percentage changes.
- Temporary-output Vite production build: passed, **2,299 modules transformed**.
- Browser E2E, Playwright, Selenium and manual browser use were intentionally excluded.

## Security, privacy, freshness, exports, and Phase 7F

The new path resolver canonicalizes original artifact paths beneath the configured root and rejects traversal and absolute/out-of-root candidates. Symlink creation was unavailable under the current Windows privileges; therefore symlink enforcement is source-reviewed but not runtime-verified here. Existing model artifact resolution also canonicalizes and enforces its model root. Public comparison routes remain owner-scoped and do not accept user-supplied filesystem paths.

Report HTML escaping and CSV formula neutralization were regression-tested. Numeric `-0.3` remains numeric; textual formula-like values receive a leading apostrophe. Existing privacy-safe report projections suppress protected category data. Full cross-owner artifact substitution, nested symlink chains, concurrent source mutation, live log privacy, and exhaustive JSON/CSV/HTML/PDF canary inspection remain incomplete.

Source and configuration hashes, stale API rejection, privacy-safe projections, and historical snapshot immutability remain covered by the full backend suite. Statistical distribution evidence is not treated as membership evidence. The existing Phase 7F partition-purpose gate remains `DESCRIPTIVE_ONLY` when partition membership semantics/estimand are unavailable; no model-performance deltas are authorized by these descriptive statistics.

## Remaining limitations and disposition

- **Task semantics:** no dataset-scoped `task_type`; evaluation task metadata is not copied across scope. Classification versus regression for numeric targets remains unqualified.
- **Typed partition labels:** ambiguous type-to-string collisions now reject safely; distinct typed IDs are not exposed as stable selector tokens. CSV/XLSX may normalize types before comparison.
- **Mounted components:** Node tests exercise the shared deferred-request guard wired to the page, but no DOM-like mount environment is installed. No new dependency was installed; page unmount and React Strict Mode remain unverified in a mounted renderer.
- **Membership provenance:** evidence systems use source-hash-bound row identities for specific evaluation/repair workflows, but that is insufficient on its own to qualify partition-conditional model comparisons. `partition_impact` remains fail-closed.
- **Security/performance:** symlink runtime testing and high-load/resource-exhaustion testing remain incomplete.
- **Universal formats:** CSV and XLSX service-level synthetic equivalence was tested; complete XLSX upload/API/history and spreadsheet feature corner cases remain unverified.
- No changes were deployed. Overall Distribution Shift, Partition Comparison, and combined Phase 7F integration remain **PARTIALLY READY**; production readiness is not established.
