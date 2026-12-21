# DataLeakGuard-CV Complete User Manual

**Source-reviewed on December 17, 2026.** This manual describes the repository implementation, not a live-browser acceptance test. It was produced from the React routes/components, frontend API adapter, FastAPI routes/schemas, database models, and service code. No application source, database, uploaded dataset, or API contract was changed for this documentation task.

## 1. What the application does

DataLeakGuard-CV is an authenticated workspace for uploading datasets, profiling them, configuring and running leakage checks, reviewing findings, creating repaired dataset artifacts, registering model files, evaluating models, inspecting evidence, comparing distributions, and saving assurance report snapshots.

It is a diagnostic and evidence-recording application. A result is not automatically a certification, proof of no leakage, causal claim, or guarantee that a model generalizes. Read each result's qualification and unavailable-state information.

### First page a new user sees

There is no public marketing/home page in the React route table:

- An unauthenticated visit to `/` is redirected to `/dashboard`, then the protected-route guard sends the visitor to `/login`.
- `/login` and `/register` are public-only routes.
- An authenticated visitor to either public route is redirected to `/dashboard`.
- Unknown paths redirect to `/dashboard` and therefore follow the same auth guard.
- While session state is loading, the UI says **“Checking session…”**. Lazy page loading says **“Loading page…”**.

The route and guard implementation is in `src/App.tsx`; session handling is in `src/context/AuthContext.tsx` and `backend/app/api/v1/auth.py`.

## 2. First-time user journey and dependencies

### Recommended order

1. **Create account / sign in.** Registration creates the account and signs in; the browser receives session cookies and a CSRF token through the auth flow.
2. **Upload a dataset** at **Datasets → Upload dataset**.
3. **Inspect the dataset detail/profile.** For tabular analysis, ensure a detailed profile exists; refresh it if the UI offers that action.
4. **Configure scan setup** at **Scan setup**: choose the split strategy and any relevant target, entity, split, and time columns. Recommendations are advisory; confirm choices yourself.
5. **Scan for leakage**. Only configured optional detectors run; exact duplicate detection can run without optional column metadata.
6. **Inspect findings and evidence**. A finding is a signal to investigate, not necessarily a confirmed defect. Check detector evidence and data context.
7. **Optionally repair or quarantine**. A repair workflow creates a separate output and operation record; it does not mean the original uploaded file is overwritten. Use a preview and explicit confirmation where provided.
8. **Optionally verify original vs repaired artifact** in **Impact analysis**. This is a separate independent scan and evidence workflow, not the same thing as marking a historical finding resolved.
9. **Register a model artifact** if evaluating an existing model. Registration does not train it.
10. **Optionally train a supported controlled model** from the Model evaluation page if the server capability says this is enabled. This is distinct from uploading/registering an existing model.
11. **Create and execute an evaluation** against a selected dataset and registered artifact (or use the separate controlled train-and-evaluate action).
12. **Compare evaluations** only when both have completed evidence. The backend applies a purpose-specific compatibility gate and may withhold deltas.
13. **Optionally inspect Distribution shift** (two datasets) and **Partition comparison** (two labels in one configured split).
14. **Generate a report snapshot**, inspect it, and optionally download PDF, HTML, JSON, or CSV.

### Prerequisite map

| Feature | Required first | Optional or independent |
|---|---|---|
| Account pages | Account | Profile/password settings; no project workflow prerequisite |
| Dataset upload | Authenticated account | Independent of model registration |
| Detailed tabular profiling | Owned tabular CSV/XLSX dataset | ZIP image datasets do not use this tabular profiling contract |
| Leakage scan | Owned dataset; scan setup; a valid split choice (`existing`, `generated`, or `none`) and explicit configuration confirmation | Target/entity/time columns are optional; their detectors then do not run if omitted |
| Existing split analysis | Dataset has a real split column and user chooses it | The app does not infer the split automatically |
| Generated split analysis | Dataset columns; user-selected row ratio/seed; if group-aware, configured entity key | Produces a separate derived split artifact/operation, not an in-place rewrite |
| Remediation | Dataset findings and an eligible action/source | Some repair modes require operation-specific config or exact values; preview/confirmation is enforced in applicable flows |
| Model registration | A supported model file | No dataset or training is required to register |
| Fixed-model evaluation | Owned CSV/XLSX dataset, owned registered model, profiled target/feature columns, explicit input/output/task/split mapping | The evaluation page supports existing splits; its generated strategy is visibly unavailable |
| Controlled training | Server capability enabled, supported numeric features and existing train/test partition | Allowlisted estimators only; not arbitrary training code or retraining an uploaded ONNX/TorchScript artifact |
| Impact analysis | Owned dataset; optional completed repair; optional completed evaluations | Dataset-only evidence can be viewed without a model; evaluation comparisons are an independent optional section |
| Leakage verification | A selected completed repair artifact for the dataset | Explicit user-triggered independent scans |
| Distribution shift | Two different owned tabular CSV/XLSX datasets | Independent of model evaluation and repair |
| Partition comparison | Owned dataset with persisted split configuration and at least two observed labels | Descriptive; does not prove record identity or qualify model evaluation |
| Reports | At least one owned dataset for the normal report workflow | Repair/evaluation/comparison selections are optional; dataset-only scope is supported |

Do not interpret “optional” as evidence that a detector or result was completed. Missing configuration can mean “not run” or “unavailable,” not zero.

## 3. Navigation and actual routes

### Sidebar

`src/components/layout/Sidebar.tsx` groups links as follows:

| Sidebar label | Destination |
|---|---|
| **Workspace → Overview** | `/dashboard` |
| **Workspace → Datasets** | `/datasets` |
| **Model security → Models** | `/model-integrity` |
| **Model security → Predictions** | `/inference-provenance` |
| **Reports** | `/reports` |
| **Comparisons** (expandable) | Model evaluation `/model-evaluation`; Distribution shift `/distribution-shift`; Partition comparison `/distribution-analysis`; Impact analysis `/impact-analysis` |
| **Settings** | `/account` |

The dataset workflow screens are reached from dataset actions/navigation and are not separate top-level sidebar entries.

### Route inventory

| Route | Displayed page/surface | Access |
|---|---|---|
| `/login` | Sign in | Public when signed out |
| `/register` | Create your account | Public when signed out |
| `/dashboard` | Security overview | Authenticated |
| `/datasets` | Datasets | Authenticated |
| `/datasets/:id` | Dataset detail/profile/history | Authenticated |
| `/analysis-setup/:id` | Scan setup | Authenticated |
| `/analysis/:id` | Analysis and scan results | Authenticated |
| `/leakage-analysis/:id` | Finding browser/investigation | Authenticated |
| `/repair/:id` | Repair (the remediation center) | Authenticated |
| `/remediation/:id` | Repair (same remediation center) | Authenticated |
| `/model-integrity` | Models / model artifact security | Authenticated |
| `/inference-provenance` | Predictions | Authenticated |
| `/model-evaluation` | Model evaluation | Authenticated |
| `/impact-analysis` | Impact analysis | Authenticated |
| `/distribution-shift` | Distribution shift | Authenticated |
| `/distribution-analysis` | Partition comparison | Authenticated |
| `/reports` | Reports | Authenticated |
| `/reports/:id` | Persisted report detail | Authenticated |
| `/account` | Settings | Authenticated |

The React router declares 17 protected route entries (the two repair routes share one component), two public routes, a root redirect, and a catch-all redirect. `src/pages/RepairPage.tsx` exists for reusable repair workflow logic/tests but is not a distinct route component in `src/App.tsx`.

## 4. Screen-by-screen guide

### 4.1 Sign in — `/login`

**Meaning and purpose.** Authenticates an existing account so the server can scope datasets, findings, model artifacts, evaluations, reports, and actions to that account.

**Visible controls.**

| UI text | What to enter/do | Required / behavior |
|---|---|---|
| **Email**; placeholder `name@organization.com` | Account email | Required, browser email input validation; server normalizes and validates |
| **Password** | Account password | Required |
| **Show password / Hide password** | Toggle visibility | Optional convenience; does not submit |
| **Sign in** | Submit credentials | Shows “Signing in…” while pending |
| **Create an account** | Navigate to `/register` | Alternative route |

**Processing.** `LoginPage.handleSubmit` → `AuthContext.login` → `src/services/api.ts:loginApi` → `POST /api/v1/auth/login` (`backend/app/api/v1/auth.py:login`). Backend checks password/rate limit/request origin, records a session, and issues HttpOnly session and CSRF cookies. Success navigates to Dashboard; failure is shown via toast. No password is stored in local storage.

**Next.** Use Datasets to upload a file or continue existing owned work.

### 4.2 Create your account — `/register`

**Visible controls and validation.**

| Exact UI label | Required? | Reason and validation |
|---|---:|---|
| **Full name**; placeholder `Your name` | Yes | Display name; client requires nonblank; server length 1–120 |
| **Email**; placeholder `name@organization.com` | Yes | Login identity; valid email syntax; server normalizes/case-folds and enforces max 320 |
| **Password** | Yes | At least 12 characters in UI; server accepts 12–256 |
| **Show password / Hide password** | No | Visibility toggle |
| **Confirm password** | Yes | Must exactly match password |
| Terms checkbox: “I agree to the Terms & Conditions and understand that DataLeakGuard-CV provides project-defined integrity assurance diagnostics.” | Yes | Explicit acknowledgment; there is no terms-modal workflow in this component |
| **Create account** | Yes | Submits after local checks |
| **Sign in** | No | Link for existing accounts |

**Processing.** `RegisterPage.handleSubmit` → `AuthContext.register` → `registerApi` → `POST /api/v1/auth/register`. Backend validates origin/rate limit/email uniqueness, hashes the password with scrypt, creates the user and a session, and returns the current user/CSRF value. On success the UI navigates directly to `/dashboard`; otherwise it displays an error toast. No user role selector or role-management UI was found; the model exposes an account identity, and data APIs enforce ownership.

### 4.3 Security overview — `/dashboard`

**Definition.** A current-work summary, not a separate analysis. It helps a user choose a dataset or see recent recorded activity.

**What is shown.** The page loads persisted dashboard summary, recent account history, owned datasets/findings, and registered models through `getDashboardSummary`, `getAccountHistory`, dataset/finding APIs, and `getModels`. UI sections include:

- **Security overview** and latest analysis timestamp where available.
- Dataset chooser/recent datasets; the selection scopes dataset-specific persisted findings/partition information.
- **Leakage by detector** (persisted finding counts/categories).
- **Dataset partitions** when partition counts are available.
- **Next actions** / workflow links.
- **Recent datasets**, **Model file checks**, and **Recent activity**.
- Loading, empty, and error/unavailable states.

The dashboard does not itself execute a scan or invent a metric trend. A missing profile or API failure is represented as unavailable/error, not as a measured zero. **All datasets** opens `/datasets`; dataset workflow actions open the selected dataset’s detail/setup screens.

**Internal path.** `src/pages/DashboardPage.tsx` → `src/services/api.ts` functions such as `getDashboardSummary`, `getAccountHistory`, `getDatasetById`, `getFindingsPage`, `getModels` → workspace/dataset routes under `/api/v1` → owner-scoped database reads and summary services. Relevant backend routes are in `backend/app/api/v1/workspace.py` and `datasets.py`.

### 4.4 Datasets — `/datasets`

**Purpose.** Register supported source files under the signed-in owner, browse/filter them, and open a dataset’s details. Upload does not itself run a leakage scan.

**Inventory controls.**

- **Upload dataset** opens the native upload dialog titled **Upload dataset**.
- **Search datasets** (placeholder: `Search datasets by name, format, or description...`) searches name, format, and description.
- Type filters: **All Types**, **Tabular**, **Computer Vision**.
- Status filter: **All statuses** plus statuses actually returned by the API.
- Sort: recent analysis or name (source-backed state).
- Paginated dataset list (10 per page), with record actions/open, workflow links, and delete action.
- Loading skeleton, error/retry, empty state, and “no filter matches” states are distinct.

**Upload dialog fields.**

| Exact UI text | Required? | Meaning / validation |
|---|---:|---|
| **Choose dataset file**; supported formats text says CSV/XLSX tables and ZIP image archives | Yes | Select one file. Unsupported extension is rejected in UI; backend validates file extension, declared type/format, size and content |
| **Dataset name**; placeholder `Enter a dataset name` | Yes | Registry display name; file selection initially derives it from filename without extension; nonblank required |
| **Dataset type** | Yes; defaults from selected file | Options **Tabular Data** and **Computer Vision** |
| **Format** | Yes; inferred from file but selectable | **CSV (.csv)**, **Excel Spreadsheet (.xlsx)**, **Archive ZIP (images/)** |
| **Description**; placeholder `Optional description of this dataset.` | No | User description; if omitted frontend sends a default description |
| **Cancel** | — | Close without submitting |
| **Upload dataset** (submit; text may change during upload) | Yes to register | Disabled while submitting; duplicate submit is guarded |

**After upload.** `DatasetsPage.handleUpload` → `uploadDataset` → multipart `POST /api/v1/datasets` → `backend/app/api/v1/datasets.py:create_dataset` → `dataset_service.create_dataset_from_upload`. Backend checks owner/session, supported type/format/extension and configured upload limit, persists dataset metadata plus artifact bytes and integrity digest, and records an audit event. Success toast appears and navigation opens `/datasets/{id}?tab=profile`. If invalid, a failure toast/error is returned. Backend default upload cap is configuration-dependent; do not infer a numeric cap from the UI.

**Delete.** Selecting delete opens the shared **Confirm action** dialog. Confirm calls owner-scoped `DELETE /api/v1/datasets/{dataset_id}`; cancel leaves it unchanged. UI wording says the dataset is detached from active registry. This action is not the normal next step and should not be used as a substitute for preserving originals.

### 4.5 Dataset detail/profile — `/datasets/:id`

**Purpose.** Inspect dataset metadata, sampled preview, column profile, findings, partition information, and persisted history; this is the natural gateway to setup.

**Sections/actions.**

- Dataset name, identifier/technical details, rows, columns, format, type and last scan when returned.
- **Scan setup** opens `/analysis-setup/:id`.
- **Findings** link opens `/leakage-analysis/:id`; finding count is persisted count if available.
- **Data preview · up to 6 sample rows** (row index and dataset columns); nulls are displayed as **Missing**.
- For images, **Image ZIP Profile** shows available archive/image counts, formats and sampled dimensions.
- Detailed tabular **Backend profile fields** and per-column **FeatureProfiles** summaries (types, missing counts/fractions, unique/category summaries where available).
- **Refresh profile** recomputes a detailed tabular profile from the stored original if shown/enabled.
- Distribution/split information and link to `/distribution-analysis?datasetId=…`.
- **Persisted dataset history** via `DatasetHistoryTimeline`.
- Skeleton, not found, API error, no-profile/empty, and not-yet-scanned states are not interchangeable.

**Internal path.** `DatasetDetailPage` → `getDatasetById`, `getFindingsPage`, `refreshDatasetProfiling` → `GET /api/v1/datasets/{id}`, findings/page and `POST /api/v1/datasets/{id}/profiling` → dataset/profiling services. Detailed profiling is supported for owned tabular CSV/XLSX and verifies stored source SHA-256 before returning/recomputing. No rows are sent to the manual as examples.

### 4.6 Scan setup — `/analysis-setup/:id`

**Purpose.** Select schema roles and split strategy deliberately before the scan. Suggestions are heuristics and never silently set fields.

**Dataset summary.** Shows rows, columns, format, type and technical ID.

**Column configuration controls.**

| UI label / action | Meaning and when needed |
|---|---|
| Role selectors: target, entity/identifier, train/test or split, timestamp/time | Each is a searchable selector over this dataset’s profiled columns. Target enables target association checks; entity + split enable cross-partition entity overlap; split enables train/test contamination; time + split enable temporal checks. Exact labels/column names matter. |
| **Suggested**, **Use suggestion**, **Why this suggestion?** | Profile-based recommendation, alternatives, supporting signals, profile type/unique/missing counts and warnings. A heuristic score is not probability and not an automatic decision. |
| **Composite entity key (optional)** | Add up to four additional grouping columns with **Add grouping column** / **Remove**; only configure when the combination identifies one entity/group. |
| **Exact-duplicate exclusions** | Add up to eight fields with **Add excluded field** / **Remove**. Default compares source fields, excluding the selected/generated split field automatically; exclude IDs only when that matches the intended duplicate definition. |
| **Contamination comparison key (optional)** | Add up to four fields with **Add comparison field** / **Remove**. If omitted, exact row content (apart from split assignment) is compared; similarity alone is not contamination. |
| **Temporal evaluation objective** | **Predict future events** or **Randomized holdout**. The latter skips temporal chronology interpretation because overlap is expected for randomized holdout. |
| Split strategy | **Use an existing split**, **Generate a separate split copy**, or **Analyze without a split**. No split is guessed or created automatically. |
| Generated split controls | Test ratio, random seed; optionally keep entity/group key together. The row-level generated split is not stratified; group-aware ratio is approximate and it does not stratify classes. Explicit confirmation is required before generation. |
| **I have reviewed and confirm this configuration** | Required before continuing. This prevents advisory suggestions from becoming an unreviewed scan config. |
| **Continue to analysis** | Enabled only when current selection is valid and confirmed; navigates to analysis. |

If a value is left empty, its optional detector is not configured. “Existing split” needs a selected real split column; no-split intentionally skips split-dependent checks. Changing selections clears prior confirmation/results. Generated split operation must succeed before it can be used.

**Internal path.** `AnalysisSetupPage` loads the owned dataset and `getColumnRecommendations`; recommendation API is `GET /api/v1/datasets/{id}/column-recommendations`. Split generation uses `generateDatasetSplit` → `POST /api/v1/datasets/{id}/split-strategies/generate`. Setup is persisted in a dataset-scoped browser key and then loaded by `AnalysisPage`; it is not a new database schema/API configuration record by itself. Review `src/pages/AnalysisSetupPage.tsx`, `src/components/analysis/SplitStrategyPanel.tsx`, `src/services/api.ts`, and `backend/app/services/split_strategy_service.py`.

### 4.7 Analysis and scan results — `/analysis/:id`

**Purpose.** Execute configured detectors and show the scan result. The page distinguishes attempted/configured detectors from those that completed.

**Key controls.**

- **Analysis overview**, **Ready to scan**, **Detector column configuration**, **Configuration used for this analysis**, and **Findings returned by this analysis** sections.
- Role selectors can be reviewed here too: **Target column**, **Entity / identifier column**, **Train/test or split column**, **Timestamp / time column**.
- Split strategy controls and generated split options as described above.
- **Predict future events** / **Randomized holdout** temporal objective.
- Profile-based recommendations with **Use suggestion**; manual selection remains available on suggestion failure.
- Group-aware split checkbox appears when generating.
- Configuration confirmation checkbox: user asserts reviewed split strategy and detector columns.
- **Scan for leakage** (or **Run again**); while active, **Analysis running…**. Disabled unless configuration is confirmed and split is ready.
- Results include configuration, detector statuses/counts, persisted findings and filter/search views. A backend failure is an error; it is not a completed scan.

**Implemented detector categories.**

| Detector | Plain-English purpose | Required configuration / limitation |
|---|---|---|
| Exact duplicates | Detect rows whose configured comparison fields exactly repeat | Runs by default; optional exclusion fields alter the comparison definition |
| Target leakage | Find deterministic or suspicious associations between target and other columns | Target column; association is a review signal, not proof of causality |
| Entity overlap | Find entity/group keys appearing across multiple partitions | Entity key (possibly composite) and split column |
| Train/test contamination | Find exact matching content across split partitions | Split column; optional explicit comparison key; no fuzzy similarity-as-proof |
| Temporal leakage | Inspect time ranges/order across partitions | Time and split columns plus objective |

The API route is `POST /api/v1/datasets/{dataset_id}/analyze/leakage`; `backend/app/api/v1/datasets.py:analyze_leakage` invokes detector services in `backend/app/services/leakage_detection_service.py` and temporal logic in `temporal_analysis_service.py`. It persists finding records/audit history. `src/services/api.ts:runDatasetAnalysis` sends configuration; `src/pages/AnalysisPage.tsx` handles loading/result UI.

**Interpretation.** Read detector status, applicability, evidence and finding severity. No enabled status, failed detector, missing evidence, “not applicable,” or zero aggregate should be turned into “no leakage.” Next, open the finding browser to review individual records/evidence.

### 4.8 Leakage analysis / finding browser — `/leakage-analysis/:id`

**Purpose.** Browse persisted findings for a dataset, filter/group by detector/severity/status, and inspect evidence without rerunning a scan.

**UI.** The page uses `DatasetWorkflowNav`, `PersistedFindingsBrowser`, `GroupedFindings`, and `FindingEvidencePanel`; finding rows/details are loaded through owner-scoped finding list/page and finding/evidence endpoints. Controls include the detector group/expansion, status/severity filtering, pagination/search where surfaced, and links into repair workflows. The precise available action depends on finding type, status, evidence, and eligibility; unsupported findings do not get a fabricated repair action.

**Internal path.** Page/component → `getFindingsPage`, `getFindingById`/evidence in `src/services/api.ts` → `GET /api/v1/datasets/{id}/findings/page`, `/findings/{finding_id}`, `/findings/{finding_id}/evidence` → `backend/app/api/v1/datasets.py` and `findings.py`, persisted DB evidence. The server remains responsible for owner checks and privacy projection.

### 4.9 Repair / remediation center — `/repair/:id` and `/remediation/:id`

**Purpose.** Select eligible findings and produce a separate repaired artifact or operation. Preserve the original so the user can compare before/after. Repair is not itself proof of resolution.

**Page features.**

- Header **Repair**, dataset workflow navigation.
- Finding search (placeholder `ID, description, or evidence`), severity options **All severities**, **Low**, **Medium**, **High**, **Other / unclassified**; status **All statuses**, **Open**, **Resolved**.
- Finding browser with detector groups, pagination and eligible selection.
- Operation/action controls are detector/evidence-specific; unsupported/ineligible findings are not offered unsafe actions.
- Source selection label **Current working source**: **Independent · original upload** or an eligible prior operation output. If the selected source is unavailable, execution is blocked rather than silently substituting another file.
- Generated split controls, where the selected repair requires them: test ratio, random seed, training/test labels, feature choices; temporal modes expose confirmed cutoff date and labels; other plan kinds can expose **Retain partition** and an exact partition field.
- **Review preview and apply**, **Clear all selections**, and **Preview remediation plan**-style controls appear in the plan workflow.
- Previewed plan shows planned changes/affected counts and artifacts. Explicit checkbox confirmation is required before **Execute remediation plan**; user can **Cancel plan**. Download links appear for generated artifacts/report/manifest when present.
- **Remediation history**, recent dataset audit events, paging, retry/load, and **Back to dataset**.
- Optional **train-only missing-value preprocessing** panel offers per-column strategy and constants, a preview, a required confirmation, execution, and artifact download. It is a preprocessing workflow, not a generic leakage repair. It uses training-only fit where the persisted split supports it.

Do not guess strategy names or assume all findings have the same repair. Read the actual options exposed for the selected detector and follow preview/eligibility messages. A confirmed action may create an operation, output, report/manifest and audit event; errors retain failure state. Historical finding resolution and independent verification are separate concepts.

**Internal path.** `RemediationCenterPage`/`RepairPage` → `src/services/api.ts` remediation/repair functions → `/api/v1/datasets/{id}/remediation-plans/preview`, `.../{plan_id}/execute`, cancel/history/artifact download; per-finding repair/quarantine endpoints live in `repairs.py` and `quarantine.py`; train-only preview/execute in `preprocessing.py`. Services include `remediation_service.py`, `repair_service.py`, `quarantine_service.py`, `preprocessing_service.py`; artifact storage helpers persist separate outputs. These routes check ownership and source integrity.

### 4.10 Models — `/model-integrity` (deep explanation)

#### What “model registration” means here

A machine-learning model is a learned function that maps inputs (features) to predictions. A **model artifact** is the stored file containing an executable model representation. Registering an artifact means uploading bytes into this application, assigning a name and optional version, computing/storing a SHA-256 fingerprint, assigning an artifact ID, and recording it for later integrity checks/evaluation. **It does not train the model.**

#### Register model dialog: exact fields

Open **Models → Register model**. Dialog title: **Register model**.

| Exact UI label / placeholder | Required? | Example (synthetic) | Stored/used for |
|---|---:|---|---|
| **Select model binary** (file picker; accepted `.onnx`, `.pt`, `.pth`, `.torchscript`) | Yes | `readmission-v3.onnx` | File bytes are bounded, format inferred from extension, digest computed; artifact bytes are saved in model artifact storage and referenced by `ModelArtifact.storage_filename` |
| **Artifact name** | Yes | `readmission-risk` | `ModelArtifact.name`; list/search and later selector display |
| **Version (optional)** | No | `3.0.0` | `ModelArtifact.version`; inventory and selectors |
| **Cancel** | — | — | Closes without upload |
| **Register model** | Yes to register | — | Sends multipart artifact upload; while active button says **Registering…** |

The UI also says “Automatic SHA-256 digest computation” and lists supported formats. It does not collect a training dataset, model identifier, model architecture, parameter count, framework, or free-form metadata in this dialog. The backend schema supports metadata and an optional expected digest, but this UI does not expose those fields. Architecture/framework/parameters shown in registration details are returned metadata when available; they are not proof that the application trained the artifact.

#### Internal path and storage

`ModelIntegrityPage.handleUpload` → `uploadModelArtifact` (`src/services/api.ts`) → multipart `POST /api/v1/model-artifacts` → `backend/app/api/v1/workflows.py:upload_model_artifact` → validates safe filename, supported extension, nonempty bytes, configured size, optional digest/JSON metadata; calls model artifact storage helper; persists `ModelArtifact` and an audit event. Database fields include owner, ID, name, optional version, internal storage filename, original filename, format, SHA-256, size, metadata and created time (`backend/app/db/models.py:ModelArtifact`). The artifact ID is generated by the server and is distinct from its human name/version.

After success the UI adds it to the inventory, selects it, closes the dialog, clears name/version/file, and reports the stored digest. The model is selected later in **Model evaluation** or **Predictions**.

#### Registration, training data and provenance

- There is **no required registration-to-training-dataset link** in `ModelArtifact`. It is not a model registry with a complete lineage graph.
- Evaluation records separately bind a `model_artifact_id` to `dataset_id`, task/target/split configuration and recorded metrics.
- The optional controlled training route creates a model artifact and evaluation as a combined training/evaluation operation, with a recorded training experiment. It is a separate capability and is disabled unless server-side enablement is true.
- Uploading a pretrained model does not record its true training data unless separate metadata/evidence is supplied through supported API contracts; do not infer training provenance from artifact name/version.
- Model identifier means the server-generated artifact record ID; model version is user-entered optional descriptive text, not cryptographic identity. SHA-256 is byte identity check, not safety or behavioral correctness.

#### Inventory and model checks

Inventory controls: **Search models** placeholder `Search name, version or identifier`; format dropdown **All formats** plus the formats actually present; click a model row to select it. Row presents name, format, version or **Version not recorded**, registration date, shortened ID, and file-integrity state.

Selected-model sections:

- **File integrity** → **Verify file**, last check, **File fingerprint (SHA-256)**, registration details, **Download model file**.
- **File check history** lists timestamps, file and overall status or **No file checks recorded**.
- A passing hash means stored bytes match registered bytes. UI explicitly warns: it does not prove safety, accuracy, or behavior.
- Invalid format, empty/oversize file, digest mismatch, ownership or storage failure prevents registration/evaluation or produces a failure state; a hash match does not make an incompatible model executable.

#### Behavioral verification under Models

`ModelBehaviorPanel` offers test prediction and recorded golden-vector/fingerprint checks. Input editors support **Input fields** / **Raw JSON**; vector IDs, tensor names, dtypes (`float32`, `float64`, `int32`, `int64`, `bool`), dimensions and values; add/remove bounded inputs/tensors/dimensions. A PyTorch file may require the supported architecture selector (`linear-f32-v1`).

Golden-vector approval has **Approval reason**, approval checkbox, **Golden-vector set JSON**, **Register golden-vector set**; later select **Approved vector set** and **Approved fingerprint baseline**, then **Verify golden vectors & fingerprint** or **Run drift analysis**. These actions require explicit approval and recorded reference evidence; they do not run arbitrary scripts. **Reload behavioral history** reloads stored records. Exact technical results depend on backend capability and model signature.

**Backend routes.** Model artifact list/get/upload/download and hash checks are in `/api/v1/model-artifacts…` (`workflows.py`); behavior routes are `/api/v1/model-artifacts/{artifact_id}/inference`, `golden-sets`, `fingerprints`, `behavior/verify`, `drift`, and `behavior/history` (`backend/app/api/v1/model_behavior.py`).

### 4.11 Predictions — `/inference-provenance`

**Purpose.** Run a bounded prediction request for a selected owned dataset/model context and preserve verifiable provenance evidence where supported. It is not batch evaluation or training.

**Controls.**

- **Owned dataset** dropdown; **Registered model** dropdown.
- PyTorch-only **Supported architecture** (`linear-f32-v1` in the visible option).
- **Input fields** / **Raw JSON** tensor vector editor. Vector fields include Vector ID, Tensor name, Data type, Dimensions, Values, Add/remove input set/tensor/dimension; JSON mode is data-only.
- **Insert generic example** is explicitly generic and **not based on the selected model**.
- **Optional preprocessing notes** → **Preprocessing metadata JSON (evidence only; no preprocessing is executed)**.
- Submit action runs the prediction; records can be selected from history; signed evidence can show **Verify evidence**. Legacy unsigned metadata cannot be verified.
- Results display prediction tensors, evidence checks and provenance flow states; unsigned/incomplete evidence remains unavailable.

**Internal path.** `InferenceProvenancePage` + `TensorVectorEditor` → `runInference`, nonce challenge and provenance verification functions in `src/services/api.ts` → challenge/inference/provenance endpoints under `/api/v1/provenance` and model behavior → `provenance_service.py`, signing and model worker. Challenges are obtained from server; frontend does not invent hashes/signatures. Dataset/model ownership and artifact integrity apply.

### 4.12 Model evaluation — `/model-evaluation`

**Purpose.** Evaluate an existing registered model’s predictions on selected rows, or use the separately gated controlled training workflow. This page requires model/schema mapping; it does not train merely by registering a model.

#### Fixed-model evaluation setup

| Exact UI field | Meaning / requirements |
|---|---|
| **Dataset** | Owned dataset; select the CSV/XLSX dataset to score. Target/feature column choices depend on profile metadata. |
| **Registered Model** | Model artifact to execute; must be owned, supported, available and hash-valid. |
| **Evaluation Type**: `baseline`, `post_remediation` | Labels the purpose. For post-remediation select the next field. |
| **Completed repair artifact** | Only shown for `post_remediation`; choose an owned hash-verified output for this dataset. Empty means no available eligible repaired artifacts and should block that setup. |
| **Split Strategy**: `existing`, `generated (unavailable)` | Current UI exposes existing split; generated is disabled/unavailable on this fixed-model form. |
| **Target Column** | Ground-truth target used to calculate task metrics; required to save setup. Profile dataset first if no columns. |
| **Ordered numeric feature columns (Ctrl/Cmd-click to select)** | Select numeric inputs in the exact same order as the model expects; must not include target. No categorical encoding or automatic preprocessing is performed. Up/down buttons explicitly reorder selected inputs. At least one required. |
| **Model input name** | Model signature input tensor name; default may be discovered from artifact signature; align with model’s actual input. |
| **Numeric input dtype** | `float32`, `float64`, `int32`, or `int64`; must match model signature. |
| **Output tensor** | Only appears when the model has multiple outputs; select the output to interpret. |
| **Declared task** | **Binary classification**, **Multiclass classification**, **Single-output regression**. Declares how outputs/targets are interpreted; not inferred as ground truth from model name. |
| **Output interpretation** | Depends on task: direct class labels, binary probability/logit, multiclass probabilities/logits, or regression scalar. Select according to output representation. |
| **Ordered class labels (comma-separated)** | Classification only; class ordering aligns scores/output columns with actual target labels. |
| **Positive class** | Binary probability/logit interpretation; defines which class probability/logit is positive. |
| **Split Configuration** | Existing split column, train label (default `train`), test label (default `test`). Must identify actual rows in stored dataset. |
| **Save evaluation setup** | Creates a pending config record; it does not claim completed metrics until execution succeeds. |

The page also has a separate **Train [linear/logistic regression] + evaluate** action when capability is enabled. It uses server-declared allowlisted estimators (`logistic_regression`, `linear_regression`), numerical feature inputs, target, existing partition column/train/test labels and task-specific settings; no arbitrary script/file is uploaded. `controlled_training` is reported by `/model-evaluations/capabilities` and must be enabled by operator configuration. Unsupported features include arbitrary training scripts, retraining uploaded ONNX/TorchScript models, categorical encoding, and generated evaluation splits. Do not assume this action is available in every installation.

**Execution and result.** Save setup → select its pending history row and **Execute evaluation** (actual row action text is in the component) → backend `POST /api/v1/model-evaluations/{evaluation_id}/execute` → `evaluation_service.execute_evaluation` → `evaluation_execution.run_fixed_model_evaluation`; model bytes are run in the constrained Docker model worker, not loaded into the API process. It binds dataset/model hashes, maps finite numeric features to tensors, scores selected partition, computes task metrics and records status `pending/running/completed/failed`. Source bounds include 30 MiB dataset, 3,000 rows, 512 features, and worker batching limits; violations fail rather than extrapolate.

Classification results can contain evaluated samples, accuracy, balanced accuracy, macro/weighted precision/recall/F1, confusion matrix and per-class support/metrics. Generic precision/recall/F1, ROC-AUC and log-loss are unavailable where semantics/calculation are not supported. Regression results include MAE/MSE/RMSE and relevant recorded numeric values. Undefined values stay unavailable, not zero.

Other views include **Evaluation overview**, history search placeholder `Search ID, target, split, or evidence origin`, status filter **All statuses**, **Completed**, **Pending**, **Failed**, **Running**, and a comparison panel with **Baseline Evaluation**, **Corrected Evaluation**, **Compare Evaluations**. Both must be different completed evaluations on the same dataset; backend qualification must permit differences before deltas are shown.

**External evaluation import** is separate: **Load schema guide**, **Choose JSON file**, **Versioned evaluation JSON**, **Validate import**, then **Confirm and save**. Only versioned data JSON is accepted; no scripts or serialized objects execute. Prediction-level imports are aligned to selected immutable dataset partition and metrics recalculated; metrics-only imports remain externally reported/unverified. Provenance origin remains external. See `backend/app/schemas/workflows.py:ExternalEvaluationImport`.

### 4.13 Impact analysis — `/impact-analysis`

**Purpose.** Bring together stored dataset/finding/repair/evaluation evidence and apply compatibility checks. It is not a causal-effect estimator by visual implication.

**Scope controls:** **Owned dataset**; **Completed repaired artifact** dropdown with **Original dataset / no repair selected** option; selection is restricted to operations for selected dataset. Sections/tabs: **Overview**, **Leakage impact**, **Dataset quality**, **Partition impact**, **Model performance**, **Impact history**.

**Leakage verification.** When a repair artifact is selected, **Run leakage verification** triggers a separate original-vs-repaired check; while active says “Verifying…”. Error offers **Retry verification**. Table columns include **Detector**, **Persisted historical**, **Original scan**, **Repaired scan**, **Applicability**, **Comparison**, **Identity match**. Not-applicable/unavailable/unmatched results are not “resolved”; zero supported findings does not certify the data leakage-free.

**Scientific model comparison.** Select **Baseline evaluation**, **Corrected / comparison evaluation**, and **Comparison purpose**:

1. Identical verified population (`strict_identical_population`)
2. Verified matched records (`verified_matched_record`)
3. Before / after remediation (`remediation_impact`)
4. Before / after retraining (`retraining_impact`)
5. Model versus model (`model_versus_model`)
6. Partition impact (`partition_impact`)
7. Descriptive only (`descriptive`)

Then **Compare selected evaluations**. Backend checks the stated purpose, evaluation/model identity, repair lineage, partition/membership evidence, population and metric protocol as relevant. Missing evidence is fail-closed/descriptive-only. Matched-subset metrics, if returned, refer only to verified intersection and are separate from full-population metrics. Equal counts are not proof of same rows. No compatibility → no deltas.

Internal path: `ImpactAnalysisPage` → `getImpactAnalysis`, `verifyImpactAnalysis`, `compareModelEvaluations` → `/api/v1/impact-metrics/{dataset_id}`, `/verify`, `/model-evaluations/compare` → `workflow_service.py`, `impact_verification_service.py`, evaluation comparison/evidence services. UI tabs and current snapshot do not imply complete history; current API exposes latest persisted impact snapshot.

### 4.14 Distribution shift — `/distribution-shift`

**Purpose.** Compare two different owned tabular datasets’ feature distributions. It does not compare model performance or prove leakage.

**Controls:** **Reference dataset**, **Comparison dataset**, **Compare datasets**. Same dataset cannot be compared to itself; controls remain usable after a prior result. Results include comparison status, feature-level measured/unavailable states, reference/comparison population sizes, provenance (hashes for verified new comparisons), PSI/TV measures, explanatory methodology, and **Comparison history** with previous/next paging and ability to open a stored comparison.

- Numeric PSI uses pooled empirical-quantile bins and smoothing.
- Categorical total variation compares category proportions.
- Missing/incompatible/unsupported/insufficient evidence remains unavailable.
- PSI cutoffs are review heuristics; they are not universal safety limits.
- The UI may show legacy fields such as Wasserstein/OOD as “Not measured” when they are not persisted; do not treat their labels as proof the backend computed them.
- A shift is not proof of leakage, causal impact, or model degradation.

Internal path: `createDistributionComparison` → `POST /api/v1/distribution-comparisons`; history `GET` same resource → `backend/app/api/v1/workflows.py` → distribution statistics/service and owner/source checks. `LatestRequestGeneration` prevents stale responses from replacing newer selections.

### 4.15 Partition comparison — `/distribution-analysis`

**Purpose.** Compare two exact observed partition labels within one dataset, often train vs test, using descriptive feature/target distributions.

**Controls:** **Dataset**, **Reference partition**, **Comparison partition** (observed labels via datalist; placeholders `Choose observed label` and `Choose a different label`), **Compare partitions**; a categorical-feature selector appears when categorical features exist. Dataset must have persisted split-column configuration and at least two observed labels; partitions must differ. Labels are matched exactly; preserve whitespace/case/Unicode as recorded.

**Result sections:** **Population shares** with percentages and explicit denominator scopes, selected counts and rows outside pair where reported; **Target distribution**; **Numerical feature means**; **Categorical proportions**; feature metrics and unavailable states. Categorical proportions use appropriate nonmissing feature populations. The configured target summary follows profile kind; the contract does not independently know whether a numeric target is regression or numeric-encoded classification.

Changes in stored source or split/profile configuration make evidence stale; a stale result should be recomputed, and report views do not silently treat it as current. The workflow does not provide record identity, entity overlap, reassignment proof, or evaluation-population qualification; it cannot independently authorize Phase 7F partition-impact comparison.

Internal path: `getPartitionDistributionAnalysis`/`createPartitionDistributionAnalysis` → `GET/POST /api/v1/datasets/{id}/distribution-analysis` → `partition_distribution_service.py` and `workflow_service.py` for current report projection. Request-generation guards prevent outdated request results from overwriting current state.

### 4.16 Reports — `/reports` and `/reports/:id`

**Purpose.** Save a versioned, immutable snapshot of server-side evidence and later inspect/export it. A report is not a certification and does not retroactively mutate evidence.

**Generation fields/actions.**

| UI label | Meaning |
|---|---|
| **Report dataset** | Choose an owned dataset; report UI requires one for normal generation; backend contract can represent dataset as optional for supported API callers |
| **Completed repair artifact** | Optional repair operation for dataset scope; **Dataset-only scope** leaves it empty |
| **Baseline evaluation** / **Corrected evaluation** | Optional distinct evaluations; both are needed for a scientific comparison |
| **Comparison purpose** | Seven modes listed in Impact Analysis; defaults/selected mode do not override backend eligibility |
| **Generate evidence snapshot** | Creates/stores report from actual server-side evidence; loading state **Generating…** |
| **Search saved reports**; placeholder `Search reports by ID, dataset, or model name...` | Filter history |
| **Recorded disposition** | **All dispositions** plus values present in saved reports |
| Report row actions | **Open report**, **Download JSON**, **Download HTML**, **Download CSV**, **Download PDF**, **Delete snapshot** |
| Delete dialog | Shared confirmation; cancel leaves report, confirm deletes the selected owner-scoped report |

The history table headings are **Report**, **Dataset / model**, **Created**, **Disposition**, **Actions**. Detail page sections include **Evidence scope**, **Leakage and remediation**, **Dataset quality and partitions**, **Scientific model comparison**, and qualified status/warning/unavailable information.

**Internal path.** `ReportsPage.handleGenerate` → `generateAssuranceReport` → `POST /api/v1/reports` → `backend/app/api/v1/workflows.py:create_report` and `workflow_service.py`, which validates owner and selected dataset/repair/evaluation relationships, snapshots persisted evidence and applies privacy-safe projections. Detail/list use `GET /api/v1/reports` and `/{report_id}`. Export uses `GET /{report_id}/download?format=…`; supported formats exactly **PDF, HTML, JSON, CSV**. Exports derive from saved snapshot. Private record identity/prediction/target sidecars and storage paths are excluded. Historical reports remain immutable. Do not describe selected cross-dataset Distribution Shift pair as report content; current report contract does not take that pair scope.

### 4.17 Settings — `/account`

**Profile:** **Display name** (required, max 120), **Email** (required, max 320), **Save profile**. Calls `PATCH /api/v1/auth/profile`.

**Change password:** **Current password**, **New password (at least 12 characters)**, **Change password**. Calls `POST /api/v1/auth/password`; current password must validate; new password length is checked.

**Workspace appearance:** light/dark selection. Preference is stored on this device (local storage) and can also be toggled from header; it is not account-synced.

**Account history:** events recorded since persistent activity tracking was enabled; empty state says **No recorded account events**. Event details can be expanded. Data comes from `/api/v1/account/history`.

**Sign out** appears in sidebar and clears the server session (`POST /api/v1/auth/logout`) then navigates to login.

## 5. Major concepts in beginner-friendly English

### Dataset management and profiling

Upload stores a source artifact and owner-scoped metadata. Profiling summarizes structure—row/column counts, data types, missing values, duplicates and column/category summaries—so users can choose correct columns and notice data-quality issues. Profiling is not a leakage decision and does not clean the file.

### Data leakage and implemented detectors

Data leakage occurs when training or evaluation receives information it would not legitimately have at prediction time, or when evaluation partitions share information in a way that inflates results. The app implements exact duplicates, target association, entity overlap, train/test contamination and temporal checks as detailed above. Their applicability depends on configured fields; “not run” is not “passed.”

### Remediation and preserving originals

Repairs can alter/remove/quarantine selected evidence according to supported strategy and produce a distinct operation/output. Keeping the original enables reproducibility and before/after comparison. Preview explains planned action; confirmation is a guard. A new artifact may still contain residual findings or create new risks, so verification is separate.

### Model registration vs training

Registration stores model bytes and identity metadata for later selection/checking. Training learns model parameters from data. These are separate operations. The UI’s **Register model** only uploads an existing file. A limited **Train … + evaluate** operation can train a supported linear estimator if the server explicitly enables it.

### Evaluation metrics

- **Accuracy:** fraction of evaluated rows predicted correctly.
- **Precision:** among rows predicted as a class, proportion truly in it.
- **Recall:** among true rows of a class, proportion found.
- **F1:** harmonic mean of precision and recall.
- **Macro average:** average across classes with equal class weight.
- **Weighted average:** average weighted by class support.
- **Confusion matrix:** counts by actual class (rows) and predicted class (columns).
- **MAE:** mean absolute prediction error for regression.
- **MSE / RMSE:** mean squared error / its square root.

Only metrics actually calculated and recorded are shown. ROC-AUC/log-loss are not computed in the fixed worker path noted by its metrics; generic class averages can be ambiguous and are withheld. Undefined is not zero.

### Impact and verification

Impact analysis compares recorded evidence for selected scope. **Compatibility** means the backend determined that selected evaluations/evidence are comparable under a chosen purpose and required bindings. It is not synonymous with “same model” or “same number of rows.” Matched-record evidence uses verified row identities; without such evidence the comparison fails closed or stays descriptive.

Independent leakage verification re-scans the selected original/repaired artifacts. A prior finding marked resolved is workflow history; it is not proof the independent scan found no residual issue. A detector may be inapplicable, failed, unmatched or unavailable. Keep those states distinct.

### Distribution shift

Distribution shift means input feature distributions differ between two populations/datasets. **PSI** summarizes changes in binned numeric proportions; **total variation** summarizes categorical proportion differences. They are descriptive signals. Built-in cutoffs are review heuristics; the app does not treat them as universal scientific boundaries or a leakage/model-degradation verdict.

### Reports

Reports create a stable historical snapshot of persisted evidence and qualification/warnings for a selected scope. They are useful for review and sharing, but they are only as complete and qualified as their included source evidence. Export does not convert descriptive evidence into verified evidence.

## 6. Realistic synthetic walkthrough (hypothetical, not an observed result)

Scenario: an analyst wants to examine a **synthetic** readmission dataset. Example fields: `synthetic_patient_key`, `age`, `prior_visits`, `discharge_time`, `readmitted_30d`, and `split`. This data is invented for illustration; no repository/user rows or results are being represented.

| Stage | User action / page | Input and purpose | Processing / possible output | Next step |
|---|---|---|---|---|
| 1 | Register and sign in | Name, email, password, acknowledgment | Account and session established; no project data yet | Dataset page |
| 2 | Upload dataset | CSV file; name `synthetic-readmission`; type Tabular; format CSV | Source file registered and hashed; detail page opens | Inspect profile |
| 3 | Dataset detail | Review row/column/type/missing summaries | Profile describes data; no claim of safe/unsafe | Configure scan |
| 4 | Scan setup | Existing split `split`; target `readmitted_30d`; entity key `synthetic_patient_key`; time `discharge_time`; objective `Predict future events`; confirm | Configuration determines which checks are applicable | Scan |
| 5 | Scan | **Scan for leakage** | Backend returns actual detector statuses/findings. Hypothetically, if entity overlap is returned, investigate it; no result is assumed here | Finding evidence |
| 6 | Finding review | Open finding and inspect detector details; compare affected data context safely | The finding’s type/evidence indicate why it was returned; it is not automatically causal proof | Decide whether remediation is appropriate |
| 7 | Optional repair | Select eligible finding/action and original source, preview, inspect, explicitly confirm | Separate operation and repaired artifact are created if request succeeds | Evaluate/verify |
| 8 | Optional registration | Upload an independently trained compatible model; name `readmission-risk`, version `3.0.0` | Artifact ID and byte digest recorded. This step does not train or link the model to this dataset | Model evaluation |
| 9 | Evaluation | Select owned dataset/model, target, ordered numeric features (`age`, `prior_visits`), actual input/output mapping, binary task/label order, existing `split`, train/test labels | Pending setup, then isolated worker execution; actual metrics only if it completes successfully | Compare only when a legitimate second evaluation exists |
| 10 | Optional controlled training | Only if server reports capability enabled; supported numeric features and existing split | Allowlisted estimator trains in isolated worker and returns model+evaluation; not arbitrary training | Inspect result and provenance |
| 11 | Impact/verification | Select dataset and completed repair; run leakage verification; choose two completed evaluations and purpose if appropriate | Independent detector outcomes and a compatibility result; possibly descriptive-only/unavailable; no values are presumed | Review evidence scope |
| 12 | Distribution shift (independent) | Select a second owned synthetic dataset, if available | PSI/TV feature metrics, unavailable states and source provenance | Interpret as descriptive shift only |
| 13 | Partition comparison (independent) | Select `split`, labels `train` and `test` exactly | Counts/proportions and descriptive feature/target summaries | Does not prove membership or equivalence |
| 14 | Report | Select dataset; optionally repair and both evaluations/purpose; generate | Immutable snapshot of available qualified evidence | Open report and inspect limitations |
| 15 | Export | Download PDF/HTML/JSON/CSV | Format-specific rendering of same saved snapshot | Share only with appropriate privacy controls |

If any step fails, return to the message/status on that page. Do not replace a failed or unavailable result with an invented success.

## 7. End-to-end workflow diagrams

### First-time user journey

```mermaid
flowchart TD
  A[Open app] --> B{Authenticated session?}
  B -- No --> C[Sign in or Create your account]
  C --> D[Security overview]
  B -- Yes --> D
  D --> E[Upload or select owned dataset]
  E --> F[Inspect dataset detail/profile]
  F --> G[Configure and confirm scan setup]
  G --> H[Run leakage scan]
  H --> I[Inspect persisted findings/evidence]
  I --> J{Eligible action needed?}
  J -- No --> K[Continue evaluation or report]
  J -- Yes --> L[Preview remediation]
  L --> M[Confirm separate repair artifact]
  M --> N[Optional independent verification]
  N --> K
  K --> O[Optional model registration/evaluation]
  O --> P[Optional distribution/partition analysis]
  P --> Q[Generate report snapshot]
  Q --> R[Inspect/export PDF, HTML, JSON, or CSV]
```

### Dataset lifecycle

```mermaid
flowchart LR
  U[Upload CSV/XLSX/ZIP] --> V[Validate type, format, size, owner]
  V --> S[Store source artifact + digest + dataset record]
  S --> P[Profile tabular source]
  P --> C[Configure target/entity/split/time]
  C --> A[Analysis and evidence]
  A --> H[Dataset detail/history]
  A --> R[Optional separate repair output]
```

### Leakage detection lifecycle

```mermaid
flowchart TD
  A[Select dataset] --> B[Choose existing/generated/no split]
  B --> C[Select optional target/entity/time roles]
  C --> D[Review recommendations and optional keys]
  D --> E[Confirm configuration]
  E --> F[Request scan]
  F --> G[Exact duplicate check always eligible]
  F --> H[Target check if target configured]
  F --> I[Entity overlap if entity + split configured]
  F --> J[Train/test contamination if split configured]
  F --> K[Temporal check if time + split configured]
  G --> L[Persist statuses/findings]
  H --> L
  I --> L
  J --> L
  K --> L
  L --> M[Review evidence; unavailable/not-run is not zero]
```

### Remediation lifecycle

```mermaid
flowchart TD
  A[Inspect finding] --> B{Action eligible?}
  B -- No --> C[No repair action; preserve state]
  B -- Yes --> D[Choose source artifact]
  D --> E[Choose supported remediation/config]
  E --> F[Preview plan]
  F --> G{Review and confirm?}
  G -- No --> H[Cancel/leave original unchanged]
  G -- Yes --> I[Execute owner-scoped operation]
  I --> J[Store separate output and audit record]
  J --> K[Inspect history/download artifact]
  K --> L[Optional independent leakage verification]
```

### Model lifecycle

```mermaid
flowchart LR
  A[Existing model file] --> B[Register model artifact]
  B --> C[Server ID + name/version + format + SHA-256]
  C --> D[Integrity/behavior checks]
  C --> E[Fixed-model evaluation setup]
  E --> F[Isolated worker executes predictions]
  F --> G[Persist evaluation metrics/status]
  H[Optional allowlisted training, if enabled] --> I[Worker trains + evaluates]
  I --> C
```

### Impact verification lifecycle

```mermaid
flowchart TD
  A[Choose dataset] --> B[Optionally choose completed repair]
  B --> C[Read persisted impact/quality/finding evidence]
  C --> D{Request independent verification?}
  D -- Yes, repair selected --> E[Rescan original and repaired artifacts]
  D -- No --> G[Review existing evidence]
  E --> G
  G --> H[Optionally choose completed evaluations]
  H --> I[Choose one of seven comparison purposes]
  I --> J[Backend checks identity, population, protocol, lineage]
  J --> K{Qualified comparable?}
  K -- Yes --> L[Show qualified differences and separate matched subset]
  K -- No --> M[Show descriptive/unavailable; withhold deltas]
```

### Report lifecycle

```mermaid
flowchart LR
  A[Choose dataset scope] --> B[Optional repair/evaluation pair/purpose]
  B --> C[Server validates ownership and evidence]
  C --> D[Build versioned privacy-safe snapshot]
  D --> E[Persist immutable report]
  E --> F[Open report detail]
  F --> G{Export format}
  G --> H[PDF]
  G --> I[HTML]
  G --> J[JSON]
  G --> K[CSV]
```

### Complete application workflow with independent branches

```mermaid
flowchart TD
  A[Register/sign in] --> B[Dataset upload]
  B --> C[Profile and configure]
  C --> D[Leakage scan]
  D --> E[Finding review]
  E --> F{Optional repair?}
  F -- Yes --> G[Preview and create separate repaired artifact]
  G --> H{Optional independent verification?}
  F -- No --> I[Model workflow optional]
  H --> I
  I --> J[Register existing artifact OR capability-gated controlled train]
  J --> K[Evaluation]
  K --> L{Two compatible completed evaluations?}
  L -- Yes --> M[Purpose-specific comparison; may still be descriptive]
  L -- No --> N[No comparison deltas]
  E --> O[Distribution shift: two owned datasets, independent]
  E --> P[Partition comparison: one split dataset, independent]
  M --> Q[Report snapshot]
  N --> Q
  H --> Q
  O --> Q
  P --> Q
  Q --> R[Inspect and export]
```

## 8. Troubleshooting and safe interpretation

| Message/state | Meaning | Next step |
|---|---|---|
| No dataset / dataset not found | Missing selection, unavailable record, or not owned by this account | Return to Datasets and select an owned item |
| Detailed profile missing | Tabular profile not yet generated | Use profile refresh where available; check source integrity |
| Recommendations unavailable | Advisory recommendation endpoint failed | Choose columns manually; recommendations are optional |
| Split not ready | Existing split lacks a chosen column or generated operation did not complete | Correct setup; do not run as if split checks completed |
| Detector unavailable / skipped / failed | No qualified measurement for that detector | Read reason/applicability; do not treat as zero |
| Evaluation pending/running/failed | No completed metric result yet | Execute pending setup or address returned failure; do not compare incomplete evaluations |
| Compatibility descriptive-only | Required identity/population/protocol evidence is missing or mismatched | Keep differences withheld; do not force a numeric interpretation |
| Stale comparison/profile | Original source bytes or relevant schema/split config changed since measurement | Recompute; historical report remains historical |
| File hash passes | Stored model bytes match registration digest | This does not prove behavior, security, accuracy or provenance |

## 9. Source map

| Concern | Primary source |
|---|---|
| Frontend routes/auth guards | `src/App.tsx`, `src/context/AuthContext.tsx` |
| Sidebar/header/shell | `src/components/layout/Sidebar.tsx`, `Navbar.tsx`, `src/layouts/DashboardLayout.tsx` |
| Frontend API calls/contracts | `src/services/api.ts`, `src/types/index.ts` |
| Auth and ownership dependencies | `backend/app/api/v1/auth.py`, `backend/app/api/identity.py` |
| Dataset upload/profile/scan | `backend/app/api/v1/datasets.py`, `backend/app/core/dataset_service.py`, `backend/app/services/profiling_service.py`, `leakage_detection_service.py` |
| Findings/actions | `backend/app/api/v1/findings.py`, `repairs.py`, `quarantine.py`, `remediation.py`, `preprocessing.py` |
| Model artifact/evaluation/report/distribution/impact endpoints | `backend/app/api/v1/workflows.py`, `backend/app/api/v1/model_behavior.py` |
| Evaluation execution/comparison | `backend/app/services/evaluation_service.py`, `evaluation_execution.py`, `evaluation_evidence.py`, `docker_model_worker.py` |
| Impact and partition/distribution services | `backend/app/services/impact_verification_service.py`, `partition_distribution_service.py`, `distribution_statistics.py` |
| Report snapshots/exports | `backend/app/services/workflow_service.py`, report presentation helpers in `workflows.py` |
| Database records | `backend/app/db/models.py`, `backend/app/db/leakage_models.py` |

The API routers are mounted under the configured `/api/v1` prefix in `backend/app/main.py`. Backend ownership checks, not hidden/disabled frontend controls, are the security boundary.

