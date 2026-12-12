# Original Phase 7C — Premium Evidence-Driven Impact Analysis Workspace

**Date:** December 8, 2026
**Status:** Ready for manual verification; not browser- or production-verified.

## Workspace implementation

`src/pages/ImpactAnalysisPage.tsx` now presents six sections in the existing
Impact Analysis route:

- **Overview:** selected dataset/artifact scope, original and retained counts,
  retention, identity-qualified affected records/entities, recorded and
  verified findings, actual residual scan count, and model-comparison status.
- **Leakage impact:** persisted detector/severity findings, recorded versus
  independently verified resolution, matched residual/new findings, scan
  counts, comparable reduction, and an actual before/after detector chart.
  Verification runs only after an explicit user action.
- **Dataset quality:** artifact row/column counts, missingness, duplicate
  counts, retention, and identity-backed affected/removed/quarantined values.
  The view states that removed/quarantined sets can overlap and that net row
  change is not an exact removal count.
- **Partition impact:** actual arbitrary-label partition counts/proportions,
  missing labels, target-class distributions, verified record transitions and
  per-original-partition retained/reassigned/removed/quarantined dispositions
  where supplied. It does not infer integrity from composition or repair
  completion.
- **Model performance:** completed dataset evaluations, task/target/split and
  evidence origin, actual available metrics, per-class metrics and valid
  confusion matrices, comparison purpose, backend compatibility, matched
  population/coverage, matched-subset recomputed metrics, compatible metric
  differences and backend direction/performance assessment.
- **Impact history:** the actual latest snapshot identifier/time and scoped
  verification status. It explicitly does not imply a paginated history
  endpoint where none exists.

Dataset and completed repair selections are URL-backed. Repair selection is
cleared/revalidated when the dataset changes; only completed operations with
an output reference are offered. Evaluation listing uses
`GET /api/v1/model-evaluations?dataset_id=…&skip=0&limit=100`, matching the
backend maximum. The dataset repair-history API has no pagination contract.
Stale asynchronous scope/comparison responses are invalidated.

## API contracts and normalization

- `GET /api/v1/impact-metrics/{dataset_id}` keeps the legacy `metrics` object
  and returns versioned `analysis`; when selected, the page adds
  `?repair_operation_id={id}`. `normalizeImpactAnalysisPayload` validates the
  response envelope, filters malformed legacy counts, and keeps the nested
  versioned evidence un-camel-cased so detector names, partition labels and
  class keys are not changed.
- `POST /api/v1/impact-metrics/{dataset_id}/verify` receives
  `{ "repair_operation_id": "{selected completed operation}" }`. Duplicate
  in-flight calls are disabled; successful results refresh the selected
  impact scope. Failure, partial, unavailable and refresh-error states remain
  visible without claiming success prematurely.
- `POST /api/v1/model-evaluations/compare` receives baseline/corrected IDs and
  one backend-supported `comparison_mode`: strict identical population
  (default), verified matched record, remediation impact, retraining impact,
  model versus model, partition impact, or descriptive. API mapping now
  retains `MATCHED_COMPARISON_UNAVAILABLE`, compatibility reasons/warnings,
  population relationship, and matched-evidence summaries.

Metric differences render only for backend status `COMPARABLE`; descriptive,
incompatible, missing and legacy evidence do not get fabricated deltas.
Classification percentage-point values remain distinct from raw metric
deltas. Regression metrics are displayed individually with backend direction,
not combined into a score. The interface avoids causality and significance
claims. It does not download private prediction, target, identity, or
sidecar evidence.

## Theme, privacy, and limitations

The workspace uses existing semantic CSS variables, chart colors and
persisted light/dark theme. Layouts use responsive grids and overflow-safe
tables/charts; native controls remain keyboard accessible. No dependency,
backend code, route, database schema or migration was added.

The impact GET contract returns only the latest snapshot; no historical
analysis list is synthesized. Evaluation API records may not include model
display name/version/format, so the UI uses their actual artifact IDs rather
than inventing metadata. Phase 7A/7B remain **PARTIALLY READY** under the
backend's documented outstanding adversarial identity/ownership/path/lineage,
partition-integrity, external prediction identity, and protocol coverage.
External manual import qualification is not claimed as complete. Phase 7D
assurance-report integration remains out of scope.

## Validation and changed files

Focused direct Node selection:

```text
src/services/api.test.ts
src/components/common/IntelligenceCharts.test.tsx
src/pages/ImpactAnalysisPage.test.tsx
66 passed, 0 failed, 0 skipped
```

`npm run lint` passed (`tsc --noEmit`). Vite production build passed with
2,298 modules transformed; Vite emitted its informational warning that the
temporary output directory is outside the project root and would not be
emptied. Scoped `git diff --check` passed. No backend tests were needed because
backend source was unchanged. No browser automation, Playwright, screenshots,
manual visual review, Docker, protected database, or existing user artifact
was accessed. No migration is required.

Source/test changes:

- `src/pages/ImpactAnalysisPage.tsx`
- `src/pages/ImpactAnalysisPage.test.tsx`
- `src/services/api.ts`
- `src/services/api.test.ts`
- `src/types/index.ts`

## Manual verification and next phases

Owner manual verification should inspect light/dark contrast, responsive
tabular layouts, real owned-dataset/repair selectors, explicit verification
success and failure, arbitrary partition labels, unavailable states, and
matched/descriptive/incompatible comparisons. No browser E2E result is
claimed.

**Phase 7D requirements:** assurance report generation must consume only
backend-verified, owner-bound and artifact-bound Phase 7A/7B evidence; preserve
evidence origin, scope, timestamps, comparison modes, unavailable/partial
reasons, warnings and historical limitations; never expose raw private
prediction/target/identity data; and must not elevate descriptive evidence to
verified resolution, causal impact, statistical significance or compliance.
It requires its own API contract, privacy/security review, focused tests and
manual report acceptance.


## Phase 7E correction follow-up — December 9, 2026

The comparison mapper failure is corrected for valid optional/null compatibility fields across the seven supported purposes. Malformed states remain rejected. Impact presentation separates historical persisted findings from independent original/repaired scans, verified matched resolutions, residuals, newly introduced findings and detector applicability; verification summaries are selected only for the active artifact/lineage/configuration scope. Missing detector-level evidence remains unavailable.

Focused frontend validation now passes **67 tests**; TypeScript and the 2,298-module production build pass. Phase 7C is **READY FOR MANUAL VERIFICATION**, but corrected comparisons and evidence labels have not been independently rerun in the browser. Earlier user-reported responsive/visual acceptance is retained as user evidence, not represented as new automated validation.


## Phase 7E correction follow-up — December 9, 2026

The comparison mapper failure is corrected for valid optional/null compatibility fields across the seven supported purposes. Malformed states remain rejected. Impact presentation separates historical persisted findings from independent original/repaired scans, verified matched resolutions, residuals, newly introduced findings and detector applicability; verification summaries are selected only for the active artifact/lineage/configuration scope. Missing detector-level evidence remains unavailable.

Focused frontend validation now passes **67 tests**; TypeScript and the 2,298-module production build pass. Phase 7C is **READY FOR MANUAL VERIFICATION**, but corrected comparisons and evidence labels have not been independently rerun in the browser. Earlier user-reported responsive/visual acceptance is retained as user evidence, not represented as new automated validation.
