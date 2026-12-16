/** Authenticated API service for the DataLeakGuard-CV FastAPI backend. */

import { getCsrfToken } from './csrf';
import {
  Dataset,
  PersistedFinding,
  DatasetFindingPage,
  FindingPageFilters,
  DatasetHistoryPage,
  DatasetHistoryItem,
  ColumnRecommendationsResponse,
  FindingCategorySummary,
  AnalysisResult,
  AnalysisStage,
  DatasetOperationRecord,
  SplitGenerationOperation,
  CombinedRepairMetadata,
  CombinedRepairPreview,
  RemediationActionRequest,
  RemediationPlanPage,
  RemediationPlanRecord,
  ImputationOperation,
  ImputationPreview,
  ImputationRequest,
  FindingOperationType,
  Model,
  InferenceRecord,
  DistributionShift,
  ImpactAnalysis,
  AssuranceReport,
  PersistedReportContent,
  PersistedReportDataset,
  PersistedReportImpact,
  Activity,
  ModelEvaluation,
  ModelEvaluationComparison,
  ModelEvaluationCreateRequest,
  EvaluationType,
  EvaluationStatus,
  EvaluationMetrics
} from '../types';

const toCamelCase = (obj: any): any => {
  if (obj === null || typeof obj !== 'object') return obj;
  if (Array.isArray(obj)) {
    return obj.map(toCamelCase);
  }
  return Object.keys(obj).reduce((acc, key) => {
    const camelKey = key.replace(/_([a-z])/g, (_, character) => character.toUpperCase());
    // @ts-ignore
    // Dataset preview row keys are user-provided column names, not API field
    // names. Preserve them verbatim so they continue matching `columns[].name`.
    acc[camelKey] = key === 'preview_rows' ? obj[key] : toCamelCase((obj as any)[key]);
    return acc;
  }, {});
};

const toSnakeCase = (obj: any): any => {
  if (obj === null || typeof obj !== 'object') return obj;
  if (Array.isArray(obj)) {
    return obj.map(toSnakeCase);
  }
  return Object.keys(obj).reduce((acc, key) => {
    const snakeKey = key.replace(/([A-Z])/g, (_, character) => `_${character.toLowerCase()}`);
    // @ts-ignore
    acc[snakeKey] = toSnakeCase((obj as any)[key]);
    return acc;
  }, {});
};

const getApiBaseUrl = (): string =>
  (import.meta.env?.VITE_API_BASE_URL || '/api/v1').replace(/\/+$/, '');

export async function apiFetch(
  input: RequestInfo | URL,
  init: RequestInit = {}
): Promise<Response> {
  const headers = new Headers(init.headers);
  const method = (init.method ?? 'GET').toUpperCase();
  const csrfToken = getCsrfToken();
  if (csrfToken && ['POST', 'PUT', 'PATCH', 'DELETE'].includes(method)) {
    headers.set('X-CSRF-Token', csrfToken);
  }
  return fetch(input, {
    ...init,
    headers,
    credentials: 'include',
  });
}

export interface ApiUser {
  id: string;
  email: string;
  displayName: string;
  createdAt: string;
}

export interface ApiAuthResponse {
  user: ApiUser;
  csrfToken: string;
}

export interface ApiNotification {
  id: string;
  eventType: string;
  title: string;
  message: string;
  createdAt: string;
  readAt: string | null;
  datasetId: string | null;
  findingId: string | null;
  operationId: string | null;
}

export interface DashboardSummary {
  datasetCount: number;
  findingCount: number;
  openFindingCount: number;
  highOrCriticalFindingCount: number;
  latestAnalysisAt: string | null;
  recentDatasets: Array<{
    id: string;
    name: string;
    status: string | null;
    lastAnalysis: string | null;
  }>;
  recentOperations: Array<{
    id: string;
    datasetId: string;
    operationType: string;
    status: string;
    createdAt: string | null;
  }>;
  models: { available: boolean; count?: number; reason?: string };
  reports: { available: boolean; count?: number; reason?: string };
}

async function readApiError(response: Response, fallback: string): Promise<Error> {
  try {
    const body: unknown = await response.json();
    if (isRecord(body) && typeof body.detail === 'string') return new Error(body.detail);
  } catch {
    // Fall through to status-based message.
  }
  return new Error(`${fallback} (${response.status})`);
}

export async function loginApi(email: string, password: string): Promise<ApiAuthResponse> {
  const response = await apiFetch(`${getApiBaseUrl()}/auth/login`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ email, password }),
  });
  if (!response.ok) throw await readApiError(response, 'Login failed');
  return toCamelCase(await response.json());
}

export async function registerApi(
  displayName: string,
  email: string,
  password: string
): Promise<ApiAuthResponse> {
  const response = await apiFetch(`${getApiBaseUrl()}/auth/register`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ display_name: displayName, email, password }),
  });
  if (!response.ok) throw await readApiError(response, 'Registration failed');
  return toCamelCase(await response.json());
}

export async function getCurrentUserApi(): Promise<ApiAuthResponse | null> {
  const response = await apiFetch(`${getApiBaseUrl()}/auth/me`);
  if (response.status === 401) return null;
  if (!response.ok) throw await readApiError(response, 'Could not load the current user');
  return toCamelCase(await response.json());
}

export async function logoutApi(): Promise<void> {
  const response = await apiFetch(`${getApiBaseUrl()}/auth/logout`, { method: 'POST' });
  if (!response.ok) throw await readApiError(response, 'Logout failed');
}

export async function updateProfileApi(payload: {
  displayName: string;
  email: string;
}): Promise<ApiUser> {
  const response = await apiFetch(`${getApiBaseUrl()}/auth/profile`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ display_name: payload.displayName, email: payload.email }),
  });
  if (!response.ok) throw await readApiError(response, 'Profile update failed');
  return toCamelCase(await response.json());
}

export async function changePasswordApi(
  currentPassword: string,
  newPassword: string
): Promise<void> {
  const response = await apiFetch(`${getApiBaseUrl()}/auth/password`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ current_password: currentPassword, new_password: newPassword }),
  });
  if (!response.ok) throw await readApiError(response, 'Password change failed');
}

export async function getDashboardSummary(): Promise<DashboardSummary> {
  const response = await apiFetch(`${getApiBaseUrl()}/dashboard/summary`);
  if (!response.ok) throw await readApiError(response, 'Could not load dashboard data');
  return toCamelCase(await response.json());
}

export async function getNotifications(): Promise<ApiNotification[]> {
  const response = await apiFetch(`${getApiBaseUrl()}/notifications?limit=30`);
  if (!response.ok) throw await readApiError(response, 'Could not load notifications');
  return toCamelCase(await response.json());
}

export async function markNotificationRead(id: string): Promise<void> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/notifications/${encodeURIComponent(id)}/read`,
    { method: 'POST' }
  );
  if (!response.ok) throw await readApiError(response, 'Could not update notification');
}

export async function markAllNotificationsRead(): Promise<void> {
  const response = await apiFetch(`${getApiBaseUrl()}/notifications/read-all`, { method: 'POST' });
  if (!response.ok) throw await readApiError(response, 'Could not update notifications');
}

export async function getAccountHistory(limit = 100): Promise<Array<Record<string, unknown>>> {
  const response = await apiFetch(`${getApiBaseUrl()}/account/history?limit=${limit}`);
  if (!response.ok) throw await readApiError(response, 'Could not load account history');
  const data: unknown = await response.json();
  return Array.isArray(data) ? data.map(toCamelCase) : [];
}

export async function getDatasetHistory(datasetId: string): Promise<Array<Record<string, unknown>>> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/history`
  );
  if (!response.ok) throw await readApiError(response, 'Could not load dataset history');
  const data: unknown = await response.json();
  return Array.isArray(data) ? data.map(toCamelCase) : [];
}

export async function getDatasetHistoryPage(
  datasetId: string,
  filters: {
    skip?: number;
    limit?: number;
    eventType?: string;
    status?: string;
    startDate?: string;
    endDate?: string;
    search?: string;
  } = {}
): Promise<DatasetHistoryPage> {
  const query = new URLSearchParams();
  if (filters.skip !== undefined) query.set('skip', String(filters.skip));
  if (filters.limit !== undefined) query.set('limit', String(filters.limit));
  if (filters.eventType) query.set('event_type', filters.eventType);
  if (filters.status) query.set('status', filters.status);
  if (filters.startDate) query.set('start_date', filters.startDate);
  if (filters.endDate) query.set('end_date', filters.endDate);
  if (filters.search?.trim()) query.set('search', filters.search.trim());

  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/history/page?${query.toString()}`
  );
  if (!response.ok) throw await readApiError(response, 'Could not load dataset history');
  const raw: unknown = await response.json();
  if (!isRecord(raw) || !Array.isArray(raw.items)) {
    throw new Error('Invalid dataset history page response');
  }
  const items: DatasetHistoryItem[] = raw.items.map((item: unknown) => {
    if (!isRecord(item)) throw new Error('Invalid dataset history item');
    const mapped = toCamelCase(item);
    return {
      id: String(mapped.id ?? ''),
      eventType: String(mapped.eventType ?? ''),
      outcome: String(mapped.outcome ?? ''),
      details: isRecord(item.details) ? item.details : null,
      createdAt: String(mapped.createdAt ?? ''),
      completedAt: typeof mapped.completedAt === 'string' ? mapped.completedAt : null,
      datasetId: String(mapped.datasetId ?? ''),
      datasetName: String(mapped.datasetName ?? ''),
      findingId: typeof mapped.findingId === 'string' ? mapped.findingId : null,
      operationId: typeof mapped.operationId === 'string' ? mapped.operationId : null,
      userId: typeof mapped.userId === 'string' ? mapped.userId : null,
      failureReason: typeof mapped.failureReason === 'string' ? mapped.failureReason : null,
    };
  });
  return {
    items,
    total: typeof raw.total === 'number' ? raw.total : 0,
    skip: typeof raw.skip === 'number' ? raw.skip : 0,
    limit: typeof raw.limit === 'number' ? raw.limit : 25,
  };
}

export async function changePassword(
  currentPassword: string,
  newPassword: string
): Promise<void> {
  await changePasswordApi(currentPassword, newPassword);
}

const isRecord = (value: unknown): value is Record<string, unknown> =>
  value !== null && typeof value === 'object' && !Array.isArray(value);

const requireString = (finding: Record<string, unknown>, field: string): string => {
  const value = finding[field];
  if (typeof value !== 'string') {
    throw new Error(`Invalid finding response: expected "${field}" to be a string`);
  }
  return value;
};

export function mapPersistedFinding(value: unknown): PersistedFinding {
  if (!isRecord(value)) {
    throw new Error('Invalid finding response: expected an object');
  }

  return {
    id: requireString(value, 'id'),
    datasetId: requireString(value, 'dataset_id'),
    findingType: requireString(value, 'finding_type'),
    severity: requireString(value, 'severity'),
    status: requireString(value, 'status'),
    description: requireString(value, 'description'),
    evidence: isRecord(value.evidence) ? value.evidence : null,
    createdAt: typeof value.created_at === 'string' ? value.created_at : null,
  };
}

export function getFindingTypeLabel(findingType: string): string {
  const labels: Record<string, string> = {
    exact_duplicate: 'Exact duplicate',
    entity_overlap: 'Entity overlap',
    target_leakage: 'Target leakage',
    temporal_leakage: 'Temporal leakage',
    train_test_contamination: 'Train/test contamination',
  };
  return labels[findingType] ?? `Unknown finding type (${findingType})`;
}

export function summarizeFindings(
  findings: PersistedFinding[]
): FindingCategorySummary[] {
  const counts = new Map<string, number>();
  for (const finding of findings) {
    counts.set(finding.findingType, (counts.get(finding.findingType) ?? 0) + 1);
  }

  return Array.from(counts, ([findingType, findingsCount]) => ({
    findingType,
    label: getFindingTypeLabel(findingType),
    findingsCount,
  }));
}

// ==========================================
// DATASET OPERATIONS
// ==========================================

export async function getDatasets(): Promise<Dataset[]> {
  const res = await apiFetch(`${getApiBaseUrl()}/datasets`);
  if (!res.ok) {
    throw new Error(`Failed to fetch datasets: ${res.status}`);
  }
  const data = await res.json();
  if (!Array.isArray(data)) {
    throw new Error('Expected an array of datasets from the API');
  }
  return data.map(toCamelCase);
}

export async function getDatasetById(id: string): Promise<Dataset | null> {
  const res = await apiFetch(`${getApiBaseUrl()}/datasets/${encodeURIComponent(id)}`);
  if (res.status === 404) {
    return null;
  }
  if (!res.ok) {
    throw new Error(`Failed to fetch dataset: ${res.status}`);
  }
  const data = await res.json();
  return toCamelCase(data);
}

export interface DatasetProfilingResult {
  datasetId: string;
  datasetName: string;
  sourceFileSha256: string;
  generatedAt: string;
  profile: NonNullable<Dataset['profile']>;
}

function mapDatasetProfilingResult(raw: unknown): DatasetProfilingResult {
  if (!isRecord(raw) || !isRecord(raw.profile)) {
    throw new Error('Invalid dataset profiling response');
  }
  const mapped = toCamelCase(raw);
  const rawProfile = raw.profile as Record<string, unknown>;
  const profile = mapped.profile as NonNullable<Dataset['profile']>;
  // `dtypes` is an object indexed by caller-provided column names; preserve
  // those keys instead of applying API field-name conversion to them.
  if (isRecord(rawProfile.dtypes)) {
    (profile as Record<string, unknown>).dtypes = rawProfile.dtypes;
  }
  if (
    typeof mapped.datasetId !== 'string' ||
    typeof mapped.datasetName !== 'string' ||
    typeof mapped.sourceFileSha256 !== 'string' ||
    typeof mapped.generatedAt !== 'string' ||
    !Array.isArray(profile.columnProfiles)
  ) {
    throw new Error('Invalid dataset profiling response fields');
  }
  return {
    datasetId: mapped.datasetId,
    datasetName: mapped.datasetName,
    sourceFileSha256: mapped.sourceFileSha256,
    generatedAt: mapped.generatedAt,
    profile,
  };
}

export async function getDatasetProfiling(datasetId: string): Promise<DatasetProfilingResult> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/profiling`
  );
  if (!response.ok) throw await readApiError(response, 'Could not load detailed dataset profiling');
  return mapDatasetProfilingResult(await response.json());
}

export async function refreshDatasetProfiling(datasetId: string): Promise<DatasetProfilingResult> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/profiling`,
    { method: 'POST' }
  );
  if (!response.ok) throw await readApiError(response, 'Could not refresh dataset profiling');
  return mapDatasetProfilingResult(await response.json());
}

export function getSupportedUploadDetails(
  fileName: string
): { type: 'tabular' | 'computer-vision'; format: 'CSV' | 'XLSX' | 'ZIP' } | null {
  const extension = fileName.includes('.') ? fileName.split('.').pop()?.toLowerCase() : undefined;
  if (extension === 'csv') return { type: 'tabular', format: 'CSV' };
  if (extension === 'xlsx') return { type: 'tabular', format: 'XLSX' };
  if (extension === 'zip') return { type: 'computer-vision', format: 'ZIP' };
  return null;
}

export async function uploadDataset(payload: {
  name: string;
  type: 'tabular' | 'computer-vision';
  format: 'CSV' | 'XLSX' | 'ZIP';
  description: string;
  file: File;
}): Promise<Dataset> {
  const formData = new FormData();
  formData.append('name', payload.name);
  formData.append('type', payload.type);
  formData.append('format', payload.format);
  formData.append('description', payload.description);
  formData.append('file', payload.file);

  const res = await apiFetch(`${getApiBaseUrl()}/datasets`, {
    method: 'POST',
    body: formData,
  });
  if (!res.ok) {
    throw new Error(`Failed to upload dataset: ${res.statusText}`);
  }
  const data = await res.json();
  return toCamelCase(data);
}

export async function deleteDataset(id: string): Promise<boolean> {
  const res = await apiFetch(`${getApiBaseUrl()}/datasets/${encodeURIComponent(id)}`, {
    method: 'DELETE',
  });
  if (!res.ok) {
    throw new Error(`Failed to delete dataset: ${res.statusText}`);
  }
  // Backend returns 204 No Content on success; treat any 2xx as success.
  return true;
}

// ==========================================
// ANALYSIS OPERATIONS
// ==========================================

export interface LeakageAnalysisOptions {
  entityColumn?: string;
  entityColumns?: string[];
  duplicateExclusionColumns?: string[];
  contaminationKeyColumns?: string[];
  splitColumn?: string;
  targetColumn?: string;
  timeColumn?: string;
  temporalObjective?: 'future_prediction' | 'randomized_holdout';
  splitStrategy?: 'existing' | 'generated' | 'none';
  splitOperationId?: string;
  configurationConfirmed?: boolean;
}

type DetectorStageStatus = AnalysisStage['status'];

export function buildAnalysisStages(
  typeCounts: Record<string, number>,
  options: LeakageAnalysisOptions = {},
  execution: 'not_started' | 'running' | 'completed' | 'failed' = 'not_started'
): AnalysisStage[] {
  const hasEntity = Boolean(options.entityColumns?.length || options.entityColumn);
  const hasSplit = options.splitStrategy === 'none'
    ? false
    : Boolean(options.splitColumn || (options.splitStrategy === 'generated' && options.splitOperationId));
  const hasTime = Boolean(options.timeColumn);
  const noSplit = options.splitStrategy === 'none';
  const randomizedTemporalHoldout =
    options.temporalObjective === 'randomized_holdout' && hasTime && hasSplit;
  const detectorStages: Array<{
    id: number;
    name: string;
    findingType?: string;
    requested: boolean;
    needsConfiguration?: boolean;
    skipped?: boolean;
    requirement: string;
  }> = [
    {
      id: 1,
      name: 'Dataset Profiling',
      requested: false,
      skipped: true,
      requirement: 'Profiling is not part of the leakage-analysis request.'
    },
    {
      id: 2,
      name: 'Exact Duplicate Detection',
      findingType: 'exact_duplicate',
      requested: true,
      requirement: 'Runs for every leakage-analysis request.'
    },
    {
      id: 3,
      name: 'Entity Overlap',
      findingType: 'entity_overlap',
      requested: hasEntity && hasSplit,
      needsConfiguration: hasEntity && !hasSplit && !noSplit,
      skipped: noSplit,
      requirement: 'Select both an entity/identifier column and a split column.'
    },
    {
      id: 4,
      name: 'Target Leakage',
      findingType: 'target_leakage',
      requested: Boolean(options.targetColumn),
      requirement: 'Select a target column to run this detector.'
    },
    {
      id: 5,
      name: 'Temporal Leakage',
      findingType: 'temporal_leakage',
      requested: hasTime && hasSplit,
      needsConfiguration: hasTime && !hasSplit && !noSplit,
      skipped: noSplit,
      requirement: 'Select both a timestamp/time column and a split column.'
    },
    {
      id: 6,
      name: 'Train/Test Contamination',
      findingType: 'train_test_contamination',
      requested: hasSplit,
      skipped: noSplit,
      requirement: 'Select a split column to run this detector.'
    },
    {
      id: 7,
      name: 'Distribution Analysis',
      requested: false,
      skipped: true,
      requirement: 'No distribution-analysis detector is called by this endpoint.'
    },
    {
      id: 8,
      name: 'Report Generation',
      requested: false,
      skipped: true,
      requirement: 'This endpoint does not generate a report.'
    }
  ];

  return detectorStages.map((stage) => {
    let status: DetectorStageStatus;
    if (stage.skipped || (stage.id === 5 && randomizedTemporalHoldout)) {
      status = 'skipped';
    } else if (stage.needsConfiguration) {
      status = 'needs_configuration';
    } else if (!stage.requested) {
      status = 'not_run';
    } else if (execution === 'running') {
      status = 'running';
    } else if (execution === 'failed') {
      status = 'failed';
    } else if (execution === 'completed') {
      status = 'completed';
    } else {
      status = 'not_run';
    }

    const findingsCount =
      status === 'completed' && stage.findingType
        ? typeCounts[stage.findingType] ?? 0
        : undefined;

    return {
      id: stage.id,
      name: stage.name,
      status,
      ...(stage.findingType ? { findingType: stage.findingType } : {}),
      ...(findingsCount !== undefined ? { findingsCount } : {}),
      description:
        status === 'completed'
          ? `${stage.requirement} The backend request completed successfully.`
          : stage.skipped && noSplit
            ? `${stage.requirement} Not evaluated because no split strategy was selected.`
            : stage.id === 5 && randomizedTemporalHoldout
              ? 'Temporal range ordering is not interpreted as leakage for a randomized-holdout objective.'
            : stage.requirement
    };
  });
}

export async function runDatasetAnalysis(
  datasetId: string,
  optionsOrProgress: LeakageAnalysisOptions | ((stageIndex: number, stageName: string) => void) = {},
  onProgress?: (stageIndex: number, stageName: string) => void
): Promise<AnalysisResult> {
  // Retain compatibility with the previous callback-as-second-argument form.
  const options = typeof optionsOrProgress === 'function' ? {} : optionsOrProgress;
  const reportProgress = typeof optionsOrProgress === 'function' ? optionsOrProgress : onProgress;

  // Build request body matching backend LeakageAnalysisRequest model.
  // Use toSnakeCase for proper camelCase -> snake_case conversion.
  const requestBody: Record<string, unknown> = {};
  if (options.splitColumn) requestBody.split_column = options.splitColumn;
  if (options.splitStrategy) requestBody.split_strategy = options.splitStrategy;
  if (options.splitOperationId) requestBody.split_operation_id = options.splitOperationId;
  if (options.configurationConfirmed) requestBody.configuration_confirmed = true;
  if (options.targetColumn) requestBody.target_column = options.targetColumn;
  if (options.duplicateExclusionColumns?.length) {
    requestBody.duplicate_exclusion_columns = options.duplicateExclusionColumns;
  }
  if (options.contaminationKeyColumns?.length) {
    requestBody.contamination_key_columns = options.contaminationKeyColumns;
  }
  const hasResolvedSplit = Boolean(
    options.splitColumn
    || (options.splitStrategy === 'generated' && options.splitOperationId)
  );
  const entityColumns = options.entityColumns?.length
    ? options.entityColumns
    : options.entityColumn ? [options.entityColumn] : [];
  const canPersistSplitDependentConfiguration =
    hasResolvedSplit || options.splitStrategy === 'none';
  if (entityColumns.length > 1 && canPersistSplitDependentConfiguration) {
    requestBody.entity_columns = entityColumns;
  } else if (entityColumns.length === 1 && canPersistSplitDependentConfiguration) {
    requestBody.entity_column = entityColumns[0];
  }
  if (options.timeColumn && canPersistSplitDependentConfiguration) {
    requestBody.time_column = options.timeColumn;
  }
  if (options.timeColumn && options.temporalObjective) {
    requestBody.temporal_objective = options.temporalObjective;
  }

  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/analyze/leakage`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(toSnakeCase(requestBody)),
    }
  );
  if (!response.ok) {
    let detail = '';
    try {
      const errorBody: unknown = await response.json();
      if (isRecord(errorBody) && typeof errorBody.detail === 'string') {
        detail = `: ${errorBody.detail}`;
      }
    } catch {
      // Keep the HTTP status as the useful fallback when the body is not JSON.
    }
    throw new Error(`Leakage analysis failed (${response.status})${detail}`);
  }

  const data: unknown = await response.json();
  if (!isRecord(data) || !Array.isArray(data.findings)) {
    throw new Error('Invalid leakage analysis response: expected a findings array');
  }

  const findings = data.findings.map(mapPersistedFinding);
  const typeCounts: Record<string, number> = {};
  for (const finding of findings) {
    typeCounts[finding.findingType] = (typeCounts[finding.findingType] ?? 0) + 1;
  }

  const backendStrategy =
    data.split_strategy === 'existing' ||
    data.split_strategy === 'generated' ||
    data.split_strategy === 'none'
      ? data.split_strategy
      : null;
  const requestedStrategy = options.splitStrategy ?? (options.splitColumn ? 'existing' : undefined);
  if (options.splitStrategy === 'generated' && !backendStrategy) {
    throw new Error('Invalid leakage analysis response: backend did not return the resolved split strategy');
  }
  if (requestedStrategy && backendStrategy && backendStrategy !== requestedStrategy) {
    throw new Error(
      `Analysis split strategy mismatch: requested ${requestedStrategy}, backend resolved ${backendStrategy}`
    );
  }
  const responseStrategy =
    backendStrategy ?? requestedStrategy ?? (options.splitColumn ? 'existing' : 'none');
  const splitConfiguration = isRecord(data.split_configuration)
    ? data.split_configuration
    : {};
  if (
    responseStrategy === 'generated'
    && options.splitOperationId
    && splitConfiguration.split_operation_id !== options.splitOperationId
  ) {
    throw new Error(
      'Analysis split operation mismatch: the backend did not confirm the selected generated split'
    );
  }
  const skippedDetectors = Array.isArray(data.skipped_detectors)
    ? data.skipped_detectors.filter((item): item is string => typeof item === 'string')
    : [];
  const backendProvidedAnalysisConfiguration = isRecord(data.analysis_configuration);
  const analysisConfiguration = isRecord(data.analysis_configuration)
    ? data.analysis_configuration
    : {};
  const requestedConfigurationFields: Array<[string, unknown]> = [];
  if (options.targetColumn) {
    requestedConfigurationFields.push(['target_column', options.targetColumn]);
  }
  if (options.timeColumn) {
    requestedConfigurationFields.push(['time_column', options.timeColumn]);
    if (options.temporalObjective) {
      requestedConfigurationFields.push([
        'temporal_objective',
        options.temporalObjective,
      ]);
    }
  }
  if (options.splitStrategy === 'existing' && options.splitColumn) {
    requestedConfigurationFields.push(['split_column', options.splitColumn]);
  }
  if (options.entityColumns?.length) {
    requestedConfigurationFields.push(['entity_columns', options.entityColumns]);
  }
  if (options.contaminationKeyColumns?.length) {
    requestedConfigurationFields.push([
      'contamination_key_columns',
      options.contaminationKeyColumns,
    ]);
  }
  if (backendProvidedAnalysisConfiguration) {
    for (const [field, requestedValue] of requestedConfigurationFields) {
      if (
        analysisConfiguration[field] === undefined
        || JSON.stringify(analysisConfiguration[field]) !== JSON.stringify(requestedValue)
      ) {
        throw new Error(
          `Analysis configuration mismatch: the backend did not confirm ${field}`
        );
      }
    }
  }
  const detectorApplicability = isRecord(data.detector_applicability)
    ? data.detector_applicability
    : {};
  const resolvedOptions = { ...options, splitStrategy: responseStrategy };
  const stages = buildAnalysisStages(typeCounts, resolvedOptions, 'completed');
  const stageToDetector: Record<number, string> = {
    3: 'entity_overlap',
    4: 'target_leakage',
    5: 'temporal_leakage',
    6: 'train_test_contamination',
  };
  for (const [index, stage] of stages.entries()) {
    const detector = stageToDetector[stage.id];
    const applicability = detector ? detectorApplicability[detector] : undefined;
    if (isRecord(applicability) && typeof applicability.status === 'string') {
      const reason = typeof applicability.reason === 'string'
        ? applicability.reason
        : '';
      if (applicability.status === 'skipped') {
        stage.status = 'skipped';
        if (reason) stage.description = reason;
      } else if (applicability.status === 'requires_configuration') {
        stage.status = 'needs_configuration';
        if (reason) stage.description = reason;
      } else if (applicability.status === 'review_required') {
        stage.status = 'review_required';
        if (stage.findingType) {
          stage.findingsCount = typeCounts[stage.findingType] ?? 0;
        }
        stage.description = reason || 'Detector completed with data that requires review.';
      } else if (applicability.status === 'evaluated') {
        stage.status = 'completed';
      } else if (applicability.status === 'failed') {
        stage.status = 'failed';
        if (reason) stage.description = reason;
      }
    } else if (detector && skippedDetectors.includes(detector)) {
      stage.status = 'skipped';
    }
    if (stage.status === 'completed') reportProgress?.(index, stage.name);
  }

  return {
    id: `ans-${Date.now().toString(36)}`,
    datasetId,
    timestamp: new Date().toISOString(),
    stages,
    findings,
    summary: {
      totalFindings: findings.length,
      duplicateFindings: typeCounts.exact_duplicate ?? 0,
    },
    splitStrategy: responseStrategy,
    splitConfiguration,
    skippedDetectors,
    splitExplanation:
      typeof data.split_explanation === 'string' ? data.split_explanation : null,
    analysisConfiguration,
    detectorApplicability,
  };
}

export async function generateDatasetSplit(
  datasetId: string,
  configuration: {
    testRatio: number;
    randomSeed: number;
    groupColumns?: string[];
  }
): Promise<SplitGenerationOperation> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/split-strategies/generate`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        test_ratio: configuration.testRatio,
        random_seed: configuration.randomSeed,
        ...(configuration.groupColumns?.length
          ? { group_columns: configuration.groupColumns }
          : {}),
      }),
    }
  );
  if (!response.ok) {
    let detail = '';
    try {
      const body: unknown = await response.json();
      if (isRecord(body) && typeof body.detail === 'string') detail = `: ${body.detail}`;
    } catch {
      // Use HTTP status when the error response is not JSON.
    }
    throw new Error(`Split generation failed (${response.status})${detail}`);
  }
  const data: unknown = await response.json();
  if (!isRecord(data) || typeof data.id !== 'string' || typeof data.output_filename !== 'string') {
    throw new Error('Invalid split generation response');
  }
  return toCamelCase(data) as SplitGenerationOperation;
}

// ==========================================
// REMAINING FUNCTIONS (UNCHANGED)
// ==========================================

export async function getCategoryOverviews(
  datasetId: string
): Promise<FindingCategorySummary[]> {
  return summarizeFindings(await getFindings(datasetId));
}

export async function getFindings(datasetId: string): Promise<PersistedFinding[]> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/findings`
  );
  if (!response.ok) {
    throw new Error(`Failed to fetch findings: ${response.status}`);
  }

  const data: unknown = await response.json();
  if (!Array.isArray(data)) {
    throw new Error('Invalid findings response: expected an array');
  }
  return data.map(mapPersistedFinding);
}

export async function getFindingsPage(
  datasetId: string,
  filters: FindingPageFilters = {}
): Promise<DatasetFindingPage> {
  const query = new URLSearchParams();
  if (filters.skip !== undefined) query.set('skip', String(filters.skip));
  if (filters.limit !== undefined) query.set('limit', String(filters.limit));
  if (filters.search?.trim()) query.set('search', filters.search.trim());
  if (filters.findingType) query.set('finding_type', filters.findingType);
  if (filters.severity) query.set('severity', filters.severity);
  if (filters.status) query.set('status', filters.status);

  const suffix = query.size ? `?${query.toString()}` : '';
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/findings/page${suffix}`
  );
  if (!response.ok) {
    throw new Error(`Failed to fetch findings page: ${response.status}`);
  }
  const raw: unknown = await response.json();
  if (!isRecord(raw) || !Array.isArray(raw.items)) {
    throw new Error('Invalid findings page response');
  }
  const mapCounts = (value: unknown): DatasetFindingPage['datasetSummary'] => {
    if (!isRecord(value)) throw new Error('Invalid findings summary response');
    const statusCounts = value.status_counts;
    const detectorCounts = value.detector_counts;
    if (!isRecord(statusCounts) || !isRecord(detectorCounts)) {
      throw new Error('Invalid findings summary count maps');
    }
    const requiredCount = (field: string): number => {
      const count = value[field];
      if (typeof count !== 'number' || !Number.isFinite(count) || count < 0) {
        throw new Error(`Invalid findings summary field: ${field}`);
      }
      return count;
    };
    const countMap = (source: Record<string, unknown>) =>
      Object.fromEntries(
        Object.entries(source).filter((entry): entry is [string, number] =>
          typeof entry[1] === 'number' && Number.isFinite(entry[1]) && entry[1] >= 0
        )
      );
    return {
      total: requiredCount('total'),
      open: requiredCount('open'),
      resolved: requiredCount('resolved'),
      low: requiredCount('low'),
      medium: requiredCount('medium'),
      high: requiredCount('high'),
      otherSeverity: requiredCount('other_severity'),
      statusCounts: countMap(statusCounts),
      detectorCounts: countMap(detectorCounts),
    };
  };
  const datasetSummary = mapCounts(raw.dataset_summary);
  return {
    items: raw.items.map(mapPersistedFinding),
    total: typeof raw.total === 'number' ? raw.total : 0,
    skip: typeof raw.skip === 'number' ? raw.skip : 0,
    limit: typeof raw.limit === 'number' ? raw.limit : 25,
    datasetSummary,
    matchingSummary: mapCounts(raw.matching_summary),
    ...(isRecord(raw.detector_summary)
      ? { detectorSummary: mapCounts(raw.detector_summary) }
      : {}),
  };
}

export async function getColumnRecommendations(
  datasetId: string
): Promise<ColumnRecommendationsResponse> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/column-recommendations`
  );
  if (!response.ok) {
    throw await readApiError(response, 'Could not load column recommendations');
  }
  const raw: unknown = await response.json();
  if (!isRecord(raw) || !isRecord(raw.roles)) {
    throw new Error('Invalid column recommendations response');
  }
  const mapped = toCamelCase(raw) as ColumnRecommendationsResponse;
  const requiredRoles = ['target', 'entity', 'split', 'timestamp'] as const;
  if (requiredRoles.some((role) => !isRecord(mapped.roles[role]))) {
    throw new Error('Column recommendations response is missing a detector role');
  }
  return mapped;
}

export async function getFindingById(findingId: string): Promise<PersistedFinding | null> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/findings/${encodeURIComponent(findingId)}`
  );
  if (response.status === 404) {
    return null;
  }
  if (!response.ok) {
    throw new Error(`Failed to fetch finding: ${response.status}`);
  }

  return mapPersistedFinding(await response.json());
}

// ==========================================
// REPAIR & QUARANTINE OPERATIONS
// ==========================================

function requiredOperationString(
  value: Record<string, unknown>,
  keys: string[],
  fieldLabel: string
): string {
  for (const key of keys) {
    if (typeof value[key] === 'string') {
      return value[key] as string;
    }
  }
  throw new Error(`Invalid operation response: expected "${fieldLabel}" to be a string`);
}

function optionalOperationValue(
  value: Record<string, unknown>,
  keys: string[],
  fieldLabel: string,
  isValid: (candidate: unknown) => boolean
): unknown {
  for (const key of keys) {
    if (key in value) {
      const candidate = value[key];
      if (!isValid(candidate)) {
        throw new Error(`Invalid operation response: "${fieldLabel}" has an unexpected value`);
      }
      return candidate;
    }
  }
  return undefined;
}

function mapCombinedRepairMetadata(value: unknown): CombinedRepairMetadata | null {
  if (value === null) return null;
  if (!isRecord(value)) {
    throw new Error('Invalid operation response: operation_metadata must be an object or null');
  }

  const stringArray = (candidate: unknown, field: string): string[] => {
    if (!Array.isArray(candidate) || !candidate.every((item) => typeof item === 'string')) {
      throw new Error(`Invalid operation response: operation_metadata.${field} must be a string array`);
    }
    return candidate;
  };
  const count = (candidate: unknown, field: string): number => {
    if (typeof candidate !== 'number' || !Number.isInteger(candidate) || candidate < 0) {
      throw new Error(`Invalid operation response: operation_metadata.${field} must be a non-negative integer`);
    }
    return candidate;
  };
  const optionalStringArray = (field: string): string[] | undefined => {
    if (value[field] === undefined || value[field] === null) return undefined;
    return stringArray(value[field], field);
  };
  const optionalCount = (field: string): number | undefined => {
    if (value[field] === undefined || value[field] === null) return undefined;
    return count(value[field], field);
  };
  const rawSkippedFindings = Array.isArray(value.skipped_findings)
    ? value.skipped_findings
    : [];
  const skippedFindings = rawSkippedFindings.map((item) => {
    if (
      !isRecord(item) ||
      typeof item.finding_id !== 'string' ||
      typeof item.reason !== 'string'
    ) {
      throw new Error('Invalid operation response: skipped finding metadata is malformed');
    }
    return { findingId: item.finding_id, reason: item.reason };
  });
  const selectedFindingIds = optionalStringArray('selected_finding_ids');
  const appliedFindingIds = optionalStringArray('applied_finding_ids');
  const originalRowCount = optionalCount('original_row_count');
  const finalRowCount = optionalCount('final_row_count');
  const duplicateRowsRemoved = optionalCount('duplicate_rows_removed');

  return {
    ...(selectedFindingIds !== undefined ? { selectedFindingIds } : {}),
    ...(appliedFindingIds !== undefined ? { appliedFindingIds } : {}),
    skippedFindings,
    skippedFindingsRecorded:
      typeof value.skipped_findings_recorded === 'boolean'
        ? value.skipped_findings_recorded
        : Array.isArray(value.skipped_findings),
    ...(originalRowCount !== undefined ? { originalRowCount } : {}),
    ...(finalRowCount !== undefined ? { finalRowCount } : {}),
    ...(duplicateRowsRemoved !== undefined ? { duplicateRowsRemoved } : {}),
    ...(Array.isArray(value.evidence_reference_finding_ids)
      ? { evidenceReferenceFindingIds: stringArray(value.evidence_reference_finding_ids, 'evidence_reference_finding_ids') }
      : {}),
    ...(typeof value.repair_strategy === 'string'
      ? { repairStrategy: value.repair_strategy }
      : {}),
    ...(typeof value.verification_status === 'string'
      ? { verificationStatus: value.verification_status }
      : {}),
    ...(isRecord(value.verification)
      ? { verification: value.verification }
      : {}),
  };
}

export function mapDatasetOperationRecord(value: unknown): DatasetOperationRecord {
  if (!isRecord(value)) {
    throw new Error('Invalid operation response: expected an object');
  }

  const operationType = requiredOperationString(value, ['operation_type'], 'operation_type');
  const idKeys =
    operationType === 'repair'
      ? ['repair_id', 'id', 'quarantine_id']
      : operationType === 'quarantine'
        ? ['quarantine_id', 'id', 'repair_id']
        : ['id', 'repair_id', 'quarantine_id'];
  const record: DatasetOperationRecord = {
    id: requiredOperationString(value, idKeys, 'id'),
    datasetId: requiredOperationString(value, ['dataset_id'], 'dataset_id'),
    operationType,
    status: requiredOperationString(value, ['status'], 'status'),
  };

  const optionalFields: Array<[keyof DatasetOperationRecord, string[], string, (candidate: unknown) => boolean]> = [
    ['findingId', ['finding_id'], 'finding_id', (candidate) => candidate === null || typeof candidate === 'string'],
    ['inputFile', ['input_file'], 'input_file', (candidate) => candidate === null || typeof candidate === 'string'],
    ['inputFileSha256', ['input_file_sha256'], 'input_file_sha256', (candidate) => candidate === null || typeof candidate === 'string'],
    ['outputFilename', ['output_filename', 'output_file'], 'output_filename', (candidate) => candidate === null || typeof candidate === 'string'],
    ['outputFileSha256', ['output_file_sha256'], 'output_file_sha256', (candidate) => candidate === null || typeof candidate === 'string'],
    ['affectedRows', ['affected_rows'], 'affected_rows', (candidate) => candidate === null || (typeof candidate === 'number' && Number.isFinite(candidate))],
    ['createdAt', ['created_at'], 'created_at', (candidate) => candidate === null || typeof candidate === 'string'],
    ['completedAt', ['completed_at'], 'completed_at', (candidate) => candidate === null || typeof candidate === 'string'],
  ];

  for (const [field, keys, fieldLabel, isValid] of optionalFields) {
    const mappedValue = optionalOperationValue(value, keys, fieldLabel, isValid);
    if (mappedValue !== undefined) {
      // The field list above validates each value against its corresponding interface property.
      (record as unknown as Record<string, unknown>)[field] = mappedValue;
    }
  }

  if ('operation_metadata' in value) {
    record.operationMetadata = mapCombinedRepairMetadata(value.operation_metadata);
  }

  return record;
}

export async function getDatasetOperationHistory(
  datasetId: string
): Promise<DatasetOperationRecord[]> {
  // This existing route returns RepairRecord history for the dataset, including
  // both repair and quarantine operation types.
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/repairs`
  );
  if (!response.ok) {
    throw new Error(`Failed to fetch operation history: ${response.status}`);
  }

  const data: unknown = await response.json();
  if (!Array.isArray(data)) {
    throw new Error('Invalid operation history response: expected an array');
  }
  return data.map(mapDatasetOperationRecord);
}

function mapRemediationPlanRecord(value: unknown): RemediationPlanRecord {
  if (!isRecord(value)) throw new Error('Invalid remediation-plan response');
  const mapped = toCamelCase(value) as Partial<RemediationPlanRecord>;
  if (
    typeof mapped.id !== 'string' ||
    typeof mapped.datasetId !== 'string' ||
    typeof mapped.operationType !== 'string' ||
    typeof mapped.status !== 'string' ||
    !isRecord(mapped.plan) ||
    typeof mapped.plan.planId !== 'string' ||
    typeof mapped.plan.previewDigest !== 'string' ||
    typeof mapped.plan.originalFileSha256 !== 'string' ||
    typeof mapped.plan.originalRowCount !== 'number' ||
    typeof mapped.plan.expectedFinalRowCount !== 'number' ||
    !Array.isArray(mapped.plan.actions) ||
    !Array.isArray(mapped.plan.affectedSourceRowPositionsPreview) ||
    !Array.isArray(mapped.plan.selectedFindingIdsPreview) ||
    !Array.isArray(mapped.plan.skippedFindings)
  ) {
    throw new Error('Invalid remediation-plan response fields');
  }
  return mapped as RemediationPlanRecord;
}

export async function previewRemediationPlan(
  datasetId: string,
  actions: RemediationActionRequest[],
  sourceOperationId?: string | null
): Promise<RemediationPlanRecord> {
  if (!actions.length) throw new Error('Select at least one remediation action.');
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/remediation-plans/preview`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        actions,
        ...(sourceOperationId ? { source_operation_id: sourceOperationId } : {}),
      }),
    }
  );
  if (!response.ok) {
    throw await readApiError(response, 'Could not create remediation preview');
  }
  return mapRemediationPlanRecord(await response.json());
}

export async function executeRemediationPlan(
  datasetId: string,
  planId: string,
  previewToken: string,
  confirmed: boolean
): Promise<RemediationPlanRecord> {
  if (!previewToken.trim() || confirmed !== true) {
    throw new Error('A current preview token and explicit confirmation are required.');
  }
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/remediation-plans/${encodeURIComponent(planId)}/execute`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ preview_token: previewToken, confirmed }),
    }
  );
  if (!response.ok) {
    throw await readApiError(response, 'Could not execute confirmed remediation');
  }
  return mapRemediationPlanRecord(await response.json());
}

export async function cancelRemediationPlan(
  datasetId: string,
  planId: string,
  reason?: string
): Promise<RemediationPlanRecord> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/remediation-plans/${encodeURIComponent(planId)}/cancel`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ reason: reason ?? null }),
    }
  );
  if (!response.ok) {
    throw await readApiError(response, 'Could not cancel remediation preview');
  }
  return mapRemediationPlanRecord(await response.json());
}

export async function getRemediationPlans(
  datasetId: string,
  options: { skip?: number; limit?: number } = {}
): Promise<RemediationPlanPage> {
  const query = new URLSearchParams();
  if (options.skip !== undefined) query.set('skip', String(options.skip));
  if (options.limit !== undefined) query.set('limit', String(options.limit));
  const suffix = query.size ? `?${query.toString()}` : '';
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/remediation-plans${suffix}`
  );
  if (!response.ok) throw await readApiError(response, 'Could not load remediation history');
  const raw: unknown = await response.json();
  if (!isRecord(raw) || !Array.isArray(raw.items)) {
    throw new Error('Invalid remediation-plan history response');
  }
  const mapped = toCamelCase(raw) as RemediationPlanPage;
  return { ...mapped, items: raw.items.map(mapRemediationPlanRecord) };
}

export async function previewTrainOnlyImputation(
  datasetId: string,
  request: ImputationRequest
): Promise<ImputationPreview> {
  if (!request.splitColumn.trim() || !request.trainingPartition.trim() || request.columns.length === 0) {
    throw new Error('Choose a validated training split and at least one missing-value strategy.');
  }
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/preprocessing/imputation/preview`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        split_column: request.splitColumn,
        training_partition: request.trainingPartition,
        ...(request.splitOperationId ? { split_operation_id: request.splitOperationId } : {}),
        columns: request.columns.map((item) => ({
          column: item.column,
          method: item.method,
          ...(item.constantValue !== undefined ? { constant_value: item.constantValue } : {}),
        })),
      }),
    }
  );
  if (!response.ok) throw await readApiError(response, 'Could not preview train-only imputation');
  const raw: unknown = await response.json();
  if (!isRecord(raw)) throw new Error('Invalid train-only imputation preview response');
  const mapped = toCamelCase(raw) as ImputationPreview;
  if (
    typeof mapped.previewToken !== 'string' ||
    typeof mapped.sourceFileSha256 !== 'string' ||
    typeof mapped.splitColumn !== 'string' ||
    typeof mapped.trainingPartition !== 'string' ||
    !Array.isArray(mapped.strategies) ||
    !isRecord(mapped.missingCountsBefore) ||
    !isRecord(mapped.missingCountsAfter) ||
    typeof mapped.expectedRowCount !== 'number' ||
    typeof mapped.expectedColumnCount !== 'number' ||
    !Array.isArray(mapped.protectedColumns)
  ) {
    throw new Error('Invalid train-only imputation preview fields');
  }
  return mapped;
}

export async function executeTrainOnlyImputation(
  datasetId: string,
  request: ImputationRequest,
  previewToken: string,
  confirmed: boolean
): Promise<ImputationOperation> {
  if (!previewToken.trim() || confirmed !== true) {
    throw new Error('A current imputation preview and explicit confirmation are required.');
  }
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/preprocessing/imputation/execute`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        split_column: request.splitColumn,
        training_partition: request.trainingPartition,
        ...(request.splitOperationId ? { split_operation_id: request.splitOperationId } : {}),
        columns: request.columns.map((item) => ({
          column: item.column,
          method: item.method,
          ...(item.constantValue !== undefined ? { constant_value: item.constantValue } : {}),
        })),
        preview_token: previewToken,
        confirmed,
      }),
    }
  );
  if (!response.ok) throw await readApiError(response, 'Could not execute confirmed imputation');
  const raw: unknown = await response.json();
  if (!isRecord(raw)) throw new Error('Invalid train-only imputation operation response');
  const mapped = toCamelCase(raw) as ImputationOperation;
  if (
    typeof mapped.id !== 'string' ||
    typeof mapped.datasetId !== 'string' ||
    mapped.operationType !== 'train_only_imputation' ||
    typeof mapped.status !== 'string' ||
    !Array.isArray(mapped.affectedColumns) ||
    !isRecord(mapped.operationMetadata)
  ) {
    throw new Error('Invalid train-only imputation operation fields');
  }
  return mapped;
}

export async function previewCombinedCleanedDataset(
  datasetId: string,
  selectedFindingIds: string[]
): Promise<CombinedRepairPreview> {
  if (selectedFindingIds.length === 0) {
    throw new Error('Select at least one eligible exact-duplicate finding.');
  }
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/repairs/combined/preview`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ selected_finding_ids: selectedFindingIds }),
    }
  );
  if (!response.ok) {
    let detail = '';
    try {
      const body: unknown = await response.json();
      if (isRecord(body) && typeof body.detail === 'string') detail = `: ${body.detail}`;
    } catch {
      // Use the HTTP status if the response is not JSON.
    }
    throw new Error(`Failed to preview combined cleaning (${response.status})${detail}`);
  }

  const body: unknown = await response.json();
  if (
    !isRecord(body) ||
    typeof body.dataset_id !== 'string' ||
    typeof body.input_file_sha256 !== 'string' ||
    !Array.isArray(body.selected_finding_ids) ||
    !Array.isArray(body.applied_finding_ids) ||
    !Array.isArray(body.skipped_findings) ||
    !['preview', 'not_eligible'].includes(String(body.status)) ||
    !(body.preview_token === null || typeof body.preview_token === 'string')
  ) {
    throw new Error('Invalid combined-cleaning preview response');
  }
  const count = (value: unknown, name: string): number => {
    if (typeof value !== 'number' || !Number.isInteger(value) || value < 0) {
      throw new Error(`Invalid combined-cleaning preview: ${name} must be a non-negative integer`);
    }
    return value;
  };
  const parseStringArray = (value: unknown, name: string): string[] => {
    if (!Array.isArray(value) || !value.every((item) => typeof item === 'string')) {
      throw new Error(`Invalid combined-cleaning preview: ${name} must be a string array`);
    }
    return value;
  };
  const parseOptionalRowIndices = (): number[] | undefined => {
    if (body.affected_row_indices_preview === undefined) return undefined;
    if (
      !Array.isArray(body.affected_row_indices_preview) ||
      !body.affected_row_indices_preview.every(
        (item) => typeof item === 'number' && Number.isInteger(item) && item >= 0
      )
    ) {
      throw new Error('Invalid combined-cleaning preview: affected row references are malformed');
    }
    return body.affected_row_indices_preview;
  };
  const parseOptionalCount = (field: string): number | undefined => {
    if (body[field] === undefined) return undefined;
    return count(body[field], field);
  };
  const parseOptionalBoolean = (field: string): boolean | undefined => {
    if (body[field] === undefined) return undefined;
    if (typeof body[field] !== 'boolean') {
      throw new Error(`Invalid combined-cleaning preview: ${field} must be a boolean`);
    }
    return body[field];
  };
  const parseOptionalDigest = (field: string): string | undefined => {
    if (body[field] === undefined) return undefined;
    if (typeof body[field] !== 'string' || !/^[a-f0-9]{64}$/i.test(body[field])) {
      throw new Error(`Invalid combined-cleaning preview: ${field} must be a SHA-256 digest`);
    }
    return body[field];
  };
  const skippedFindings = body.skipped_findings.map((item) => {
    if (!isRecord(item) || typeof item.finding_id !== 'string' || typeof item.reason !== 'string') {
      throw new Error('Invalid combined-cleaning preview: skipped finding is malformed');
    }
    return { findingId: item.finding_id, reason: item.reason };
  });
  const affectedRowIndicesPreview = parseOptionalRowIndices();
  const affectedRowIndicesCount = parseOptionalCount('affected_row_indices_count');
  const affectedRowIndicesTruncated = parseOptionalBoolean('affected_row_indices_truncated');
  const affectedRowIndicesSha256 = parseOptionalDigest('affected_row_indices_sha256');
  return {
    datasetId: body.dataset_id,
    inputFileSha256: body.input_file_sha256,
    selectedFindingIds: parseStringArray(body.selected_finding_ids, 'selected_finding_ids'),
    appliedFindingIds: parseStringArray(body.applied_finding_ids, 'applied_finding_ids'),
    skippedFindings,
    originalRowCount: count(body.original_row_count, 'original_row_count'),
    finalRowCount: count(body.final_row_count, 'final_row_count'),
    duplicateRowsRemoved: count(body.duplicate_rows_removed, 'duplicate_rows_removed'),
    ...(affectedRowIndicesPreview !== undefined ? { affectedRowIndicesPreview } : {}),
    ...(affectedRowIndicesCount !== undefined ? { affectedRowIndicesCount } : {}),
    ...(affectedRowIndicesTruncated !== undefined ? { affectedRowIndicesTruncated } : {}),
    ...(affectedRowIndicesSha256 !== undefined ? { affectedRowIndicesSha256 } : {}),
    operationType: typeof body.operation_type === 'string' ? body.operation_type : 'combined_repair_preview',
    status: body.status as CombinedRepairPreview['status'],
    previewToken: body.preview_token,
    explanation: typeof body.explanation === 'string' ? body.explanation : 'Preview explanation unavailable.',
  };
}

export async function generateCombinedCleanedDataset(
  datasetId: string,
  selectedFindingIds: string[],
  previewToken: string,
  confirmed: boolean
): Promise<DatasetOperationRecord> {
  if (selectedFindingIds.length === 0) {
    throw new Error('Select at least one eligible exact-duplicate finding.');
  }
  if (!previewToken.trim() || confirmed !== true) {
    throw new Error('A current preview token and explicit confirmation are required.');
  }

  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/repairs/combined`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        selected_finding_ids: selectedFindingIds,
        preview_token: previewToken,
        confirmed,
      }),
    }
  );
  if (!response.ok) {
    let detail = '';
    try {
      const errorBody: unknown = await response.json();
      if (isRecord(errorBody) && typeof errorBody.detail === 'string') {
        detail = `: ${errorBody.detail}`;
      } else if (isRecord(errorBody) && isRecord(errorBody.detail)) {
        const errorDetail = errorBody.detail;
        const message = typeof errorDetail.message === 'string' ? errorDetail.message : '';
        const skipped = Array.isArray(errorDetail.skipped_findings)
          ? errorDetail.skipped_findings
              .filter(
                (item): item is Record<string, unknown> =>
                  isRecord(item) &&
                  typeof item.finding_id === 'string' &&
                  typeof item.reason === 'string'
              )
              .map((item) => `${item.finding_id}: ${item.reason}`)
          : [];
        detail = [
          message,
          skipped.length > 0 ? `Skipped findings — ${skipped.join('; ')}` : '',
        ]
          .filter(Boolean)
          .map((part) => `: ${part}`)
          .join('');
      }
    } catch {
      // Retain the status code when the error body is not JSON.
    }
    throw new Error(`Failed to generate combined cleaned dataset (${response.status})${detail}`);
  }
  return mapDatasetOperationRecord(await response.json());
}

export interface OperationOutputDownload {
  blob: Blob;
  filename: string;
}

function getSafeDownloadFilename(
  response: Response,
  allowedExtensions: readonly string[] = ['csv', 'xlsx']
): string {
  const disposition = response.headers.get('content-disposition');
  if (!disposition) {
    throw new Error('Download response did not include a filename');
  }

  const encodedFilename = /filename\*\s*=\s*(?:UTF-8'')?([^;]+)/i.exec(disposition);
  const plainFilename = /filename\s*=\s*(?:"([^"]+)"|([^;]+))/i.exec(disposition);
  const rawFilename = encodedFilename?.[1] ?? plainFilename?.[1] ?? plainFilename?.[2];
  if (!rawFilename) {
    throw new Error('Download response did not include a valid filename');
  }

  let filename = rawFilename.trim().replace(/^"|"$/g, '');
  if (encodedFilename) {
    try {
      filename = decodeURIComponent(filename);
    } catch {
      throw new Error('Download response included an invalid filename');
    }
  }

  const extensionPattern = allowedExtensions.join('|');
  if (
    filename.includes('..') ||
    filename.includes('/') ||
    filename.includes('\\') ||
    !new RegExp(`^[A-Za-z0-9][A-Za-z0-9._-]*\\.(?:${extensionPattern})$`, 'i').test(filename)
  ) {
    throw new Error('Download response included an unsafe filename');
  }
  return filename;
}

export async function downloadOperationOutput(
  operationId: string
): Promise<OperationOutputDownload> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/operations/${encodeURIComponent(operationId)}/download`
  );
  if (!response.ok) {
    let detail = '';
    try {
      const errorBody: unknown = await response.json();
      if (isRecord(errorBody) && typeof errorBody.detail === 'string') {
        detail = `: ${errorBody.detail}`;
      }
    } catch {
      // Keep the HTTP status as the useful fallback for non-JSON error bodies.
    }
    throw new Error(`Failed to download operation output (${response.status})${detail}`);
  }

  const filename = getSafeDownloadFilename(response);
  return {
    blob: await response.blob(),
    filename,
  };
}

export type RemediationArtifactType = 'dataset' | 'report' | 'manifest' | 'quarantine';

export async function downloadRemediationArtifact(
  operationId: string,
  artifact: RemediationArtifactType
): Promise<OperationOutputDownload> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/operations/${encodeURIComponent(operationId)}/remediation-artifacts/${artifact}`
  );
  if (!response.ok) {
    throw await readApiError(response, 'Could not download remediation artifact');
  }
  const filename = getSafeDownloadFilename(response, ['csv', 'json']);
  if ((artifact === 'manifest') !== filename.toLowerCase().endsWith('.json')) {
    throw new Error('Remediation artifact response filename does not match its type');
  }
  return { blob: await response.blob(), filename };
}

async function createFindingOperation(
  findingId: string,
  operationType: FindingOperationType
): Promise<DatasetOperationRecord> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/findings/${encodeURIComponent(findingId)}/${operationType}`,
    { method: 'POST' }
  );
  if (!response.ok) {
    throw new Error(`Failed to ${operationType} finding: ${response.status}`);
  }
  return mapDatasetOperationRecord(await response.json());
}

export function repairFinding(findingId: string): Promise<DatasetOperationRecord> {
  return createFindingOperation(findingId, 'repair');
}

export function quarantineFinding(findingId: string): Promise<DatasetOperationRecord> {
  return createFindingOperation(findingId, 'quarantine');
}

// ==========================================
// IMPACT ANALYSIS
// ==========================================

export function normalizeImpactAnalysisPayload(payload: unknown): ImpactAnalysis {
  if (!isRecord(payload) || typeof payload.dataset_id !== 'string' || !isRecord(payload.metrics)) {
    throw new Error('Invalid impact analysis response');
  }
  const recordedMetrics = Object.fromEntries(
    Object.entries(payload.metrics).filter((entry): entry is [string, number] =>
      typeof entry[1] === 'number' && Number.isSafeInteger(entry[1]) && entry[1] >= 0),
  );
  const metrics = [
    ['Findings', recordedMetrics.findings_total],
    ['Open findings', recordedMetrics.findings_open],
    ['High severity', recordedMetrics.findings_high_severity],
    ['Operations', recordedMetrics.operations_total],
    ['Affected rows', recordedMetrics.affected_rows],
  ].filter(([, value]) => typeof value === 'number').map(([metric, value]) => ({
    metric: String(metric),
    contaminated: Number(value),
    corrected: Number(value),
    difference: 0,
    percentageInflation: 0,
  }));
  return {
    datasetId: payload.dataset_id,
    modelName: 'No model evaluation configured',
    taskType: 'Persisted dataset impact metrics',
    metrics,
    recordedMetrics,
    // Keep the evidence payload raw: detector names, partition labels and class
    // labels are caller-controlled keys and must not be camel-cased.
    analysis: isRecord(payload.analysis) ? payload.analysis : undefined,
    modelEvaluationReferences: payload.model_evaluation_references
      ? toCamelCase(payload.model_evaluation_references) as ImpactAnalysis['modelEvaluationReferences']
      : undefined,
    evaluationInflationSummary: {
      accuracyDifference: 0,
      f1Difference: 0,
      rocAucDifference: 0,
      statement: 'Model performance was not evaluated by this workflow.',
      nuance: 'These metrics describe persisted findings and operations only; they do not claim model accuracy or causal impact.',
    },
  };
}

export async function getImpactAnalysis(datasetId: string, repairOperationId?: string): Promise<ImpactAnalysis> {
  const query = repairOperationId
    ? `?repair_operation_id=${encodeURIComponent(repairOperationId)}`
    : '';
  const response = await apiFetch(`${getApiBaseUrl()}/impact-metrics/${encodeURIComponent(datasetId)}${query}`);
  if (!response.ok) throw await readApiError(response, 'Could not load impact metrics');
  return normalizeImpactAnalysisPayload(await response.json());
}

export async function verifyImpactAnalysis(
  datasetId: string,
  repairOperationId: string,
): Promise<Record<string, unknown>> {
  if (!repairOperationId.trim()) throw new Error('Select a completed repair artifact before verification.');
  const response = await apiFetch(
    `${getApiBaseUrl()}/impact-metrics/${encodeURIComponent(datasetId)}/verify`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ repair_operation_id: repairOperationId }),
    },
  );
  if (!response.ok) throw await readApiError(response, 'Leakage verification failed');
  const payload: unknown = await response.json();
  if (!isRecord(payload) || !isRecord(payload.analysis)) {
    throw new Error('Invalid leakage verification response');
  }
  return payload.analysis;
}

// ==========================================
// MODEL INTEGRITY
// ==========================================

export async function getModels(): Promise<Model[]> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts`);
  if (!response.ok) throw await readApiError(response, 'Could not load model artifacts');
  return (await response.json() as ArtifactRecord[]).map(modelRecord);
}

interface ArtifactRecord {
  id: string; name: string; version?: string | null; original_filename: string;
  format?: string | null; sha256: string; created_at?: string;
  last_checked_at?: string | null; artifact_integrity?: Model['artifactIntegrity']; overall?: Model['overall'];
}

function modelRecord(artifact: ArtifactRecord): Model {
  return {
    id: artifact.id,
    name: artifact.name,
    version: artifact.version ?? 'unversioned',
    format: artifact.format === 'ONNX' || artifact.format === 'PyTorch' || artifact.format === 'TorchScript'
      ? artifact.format : detectFormatFromFilename(artifact.original_filename) ?? 'Unknown',
    sha256: artifact.sha256,
    status: 'Not Available',
    artifactIntegrity: artifact.artifact_integrity ?? 'NOT_CHECKED',
    overall: artifact.overall ?? 'NOT_CONFIGURED',
    lastVerified: artifact.last_checked_at ?? 'Not checked',
    architecture: 'Not available',
    parameters: 'Not available',
    framework: 'Not available',
    uploadedAt: artifact.created_at ?? 'Unavailable',
  };
}

function detectFormatFromFilename(filename: string): Model['format'] | null {
  const suffix = filename.toLowerCase().split('.').pop();
  if (suffix === 'onnx') return 'ONNX';
  if (suffix === 'pt' || suffix === 'pth') return 'PyTorch';
  if (suffix === 'torchscript') return 'TorchScript';
  return null;
}

export async function getModelById(id: string): Promise<Model | null> {
  const models = await getModels();
  return models.find((model) => model.id === id) ?? null;
}

export interface ModelByteCheck {
  id: string; artifact_id: string; verified: boolean; sha256?: string; reason?: string;
  checked_at: string; artifact_integrity: 'PASS' | 'FAIL' | 'ERROR'; overall: NonNullable<Model['overall']>;
}

export async function getModelChecks(modelId: string): Promise<ModelByteCheck[]> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts/${encodeURIComponent(modelId)}/checks`);
  if (!response.ok) throw await readApiError(response, 'Could not load check history');
  return response.json();
}

export async function verifyModel(modelId: string): Promise<ModelByteCheck> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts/${encodeURIComponent(modelId)}/verify`, {method: 'POST'});
  if (!response.ok) throw await readApiError(response, 'Could not verify model artifact');
  return response.json();
}

export interface ModelTensor {
  dtype: 'float32' | 'float64' | 'int32' | 'int64' | 'bool';
  shape: number[];
  values: Array<number | boolean>;
}
export interface ModelVector { id: string; inputs: Record<string, ModelTensor> }
export interface ModelInferenceRequest { architecture: 'linear-f32-v1' | null; vectors: ModelVector[] }
export interface ModelGoldenSetRequest extends ModelInferenceRequest {
  name: string; version: string; reason: string; approved: true;
  vectors: Array<ModelVector & { expected: Record<string, unknown> }>;
  tolerance: { absolute: number; relative: number; relative_floor?: number; nonfinite?: 'reject' | 'equal' };
  drift_thresholds: Array<{
    metric: 'max_absolute' | 'mean_absolute' | 'max_relative' | 'mean_relative' | 'distribution_distance' | 'discrete_change_fraction';
    threshold: number; direction: 'gt' | 'gte';
  }>;
}
export interface ModelBehaviorRecord {
  id: string; artifact_id: string; kind: string; created_at: string; status: string;
  data: {
    name?: string; version?: string; digest?: string; vector_set_id?: string;
    artifact_integrity?: string; runtime_status?: string; inference?: string;
    golden_vectors?: string; fingerprint?: string; overall?: string; error?: string;
    drift?: { status: string; affected_vector_ids?: string[] };
    [key: string]: unknown;
  };
}
export type ModelBehaviorAction = 'inference' | 'golden-sets' | 'fingerprints' | 'behavior/verify' | 'drift';
export type ModelBehaviorPayload = ModelInferenceRequest | ModelGoldenSetRequest
  | { vector_set_id: string; approved: true; reason: string }
  | { baseline_id: string; reference_artifact_id?: string };

export async function runModelBehavior(id: string, action: ModelBehaviorAction, payload: ModelBehaviorPayload): Promise<ModelBehaviorRecord> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts/${encodeURIComponent(id)}/${action}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  if (!response.ok) throw await readApiError(response, 'Model operation failed; check input names, shapes, types and approval fields');
  const record = await response.json();
  // Baseline creation can fail without creating a baseline; its persisted inference
  // record carries the actual failure. Never present it as an approved baseline.
  return record.inference_run ?? record;
}

export async function getModelBehaviorRecords(id: string, kind: 'golden-sets' | 'fingerprints' | 'behavior/history' = 'behavior/history'): Promise<ModelBehaviorRecord[]> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts/${encodeURIComponent(id)}/${kind}?limit=100`);
  if (!response.ok) throw await readApiError(response, 'Could not load model behavioral history');
  return response.json();
}

export async function uploadModelArtifact(
  file: File,
  name: string,
  version?: string,
  metadata?: Record<string, unknown>,
): Promise<Model> {
  const body = new FormData();
  body.append('name', name);
  if (version) body.append('version', version);
  if (metadata) body.append('metadata', JSON.stringify(metadata));
  body.append('file', file);
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts`, { method: 'POST', body });
  if (!response.ok) throw await readApiError(response, 'Could not upload model artifact');
  return modelRecord(await response.json());
}

export async function downloadModelArtifact(id: string): Promise<void> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-artifacts/${encodeURIComponent(id)}/download`);
  if (!response.ok) throw await readApiError(response, 'Could not download model artifact');
  const url = URL.createObjectURL(await response.blob());
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.style.display = 'none';
  document.body.appendChild(anchor);
  try {
    const header = response.headers.get('content-disposition') ?? '';
    const encoded = header.match(/filename\*=UTF-8''([^;]+)/i)?.[1];
    anchor.download = encoded ? decodeURIComponent(encoded) : header.match(/filename="([^"]+)"/)?.[1] ?? `${id}.artifact`;
    anchor.click();
  } finally {
    anchor.remove();
    setTimeout(() => URL.revokeObjectURL(url), 0);
  }
}

export async function createProvenanceRecord(datasetId: string, metadata: Record<string, unknown>) {
  const response = await apiFetch(`${getApiBaseUrl()}/provenance`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ dataset_id: datasetId, metadata }),
  });
  if (!response.ok) throw await readApiError(response, 'Could not create provenance record');
  return response.json();
}

export async function createDistributionComparison(
  referenceDatasetId: string,
  comparisonDatasetId: string
): Promise<DistributionComparisonRecord> {
  const response = await apiFetch(`${getApiBaseUrl()}/distribution-comparisons`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ reference_dataset_id: referenceDatasetId, comparison_dataset_id: comparisonDatasetId }),
  });
  if (!response.ok) throw await readApiError(response, 'Could not compare distributions');
  return mapDistributionComparisonEntry(await response.json(), 1);
}

export interface PartitionDistributionResult {
  id: string;
  datasetId: string;
  createdAt: string;
  result: Record<string, unknown>;
}

function mapPartitionDistributionResult(raw: unknown): PartitionDistributionResult {
  if (!isRecord(raw) || !isRecord(raw.result)) {
    throw new Error('Invalid partition distribution response');
  }
  if (
    typeof raw.id !== 'string' ||
    typeof raw.dataset_id !== 'string' ||
    typeof raw.created_at !== 'string'
  ) {
    throw new Error('Invalid partition distribution response fields');
  }
  return {
    id: raw.id,
    datasetId: raw.dataset_id,
    createdAt: raw.created_at,
    // Feature map keys are user-provided column names and must remain verbatim.
    result: raw.result,
  };
}

export async function getPartitionDistributionAnalysis(
  datasetId: string
): Promise<PartitionDistributionResult | null> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/distribution-analysis`
  );
  if (response.status === 404) return null;
  if (!response.ok) throw await readApiError(response, 'Could not load partition distribution analysis');
  return mapPartitionDistributionResult(await response.json());
}

export async function createPartitionDistributionAnalysis(
  datasetId: string,
  referencePartition: string,
  comparisonPartition: string
): Promise<PartitionDistributionResult> {
  const response = await apiFetch(
    `${getApiBaseUrl()}/datasets/${encodeURIComponent(datasetId)}/distribution-analysis`,
    {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        reference_partition: referencePartition,
        comparison_partition: comparisonPartition,
      }),
    }
  );
  if (!response.ok) throw await readApiError(response, 'Could not compare dataset partitions');
  return mapPartitionDistributionResult(await response.json());
}

// ==========================================
// MODEL EVALUATION (Phase 6)
// ==========================================

export async function getModelEvaluations(
  modelArtifactId?: string,
  datasetId?: string,
  skip = 0,
  limit = 25
): Promise<ModelEvaluation[]> {
  const query = new URLSearchParams();
  if (modelArtifactId) query.set('model_artifact_id', modelArtifactId);
  if (datasetId) query.set('dataset_id', datasetId);
  query.set('skip', String(skip));
  query.set('limit', String(limit));

  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations?${query.toString()}`);
  if (!response.ok) throw await readApiError(response, 'Could not load model evaluations');
  const data = await response.json();
  if (!Array.isArray(data)) throw new Error('Invalid model evaluations response');
  return data.map((item: unknown) => mapModelEvaluation(item));
}

function mapModelEvaluation(value: unknown): ModelEvaluation {
  const mapped = toCamelCase(value) as ModelEvaluation & { metricsJson?: EvaluationMetrics };
  return { ...mapped, metrics: mapped.metricsJson ?? mapped.metrics ?? {} };
}

export function mapModelEvaluationComparison(value: unknown): ModelEvaluationComparison {
  if (!isRecord(value)) {
    throw new Error('Invalid model evaluation comparison response: expected an object');
  }

  // The backend response model exposes the persisted `comparison_json` column.
  // Accept its snake/camel API forms and the former frontend-shaped `comparison`
  // form, then normalize once to the UI contract.
  const rawComparison = value.comparison_json ?? value.comparisonJson ?? value.comparison;
  if (!isRecord(rawComparison)) {
    throw new Error('Invalid model evaluation comparison response: comparison evidence is missing');
  }
  const comparison = toCamelCase(rawComparison) as Record<string, unknown>;
  const metricRecord = (
    key: 'metricDeltas' | 'percentageChanges' | 'percentagePointDifferences',
  ): Record<string, number | null> | undefined => {
    const raw = comparison[key];
    if (raw === undefined || raw === null) return undefined;
    if (!isRecord(raw)) {
      throw new Error(`Invalid model evaluation comparison response: ${key} must be an object`);
    }
    const entries = Object.entries(raw);
    if (entries.some(([, metric]) => metric !== null
      && (typeof metric !== 'number' || !Number.isFinite(metric)))) {
      throw new Error(`Invalid model evaluation comparison response: ${key} contains an invalid metric`);
    }
    return Object.fromEntries(entries) as Record<string, number | null>;
  };

  const rawCompatibility = comparison.compatibility;
  let compatibility: {
    status: 'COMPARABLE' | 'DESCRIPTIVE_ONLY' | 'MATCHED_COMPARISON_UNAVAILABLE';
    reasons: string[];
    warnings?: string[];
    verifiedConditions?: string[];
    failedConditions?: string[];
    populationRelationship?: string;
    causalClaimSupported?: false;
  } | undefined;
  const optionalStringArray = (source: Record<string, unknown>, key: string): string[] | undefined => {
    const camel = key.replace(/_([a-z])/g, (_, character: string) => character.toUpperCase());
    const candidate = source[key] !== undefined ? source[key] : source[camel];
    if (candidate === undefined || candidate === null) return undefined;
    if (!Array.isArray(candidate) || !candidate.every(item => typeof item === 'string')) {
      throw new Error(`Invalid model evaluation comparison response: compatibility ${key} is malformed`);
    }
    return candidate;
  };
  if (rawCompatibility !== undefined && rawCompatibility !== null) {
    if (!isRecord(rawCompatibility)
      || !['COMPARABLE', 'DESCRIPTIVE_ONLY', 'MATCHED_COMPARISON_UNAVAILABLE'].includes(String(rawCompatibility.status))
      || (rawCompatibility.reasons !== undefined
        && rawCompatibility.reasons !== null
        && (!Array.isArray(rawCompatibility.reasons)
          || !rawCompatibility.reasons.every((reason) => typeof reason === 'string')))
      || (rawCompatibility.causalClaimSupported !== undefined
        && rawCompatibility.causalClaimSupported !== null
        && rawCompatibility.causalClaimSupported !== false)) {
      throw new Error('Invalid model evaluation comparison response: compatibility evidence is malformed');
    }
    compatibility = {
      status: rawCompatibility.status as 'COMPARABLE' | 'DESCRIPTIVE_ONLY' | 'MATCHED_COMPARISON_UNAVAILABLE',
      reasons: optionalStringArray(rawCompatibility, 'reasons') ?? [],
      ...(optionalStringArray(rawCompatibility, 'warnings') !== undefined
        ? { warnings: optionalStringArray(rawCompatibility, 'warnings') } : {}),
      ...(optionalStringArray(rawCompatibility, 'verified_conditions') !== undefined
        ? { verifiedConditions: optionalStringArray(rawCompatibility, 'verified_conditions') } : {}),
      ...(optionalStringArray(rawCompatibility, 'failed_conditions') !== undefined
        ? { failedConditions: optionalStringArray(rawCompatibility, 'failed_conditions') } : {}),
      ...(typeof (rawCompatibility.population_relationship ?? rawCompatibility.populationRelationship) === 'string'
        ? { populationRelationship: String(rawCompatibility.population_relationship ?? rawCompatibility.populationRelationship) }
        : {}),
      ...(rawCompatibility.causalClaimSupported === false
        ? { causalClaimSupported: false as const }
        : {}),
    };
  }

  const conclusion = value.conclusion;
  if (!['improved', 'degraded', 'no_change', 'inconclusive'].includes(String(conclusion))) {
    throw new Error('Invalid model evaluation comparison response: conclusion is unavailable');
  }
  const stringField = (snake: string, camel: string): string => {
    const candidate = value[snake] ?? value[camel];
    if (typeof candidate !== 'string') {
      throw new Error(`Invalid model evaluation comparison response: ${snake} is missing`);
    }
    return candidate;
  };
  const parseOptionalObject = (key: string): Record<string, unknown> | undefined => {
    const raw = comparison[key];
    if (raw === undefined || raw === null) return undefined;
    if (!isRecord(raw)) {
      throw new Error(`Invalid model evaluation comparison response: ${key} must be an object`);
    }
    return raw;
  };
  const metricDeltas = metricRecord('metricDeltas');
  const percentageChanges = metricRecord('percentageChanges');
  const percentagePointDifferences = metricRecord('percentagePointDifferences');
  const baselineMetrics = parseOptionalObject('baselineMetrics');
  const correctedMetrics = parseOptionalObject('correctedMetrics');
  const rawDirections = parseOptionalObject('metricDirections');
  let metricDirections: Record<string, 'higher_is_better' | 'lower_is_better'> | undefined;
  if (rawDirections) {
    if (Object.values(rawDirections).some((direction) =>
      direction !== 'higher_is_better' && direction !== 'lower_is_better')) {
      throw new Error('Invalid model evaluation comparison response: metric directions are malformed');
    }
    metricDirections = rawDirections as Record<string, 'higher_is_better' | 'lower_is_better'>;
  }
  const confusionMatrixComparison = comparison.confusionMatrixComparison;
  if (confusionMatrixComparison !== undefined && confusionMatrixComparison !== null
    && (!isRecord(confusionMatrixComparison)
      || !(typeof confusionMatrixComparison.error === 'string'
        || (Array.isArray(confusionMatrixComparison.delta)
          && Array.isArray(confusionMatrixComparison.baselineShape))))) {
    throw new Error('Invalid model evaluation comparison response: confusion matrix evidence is malformed');
  }

  return {
    id: stringField('id', 'id'),
    baselineEvaluationId: stringField('baseline_evaluation_id', 'baselineEvaluationId'),
    correctedEvaluationId: stringField('corrected_evaluation_id', 'correctedEvaluationId'),
    datasetId: stringField('dataset_id', 'datasetId'),
    createdAt: stringField('created_at', 'createdAt'),
    conclusion: conclusion as ModelEvaluationComparison['conclusion'],
    comparison: {
      ...(metricDeltas ? { metricDeltas } : {}),
      ...(percentageChanges ? { percentageChanges } : {}),
      ...(percentagePointDifferences ? { percentagePointDifferences } : {}),
      ...(baselineMetrics ? { baselineMetrics: baselineMetrics as EvaluationMetrics } : {}),
      ...(correctedMetrics ? { correctedMetrics: correctedMetrics as EvaluationMetrics } : {}),
      ...(compatibility !== undefined ? { compatibility } : {}),
      ...(typeof comparison.comparisonMode === 'string' ? { comparisonMode: comparison.comparisonMode } : {}),
      ...(isRecord(comparison.matchedRecordComparison)
        ? { matchedRecordComparison: comparison.matchedRecordComparison }
        : {}),
      ...(isRecord(comparison.metricPerformance)
        ? { metricPerformance: comparison.metricPerformance }
        : {}),
      ...(typeof comparison.performanceAssessment === 'string'
        ? { performanceAssessment: comparison.performanceAssessment }
        : {}),
      ...(metricRecord('percentagePointDifferences')
        ? { percentagePointDifferences: metricRecord('percentagePointDifferences') }
        : {}),
      ...(typeof comparison.taskType === 'string' ? { taskType: comparison.taskType } : {}),
      ...(metricDirections ? { metricDirections } : {}),
      ...(confusionMatrixComparison !== undefined && confusionMatrixComparison !== null
        ? { confusionMatrixComparison: confusionMatrixComparison as NonNullable<ModelEvaluationComparison['comparison']>['confusionMatrixComparison'] }
        : {}),
    },
  };
}

export interface ModelCapabilities {
  status: 'AVAILABLE' | 'PARTIAL' | 'UNAVAILABLE' | 'UNSUPPORTED';
  format: string | null;
  artifactSha256: string;
  signature: { inputs: Array<{ name?: string; type?: string; shape?: unknown[] | null }>;
               outputs: Array<string | { name?: string; type?: string; shape?: unknown[] | null }> } | null;
  capabilities: Record<string, boolean | string>;
  reason?: string;
  reasonCode?: string;
}

export interface ControlledTrainingRequest {
  datasetId: string;
  sourceOperationId?: string;
  featureColumns: string[];
  targetColumn: string;
  partitionColumn: string;
  trainLabel: string;
  testLabel: string;
  taskType: 'binary_classification' | 'multiclass_classification' | 'regression';
  estimator: 'logistic_regression' | 'linear_regression';
  classLabels?: string[];
  preprocessing: 'none' | 'standardize';
  seed: number;
  iterations: number;
  learningRate: number;
}

export async function getEvaluationCapabilities(): Promise<{
  fixedModelEvaluation: boolean;
  controlledTraining: boolean;
  supportedTrainingEstimators: string[];
  unsupported: string[];
}> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/capabilities`);
  if (!response.ok) throw await readApiError(response, 'Could not load evaluation capabilities');
  return toCamelCase(await response.json());
}

export async function trainAndEvaluateModel(request: ControlledTrainingRequest): Promise<{
  model: Model;
  evaluation: ModelEvaluation;
  trainingExperiment: Record<string, unknown>;
}> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/train`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(toSnakeCase(request)),
  });
  if (!response.ok) throw await readApiError(response, 'Controlled training failed');
  const result = toCamelCase(await response.json());
  return { ...result, evaluation: mapModelEvaluation(result.evaluation) };
}

export async function getModelCapabilities(
  modelArtifactId: string,
  architecture?: string
): Promise<ModelCapabilities> {
  const query = architecture ? `?architecture=${encodeURIComponent(architecture)}` : '';
  const response = await apiFetch(
    `${getApiBaseUrl()}/model-artifacts/${encodeURIComponent(modelArtifactId)}/capabilities${query}`
  );
  if (!response.ok) throw await readApiError(response, 'Could not inspect model capabilities');
  return toCamelCase(await response.json()) as ModelCapabilities;
}

export async function getModelEvaluationById(id: string): Promise<ModelEvaluation | null> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/${encodeURIComponent(id)}`);
  if (response.status === 404) return null;
  if (!response.ok) throw await readApiError(response, 'Could not load model evaluation');
  return mapModelEvaluation(await response.json());
}

export async function createModelEvaluation(request: ModelEvaluationCreateRequest): Promise<ModelEvaluation> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(toSnakeCase(request)),
  });
  if (!response.ok) throw await readApiError(response, 'Could not create model evaluation');
  return mapModelEvaluation(await response.json());
}

export async function executeModelEvaluation(evaluationId: string): Promise<ModelEvaluation> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/${encodeURIComponent(evaluationId)}/execute`, {
    method: 'POST',
  });
  if (!response.ok) throw await readApiError(response, 'Could not execute model evaluation');
  return mapModelEvaluation(await response.json());
}

export async function compareModelEvaluations(
  baselineEvaluationId: string,
  correctedEvaluationId: string,
  comparisonMode = 'strict_identical_population',
): Promise<ModelEvaluationComparison> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/compare`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      baseline_evaluation_id: baselineEvaluationId,
      corrected_evaluation_id: correctedEvaluationId,
      comparison_mode: comparisonMode,
    }),
  });
  if (!response.ok) throw await readApiError(response, 'Could not compare model evaluations');
  return mapModelEvaluationComparison(await response.json());
}

export async function getExternalEvaluationImportTemplate(): Promise<Record<string, unknown>> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/import/template`);
  if (!response.ok) throw await readApiError(response, 'Could not load the import template');
  return response.json();
}

export async function validateExternalEvaluationImport(payload: Record<string, unknown>): Promise<Record<string, unknown>> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/import/validate`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(payload),
  });
  if (!response.ok) throw await readApiError(response, 'External evaluation validation failed');
  return toCamelCase(await response.json());
}

export async function confirmExternalEvaluationImport(
  payload: Record<string, unknown>,
  validationDigest: string
): Promise<ModelEvaluation> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/import`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ payload, validation_digest: validationDigest }),
  });
  if (!response.ok) throw await readApiError(response, 'External evaluation import failed');
  return mapModelEvaluation(await response.json());
}

export async function getModelEvaluationComparison(comparisonId: string): Promise<ModelEvaluationComparison | null> {
  const response = await apiFetch(`${getApiBaseUrl()}/model-evaluations/compare/${encodeURIComponent(comparisonId)}`);
  if (response.status === 404) return null;
  if (!response.ok) throw await readApiError(response, 'Could not load model evaluation comparison');
  return mapModelEvaluationComparison(await response.json());
}

// ==========================================
// INFERENCE PROVENANCE
// ==========================================

export async function getInferenceRecords(): Promise<InferenceRecord[]> {
  const response = await apiFetch(`${getApiBaseUrl()}/provenance`);
  if (!response.ok) throw await readApiError(response, 'Could not load provenance records');
  const records = await response.json() as Array<{ id: string; dataset_id: string; metadata: Record<string, unknown>; created_at?: string; prediction_status: string }>;
  return records.map((record): InferenceRecord => {
    const evidence = isRecord(record.metadata) ? record.metadata : {};
    const payload = isRecord(evidence.signed_payload) ? evidence.signed_payload : {};
    const inputs = Array.isArray(payload.inputs) ? payload.inputs : [];
    const outputs = Array.isArray(payload.outputs) ? payload.outputs : [];
    const config = isRecord(payload.configuration) ? payload.configuration : {};
    return ({
    id: record.id,
    timestamp: record.created_at ?? 'Unavailable',
    modelId: String(payload.model_artifact_id ?? 'legacy'),
    inputHash: String(payload.input_sha256 ?? 'Not supplied'),
    outputHash: String(payload.output_sha256 ?? 'Not supplied'),
    configHash: String(payload.configuration_sha256 ?? 'Not supplied'),
    nonce: String(payload.nonce ?? 'Not supplied'),
    sequenceNumber: 0,
    digitalSignature: String(evidence.signature ?? 'Not supplied'),
    verificationStatus: evidence.schema_version === 'provenance-record-v1' ? 'SIGNED' : 'LEGACY_METADATA_ONLY',
    modelName: payload.model_artifact_id ? `Artifact ${String(payload.model_artifact_id)}` : 'Legacy metadata-only',
    prediction: { label: evidence.schema_version === 'provenance-record-v1' ? 'Actual tensor output' : 'No prediction', confidence: null },
    inputMetadata: {
      filename: inputs.length ? 'Canonical tensor input' : 'Not supplied',
      dimensions: inputs.map((v) => isRecord(v) ? `${String(v.id)}: ${JSON.stringify(v.inputs)}` : '').filter(Boolean).join('; ') || 'Not supplied',
      sizeKb: 0,
      preprocessingConfig: JSON.stringify(config),
    },
    evidence,
    predictionOutput: outputs.length ? outputs : undefined,
  });
  });
}

export interface ProvenanceInferenceRequest {
  dataset_id: string;
  model_artifact_id: string;
  architecture?: 'linear-f32-v1';
  vectors: Array<{ id: string; inputs: Record<string, { dtype: string; shape: number[]; values: Array<number | boolean> }> }>;
  preprocessing?: Record<string, unknown>;
  inference_config?: Record<string, unknown>;
}

export async function runInference(payload: ProvenanceInferenceRequest): Promise<Record<string, unknown>> {
  const challengeResponse = await apiFetch(`${getApiBaseUrl()}/provenance/challenges`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(payload),
  });
  if (!challengeResponse.ok) throw await readApiError(challengeResponse, 'Could not obtain a provenance nonce challenge');
  const challenge = await challengeResponse.json() as { nonce_challenge: string };
  const response = await apiFetch(`${getApiBaseUrl()}/provenance/infer`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ ...payload, nonce_challenge: challenge.nonce_challenge }),
  });
  if (!response.ok) throw await readApiError(response, 'Inference provenance could not be completed');
  return response.json();
}

export async function getInferenceChecks(recordId: string): Promise<Array<{
  id: string; created_at: string; outcome: string; result: Record<string, unknown>;
}>> {
  const response = await apiFetch(`${getApiBaseUrl()}/provenance/${encodeURIComponent(recordId)}/checks`);
  if (!response.ok) throw await readApiError(response, 'Could not load provenance verification history');
  return response.json();
}

export async function verifyInferenceProvenance(recordId: string): Promise<Record<string, unknown>> {
  const response = await apiFetch(`${getApiBaseUrl()}/provenance/${encodeURIComponent(recordId)}/verify`, {
    method: 'POST',
  });
  if (!response.ok) throw await readApiError(response, 'Could not verify provenance');
  return response.json();
}

// ==========================================
// DISTRIBUTION SHIFT
// ==========================================

export interface DistributionComparisonRecord {
  id: string;
  referenceDatasetId: string;
  comparisonDatasetId: string;
  createdAt: string | null;
  metrics: Record<string, {
    kind: 'numeric' | 'categorical' | 'unavailable' | 'datetime';
    status?: string;
    psi?: number | null;
    distribution_delta?: number | null;
    missing_delta?: number | null;
    reason?: string;
    reference_kind?: string | null;
    comparison_kind?: string | null;
  }>;
  provenance?: Record<string, unknown>;
}

function mapDistributionComparisonEntry(
  record: unknown,
  index: number
): DistributionComparisonRecord {
  if (!record || typeof record !== 'object' || Array.isArray(record)) {
    throw new Error(`Comparison history entry ${index} is malformed.`);
  }
  const item = record as Record<string, unknown>;
  if (typeof item.id !== 'string' || typeof item.reference_dataset_id !== 'string'
    || typeof item.comparison_dataset_id !== 'string' || !item.metrics
    || typeof item.metrics !== 'object' || Array.isArray(item.metrics)) {
    throw new Error(`Comparison history entry ${index} has invalid identifiers or metrics.`);
  }
  const metrics: DistributionComparisonRecord['metrics'] = {};
  for (const [featureName, value] of Object.entries(item.metrics)) {
    if (!value || typeof value !== 'object' || Array.isArray(value)) {
      throw new Error(`Comparison history metric "${featureName}" is malformed.`);
    }
    const metric = value as Record<string, unknown>;
    const kind = metric.kind;
    if (kind !== 'numeric' && kind !== 'categorical'
      && kind !== 'unavailable' && kind !== 'datetime') {
      throw new Error(`Comparison history metric "${featureName}" uses an unsupported metric type.`);
    }
    const score = kind === 'numeric' ? metric.psi
      : kind === 'categorical' ? metric.distribution_delta : null;
    if (score !== null && score !== undefined
      && (typeof score !== 'number' || !Number.isFinite(score))) {
      throw new Error(`Comparison history metric "${featureName}" has an unsupported value.`);
    }
    if ((kind === 'numeric' || kind === 'categorical')
      && metric.status !== 'insufficient_data' && metric.status !== 'not_comparable'
      && metric.status !== 'incompatible_types' && metric.status !== 'unsupported'
      && (typeof score !== 'number' || !Number.isFinite(score))) {
      throw new Error(`Comparison history metric "${featureName}" is missing its measured value.`);
    }
    const missingDelta = metric.missing_delta;
    if (missingDelta !== undefined && missingDelta !== null
      && (typeof missingDelta !== 'number' || !Number.isFinite(missingDelta))) {
      throw new Error(`Comparison history missing-value metric "${featureName}" is invalid.`);
    }
    metrics[featureName] = {
      kind,
      ...(typeof metric.status === 'string' ? { status: metric.status } : {}),
      ...(kind === 'numeric' ? { psi: typeof score === 'number' ? score : null } : {}),
      ...(kind === 'categorical'
        ? { distribution_delta: typeof score === 'number' ? score : null } : {}),
      missing_delta: missingDelta ?? null,
      ...(typeof metric.reason === 'string' ? { reason: metric.reason } : {}),
      ...(typeof metric.reference_kind === 'string' || metric.reference_kind === null
        ? { reference_kind: metric.reference_kind as string | null } : {}),
      ...(typeof metric.comparison_kind === 'string' || metric.comparison_kind === null
        ? { comparison_kind: metric.comparison_kind as string | null } : {}),
    };
  }
  return {
    id: item.id,
    referenceDatasetId: item.reference_dataset_id,
    comparisonDatasetId: item.comparison_dataset_id,
    createdAt: typeof item.created_at === 'string' ? item.created_at : null,
    metrics,
    ...(isRecord(item.provenance) ? { provenance: item.provenance } : {}),
  };
}

export async function getDistributionComparisonHistory(
  options: { skip?: number; limit?: number } = {}
): Promise<DistributionComparisonRecord[]> {
  const query = new URLSearchParams();
  query.set('skip', String(options.skip ?? 0));
  query.set('limit', String(options.limit ?? 20));
  const response = await apiFetch(`${getApiBaseUrl()}/distribution-comparisons?${query.toString()}`);
  if (!response.ok) throw await readApiError(response, 'Could not load distribution comparisons');
  const raw: unknown = await response.json();
  if (!Array.isArray(raw)) throw new Error('Invalid distribution comparison history response');
  return raw.map((record, index) => mapDistributionComparisonEntry(record, index + 1));
}

export function mapDistributionComparisonRecord(record: DistributionComparisonRecord): DistributionShift {
  if (!record) throw new Error('No persisted distribution comparison is available yet.');
  const featureShifts = Object.entries(record.metrics).map(([featureName, metric]) => {
    const driftScore = metric.kind === 'numeric' ? metric.psi
      : metric.kind === 'categorical' ? metric.distribution_delta : null;
    return {
      featureName,
      driftScore: typeof driftScore === 'number' && Number.isFinite(driftScore) ? driftScore : null,
      metricKind: metric.kind === 'numeric' ? 'PSI' as const
        : metric.kind === 'categorical' ? 'Distribution delta' as const : 'Unavailable' as const,
      threshold: null,
      status: metric.status === 'insufficient_data' ? 'Insufficient data' as const
        : metric.kind === 'unavailable' || metric.kind === 'datetime'
          ? 'Unavailable' as const : 'Recorded' as const,
      ...(metric.reason ? { reason: metric.reason } : {}),
    };
  });
  const numericPsi = featureShifts.filter((item) => item.metricKind === 'PSI'
    && typeof item.driftScore === 'number');
  const measuredFeatureCount = featureShifts.filter(
    (item) => typeof item.driftScore === 'number' && Number.isFinite(item.driftScore)
  ).length;
  const psiScore = numericPsi.length
    ? numericPsi.reduce((sum, item) => sum + (item.driftScore ?? 0), 0) / numericPsi.length
    : null;
  return {
    id: record.id,
    referenceDatasetId: record.referenceDatasetId,
    currentDatasetId: record.comparisonDatasetId,
    overallShiftDetected: null,
    shiftLevel: measuredFeatureCount ? 'Metrics recorded' : 'No metrics available',
    psiScore,
    wassersteinDistance: null,
    oodRate: null,
    classBalanceShift: [],
    featureShifts,
    provenance: record.provenance,
  };
}

export async function getDistributionShift(): Promise<DistributionShift> {
  const [record] = await getDistributionComparisonHistory({ limit: 1 });
  if (!record) throw new Error('No persisted distribution comparison is available yet.');
  return mapDistributionComparisonRecord(record);
}

// ==========================================
// REPORTS
// ==========================================

export async function getReports(): Promise<AssuranceReport[]> {
  const response = await apiFetch(`${getApiBaseUrl()}/reports`);
  if (!response.ok) throw await readApiError(response, 'Could not load reports');
  const records = await response.json() as Array<{
    id: string; title: string; created_at?: string; dataset_id?: string | null;
    content?: unknown;
  }>;
  return records.map(mapAssuranceReport);
}

function mapAssuranceReport(record: {
  id: string;
  title: string;
  created_at?: string;
  dataset_id?: string | null;
  content?: unknown;
}): AssuranceReport {
  const rawContent =
    record.content && typeof record.content === 'object'
      ? record.content as Record<string, unknown>
      : {};
  const datasets: PersistedReportDataset[] = Array.isArray(rawContent.datasets)
    ? rawContent.datasets
        .filter((value): value is Record<string, unknown> => (
          value !== null && typeof value === 'object' && !Array.isArray(value)
        ))
        .map((dataset) => ({
          id: typeof dataset.id === 'string' ? dataset.id : '',
          name: typeof dataset.name === 'string' ? dataset.name : 'Dataset name unavailable',
          format: typeof dataset.format === 'string' ? dataset.format : 'Format unavailable',
          sha256: typeof dataset.sha256 === 'string' ? dataset.sha256 : null,
        }))
    : [];
  const impactKeys: Array<keyof PersistedReportImpact> = [
    'findings_total',
    'findings_open',
    'findings_high_severity',
    'operations_total',
    'operations_completed',
    'affected_rows',
  ];
  const impact: PersistedReportImpact[] = Array.isArray(rawContent.impact)
    ? rawContent.impact.map((value) => {
        const rawMetrics =
          value && typeof value === 'object' && !Array.isArray(value)
            ? value as Record<string, unknown>
            : {};
        return Object.fromEntries(
          impactKeys.flatMap((key) => (
            typeof rawMetrics[key] === 'number' && Number.isFinite(rawMetrics[key])
              ? [[key, rawMetrics[key] as number]]
              : []
          ))
        ) as PersistedReportImpact;
      })
    : [];
  const persistedContent: PersistedReportContent = { datasets, impact, snapshot: rawContent };
  const firstDataset = datasets[0];
  const selectedEvaluations = Array.isArray(rawContent.selected_evaluations)
    ? rawContent.selected_evaluations.filter(isRecord)
    : [];
  const datasetReports = Array.isArray(rawContent.dataset_reports)
    ? rawContent.dataset_reports.filter(isRecord)
    : [];
  const selectedEvaluation = selectedEvaluations[0];
  const selectedModelId = typeof selectedEvaluation?.model_artifact_id === 'string'
    ? selectedEvaluation.model_artifact_id
    : '';
  const selectedModelName = typeof selectedEvaluation?.model_display_name === 'string'
    ? selectedEvaluation.model_display_name
    : selectedModelId;
  const datasetName = firstDataset
    ? `${firstDataset.name} (${firstDataset.format})`
    : datasets.length > 1
      ? `${datasets.length} persisted datasets`
      : 'Dataset details unavailable';
  const hasPersistedEvaluationMetrics = selectedEvaluations.some(item => isRecord(item.metrics))
    || (Array.isArray(rawContent.model_evaluation_evidence)
      && rawContent.model_evaluation_evidence.some(item => (
        isRecord(item) && Array.isArray(item.evaluations) && item.evaluations.length > 0
      )));
  const hasPersistedSeverityBreakdown = datasetReports.some(datasetReport => {
    const leakage = isRecord(datasetReport.leakage) ? datasetReport.leakage : {};
    const phase7 = isRecord(datasetReport.phase7_evidence) ? datasetReport.phase7_evidence : {};
    const analysis = isRecord(phase7.impact_analysis) ? phase7.impact_analysis : {};
    const findings = isRecord(analysis.findings) ? analysis.findings : {};
    const counts = isRecord(leakage.severity_counts)
      ? leakage.severity_counts
      : isRecord(findings.by_severity) ? findings.by_severity : {};
    return Object.keys(counts).length > 0;
  });
  const hasPersistedDistributionComparison = datasetReports.some(datasetReport => {
    const distribution = isRecord(datasetReport.distribution_analysis)
      ? datasetReport.distribution_analysis
      : {};
    return distribution.status === 'available';
  });

  return {
    id: record.id,
    title: record.title,
    datasetId: record.dataset_id ?? firstDataset?.id ?? '',
    datasetName,
    modelId: selectedModelId,
    modelName: selectedModelName || 'No model evaluation configured',
    createdAt: record.created_at ?? 'Unavailable',
    assessmentStatus: 'NOT ASSESSED',
    disposition: 'NOT ASSESSED',
    confidenceScore: null,
    projectDefinedRisk: 'NOT ASSESSED',
    executiveSummary:
      `Persisted snapshot covering ${datasets.length} dataset section(s) and ${selectedEvaluations.length} selected evaluation(s). ` +
      'It does not assign a compliance certification, risk score, or assurance rating.',
    findingsCount: { critical: null, high: null, medium: null, low: null },
    persistedContent,
    sections: {
      datasetIntegrity: 'The persisted dataset names, formats, identifiers, and available file hashes are listed below.',
      leakageFindings: hasPersistedSeverityBreakdown
        ? 'Persisted finding totals and severity aggregates are shown separately from independent artifact verification. Record-level descriptions are withheld.'
        : 'Persisted finding totals are recorded counts; a severity breakdown is unavailable in this snapshot.',
      datasetAnomalies: 'Available profile and quality evidence is shown as recorded; report generation does not infer that a lower count or rate is an improvement.',
      modelIntegrity: 'No model-integrity verdict is produced by report generation. Artifact identifiers and hashes are provenance references, not an integrity assessment.',
      inferenceProvenance: 'No inference-provenance assessment is executed during report generation. Evaluation origin is shown only where recorded and is not relabelled as local execution.',
      distributionShift: hasPersistedDistributionComparison
        ? 'A persisted distribution comparison is included below; it is descriptive evidence and was not recomputed during report generation.'
        : 'No available persisted distribution comparison is included in this snapshot.',
      performanceImpact: hasPersistedEvaluationMetrics
        ? 'Previously persisted evaluation metrics and any selected scientific comparison are summarized below; report generation did not execute inference or evaluation.'
        : 'No persisted model evaluation metrics are included in this snapshot; report generation does not execute inference or evaluation.',
      evidence: 'Aggregate evidence summaries are included where recorded; free-text finding descriptions and private record-level evidence are withheld.',
      riskAssessment: 'No risk score or confidence assessment was calculated.',
      limitations: [
        'Report generation does not execute model evaluation or inference; any displayed metrics were persisted earlier.',
        hasPersistedSeverityBreakdown
          ? 'Finding severity counts are aggregate evidence; raw finding descriptions are withheld.'
          : 'A persisted finding severity breakdown is unavailable.',
        'No automated risk score, confidence value, or disposition is assigned.',
      ],
      recommendedDisposition: 'Review the persisted dataset, finding, and operation records; no automated disposition is provided.',
    },
  };
}

export async function getReportById(id: string): Promise<AssuranceReport | null> {
  const response = await apiFetch(`${getApiBaseUrl()}/reports/${encodeURIComponent(id)}`);
  if (response.status === 404) return null;
  if (!response.ok) throw await readApiError(response, 'Could not load report');
  const raw: unknown = await response.json();
  if (!isRecord(raw)) throw new Error('Invalid persisted report response');
  return mapAssuranceReport({
    id: String(raw.id ?? ''),
    title: String(raw.title ?? 'Persisted report'),
    created_at: typeof raw.created_at === 'string' ? raw.created_at : undefined,
    dataset_id: typeof raw.dataset_id === 'string' ? raw.dataset_id : null,
    content: raw.content,
  });
}

export type AssuranceComparisonMode =
  | 'strict_identical_population'
  | 'verified_matched_record'
  | 'remediation_impact'
  | 'retraining_impact'
  | 'model_versus_model'
  | 'partition_impact'
  | 'descriptive';

export interface AssuranceReportScope {
  repairOperationId?: string;
  baselineEvaluationId?: string;
  correctedEvaluationId?: string;
  comparisonMode?: AssuranceComparisonMode;
}

export async function generateAssuranceReport(
  datasetId: string,
  _modelId: string,
  scope: AssuranceReportScope = {},
): Promise<AssuranceReport> {
  const response = await apiFetch(`${getApiBaseUrl()}/reports`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      dataset_id: datasetId,
      title: 'DataLeakGuard persisted report',
      ...(scope.repairOperationId ? { repair_operation_id: scope.repairOperationId } : {}),
      ...(scope.baselineEvaluationId ? { baseline_evaluation_id: scope.baselineEvaluationId } : {}),
      ...(scope.correctedEvaluationId ? { corrected_evaluation_id: scope.correctedEvaluationId } : {}),
      ...(scope.comparisonMode ? { comparison_mode: scope.comparisonMode } : {}),
    }),
  });
  if (!response.ok) throw await readApiError(response, 'Could not generate report');
  const created = await response.json() as {
    id: string;
    title: string;
    created_at?: string;
    dataset_id?: string | null;
    content?: unknown;
  };
  return mapAssuranceReport(created);
}

export async function deleteReport(id: string): Promise<boolean> {
  const response = await apiFetch(`${getApiBaseUrl()}/reports/${encodeURIComponent(id)}`, { method: 'DELETE' });
  if (!response.ok) throw await readApiError(response, 'Could not delete report');
  return true;
}

export async function downloadReport(id: string, format: 'json' | 'html' | 'pdf' | 'csv'): Promise<void> {
  const response = await apiFetch(`${getApiBaseUrl()}/reports/${encodeURIComponent(id)}/download?format=${format}`);
  if (!response.ok) throw await readApiError(response, 'Could not download report');
  const url = `${getApiBaseUrl()}/reports/${encodeURIComponent(id)}/download?format=${format}`;
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.style.display = 'none';
  document.body.appendChild(anchor);
  anchor.download = `${id}-report.${format}`;
  anchor.click();
  anchor.remove();
}

// ==========================================
// ACTIVITIES & METRICS
// ==========================================

export async function getActivities(): Promise<Activity[]> {
  const history = await getAccountHistory(30);
  return history.map((event, index) => ({
    id: String(event.id ?? index),
    type: String(event.eventType ?? 'activity'),
    title: String(event.eventType ?? 'Activity').replaceAll('_', ' '),
    description: `${String(event.outcome ?? 'recorded')}${event.datasetId ? ` · dataset ${event.datasetId}` : ''}`,
    timestamp: event.createdAt ? String(event.createdAt) : '',
    targetId: event.datasetId ? String(event.datasetId) : undefined,
  }));
}

export async function getDashboardStats() {
  return getDashboardSummary();
}
