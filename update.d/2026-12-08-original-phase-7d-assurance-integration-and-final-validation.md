# Original Phase 7D ? Evidence-Driven Assurance Report Integration

**Date:** December 8, 2026  
**Status:** READY FOR MANUAL VERIFICATION (automated integration scope only)

## Implementation and evidence scope

Extended the existing Assurance Report API and snapshot/service path rather than creating a second report engine. Dataset-only generation remains compatible. Optional selected repair operation, baseline/corrected evaluations and supported comparison mode are accepted; owner and dataset/source/repair-lineage relationships are validated. The existing comparison service supplies compatibility decisions and warnings. Generation remains an explicit user action; retrieval and export do not trigger detector scans, inference or training.

New reports persist a versioned `schema_version: "2.0"` snapshot containing available scope, generation and evidence timestamps, artifact/lineage references, impact and verification evidence, dataset-quality and partition summaries, evaluation/comparison output, evidence origin/status, warnings and unavailable reasons. The current impact contract yields a latest snapshot, not paginated history. Server-side scope-bound evidence is used; frontend metric submissions are not accepted as verified evidence. Historical snapshots remain immutable and readable without fabricated backfills.

## Scientific integrity, privacy and exports

Recorded resolutions remain distinct from independent verification; aggregate scan reductions are not promoted to exact finding matches. Matched evaluation results remain matched-subset scoped and use the existing comparison compatibility. Descriptive, external, partial, historical and unavailable states are not relabelled. Reports make no claim of causality, statistical significance, generalization, regulatory certification or guaranteed absence of leakage.

Raw record/entity identities, private identity/prediction/target sidecars and private storage paths are excluded. Existing PDF, HTML, JSON and CSV exports use the persisted snapshot. HTML escaping and CSV formula-injection protections are retained. Bounds: 16 MiB evidence snapshot, 32 MiB rendered export and 100 unscoped datasets. No migration or dependency was added.

## Validation and safety

- Backend focused report/impact selection: **49 passed, 0 skipped, 40 warnings**.
- Frontend focused API/component selection: **60 passed, 0 skipped**.
- `npm run lint` (`tsc --noEmit`): passed.
- Vite production build: passed, **2,298 modules**; temporary output, informational outside-root notice.
- Scoped `git diff --check`: passed.
- No browser E2E, manual visual/interaction/PDF review, or Phase 7D Docker/worker execution. Earlier pinned-worker evidence is historical, not rerun.
- Disposable in-memory databases and fixture-owned temporary artifacts only. Protected databases, `.env`, backups, credentials, keys and existing user artifacts were not accessed.
- No schema migration required.

## Changed source and test files

Backend: `backend/app/api/v1/workflows.py`, `backend/app/schemas/workflows.py`, `backend/app/services/workflow_service.py`. Tests: `backend/tests/test_profiling_distribution_reports_api.py`, `backend/tests/test_impact_analysis.py`. Frontend: `src/pages/ReportsPage.tsx`, `src/pages/ReportDetailPage.tsx`, `src/pages/ImpactAnalysisPage.tsx`, `src/services/api.ts`, `src/services/api.test.ts`.

## Readiness and remaining limitations

- Phase 7A: **PARTIALLY READY**.
- Phase 7B: **PARTIALLY READY**.
- Phase 7C: **READY FOR MANUAL VERIFICATION**.
- Phase 7D: **READY FOR MANUAL VERIFICATION**.
- Overall Phase 7: **PARTIALLY READY**.

Outstanding qualifications include broader adversarial ownership/path/lineage coverage, partition-integrity coverage, external prediction identity qualification and scientific protocol compatibility. Impact history is latest-snapshot only, repair history lacks paging, and some evaluation records lack display metadata. Report integration does not close these backend gaps.

## Manual acceptance checklist

1. Generate reports across multiple supported schemas and repair branches; verify invalid and cross-scope relationships are rejected.
2. Check recorded versus independently verified outcomes, exact versus aggregate counts, arbitrary detector/partition labels, legitimate zero values and unavailable reasons.
3. Review classification, regression, matched-subset, descriptive and incompatible comparisons; ensure compatibility warnings and subset labels persist.
4. Verify historical reports are unchanged/readable and history, ownership, retrieval and exports remain correct.
5. Review PDF/HTML/JSON/CSV consistency, escaping, formula-injection protection, long/Unicode labels, page breaks and bounded report size.
6. Review light/dark appearance, keyboard and responsive behavior, and loading/empty/partial/unauthorized/failure recovery states.
7. Verify no raw identities, sidecars, targets, predictions or private artifact paths appear in reports or exports.

Phase 7C visual/interaction acceptance and Phase 7D report/export acceptance remain owner-pending. No browser E2E or production-readiness claim is made. Phase 7A/7B limitations must be closed independently; report integration does not upgrade their readiness.


## Phase 7E corrective follow-up — December 9, 2026

New report summaries reconcile verified-resolution evidence from a persisted verification bound to the selected dataset, original/repaired hashes, repair operation/lineage and detector configuration. Historical findings and report snapshots are not rewritten. Detector-level values remain unavailable when applicability or comparison cannot be established.

The server-side privacy projection excludes private identities, sidecars, targets, predictions, sensitive feature values, secrets and private paths before report reads/exports. Synthetic canaries passed through detail/list and JSON, HTML, CSV and PDF; stored historical JSON remained unchanged. Export tests also checked HTML escaping and CSV signed-number/formula-string behavior. PDF metric/status rows were compacted and section continuation headings retained. A synthetic two-page PDF was rendered and inspected without clipping/overlap; no persisted user report was reviewed.

Final Phase 7E validation: **95 backend passed, 83 warnings, 0 skipped**; **67 frontend passed, 0 failed, 0 skipped**; TypeScript, build (2,298 modules) and scoped diff check passed. No migration/dependency was added. Browser E2E was not run because safe disposable database/artifact isolation for the existing Playwright fixtures was not established. No worker run was repeated. Phase 7D is **READY FOR MANUAL VERIFICATION**; Phase 7E and overall Phase 7 remain **PARTIALLY READY** pending manual retest and broader adversarial qualification.

Final export-path review additionally found legacy descriptive snapshots may retain unqualified deltas from older comparison behavior. The read/export projection now suppresses them and downgrades the report conclusion without rewriting the stored historical snapshot; the synthetic cross-format regression covers detail, list and all four exports.


## Phase 7E corrective follow-up — December 9, 2026

New report summaries reconcile verified-resolution evidence from a persisted verification bound to the selected dataset, original/repaired hashes, repair operation/lineage and detector configuration. Historical findings and report snapshots are not rewritten. Detector-level values remain unavailable when applicability or comparison cannot be established.

The server-side privacy projection excludes private identities, sidecars, targets, predictions, sensitive feature values, secrets and private paths before report reads/exports. Synthetic canaries passed through detail/list and JSON, HTML, CSV and PDF; stored historical JSON remained unchanged. Export tests also checked HTML escaping and CSV signed-number/formula-string behavior. PDF metric/status rows were compacted and section continuation headings retained. A synthetic two-page PDF was rendered and inspected without clipping/overlap; no persisted user report was reviewed.

Final Phase 7E validation: **95 backend passed, 83 warnings, 0 skipped**; **67 frontend passed, 0 failed, 0 skipped**; TypeScript, build (2,298 modules) and scoped diff check passed. No migration/dependency was added. Browser E2E was not run because safe disposable database/artifact isolation for the existing Playwright fixtures was not established. No worker run was repeated. Phase 7D is **READY FOR MANUAL VERIFICATION**; Phase 7E and overall Phase 7 remain **PARTIALLY READY** pending manual retest and broader adversarial qualification.
