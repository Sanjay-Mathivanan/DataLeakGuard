# DataLeakGuard-CV Feature Purpose Reference

**Source-reviewed: December 17, 2026.** This companion explains why the implemented screens and important controls exist. For the exact field labels, step-by-step interactions, source/API traces, interpretation guide, synthetic example, and workflow diagrams, see [the Complete User Manual](DATALEAKGUARD_CV_COMPLETE_USER_MANUAL.md).

This reference describes repository behavior, not a live-browser verification. It does not claim that a workflow always succeeds or that diagnostic evidence certifies a dataset or model.

## 1. Product purpose

DataLeakGuard-CV organizes evidence about datasets, leakage checks, repairs, model artifacts, evaluations, comparisons, and reports. The practical purpose is to help a technical user ask, record, and review questions such as:

- What data and schema were inspected?
- Which checks were configured and actually completed?
- What evidence supports a finding?
- What changed when a separate repaired artifact was produced?
- Is a model evaluation meaningfully comparable with another evaluation?
- Which evidence is missing, stale, unsupported, or only descriptive?

It is an assurance and investigation workspace—not an automatic proof that data is safe, a model is valid, or an intervention caused an improvement.

## 2. Screen and module purpose map

| Actual screen / route | Why it exists | Why its important actions exist |
|---|---|---|
| **Sign in** `/login` | Establishes an authenticated account context so server-side data and operations can be scoped to the user. | Email/password authenticate; show/hide is a usability toggle; account link takes a new user to registration. |
| **Create your account** `/register` | Creates a user identity and session before private datasets or evidence can be accessed. | Name and email identify the account; password establishes credentials; confirmation catches entry mistakes; acknowledgment records acceptance of the stated diagnostic scope. |
| **Security overview** `/dashboard` | Provides a starting point into the user's existing workspace and summarizes persisted information without making the dashboard itself a new analysis. | Dataset selection scopes relevant summaries; workflow links route users to real next steps; activity and detector sections expose recorded state rather than fabricated trends. |
| **Datasets** `/datasets` | Registers and organizes source files owned by the account. This separates file intake from later profiling and analysis. | Upload captures a file and its registry metadata; search, type/status filters, and sorting help locate records; pagination controls large lists; open actions inspect an item; delete requires confirmation because it changes registry availability. |
| **Dataset detail/profile** `/datasets/:id` | Makes the selected source understandable before choosing columns or interpreting checks. | Preview and profile summarize schema and available data characteristics; refresh profile recomputes supported profiling; scan setup and findings links connect the dataset to analysis; history helps distinguish current information from prior operations. |
| **Scan setup** `/analysis-setup/:id` | Requires the user to explicitly describe dataset roles and split semantics instead of silently guessing them. | Target/entity/split/time selectors determine which checks can run; composite keys describe group identity; exclusion/comparison fields define comparison semantics; temporal objective avoids treating randomized holdout as future prediction; split strategy makes the population basis explicit; confirmation records that configuration was reviewed. |
| **Analysis and scan results** `/analysis/:id` | Runs configured checks and shows which detector states and findings were actually returned. | Scan action starts an analysis; progress/loading communicates pending work; status and result sections distinguish completed, skipped, unavailable, and failed checks; links lead to persisted finding details. |
| **Leakage analysis / finding browser** `/leakage-analysis/:id` | Supports investigation of persisted findings without conflating a finding with a scan or an automatic verdict. | Search/filter/group controls narrow findings; selecting a finding reveals its evidence; only eligible actions are offered, so unsupported repairs are not presented as universally valid. |
| **Repair / remediation center** `/repair/:id`, `/remediation/:id` | Creates a traceable alternative artifact when a finding and supported repair action warrant intervention. The original remains the reference input. | Choosing source/action/config scopes the proposed change; preview lets the user review its impact; explicit confirmation prevents accidental execution; operation history and verification links preserve traceability. Both routes use the same center. |
| **Models** `/model-integrity` | Stores and inspects model artifacts that can later be selected for checks or evaluation. Registration is not training. | Upload registers existing bytes; artifact name and optional version label the registry entry; integrity/behavior checks evaluate specific properties; model list/actions locate the registered artifact. |
| **Predictions** `/inference-provenance` | Presents the application's prediction/inference provenance surface where supported by recorded evidence. It is separate from model-file registration and dataset profiling. | Selection and filters scope available recorded prediction evidence; unavailable states must remain explicit when provenance is absent. Consult the manual's route-level source trace for the implemented controls and limitations. |
| **Model evaluation** `/model-evaluation` | Executes or records model evaluation under an explicit dataset, task, feature, target, mapping, and split protocol. | Dataset/model selectors bind the run to owned inputs; target/features/mappings describe the prediction contract; task and label controls define interpretation; split selectors establish evaluation populations; execute/refresh actions drive the supported worker lifecycle; history selects completed evidence. |
| **Impact analysis** `/impact-analysis` | Brings together dataset/repair evidence, independent leakage verification, and optional evaluation comparisons while enforcing qualification rules. | Dataset and repair selection establish scope; verification starts an independent rescan; baseline/corrected evaluation selection and purpose request a comparison; qualification and matched-population sections explain whether deltas may be shown. |
| **Distribution shift** `/distribution-shift` | Describes feature-distribution differences between two owned datasets, independently of model evaluation or leakage repair. | Reference/comparison selectors define the pair; compare runs the supported statistics; feature tables/charts expose measured values and missing/incompatible evidence; history makes prior comparisons inspectable. |
| **Partition comparison** `/distribution-analysis` | Describes populations within a dataset's configured split, such as train and test. | Dataset/split/partition selectors choose exact labels and denominator context; compare requests summaries; counts and feature/target distributions describe differences without proving record identity. |
| **Reports** `/reports` | Persists an inspectable snapshot of selected existing evidence for review and export. | Dataset defines scope; optional repair/evaluations add related evidence; comparison purpose does not bypass qualification; generate creates a snapshot; search/disposition filters locate history; open inspects it; exports provide PDF/HTML/JSON/CSV representations; delete is confirmed. |
| **Report detail** `/reports/:id` | Shows what a particular saved snapshot actually contained at its creation time. | Evidence sections and warnings help interpret scope and qualification; downloads serialize the saved snapshot rather than recalculating or silently updating historical evidence. |
| **Settings** `/account` | Allows users to maintain account details, credentials, local appearance preference, and inspect recorded activity. | Profile save updates identity details; current/new password fields protect credential change; theme selector changes local presentation; history provides account-event context; sign-out terminates the session. |

The route definitions are in `src/App.tsx`; visible sidebar destinations are in `src/components/layout/Sidebar.tsx`. Dataset-specific workflow screens are reachable through dataset actions and are intentionally not all duplicated as sidebar links.

## 3. Why the major technical modules exist

### Dataset management and profiling

**Why:** Analysis requires a specific, owner-scoped source and enough schema context to configure checks. Profiling helps users recognize types, missingness, cardinality, and preview content before making those choices.

**What it does not mean:** A profile is not cleaning, proof of data quality, or a leakage verdict. Uploading does not automatically mean every analysis has run.

**Implementation anchors:** `src/pages/DatasetsPage.tsx`, `src/pages/DatasetDetailPage.tsx`, `src/services/api.ts`; `backend/app/api/v1/datasets.py`, `backend/app/core/dataset_service.py`, `backend/app/services/profiling_service.py`.

### Leakage detection

**Why:** Leakage can make an evaluation look more trustworthy than it is by exposing target-related information, shared entities/records, partition contamination, or time-order violations. The checks help direct investigation before a result is trusted.

Implemented detector categories and their purpose:

| Detector category | Why it exists | Configuration caveat |
|---|---|---|
| Exact duplicates | Identifies repeated rows under the configured comparison definition. | Exclusions and split-field treatment affect the meaning of an exact match. |
| Target association | Highlights feature/target associations that may warrant leakage review. | Requires a configured target; association alone does not prove leakage or causation. |
| Entity overlap | Finds the same configured entity/group crossing partitions. | Requires entity identity and a split; composite keys are optional when one field is insufficient. |
| Train/test contamination | Checks configured split populations for matching/contaminating records under the implemented comparison key. | Requires a split; similarity alone is not equivalent to exact contamination. |
| Temporal leakage | Reviews time ordering/ranges across partitions. | Requires time and split roles plus the selected temporal objective. |

Not configured, not applicable, unsupported, failed, unavailable, stale, or measured zero are different states. A missing detector result must not be translated into “no leakage.”

**Implementation anchors:** `src/pages/AnalysisSetupPage.tsx`, `src/pages/AnalysisPage.tsx`, `src/pages/LeakageAnalysisPage.tsx`; `backend/app/api/v1/datasets.py:analyze_leakage`, `backend/app/services/leakage_detection_service.py`, temporal analysis services.

### Remediation

**Why:** When investigation supports a corrective action, the user needs a controlled, reviewable way to create an alternative dataset artifact and retain operation history.

**Why retain the original:** It is the baseline for reproducibility, auditability, and before/after evidence. A repair is a new operation/output; it is not proof that every issue was removed.

**Why preview and confirmation:** The proposed transformation may affect records or columns. Preview and confirmation make the selected operation explicit before execution.

**Implementation anchors:** `src/pages/RemediationCenterPage.tsx`, `src/pages/RepairPage.tsx`; `backend/app/api/v1/repairs.py`, `quarantine.py`, `remediation.py`, and the applicable operation services.

### Model registration

**Why:** A stable registry entry lets later workflows identify and select an uploaded model artifact and inspect its recorded metadata/integrity information.

**Boundary:** Registration stores an existing supported model file. It does not train the model and does not, in the current form, establish the training dataset or provenance link merely from the upload.

**Implementation anchors:** `src/pages/ModelIntegrityPage.tsx`; `POST /api/v1/model-artifacts` in `backend/app/api/v1/workflows.py`; `ModelArtifact` in `backend/app/db/models.py`.

The exact registration dialog and later uses are documented in the [manual's model section](DATALEAKGUARD_CV_COMPLETE_USER_MANUAL.md#410-models--model-integrity-deep-explanation).

### Model evaluation

**Why:** A registered model file alone does not supply trustworthy performance evidence. Evaluation requires a dataset and an explicit prediction/evaluation protocol, then records outputs and qualification metadata.

**Metrics:** Classification metrics such as accuracy, precision, recall, F1 and confusion matrices summarize different error aspects. Regression metrics such as MAE/MSE/RMSE summarize prediction error magnitude. The UI should only present metrics actually returned by the implemented evaluator; undefined or unavailable values are not zero.

**Training boundary:** A separately exposed controlled training path is capability-gated and allowlisted. It is distinct from registration and is not arbitrary user-code execution.

**Implementation anchors:** `src/pages/ModelEvaluationPage.tsx`, `src/pages/ModelEvaluationComparisonPanel.tsx`; `backend/app/services/evaluation_service.py`, `evaluation_execution.py`, `evaluation_evidence.py`, and `docker_model_worker.py`.

### Impact analysis and leakage verification

**Why impact analysis exists:** It organizes evidence around a dataset and optional repaired artifact and allows evaluation evidence to be compared only under the selected purpose's backend qualification rules.

**Why compatibility matters:** Same-looking metrics do not necessarily describe the same task, protocol, artifact lineage, or population. Compatibility gates prevent unsupported deltas from being presented as qualified changes.

**Why matched records matter:** Matched evidence can isolate a common population for a defensible comparison. It must remain distinct from full-population metrics; absent matched evidence does not become a measured zero or an authorized causal claim.

**Why verification is independent:** A historical finding's disposition records workflow state. Re-scanning original and repaired artifacts asks a new evidence question and can identify residual or newly detected findings.

**Implementation anchors:** `src/pages/ImpactAnalysisPage.tsx`; `backend/app/services/impact_verification_service.py`, evaluation evidence/comparison services, and workflow projections.

### Distribution Shift

**Why:** Feature distributions can differ between datasets or collection periods. The comparison gives reviewers a descriptive signal to investigate population or schema changes.

**Implemented statistics:** Numeric Population Stability Index (PSI) and categorical total variation (TV) as supported by the current implementation. These are descriptive summaries, not proof of leakage, causality, or model degradation. Incompatible/missing features remain explicit.

**Implementation anchors:** `src/pages/DistributionShiftPage.tsx`; `backend/app/services/distribution_statistics.py` and distribution workflow endpoints.

### Partition Comparison

**Why:** Train/test or other partition summaries help users inspect whether configured partitions have different sizes or feature/target distributions.

**Interpretation boundary:** A distribution difference may warrant review; matching distributions or counts do not prove identical record membership. Full-dataset proportions and selected-pair proportions have different denominators and must not be conflated.

**Implementation anchors:** `src/pages/PartitionDistributionPage.tsx`; `backend/app/services/partition_distribution_service.py` and `workflow_service.py`.

### Reports

**Why:** A saved snapshot lets a reviewer return to the evidence and qualification that existed at report creation time. It provides a durable review/export unit without silently recalculating historical evidence.

**Why four formats:** PDF and HTML support human-readable review; JSON and CSV support structured downstream inspection. The format does not change the underlying evidence qualification.

**Privacy boundary:** Report projections exclude protected record-level identifiers and private sidecars according to backend policy. A report is not a certificate and does not improve its source evidence.

**Implementation anchors:** `src/pages/ReportsPage.tsx`, `src/pages/ReportDetailPage.tsx`; `backend/app/api/v1/workflows.py`, `backend/app/services/workflow_service.py`, and report presentation/export helpers.

## 4. Why important controls and states exist

| Control or state | Purpose |
|---|---|
| Search, filters, sort, pagination | Make real user-owned records and evidence manageable without changing or fabricating the underlying data. |
| Explicit selectors for dataset, model, target, features, split, labels, and comparison purpose | Bind an operation to user-reviewed inputs and preserve the semantics of what is being measured. |
| Recommendations / suggestions | Offer profile-derived assistance while leaving the final schema decision to the user. A recommendation score is not a probability or an automatic configuration. |
| Preview | Show a proposed repair/split/operation before committing it where that workflow supports preview. |
| Confirmation dialog | Reduce accidental destructive or consequential actions and explicitly distinguish cancel from execute. |
| Loading/progress state | Tell the user a request is pending; it is not a result or success claim. |
| Empty state | Distinguish “nothing recorded yet” from an error or a measured zero. |
| Error state and retry | Communicate that a request did not produce normal evidence and provide recovery where implemented. |
| Unavailable/unsupported/not-applicable state | Preserve evidence semantics when no valid measurement can be returned. |
| Stale state | Warn that stored evidence may no longer describe current source/configuration and may require recomputation. |
| COMPARABLE / DESCRIPTIVE_ONLY qualification | Explain whether comparison rules permit qualified deltas or only descriptive presentation. The frontend does not override backend gates. |
| History/timeline | Preserve operational context and traceability; history is not the same as a fresh evaluation or verification. |
| Export action | Serialize a saved report for review; it does not add unsupported evidence or change scientific calculations. |
| Theme control | Improve readability in the user's chosen appearance mode; it does not change stored data or analysis semantics. |

## 5. Dependency and workflow boundaries

The primary supported dependency chain is:

1. An account is needed for owner-scoped workspace access.
2. A dataset is needed for dataset profiling and leakage scan.
3. Scan configuration determines which optional detector categories can run.
4. Findings can lead to a repair only where an action is eligible; repair is optional.
5. Independent verification requires an applicable completed repair artifact and explicit user action.
6. Model registration can happen independently of dataset upload; evaluation requires an eligible dataset and registered artifact, except the distinct capability-gated controlled train/evaluate path.
7. Evaluation comparison needs completed evaluations and still may return descriptive-only or unavailable qualification.
8. Distribution Shift requires two different owned tabular datasets and is independent of repair/model evaluation.
9. Partition Comparison requires one dataset with a configured split and observed partitions; it is descriptive.
10. Report generation normally selects a dataset; repair/evaluation evidence is optional and subject to server-side ownership and qualification checks.

Thus, the screen order is not a mandatory linear wizard. Distribution Shift, Partition Comparison, and model work are branches. A report may be dataset-only. The full dependency table is in the [Complete User Manual](DATALEAKGUARD_CV_COMPLETE_USER_MANUAL.md#2-first-time-user-journey-and-dependencies).

## 6. What the product does not imply

- Registering a model does not train it or prove its provenance.
- A recommendation does not automatically define correct column roles.
- A finding is a signal and is not necessarily a confirmed defect.
- An unconfigured or unavailable detector is not a pass.
- A repair operation does not prove that all leakage is gone.
- A “resolved” workflow state is not a substitute for independent verification.
- A changed metric is not a qualified improvement unless the applicable comparison gate allows it.
- Distribution shift does not establish leakage, causality, or model degradation.
- Partition summaries do not prove record membership or equivalence.
- A report/export is not a certification; it preserves the available evidence and limitations.
- Frontend visibility is not authorization. Backend ownership and access checks remain the security boundary.

## 7. Source map

| Implementation area | Source files |
|---|---|
| Routes and auth guards | `src/App.tsx`, `src/context/AuthContext.tsx` |
| Navigation and shell | `src/components/layout/Sidebar.tsx`, `Navbar.tsx`, `src/layouts/DashboardLayout.tsx` |
| Frontend API and contracts | `src/services/api.ts`, `src/types/index.ts` |
| Dataset pages and services | `src/pages/DatasetsPage.tsx`, `DatasetDetailPage.tsx`, `AnalysisSetupPage.tsx`, `AnalysisPage.tsx`; `backend/app/api/v1/datasets.py`, `backend/app/core/dataset_service.py`, `backend/app/services/profiling_service.py` |
| Findings and repairs | `src/pages/LeakageAnalysisPage.tsx`, `RemediationCenterPage.tsx`; `backend/app/api/v1/findings.py`, `repairs.py`, `quarantine.py`, `remediation.py` |
| Model and evaluation | `src/pages/ModelIntegrityPage.tsx`, `ModelEvaluationPage.tsx`, `ModelEvaluationComparisonPanel.tsx`; `backend/app/services/evaluation_service.py`, `evaluation_execution.py` |
| Impact and verification | `src/pages/ImpactAnalysisPage.tsx`; `backend/app/services/impact_verification_service.py` |
| Distribution and partition analysis | `src/pages/DistributionShiftPage.tsx`, `PartitionDistributionPage.tsx`; `backend/app/services/distribution_statistics.py`, `partition_distribution_service.py` |
| Reports | `src/pages/ReportsPage.tsx`, `ReportDetailPage.tsx`; `backend/app/services/workflow_service.py`, `backend/app/api/v1/workflows.py` |
| Persisted entities | `backend/app/db/models.py`, `backend/app/db/leakage_models.py` |

For full source-to-response call chains and exact control labels, refer to the manual. The route inventory and source mappings are based on repository declarations; actual browser rendering, viewport behavior, and runtime accessibility were not tested for this documentation-only task.
