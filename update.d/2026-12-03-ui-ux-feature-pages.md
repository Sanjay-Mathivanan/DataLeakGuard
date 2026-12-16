# Feature-page UI follow-up

December 3, 2026. The phase-one dashboard, navigation, shell, and auth screens were left alone. No dependencies were added or removed.

- Data: dataset list has keyboard-operable file selection and clearer format guidance; detail and profiling have pressed states and missing-value meters; analysis setup and run pages explain their distinct roles; findings explain five detector categories and show persisted severity totals; split configuration shows actual generated row counts and proportions.
- Remediation: guidance explains review, preview, confirmation, separate outputs, quarantine, and the group/chronology caveat. Existing remediation and quarantine mechanics are unchanged.
- Model security: Model Integrity guides file checks and progressively discloses inference, approved golden tests, and fingerprint controls. Provenance has a five-step flow, optional example and preprocessing metadata, copyable evidence, and separate verification statuses/history from the existing owner-scoped endpoint. A dataset is linked for context only. Signed and legacy metadata records are distinct.
- Monitoring and account: impact shows recorded counts, not a misleading before/after delta. Distribution, partition comparison, evaluation and report detail got contextual interpretation guidance; report search is labeled and the table scrolls locally. Profile/password/activity have jump links and password autocomplete hints.

## Files

- `src/pages/`: `AccountPage.tsx`, `AnalysisPage.tsx`, `AnalysisSetupPage.tsx`, `DatasetDetailPage.tsx`, `DatasetsPage.tsx`, `DistributionShiftPage.tsx`, `ImpactAnalysisPage.tsx`, `InferenceProvenancePage.tsx`, `LeakageAnalysisPage.tsx`, `ModelEvaluationPage.tsx`, `ModelIntegrityPage.tsx`, `PartitionDistributionPage.tsx`, `RemediationCenterPage.tsx`, `ReportDetailPage.tsx`, `ReportsPage.tsx`.
- Shared: `src/components/common/FeatureGuide.tsx`, `src/components/analysis/SplitStrategyPanel.tsx`, `src/components/dataset/FeatureProfiles.tsx`, `src/components/leakage/PersistedFindingsBrowser.tsx`, `src/components/model/ModelBehaviorPanel.tsx`.
- API client: `src/services/api.ts` adds a read client for the existing provenance checks endpoint. Browser: `e2e/ui-feature-smoke.mjs`.
- Documentation: `README.md`, `DataLeakGuard-CV_PROJECT_MASTER_CONTEXT.md`, `DataLeakGuard-CV_IMPLEMENTATION_REPORT.md`, `DataLeakGuard-CV_E2E_TEST_REPORT.md`, `STEP_8_MODEL_INTEGRITY.md`, and this entry.

## Verification and limits

- `rtk proxy npm run lint` passed (TypeScript only; no independent ESLint configured). `rtk proxy npm test` passed 115, failed 0, skipped 0 outside the sandbox after Node's sandbox user-information call failed. `rtk proxy npm run build -- --outDir <temporary-directory>` passed.
- `rtk proxy node e2e/ui-feature-smoke.mjs <temporary-build-directory>`: six mocked Chromium routes passed overflow checks at 1440, 1024, 768 and 390 px. Exercised upload form opening and name input, leakage and tensor example disclosures, report search input, and account history jump. Model Integrity was a render-only check.
- No backend, database or vault accesses; no hash baseline was taken because validation was frontend-only. The historical database anomaly and group/chronology caveat are unresolved.
- Partial completion: several pages got guidance rather than deeper content redesign (analysis configuration/execution, remediation, distribution, partition distribution, evaluation, report detail). Active split generation, repair, model checks, signed inference, clipboard, and production API integration were not exercised in the browser. No screenshots, visual review, or formal accessibility audit. The unused historical RepairPage component is not a separate route.
