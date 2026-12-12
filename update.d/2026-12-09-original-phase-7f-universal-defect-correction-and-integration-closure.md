# Original Phase 7F — universal defect correction and integration closure

**Date:** December 9, 2026  
**Readiness:** **PARTIALLY READY**. This continuation does not close every Phase 7F acceptance criterion or establish production readiness.

## Documentation and safety

The documentation-first review was completed before source investigation. The refreshed inventory contained **41 project-owned Markdown files**; unchanged previously reviewed content was reused, and Phase 7E plus the newer Phase 7 implementation/audit records were reviewed. The inspected evidence flow uses existing evaluation lifecycle/evidence, leakage verification, impact, report/workflow, API and frontend presentation layers.

Protected database, environment/credential files, existing user datasets, models, reports, repaired artifacts and private sidecars were not intentionally opened or modified. Existing dirty-worktree changes—including database/bytecode indicators and unrelated source/documentation edits—were preserved. No destructive Git/database action was taken.

## Root causes and corrections

### P7F-01 — detector evidence reconciliation

Aggregate verification could be presented as though each detector had produced the same measurement. Detector evidence now exposes scoped measured counts, applicability, execution, comparison eligibility, identity matching and unavailable states. Measured zero is distinct from missing evidence. Missing identity-comparison support does not imply zero resolved findings. Impact Analysis maps these states. Aggregate completion still does not establish that every detector was applicable or comparable.

### P7F-02/03/04 — purpose-aware scientific eligibility

Generic matching or metadata is insufficient to establish every comparison purpose. Retraining impact requires distinct model hashes and training-run identity; model-versus-model requires distinct model hashes; remediation impact requires original-to-repair lineage. Partition impact remains descriptive/non-comparable where trusted membership and purpose-specific partition semantics are unavailable. Existing purpose identifiers were retained. Missing prerequisites return reasons rather than fabricated comparable results.

Strict population equivalence and verified matched-record comparison still depend on trustworthy prediction/identity, target, protocol and population evidence for the selected evaluation pair. This continuation does not claim every purpose can produce scientifically comparable deltas.

### P7F-05 — matched report evidence

Matched-comparison snapshot coverage and regression tests were added while reusing existing report evidence assembly/presentation. Matched-subset metrics remain distinct from full-population metrics. A live application workflow generating a report from a selected matched comparison and checking every export was not executed in this continuation.

### P7F-06/07 — metric and evaluation provenance

Ambiguous generic classification precision/recall/F1 aliases are no longer filled by copying macro values. Explicit averaging/class semantics are required. Comparison is task-aware and rejects non-finite values; valid zero and finite negative regression values remain measurements. Matched regression evidence omits per-record actuals, predictions and residuals. Controlled-training records a run identifier and evaluation evidence checks it against registered model metadata. Missing historical/external provenance is not invented. Broader metric registry, protocol, label and partition provenance qualification remains open.

### P7F-08/09 — report presentation

A shared presentation model supplies structured report summaries. HTML has semantic sections/navigation, responsive/print styling and escaped content; PDF uses the shared summary. A synthetic PDF rendered to three pages was inspected with no observed clipping/overlap. This does not establish accessibility, browser/mobile behavior, real persisted-report consistency, long-table behavior or complete PDF/HTML acceptance.

### P7F-10/11 — history and security

Existing report snapshots and non-mutating read/export projections remain in use; no historical report was rewritten. The full immutability lifecycle under changing dataset, repair, verification and evaluation state was not rerun. Cross-owner/workspace and nested ownership, path traversal, artifact substitution, resource limits, arbitrary privacy canaries, external identity and failure-handling adversarial matrices remain incomplete.

## Files changed in this continuation

- `backend/app/services/evaluation_service.py` — comparison-purpose eligibility and metric handling.
- `backend/app/services/evaluation_execution.py` — controlled evaluation execution metadata.
- `backend/app/services/evaluation_evidence.py` — prediction evidence/provenance checks and matched evidence.
- `backend/app/services/impact_verification_service.py` — scoped detector verification projection.
- `backend/app/services/workflow_service.py` — report/impact evidence and presentation assembly.
- `backend/tests/test_evaluation_execution.py`
- `backend/tests/test_evaluation_evidence.py`
- `backend/tests/test_impact_analysis.py`
- `backend/tests/test_report_pdf.py`
- `src/pages/ImpactAnalysisPage.tsx` — detector evidence-state presentation.

These files were already dirty in the working tree; broad pre-existing changes were preserved. No migration, dependency or public comparison-purpose identifier change was introduced. The complete seven-purpose API/manual qualification remains open.

## Validation performed

Earlier consolidated backend validation reported **143 passed, 0 failed, 0 skipped, 115 warnings**; six pinned-worker integration tests passed using the existing image without rebuild or pull.

Later focused command, from `backend/`:

```text
python -m pytest -q tests/test_impact_analysis.py tests/test_evaluation_evidence.py tests/test_evaluation_execution.py tests/test_evaluation_worker_integration.py tests/test_profiling_distribution_reports_api.py tests/test_report_pdf.py tests/test_external_evaluation_import.py tests/test_remediation_identity_adversarial.py
```

With `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and `PYTHONDONTWRITEBYTECODE=1`, this produced **67 passed, 6 skipped, 43 warnings**. Skipped tests are not counted as passes; this is separate from the successful pinned-worker run.

Focused frontend tests previously passed **74/74**. TypeScript checking and production build passed earlier in this continuation; build reported **2,298 modules**. A later rerun of `api.test.ts`, `ImpactAnalysisPage.test.tsx` and `ModelEvaluationComparisonPanel.test.tsx` failed before test execution: each test file hit Node `uv_os_get_passwd returned ENOMEM` (zero cases passed in that rerun). It was not retried and dependencies were not reinstalled. Scoped `git diff --check` passed. Synthetic PDF inspection was limited to checking for visible clipping/overlap.

No browser E2E, authenticated upload-to-report workflow, standalone HTML browser review, live application report/export, full manual multi-schema workflow or complete adversarial matrix was executed. The checked-in Playwright fixture was not run because its backend database and artifact roots were not confirmed disposable.

## Phase classification

- Phase 7A: **PARTIALLY READY**
- Phase 7A.2: **PARTIALLY READY**
- Phase 7A.3: **PARTIALLY READY**
- Phase 7B: **PARTIALLY READY**
- Phase 7B.1: **PARTIALLY READY**
- Phase 7C: **READY FOR MANUAL VERIFICATION**
- Phase 7D: **READY FOR MANUAL VERIFICATION**
- Phase 7E: **PARTIALLY READY**
- Phase 7F: **PARTIALLY READY**
- Overall Phase 7: **PARTIALLY READY**
- Production readiness: **not established**

## Manual retest checklist

1. In an authorized disposable workspace, exercise classification and regression datasets with different schemas and targets.
2. Compare strict population, matched records, remediation, retraining, model-versus-model, partition and descriptive purposes; verify missing prerequisites explain non-comparability.
3. Check detector rows for measured zero/non-zero, inapplicable, failed, unmeasured and unavailable evidence; confirm aggregate counts are not copied to detector outcomes.
4. For verified matched evidence, check matched/unmatched counts, coverage, target alignment and metrics computed only on the matched subset.
5. Generate a report with explicit dataset, repair, evaluation pair and comparison purpose. Confirm there is no silent scope or mode substitution.
6. Export that same report as PDF, HTML, JSON and CSV. Compare provenance, metrics, warnings and unavailable states. Review PDF pagination and HTML on desktop/mobile sizes.
7. Retrieve an older report after changing current related evidence; confirm its stored identity/content remains unchanged and no newer evidence is attached.
8. In disposable accounts/workspaces, test cross-owner denial, invalid artifact lineage, stale evidence, unsafe paths and synthetic privacy canaries through API, UI, logs and exports.
9. Record browser/accessibility checks separately from service tests. Do not interpret results as certification or proof that leakage is absent.

Phase 8 was not started.
