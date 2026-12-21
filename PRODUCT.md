# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

**Primary:** Data scientists, ML engineers, and AI researchers who upload datasets, profile them, run leakage/integrity detection, review findings, apply repairs, evaluate models, and produce assurance reports.

**Secondary:** AI assurance teams, compliance reviewers, and technical evaluators who need audit-ready evidence, qualified comparison workflows, and privacy-safe report exports.

## Product Purpose

DataLeakGuard-CV is an evidence-based integrity assurance platform for trustworthy ML/CV pipelines. It provides an end-to-end workflow:

1. **Dataset profiling** — upload CSV/XLSX, automatic column profiling, semantic type inference, target/split configuration
2. **Leakage detection** — exact duplicates, entity overlap, target leakage, temporal leakage, train/test contamination
3. **Finding review & evidence** — persisted findings with supporting evidence, severity states, detector-specific details
4. **Remediation & repair** — supported repair actions with previews, original/repaired artifact comparison, operation history
5. **Model integrity** — model upload, signature discovery, golden-vector verification, drift detection, inference provenance
6. **Model evaluation** — bounded inference on held-out partitions, classification/regression metrics, comparison against approved baselines
7. **Impact Analysis** — seven comparison purposes (strict identical population, verified matched records, remediation, retraining, model-vs-model, partition comparison, descriptive-only) with purpose-specific qualification
8. **Distribution Shift** — cross-dataset statistical comparison (5-bin PSI, categorical TV) with source provenance
9. **Partition Comparison** — within-dataset partition comparison (10-bin PSI, overlap, categorical TV) with configuration freshness
10. **Assurance Reports** — versioned immutable snapshots with PDF/HTML/JSON/CSV exports, privacy-safe projections, historical preservation

Success means: users can confidently assess dataset/pipeline integrity, produce qualified comparisons with fail-closed scientific boundaries, and export audit-ready reports without fabricating evidence or weakening qualification.

## Positioning

The meaningfully different mechanism is **purpose-specific qualified comparison with fail-closed scientific boundaries**. Neighboring products typically show metric deltas without verifying population compatibility, record identity, protocol alignment, or task semantics. DataLeakGuard-CV only authorizes metric differences when the backend explicitly qualifies the comparison as COMPARABLE for that specific purpose — otherwise it presents descriptive evidence with explicit unavailable/unsupported/insufficient states. This is not a general-purpose model quality tool; it is an integrity assurance workflow where descriptive similarity never implies causal safety.

## Operating Context

**Workflows:** Dataset upload → profile → configure → scan → review → repair → re-scan → model upload → evaluate → compare → report
**Environments:** Local development (SQLite), isolated test databases, disposable artifact storage
**Tools:** Vite/React/TypeScript frontend (port 3000), FastAPI/Python backend (port 8000), Docker worker for model inference
**Documents:** Dataset schemas, leakage findings, repair records, evaluation records, comparison histories, assurance report snapshots
**Rituals:** Owner-scoped access, source-hash integrity verification, configuration fingerprint freshness checks, immutable report snapshots

## Capabilities and Constraints

**Confirmed functionality:**
- Dataset upload (CSV/XLSX), profiling, column semantic types, target/split configuration
- Five leakage detector categories with evidence persistence
- Finding details with evidence panels, severity, affected records
- Repair/quarantine operations with previews, history, hash verification
- Model upload, fingerprinting, signature discovery, golden-vector checks, inference provenance
- Model evaluation on held-out partitions (classification/regression)
- Seven comparison purposes with explicit qualification (COMPARABLE/DESCRIPTIVE_ONLY/unsupported)
- Distribution Shift: cross-dataset 5-bin PSI, categorical TV, source/schema provenance, history
- Partition Comparison: within-dataset 10-bin PSI, histogram overlap, categorical TV, configuration freshness
- Assurance Reports: v2.0 snapshots, PDF/HTML/JSON/CSV exports, privacy-safe projections, immutability
- Authentication (scrypt, opaque sessions, CSRF, rate limits), owner isolation, artifact path containment
- Light/dark theme, responsive layout (390px–1440px+), keyboard navigation, focus management

**Technical constraints:**
- Backend: FastAPI, SQLAlchemy 2, Pydantic 2, Pandas, openpyxl, SQLite (dev/test), isolated Docker worker
- Frontend: React 19, TypeScript, Vite, React Router 7, Tailwind 4, Recharts, Lucide React, Motion
- Tests: Node --test runner (frontend), pytest (backend), in-memory SQLite, temporary storage
- No production database, no deployed worker image, no browser E2E in automated validation
- Phase 7A/7B: PARTIALLY READY (adversarial identity/ownership/path/partition-integrity matrix incomplete)
- Phase 7C/7D: READY FOR MANUAL VERIFICATION
- Phase 7E/7F: PARTIALLY READY
- No Phase 8 started

**Terminology:** leakage finding, repair/quarantine, audit event, source hash, configuration fingerprint, population summary, evidence state (measured/zero/unavailable/unsupported/stale/descriptive-only), comparison purpose, qualification, COMPARABLE, DESCRIPTIVE_ONLY, distribution shift, partition distribution, PSI, total variation

**Explicitly undecided:**
- Dataset-scoped authoritative task_type (classification/regression) — currently evaluation-scoped only
- Typed partition selection tokens — legacy string selector with collision rejection only
- Mounted React lifecycle/Strict Mode verification — no DOM-like test renderer installed
- Symlink runtime enforcement — Windows privilege limitation
- Native RSS memory benchmarking — tracemalloc Python allocations only
- Complete XLSX upload/API/history corner cases
- Exhaustive concurrent source mutation testing
- Purpose-specific membership provenance for Phase 7F positive qualification

## Brand Commitments

**Name:** DataLeakGuard-CV
**Voice:** Professional, precise, trustworthy, scientific, calm, technically sophisticated, accessible
**Identity constraints:** No fabricated scores, no invented trends, no decorative charts, no fake percentages, no misleading visual implications of causality or safety
**Existing assets:** Lucide React icon set, locally hosted Instrument Sans (SIL OFL 1.1), brand color #5145cd (violet), dark sidebar #101525

## Evidence on Hand

**Real content/data:**
- Synthetic datasets for testing (controlled populations: 1–100 vs 101–200, 50/50 vs 80/20 categories, etc.)
- Independent statistical oracles for PSI, TV, mean difference, overlap
- Backend test fixtures covering CSV/XLSX, Unicode, missing values, incompatible types
- Frontend component tests for evidence panels, request lifecycle, population percentages
- Historical Markdown documentation (45+ project-owned files in update.d/)
- Assurance report snapshots (immutable, privacy-safe projections)
- Comparison history with source/configuration provenance

**Absences (not to fabricate):**
- Real user datasets, models, or production evaluation records
- Live worker-backed inference verification (Docker engine unavailable)
- Browser E2E validation
- Complete WCAG 2.2 AA audit
- Production deployment evidence
- Regulatory compliance certification

## Product Principles

1. **Evidence over assertion** — Every claim is backed by persisted, verifiable evidence; unavailable/unsupported states are explicit, never hidden
2. **Fail-closed scientific boundaries** — Similarity ≠ safety; metric deltas only when purpose-specific qualification is COMPARABLE; descriptive evidence never implies causality
3. **Owner-scoped integrity** — All data access, artifact resolution, and report projections enforce ownership; no cross-owner leakage
4. **Immutability and provenance** — Historical snapshots never rewritten; source hashes, configuration fingerprints, and evidence creation scope preserved
5. **Precision in presentation** — Scientific measurements presented with correct denominators, units, and evidence states; zero ≠ unavailable ≠ unsupported

## Accessibility & Inclusion

**Target standard:** WCAG 2.2 AA where applicable
**Known needs:** Semantic HTML, heading hierarchy, accessible names, keyboard navigation, focus indicators, dialog focus management, color contrast (light/dark), screen-reader announcements for loading/error states, reduced-motion preferences, chart/table accessibility, touch-target usability
**Current state:** Semantic HTML structure, focus-visible outlines, ARIA labels on interactive elements, skip-to-content link, reduced-motion media query, tabular-nums for metrics. Full compliance not verified by automated testing.
