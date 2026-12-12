# Original Phase 7E — Final Impact Analysis and Assurance Correction

**Date:** December 9, 2026
**Classification:** PARTIALLY READY
**Scope:** Corrective implementation and focused integration closure. Phase 8 was not started.

## Documentation-first review

Before source investigation, the Markdown inventory was refreshed and **40 project-owned Markdown files** were reviewed. Coverage included all five primary project documents; Phase 6 evaluation, controlled training and external evaluation; Phase 7A/7B implementation and closure; Phase 7A.2, 7A.3 and 7B.1; Phase 7C/7D; assurance, architecture, security, evaluation, remediation and testing documentation; `PROJECT_ANALYSIS_REPORT.md`; `FRONTEND_AUDIT_REPORT.md`; and `backend/BACKEND_AUDIT.md`. Generated reports/results, dependencies, caches, build outputs and third-party documentation were excluded. Previously reviewed unchanged documentation was reused. The inventory count is before adding this single dated entry.

## Confirmed defects and corrections

| Defect | Root cause | Correction | Automated evidence | Manual verification | Remaining limitation |
|---|---|---|---|---|---|
| Comparison purposes 2–6 raised `compatibility evidence is malformed`. | Some valid purpose/legacy payloads omitted or returned null optional compatibility arrays and fields; the client treated these as malformed. | Normalize optional snake/camel fields, preserve reasons and warnings, accept null/omitted optional arrays, and retain rejection of malformed statuses/values. | Mapper tests cover all seven purposes, nullable evidence and invalid response rejection; 67 frontend tests passed. | Browser retest not run. | More protocol combinations and adversarial cases remain. |
| Descriptive results exposed unqualified differences. | Serialized comparison results retained deltas and confusion-matrix comparisons despite non-comparable populations/evidence. | Preserve baseline/corrected source metrics, but suppress aggregate, percentage-point, regression, per-class and confusion-matrix differences unless compatibility is explicitly `COMPARABLE`. | Backend evaluation/report and frontend descriptive/unavailable tests passed. | Live all-mode workflow retest remains. | No causal or statistical-significance conclusion is supported. |
| Impact and assurance report disagreed on verified resolutions. | Separate summary paths did not consistently select and bind verification to the currently selected artifact branch. | Reconcile from persisted verification bound to dataset, original/repaired hashes, repair operation/lineage and detector configuration; do not reuse results across branches. | Disposable API/report tests cover selected scope and exports. | No report from a real persisted user scope was generated. | Impact API history remains latest-snapshot only. |
| Detector counts mixed persisted and independently scanned evidence. | Historical findings, scan totals and matched finding identities were not sufficiently separated in presentation. | Keep persisted findings, original/repaired scans, comparable matches, verified resolutions, residuals, new findings, inapplicable detectors and unavailable results distinct. | Impact/report API and frontend evidence tests passed. | Manual detector-table retest remains. | Aggregate zero findings do not prove absence of leakage; some detector results correctly remain unavailable. |
| Legacy report statements contradicted included evidence. | Static placeholders described assessments as not performed even when prior persisted evaluation evidence was present. | Use evidence-aware wording to distinguish prior recorded evaluation from work not run during report generation, unavailable assessments and unsupported assessments. | Report snapshot/export tests passed. | Review a newly generated owner-scoped report. | No model integrity, inference provenance, shift, risk or compliance assessment is claimed without evidence. |
| Human-facing ratios appeared as fractions. | Canonical ratio values were rendered without display formatting. | Format recognized ratios as percentages in report/UI presentation while retaining canonical numeric ratios in JSON. | Frontend and PDF tests passed; synthetic PDF showed 95.2%. | Real report visual review remains. | Classification changes are percentage points; regression metrics retain native units/direction. |
| Private details could appear in report views/exports. | Legacy free-text and nested record-level data were not consistently projected at every report boundary. | Apply aggregate-only server-side filtering for identifiers, sidecars, targets, predictions, feature values, secrets and private paths; do not rewrite historical snapshots. | Synthetic privacy canaries checked detail/list plus JSON, HTML, CSV and PDF; historical storage immutability was asserted. | Owner review remains. | Historical stored records are preserved; projection does not retroactively rewrite them. |
| PDF output was verbose and difficult to scan. | Metric value/status/reason expanded into separate rows and page continuations lacked section context. | Combine metric value/status/reason, widen label wrapping, retain section continuation headings, and keep bounded detail in JSON. | PDF tests: 7 passed. | A synthetic two-page PDF was rendered and inspected; no clipping/overlap observed. | Page 2 has whitespace; a real persisted report and all long-label layouts still need owner review. |
| CSV prefixed legitimate signed numbers. | Formula-injection handling treated numeric and string values alike. | Preserve finite typed numeric values, including negatives; formula-protect untrusted strings and retain normal CSV quoting. | Export test checks numeric `-0.25` and formula-like string protection. | Spreadsheet/programmatic consumer review remains. | Flat CSV consumers should use section/field/status context rather than infer unavailable as zero. |

## Integration architecture and evidence contracts

- Report generation remains an explicit authenticated action. Existing report creation accepts dataset scope and supported optional repair/evaluation comparison scope; server-side ownership, dataset and lineage checks remain in force.
- The report snapshot remains versioned (`schema_version: "2.0"` for new snapshots) and stores the evidence used at generation. Scope, artifact references/hashes, verification/evaluation references, timestamps, metric statuses, compatibility decisions, warnings and unavailable reasons are retained where available.
- Impact reads the existing dataset-scoped impact contract; verification remains an explicit `POST /api/v1/impact-metrics/{dataset_id}/verify` with the selected repair operation. Report retrieval/export does not launch scans, inference or training.
- Scientific comparisons use the existing `POST /api/v1/model-evaluations/compare` contract and its seven supported purposes. Backend compatibility is authoritative; the report renderer does not independently upgrade descriptive results. Verified matched-subset evidence is separate from full-population metrics and requires qualified prediction identity, target alignment, artifact integrity and protocol compatibility.
- Leakage reporting distinguishes workflow-recorded outcomes, persisted historical findings, independent before/after scans, comparable finding matches, verified resolutions, residual matches, new findings, inapplicability and unavailable evidence. Aggregate scan totals are not treated as exact identity accounting.
- Remediation and dataset quality preserve actual counts and identity evidence. Net row-count change is not presented as exact removed identities; removed and quarantined categories are not summed as disjoint when they overlap.
- Partition labels remain generic. Counts, distributions, transitions and record dispositions are shown only when supported by the backend evidence.
- Report summary/export uses one scope-qualified server-side evidence projection. Historical snapshots remain immutable and readable; missing newer evidence is not fabricated.

## Exports, compatibility, security

PDF, HTML, JSON and CSV are derived from the same authorized persisted snapshot. HTML is standalone, structured and escaped; JSON preserves versioned machine-readable values and explicit null/unavailable evidence; CSV protects untrusted strings while preserving typed signed numeric values; PDF uses structured, bounded sections with evidence status, headers, footers and page numbers. Human-facing percentage formatting does not alter canonical JSON ratios.

Privacy filtering is applied before report persistence/presentation where applicable and at read/export boundaries for historical content. Tests use synthetic canaries for entity/record identifiers, descriptions, targets, predictions, raw feature values, paths and secrets. No raw private sidecars are fetched to render reports. Historical content is not silently rewritten.

No database migration or dependency was added. Report history, ownership checks and existing export endpoints were preserved. No production-readiness, regulatory certification, guaranteed integrity, causality, statistical significance, generalization or guaranteed absence-of-leakage statement is made.

## Changed Phase 7E source/test files

- Backend: `backend/app/api/v1/workflows.py`, `backend/app/schemas/workflows.py`, `backend/app/services/evaluation_service.py`, `backend/app/services/workflow_service.py`.
- Backend tests: `backend/tests/test_profiling_distribution_reports_api.py`, `backend/tests/test_report_pdf.py`, `backend/tests/test_remediation_identity_adversarial.py`.
- Frontend: `src/pages/ImpactAnalysisPage.tsx`, `src/pages/ImpactAnalysisPage.test.tsx`, `src/pages/ModelEvaluationComparisonPanel.tsx`, `src/pages/ModelEvaluationComparisonPanel.test.tsx`, `src/pages/ReportsPage.tsx`, `src/pages/ReportDetailPage.tsx`, `src/services/api.ts`, `src/services/api.test.ts`, `src/types/index.ts`.
- Documentation: five primary documents, project/frontend/backend audits, relevant Phase 7A/B/C/D records, and this one dated Phase 7E entry.

Other earlier-phase and unrelated dirty-worktree changes were preserved; no destructive Git operation was used.

## Validation

- **Backend:** 95 passed, 0 failed, 0 skipped, 83 warnings. Focused selection covered impact, evaluation evidence, report/API exports, PDF, external evaluation, remediation plans, security and identity-adversarial tests.
- **Frontend:** 67 passed, 0 failed, 0 skipped across API mapper, Impact Analysis and comparison panel tests.
- **TypeScript:** `npm run lint` passed; the package script runs `tsc --noEmit`, not ESLint.
- **Production build:** passed with 2,298 modules; output was directed to a temporary directory.
- **Diff check:** scoped `git diff --check` passed.
- **PDF rendering:** synthetic evidence only; two pages rendered with PyMuPDF and visually reviewed. No clipping/overlap observed; this is not inspection of a persisted user report.
- **Docker/pinned worker:** no new execution or rebuild. Prior pinned-worker results are historical, not newly validated.
- **Browser E2E:** not run. Existing Playwright fixtures call a local backend reset endpoint, register users and upload artifacts; their database and artifact roots were not confirmed disposable.

Backend tests used `DLCV_TEST_DATABASE_URL=sqlite:///:memory:` and `PYTHONDONTWRITEBYTECODE=1`. Protected persistent databases, `.env`, backups, credentials, signing keys, user datasets/models/repair artifacts/reports and private sidecars were not read or modified. Existing dirty-worktree indicators for the protected database and tracked bytecode were preserved without inspecting their contents.

## Remaining manual verification

1. Configure and verify a disposable backend database and fixture-owned artifact root before running the existing browser tests; confirm no persistent user registration or artifact write is possible.
2. Re-run all seven comparison purposes from the UI over identical, overlapping and incompatible populations. Confirm malformed responses still fail, unavailable responses render normally, descriptive results have no deltas, metric direction is correct, and matched metrics are explicitly subset-scoped.
3. Reproduce the selected-repair verification workflow and compare Impact Analysis with a newly generated assurance report: dataset/artifact hashes, repair lineage, detector configuration, timestamps, comparable findings, verified resolutions, residual scan totals and new findings must agree.
4. Review each detector’s applicability and unavailable reason; do not infer every persisted finding was independently resolved or that zero supported findings means leakage-free.
5. Generate reports for multiple schema families, classification and regression, composite entities, configured/missing partitions, missing labels and unavailable evidence. Verify cross-owner and mismatched-scope requests are rejected.
6. Compare JSON/HTML/CSV/PDF scope, provenance, counts, retention, partition evidence, evaluations, compatibility and warnings. Check Unicode/long labels, page breaks, HTML escaping, signed CSV values, formula injection, privacy canaries and historical snapshot immutability.
7. Recheck light/dark themes, responsive and keyboard access, loading/empty/error/unauthorized states, and ensure no raw identities, targets, predictions, sidecars or private paths appear.

## Readiness classification

- Phase 7A: **PARTIALLY READY**
- Phase 7A.2: **PARTIALLY READY**
- Phase 7A.3: **PARTIALLY READY**
- Phase 7B: **PARTIALLY READY**
- Phase 7B.1: **PARTIALLY READY**
- Phase 7C: **READY FOR MANUAL VERIFICATION**
- Phase 7D: **READY FOR MANUAL VERIFICATION**
- Phase 7E: **PARTIALLY READY**
- Overall Phase 7: **PARTIALLY READY**

The complete cross-owner/path/lineage adversarial matrix, broader partition-integrity cases, external prediction identity qualification and additional protocol-compatibility coverage remain open. Manual Phase 7C/7D acceptance and safe browser E2E remain outstanding. Phase 8 was not started.

### Final historical comparison projection correction

During final export-path review, an additional gap was confirmed: previously persisted `DESCRIPTIVE_ONLY` report snapshots could contain metric/performance differences from earlier comparison behavior. The report projection now treats absent, malformed or non-`COMPARABLE` compatibility as insufficient to show derived differences. It nulls metric/percentage-point/per-class difference maps, removes confusion-matrix and performance assessments, clears direction maps, and projects the report-level conclusion to `inconclusive`, while retaining independently recorded baseline/corrected metrics and compatibility reasons. This is a read/export projection only; stored historical snapshots are not rewritten.

The cross-format historical fixture verifies this through report detail/list and JSON/HTML/CSV/PDF, including stored-snapshot immutability. The final consolidated backend count remains **95 passed, 0 failed, 0 skipped, 83 warnings**.
