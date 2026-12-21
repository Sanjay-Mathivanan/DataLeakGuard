import { chartTooltip, chartTooltipText } from '../components/common/chartPresentation';
import { TableRegion } from '../components/common/TableRegion';
import { useEffect, useMemo, useRef, useState } from 'react';
import type { ReactNode } from 'react';
import { Link, useSearchParams } from 'react-router-dom';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import {
  compareModelEvaluations,
  getDatasetOperationHistory,
  getDatasets,
  getImpactAnalysis,
  getModelEvaluations,
  verifyImpactAnalysis,
} from '../services/api';
import type {
  Dataset,
  DatasetOperationRecord,
  ImpactAnalysis,
  ModelEvaluation,
  ModelEvaluationComparison,
} from '../types';

const tabs = [
  ['overview', 'Overview'],
  ['leakage', 'Leakage impact'],
  ['quality', 'Dataset quality'],
  ['partition', 'Partition impact'],
  ['performance', 'Model performance'],
  ['history', 'Impact history'],
] as const;
type TabId = (typeof tabs)[number][0];
const comparisonModes = [
  ['strict_identical_population', 'Identical verified population'],
  ['verified_matched_record', 'Verified matched records'],
  ['remediation_impact', 'Before / after remediation'],
  ['retraining_impact', 'Before / after retraining'],
  ['model_versus_model', 'Model versus model'],
  ['partition_impact', 'Partition impact'],
  ['descriptive', 'Descriptive only'],
] as const;
const operationalMetricLabels: Record<string, string> = {
  findings_total: 'Persisted findings',
  findings_open: 'Open findings',
  findings_high_severity: 'High-severity findings',
  operations_total: 'Recorded repair operations',
  operations_completed: 'Completed repair operations',
  affected_rows: 'Rows reported as affected by operations',
};

type Row = Record<string, unknown>;
const record = (value: unknown): Row => value && typeof value === 'object' && !Array.isArray(value) ? value as Row : {};
const valueAt = (source: unknown, key: string): unknown => {
  const row = record(source);
  const camel = key.replace(/_([a-z])/g, (_, character: string) => character.toUpperCase());
  return row[key] ?? row[camel];
};
const safeNumber = (value: unknown): number | undefined =>
  typeof value === 'number' && Number.isFinite(value) ? value : undefined;
const objectEntries = (value: unknown): Array<[string, unknown]> =>
  Object.entries(record(value));
const labelize = (value: string) => value.replace(/([a-z0-9])([A-Z])/g, '$1 $2').replaceAll('_', ' ');

export function EvidenceValue({ evidence, suffix = '' }: { evidence: unknown; suffix?: string }) {
  const item = record(evidence);
  const number = safeNumber(item.value);
  const status = typeof item.status === 'string' ? item.status.replaceAll('_', ' ') : 'unavailable';
  const reason = typeof item.reason === 'string' ? item.reason : undefined;
  const displayNumber = number === undefined ? undefined : suffix === '%' ? number * 100 : number;
  return <span title={reason} className="inline-flex flex-wrap items-baseline gap-x-2">
    <strong className="tabular-nums">{displayNumber === undefined ? 'Unavailable' : `${displayNumber.toLocaleString(undefined, { maximumFractionDigits: 4 })}${suffix}`}</strong>
    <span className="text-xs capitalize text-[var(--muted)]">{status}</span>
  </span>;
}

function MetricCard({ label, value, note }: { label: string; value: unknown; note?: string }) {
  return <article className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4 shadow-[var(--depth)]">
    <p className="text-xs font-medium text-[var(--muted)]">{label}</p>
    <div className="mt-2 text-xl font-semibold tracking-tight">{value === undefined ? 'Unavailable' : String(value)}</div>
    {note && <p className="mt-1 text-xs text-[var(--muted)]">{note}</p>}
  </article>;
}

function Section({ title, description, children }: { title: string; description?: string; children: ReactNode }) {
  return <section className="min-w-0 space-y-4">
    <header><h2 className="text-lg font-semibold tracking-tight">{title}</h2>{description && <p className="mt-1 text-sm text-[var(--muted)]">{description}</p>}</header>
    {children}
  </section>;
}

function EvidenceTable({ rows }: { rows: Array<{ label: string; before: unknown; after: unknown; suffix?: string }> }) {
  return <TableRegion label="Evidence summary" className="rounded-lg border border-[var(--line)]">
    <table className="w-full min-w-[32rem] text-left text-sm">
      <thead className="bg-[var(--surface-soft)] text-xs text-[var(--muted)]"><tr>
        <th className="px-3 py-2 font-medium">Measure</th><th className="px-3 py-2 font-medium">Original</th><th className="px-3 py-2 font-medium">Selected artifact</th>
      </tr></thead>
      <tbody className="divide-y divide-[var(--line)]">{rows.map(row => <tr key={row.label}>
        <th scope="row" className="px-3 py-2 font-medium capitalize">{row.label}</th>
        <td className="px-3 py-2"><EvidenceValue evidence={row.before} suffix={row.suffix} /></td>
        <td className="px-3 py-2"><EvidenceValue evidence={row.after} suffix={row.suffix} /></td>
      </tr>)}</tbody>
    </table>
  </TableRegion>;
}

function PartitionChart({ title, counts }: { title: string; counts: unknown }) {
  const rows = objectEntries(counts).filter(([, count]) => safeNumber(count) !== undefined)
    .map(([partition, count]) => ({ partition, count: safeNumber(count) as number }));
  if (!rows.length) return <p className="rounded-lg border border-dashed border-[var(--line)] p-4 text-sm text-[var(--muted)]">{title}: partition counts unavailable.</p>;
  const total = rows.reduce((sum, row) => sum + row.count, 0);
  return <figure className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
    <figcaption className="mb-3 text-sm font-semibold">{title}</figcaption>
    <div className="flex h-3 overflow-hidden rounded-full bg-[var(--surface-soft)]" role="img" aria-label={`${title}: ${rows.map(row => `${row.partition} ${row.count}`).join(', ')}`}>
      {rows.map((row, index) => <span key={row.partition} title={`${row.partition}: ${row.count.toLocaleString()}`} style={{
        width: `${total ? row.count / total * 100 : 0}%`,
        background: `var(--chart-series-${['one', 'two', 'three', 'four'][index % 4]})`,
      }} />)}
    </div>
    <ul className="mt-3 grid gap-2 text-xs sm:grid-cols-2">{rows.map((row, index) => <li key={row.partition} className="flex min-w-0 items-center justify-between gap-2">
      <span className="flex min-w-0 items-center gap-2"><i aria-hidden="true" className="h-2.5 w-2.5 shrink-0 rounded-sm" style={{ background: `var(--chart-series-${['one', 'two', 'three', 'four'][index % 4]})` }} /><span className="truncate">{row.partition}</span></span>
      <strong className="tabular-nums">{row.count.toLocaleString()} <span className="font-normal text-[var(--muted)]">{total ? `(${(row.count / total * 100).toFixed(1)}%)` : ''}</span></strong>
    </li>)}</ul>
  </figure>;
}

function ConfusionMatrix({ metrics }: { metrics: Record<string, unknown> }) {
  const matrix = metrics.confusionMatrix ?? metrics.confusion_matrix;
  if (!Array.isArray(matrix) || matrix.length === 0 || matrix.length > 50
    || !matrix.every(row => Array.isArray(row) && row.length === matrix.length
      && row.every(value => Number.isSafeInteger(value) && Number(value) >= 0))) return null;
  const labelsRaw = metrics.classLabels ?? metrics.class_labels;
  const labels = Array.isArray(labelsRaw) && labelsRaw.length === matrix.length
    ? labelsRaw.map(String) : matrix.map((_, index) => `Class ${index + 1}`);
  return <TableRegion label="Recorded confusion matrix" className="mt-4">
    <p className="mb-2 text-xs text-[var(--muted)]">Recorded confusion matrix · rows are actual classes; columns are predicted classes.</p>
    <table className="w-auto border-separate border-spacing-1 text-xs"><caption className="sr-only">Recorded classification confusion matrix</caption>
      <thead><tr><th className="p-2">Actual / Predicted</th>{labels.map(label => <th key={label} scope="col" className="p-2">{label}</th>)}</tr></thead>
      <tbody>{matrix.map((row, index) => <tr key={index}><th scope="row" className="p-2 text-left">{labels[index]}</th>{(row as number[]).map((count, column) => <td key={column} className="rounded bg-[var(--surface-soft)] p-2 text-center font-mono tabular-nums">{count.toLocaleString()}</td>)}</tr>)}</tbody>
    </table>
  </TableRegion>;
}

function EvaluationMetrics({ evaluation, label }: { evaluation: ModelEvaluation | undefined; label: string }) {
  const metrics = evaluation?.metrics ?? {};
  const values = Object.entries(metrics).filter(([key, value]) =>
    !['confusionMatrix', 'perClassMetrics', 'evaluatedRecordIds', 'evaluationEvidence'].includes(key)
    && safeNumber(value) !== undefined);
  return <article className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
    <h3 className="text-sm font-semibold">{label}</h3>
    {!evaluation ? <p className="mt-3 text-sm text-[var(--muted)]">Select an evaluation to inspect its recorded evidence.</p> : <>
      <dl className="mt-3 grid gap-x-4 gap-y-2 text-xs sm:grid-cols-2">
        <dt className="text-[var(--muted)]">Evaluation</dt><dd className="break-all font-mono">{evaluation.id}</dd>
        <dt className="text-[var(--muted)]">Model artifact</dt><dd className="break-all font-mono">{evaluation.modelArtifactId}</dd>
        <dt className="text-[var(--muted)]">Origin</dt><dd>{String(metrics.evidenceOrigin ?? 'Legacy / unspecified')}</dd>
        <dt className="text-[var(--muted)]">Task / target</dt><dd>{String(metrics.taskType ?? 'Unavailable')} / {evaluation.targetColumn || 'Unavailable'}</dd>
        <dt className="text-[var(--muted)]">Evaluation partition</dt><dd>{String(metrics.evaluationLabel ?? metrics.evaluationPartition ?? 'Not recorded')} · {evaluation.splitStrategy}</dd>
        <dt className="text-[var(--muted)]">Evaluated samples</dt><dd>{String(metrics.evaluatedSamples ?? 'Unavailable')}</dd>
        <dt className="text-[var(--muted)]">Evaluation time</dt><dd>{evaluation.completedAt ? new Date(evaluation.completedAt).toLocaleString() : 'Not recorded'}</dd>
        {Array.isArray(metrics.classLabels) && <><dt className="text-[var(--muted)]">Class order</dt><dd className="break-words">{metrics.classLabels.map(String).join(' · ')}</dd></>}
        {typeof metrics.outputInterpretation === 'string' && <><dt className="text-[var(--muted)]">Prediction interpretation</dt><dd>{metrics.outputInterpretation}</dd></>}
      </dl>
      {values.length > 0 ? <dl className="mt-4 grid gap-2 sm:grid-cols-2 lg:grid-cols-3">{values.map(([name, value]) => <div key={name} className="rounded-md bg-[var(--surface-soft)] p-2">
        <dt className="text-xs capitalize text-[var(--muted)]">{labelize(name)}</dt><dd className="mt-1 font-mono text-sm tabular-nums">{Number(value).toLocaleString(undefined, { maximumFractionDigits: 6 })}</dd>
      </div>)}</dl> : <p className="mt-3 text-sm text-[var(--muted)]">No numeric metric values were recorded.</p>}
      {record(metrics.perClassMetrics ?? metrics.per_class_metrics) && Object.keys(record(metrics.perClassMetrics ?? metrics.per_class_metrics)).length > 0 && <TableRegion label="Per-class metrics" className="mt-4">
        <h4 className="mb-2 text-xs font-semibold">Per-class metrics</h4>
        <table className="w-full min-w-[28rem] text-left text-xs"><thead className="bg-[var(--surface-soft)]"><tr><th className="p-2">Class</th><th className="p-2">Precision</th><th className="p-2">Recall</th><th className="p-2">F1</th><th className="p-2">Support</th></tr></thead><tbody className="divide-y divide-[var(--line)]">{objectEntries(metrics.perClassMetrics ?? metrics.per_class_metrics).map(([className, values]) => <tr key={className}><th className="p-2">{className}</th>{['precision', 'recall', 'f1', 'support'].map(metric => <td key={metric} className="p-2 tabular-nums">{safeNumber(valueAt(values, metric))?.toLocaleString(undefined, { maximumFractionDigits: 4 }) ?? 'Unavailable'}</td>)}</tr>)}</tbody></table>
      </TableRegion>}
      <ConfusionMatrix metrics={metrics} />
    </>}
  </article>;
}

export function operationalCounts(data: ImpactAnalysis) {
  const raw = data.recordedMetrics;
  if (raw) return Object.entries(raw)
    .filter(([, count]) => Number.isSafeInteger(count) && count >= 0)
    .map(([key, count]) => ({ key, label: operationalMetricLabels[key] ?? labelize(key), count }));
  const legacyLabels = [
    ['Findings', 'Persisted findings'],
    ['Open findings', 'Open findings'],
    ['High severity', 'High-severity findings'],
    ['Operations', 'Recorded operations'],
    ['Affected rows', 'Affected rows'],
  ];
  return legacyLabels.map(([key, label]) => ({
    key,
    label,
    count: data.metrics.find(metric => metric.metric === key)?.contaminated,
  }));
}

export function ImpactAnalysisPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const initialRepairId = useRef(searchParams.get('repair_operation_id') ?? '');
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [operations, setOperations] = useState<DatasetOperationRecord[]>([]);
  const [evaluations, setEvaluations] = useState<ModelEvaluation[]>([]);
  const [datasetId, setDatasetId] = useState(searchParams.get('dataset_id') ?? '');
  const [repairId, setRepairId] = useState(searchParams.get('repair_operation_id') ?? '');
  const [baselineId, setBaselineId] = useState('');
  const [correctedId, setCorrectedId] = useState('');
  const [comparisonMode, setComparisonMode] = useState<string>('strict_identical_population');
  const [comparison, setComparison] = useState<ModelEvaluationComparison | null>(null);
  const [analysis, setAnalysis] = useState<ImpactAnalysis>();
  const [verificationResult, setVerificationResult] = useState<Record<string, unknown>>();
  const [activeTab, setActiveTab] = useState<TabId>('overview');
  const [listLoading, setListLoading] = useState(true);
  const [scopeLoading, setScopeLoading] = useState(false);
  const [analysisLoading, setAnalysisLoading] = useState(false);
  const [reloadKey, setReloadKey] = useState(0);
  const [verificationBusy, setVerificationBusy] = useState(false);
  const [comparisonBusy, setComparisonBusy] = useState(false);
  const [error, setError] = useState('');
  const [scopeError, setScopeError] = useState('');
  const [verificationError, setVerificationError] = useState('');
  const [comparisonError, setComparisonError] = useState('');
  const scopeVersion = useRef(0);
  const comparisonVersion = useRef(0);

  useEffect(() => {
    let active = true;
    getDatasets().then(rows => {
      if (!active) return;
      setDatasets(rows);
      const requested = searchParams.get('dataset_id');
      setDatasetId(requested && rows.some(row => row.id === requested) ? requested : rows[0]?.id ?? '');
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof Error ? cause.message : 'Datasets could not be loaded.');
    }).finally(() => { if (active) setListLoading(false); });
    return () => { active = false; };
  // Initial URL scope is intentionally read once; later scope changes use local state and URL updates.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    scopeVersion.current += 1;
    comparisonVersion.current += 1;
    setVerificationBusy(false);
    setComparisonBusy(false);
    if (!datasetId) {
      setOperations([]);
      setEvaluations([]);
      setRepairId('');
      setAnalysis(undefined);
      return;
    }
    let active = true;
    setRepairId('');
    setBaselineId('');
    setCorrectedId('');
    setComparison(null);
    setVerificationResult(undefined);
    setAnalysis(undefined);
    setScopeError('');
    setScopeLoading(true);
    Promise.all([
      getDatasetOperationHistory(datasetId),
      getModelEvaluations(undefined, datasetId, 0, 100),
    ]).then(([operationRows, evaluationRows]) => {
      if (!active) return;
      const available = operationRows.filter(operation => operation.status === 'completed'
        && (!!operation.outputFilename || !!operation.outputFileSha256));
      setOperations(available);
      setEvaluations(evaluationRows.filter(evaluation => evaluation.status === 'completed'));
      const requestedOperation = initialRepairId.current || searchParams.get('repair_operation_id');
      setRepairId(requestedOperation && available.some(item => item.id === requestedOperation) ? requestedOperation : '');
      initialRepairId.current = '';
    }).catch((cause: unknown) => {
      if (active) setScopeError(cause instanceof Error ? cause.message : 'Repair and evaluation history could not be loaded.');
    }).finally(() => { if (active) setScopeLoading(false); });
    return () => { active = false; };
  // Selection is deliberately dataset-scoped; URL values are initial context, not a second source of truth.
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [datasetId, reloadKey]);

  useEffect(() => {
    const next = new URLSearchParams(searchParams);
    if (datasetId) next.set('dataset_id', datasetId);
    else next.delete('dataset_id');
    if (repairId) next.set('repair_operation_id', repairId);
    else next.delete('repair_operation_id');
    setSearchParams(next, { replace: true });
  }, [datasetId, repairId, setSearchParams]); // searchParams changes only through this workspace.

  useEffect(() => {
    if (!datasetId) return;
    const requestVersion = ++scopeVersion.current;
    let active = true;
    setAnalysis(undefined);
    setAnalysisLoading(true);
    setVerificationBusy(false);
    setVerificationError('');
    getImpactAnalysis(datasetId, repairId || undefined).then(result => {
      if (active && requestVersion === scopeVersion.current) setAnalysis(result);
    }).catch((cause: unknown) => {
      if (active && requestVersion === scopeVersion.current) setScopeError(cause instanceof Error ? cause.message : 'Impact evidence could not be loaded.');
    }).finally(() => { if (active && requestVersion === scopeVersion.current) setAnalysisLoading(false); });
    return () => { active = false; };
  }, [datasetId, repairId, reloadKey]);

  const selectedDataset = datasets.find(dataset => dataset.id === datasetId);
  const selectedOperation = operations.find(operation => operation.id === repairId);
  const backendAnalysis = record(analysis?.analysis);
  const findings = record(valueAt(backendAnalysis, 'findings'));
  const rows = record(valueAt(backendAnalysis, 'rows'));
  const quality = record(valueAt(backendAnalysis, 'dataset_quality'));
  const partition = record(valueAt(backendAnalysis, 'partition_impact'));
  const verification = record(valueAt(backendAnalysis, 'leakage_verification'));
  const activeVerification = verificationResult ?? (Object.keys(verification).length ? verification : undefined);
  const verifiedFindings = record(valueAt(activeVerification, 'verified_resolved_findings'));
  const newFindings = record(valueAt(activeVerification, 'newly_introduced_findings'));
  const residualFindings = record(valueAt(activeVerification, 'residual_matched_findings'));
  const verificationBefore = record(valueAt(activeVerification, 'before'));
  const verificationAfter = record(valueAt(activeVerification, 'after'));
  const byDetectorBefore = record(valueAt(verificationBefore, 'by_detector'));
  const byDetectorAfter = record(valueAt(verificationAfter, 'by_detector'));
  const byDetectorInitial = record(valueAt(findings, 'by_detector_type'));
  const bySeverity = record(valueAt(findings, 'by_severity'));
  const detectorApplicabilityBefore = record(valueAt(activeVerification, 'detector_applicability_before'));
  const detectorApplicabilityAfter = record(valueAt(activeVerification, 'detector_applicability_after'));
  const detectorFindingMatches = record(valueAt(activeVerification, 'detector_finding_matches'));
  const detectorEvidence = record(valueAt(activeVerification, 'detectors'));
  const transitions = record(valueAt(partition, 'record_transitions'));
  const transitionCounts = record(valueAt(transitions, 'transition_counts'));
  const selectedBaseline = evaluations.find(item => item.id === baselineId);
  const selectedCorrected = evaluations.find(item => item.id === correctedId);
  const matchedEvidence = record(valueAt(comparison?.comparison, 'matched_record_comparison'));
  const comparisonCompatibility = record(valueAt(comparison?.comparison, 'compatibility'));
  const deltas = record(valueAt(comparison?.comparison, 'metric_deltas'));
  const metricDirections = record(valueAt(comparison?.comparison, 'metric_directions'));

  const runVerification = async () => {
    if (!repairId || verificationBusy) return;
    const requestVersion = scopeVersion.current;
    const datasetAtRequest = datasetId;
    const repairAtRequest = repairId;
    setVerificationBusy(true);
    setVerificationError('');
    setVerificationResult(undefined);
    try {
      const result = await verifyImpactAnalysis(datasetId, repairId);
      if (requestVersion !== scopeVersion.current) return;
      setVerificationResult(result);
      try {
        const refreshed = await getImpactAnalysis(datasetAtRequest, repairAtRequest);
        if (requestVersion === scopeVersion.current) setAnalysis(refreshed);
      } catch {
        if (requestVersion === scopeVersion.current) setScopeError('Verification completed successfully, but refreshed impact evidence could not be loaded.');
      }
    } catch (cause) {
      if (requestVersion === scopeVersion.current) setVerificationError(cause instanceof Error ? cause.message : 'Leakage verification failed.');
    } finally {
      if (requestVersion === scopeVersion.current) setVerificationBusy(false);
    }
  };

  const runComparison = async () => {
    if (!baselineId || !correctedId || baselineId === correctedId || comparisonBusy) return;
    const requestVersion = ++comparisonVersion.current;
    setComparisonBusy(true);
    setComparisonError('');
    setComparison(null);
    try {
      const result = await compareModelEvaluations(baselineId, correctedId, comparisonMode);
      if (requestVersion === comparisonVersion.current) setComparison(result);
    } catch (cause) {
      if (requestVersion === comparisonVersion.current) setComparisonError(cause instanceof Error ? cause.message : 'Evaluation comparison failed.');
    } finally {
      if (requestVersion === comparisonVersion.current) setComparisonBusy(false);
    }
  };

  const operationLabel = (item: DatasetOperationRecord) =>
    `${item.operationType.replaceAll('_', ' ')} · ${item.completedAt ? new Date(item.completedAt).toLocaleDateString() : item.id.slice(0, 8)} · ${item.id.slice(0, 8)}`;
  const measureRows = useMemo(() => [
    { label: 'record count', before: valueAt(rows, 'original_count'), after: valueAt(rows, 'retained_count') },
    { label: 'net row-count change', before: undefined, after: valueAt(rows, 'net_row_count_change') },
    { label: 'unique affected records', before: undefined, after: valueAt(rows, 'unique_affected') },
    { label: 'verified removed records', before: undefined, after: valueAt(rows, 'removed_count') },
    { label: 'verified quarantined records', before: undefined, after: valueAt(rows, 'quarantined_count') },
    { label: 'data retention rate', before: undefined, after: valueAt(rows, 'retention_rate'), suffix: '%' },
  ], [rows]);

  const evalMetricRows = useMemo(() => {
    const left = record(selectedBaseline?.metrics);
    const right = record(selectedCorrected?.metrics);
    const shared = Object.keys(left).filter(key => safeNumber(left[key]) !== undefined && safeNumber(right[key]) !== undefined);
    return shared.map(key => ({ metric: key, baseline: safeNumber(left[key])!, corrected: safeNumber(right[key])! }));
  }, [selectedBaseline, selectedCorrected]);
  const detectorChartRows = [...new Set([
    ...Object.keys(detectorEvidence),
    ...Object.keys(byDetectorBefore),
    ...Object.keys(byDetectorAfter),
  ])]
    .map(detector => {
      const evidence = record(detectorEvidence[detector]);
      const beforeMeasure = record(valueAt(evidence, 'original_scan_count'));
      const afterMeasure = record(valueAt(evidence, 'repaired_scan_count'));
      return {
        detector: labelize(detector),
        before: safeNumber(valueAt(beforeMeasure, 'value')) ?? safeNumber(byDetectorBefore[detector]),
        after: safeNumber(valueAt(afterMeasure, 'value')) ?? safeNumber(byDetectorAfter[detector]),
      };
    })
    .filter(row => row.before !== undefined || row.after !== undefined);
  const detectorEvidenceRows = [...new Set([
    ...Object.keys(byDetectorInitial),
    ...Object.keys(detectorEvidence),
    ...Object.keys(byDetectorBefore),
    ...Object.keys(byDetectorAfter),
    ...Object.keys(detectorApplicabilityBefore),
    ...Object.keys(detectorApplicabilityAfter),
    ...Object.keys(detectorFindingMatches),
  ])].map(detector => {
    const match = record(detectorFindingMatches[detector]);
    const current = record(detectorEvidence[detector]);
    const originalScan = record(valueAt(current, 'original_scan_count'));
    const repairedScan = record(valueAt(current, 'repaired_scan_count'));
    const identityMatch = record(valueAt(current, 'identity_matching'));
    const comparisonEvidence = record(valueAt(current, 'comparison'));
    const applicabilityLabel = (value: unknown) => {
      if (typeof value === 'string') return labelize(value);
      const state = record(value).status;
      return typeof state === 'string' ? labelize(state) : 'Unavailable';
    };
    return {
      detector,
      persisted: safeNumber(byDetectorInitial[detector]),
      before: safeNumber(valueAt(originalScan, 'value')) ?? safeNumber(byDetectorBefore[detector]),
      after: safeNumber(valueAt(repairedScan, 'value')) ?? safeNumber(byDetectorAfter[detector]),
      beforeApplicability: applicabilityLabel(valueAt(
        record(valueAt(current, 'applicability')), 'original',
      ) ?? detectorApplicabilityBefore[detector]),
      afterApplicability: applicabilityLabel(valueAt(
        record(valueAt(current, 'applicability')), 'repaired',
      ) ?? detectorApplicabilityAfter[detector]),
      matchStatus: typeof identityMatch.status === 'string'
        ? labelize(identityMatch.status)
        : typeof match.status === 'string' ? labelize(match.status) : 'Not compared',
      comparisonStatus: typeof comparisonEvidence.status === 'string'
        ? labelize(comparisonEvidence.status) : 'Not compared',
      matchReason: typeof identityMatch.reason === 'string'
        ? identityMatch.reason
        : typeof match.reason === 'string' ? match.reason
          : typeof comparisonEvidence.reason === 'string' ? comparisonEvidence.reason : '',
      resolved: safeNumber(identityMatch.verified_resolved_findings) ?? safeNumber(match.verified_resolved_findings),
      residual: safeNumber(identityMatch.matched_residual_findings) ?? safeNumber(match.residual_matched_findings),
      introduced: safeNumber(identityMatch.newly_introduced_findings) ?? safeNumber(match.newly_introduced_findings),
      unmatchedBefore: safeNumber(identityMatch.unmatched_original_findings) ?? safeNumber(match.unmatched_initial_findings),
      unmatchedAfter: safeNumber(identityMatch.unmatched_repaired_findings) ?? safeNumber(match.unmatched_after_findings),
      beforeScanStatus: typeof originalScan.status === 'string' ? labelize(originalScan.status) : 'Not measured',
      afterScanStatus: typeof repairedScan.status === 'string' ? labelize(repairedScan.status) : 'Not measured',
    };
  });

  const activeTabContent = () => {
    if (!analysis) return null;
    if (activeTab === 'overview') return <div className="space-y-6">
      <Section title="Evidence overview" description="Snapshot metrics are evidence-qualified; missing or unverified values remain unavailable.">
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard label="Original records" value={valueAt(rows, 'original_count') && safeNumber(valueAt(valueAt(rows, 'original_count'), 'value'))?.toLocaleString()} />
          <MetricCard label="Retained records" value={safeNumber(valueAt(valueAt(rows, 'retained_count'), 'value'))?.toLocaleString()} />
          <MetricCard label="Retention rate" value={safeNumber(valueAt(valueAt(rows, 'retention_rate'), 'value')) === undefined ? undefined : `${(Number(valueAt(valueAt(rows, 'retention_rate'), 'value')) * 100).toFixed(1)}%`} />
          <MetricCard label="Unique affected records" value={safeNumber(valueAt(valueAt(rows, 'unique_affected'), 'value'))?.toLocaleString()} note={String(valueAt(valueAt(rows, 'unique_affected'), 'status') ?? 'Evidence unavailable')} />
          <MetricCard label="Unique affected entities" value={safeNumber(valueAt(valueAt(rows, 'unique_affected_entities'), 'value'))?.toLocaleString()} note={String(valueAt(valueAt(rows, 'unique_affected_entities'), 'status') ?? 'Evidence unavailable')} />
        </div>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard label="Persisted findings" value={safeNumber(valueAt(findings, 'persisted_total'))?.toLocaleString()} />
          <MetricCard label="Workflow-recorded resolved" value={safeNumber(valueAt(findings, 'recorded_resolved'))?.toLocaleString()} note="Workflow status; not independent verification." />
          <MetricCard label="Verified resolved findings" value={safeNumber(valueAt(verifiedFindings, 'value'))?.toLocaleString()} note={String(valueAt(verifiedFindings, 'status') ?? 'Verification not performed')} />
          <MetricCard label="Residual scan findings" value={safeNumber(valueAt(activeVerification, 'residual_findings'))?.toLocaleString()} note="Actual post-repair scan count." />
          <MetricCard label="Model comparison status" value={comparison ? String(valueAt(comparisonCompatibility, 'status') ?? 'Unavailable') : 'Not run'} note="A model comparison is initiated explicitly in Model performance." />
        </div>
      </Section>
      <div className="grid gap-4 lg:grid-cols-2">
        <article className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
          <h3 className="text-sm font-semibold">Selected scope</h3>
          <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-[9rem_1fr]">
            <dt className="text-[var(--muted)]">Dataset</dt><dd>{selectedDataset?.name ?? 'Unavailable'}</dd>
            <dt className="text-[var(--muted)]">Original artifact</dt><dd className="break-all font-mono text-xs">{String(valueAt(valueAt(backendAnalysis, 'original_artifact'), 'sha256') ?? 'Not verified')}</dd>
            <dt className="text-[var(--muted)]">Repaired artifact</dt><dd>{selectedOperation ? operationLabel(selectedOperation) : 'No repair selected'}</dd>
            <dt className="text-[var(--muted)]">Analysis timestamp</dt><dd>{String(valueAt(backendAnalysis, 'created_at') ?? 'Not recorded')}</dd>
          </dl>
        </article>
        <article className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
          <h3 className="text-sm font-semibold">Evidence qualification</h3>
          <p className="mt-2 text-sm text-[var(--muted)]">{String(valueAt(backendAnalysis, 'evidence_source') ?? 'Evidence source not reported.')}</p>
          {Array.isArray(valueAt(backendAnalysis, 'warnings')) && <ul className="mt-3 list-disc space-y-1 pl-5 text-xs text-[var(--muted)]">{(valueAt(backendAnalysis, 'warnings') as unknown[]).filter((item): item is string => typeof item === 'string').map((warning, index) => <li key={index}>{warning}</li>)}</ul>}
        </article>
      </div>
    </div>;

    if (activeTab === 'leakage') return <div className="space-y-5">
      <Section title="Artifact-aware leakage verification" description="Verification runs only on explicit request and requires a completed, selected repair operation.">
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
          <div><p className="text-sm font-semibold">{selectedOperation ? 'Ready to verify selected repair' : 'Select a completed repair artifact'}</p>
            <p className="mt-1 text-xs text-[var(--muted)]">{selectedOperation ? operationLabel(selectedOperation) : 'The original artifact will not be substituted for a missing repair artifact.'}</p></div>
          <button type="button" disabled={!selectedOperation || verificationBusy} onClick={runVerification} className="button-primary min-h-10 disabled:cursor-not-allowed disabled:opacity-50">{verificationBusy ? 'Verifying…' : 'Run leakage verification'}</button>
        </div>
        {verificationError && <div role="alert" className="state-panel state-error"><p>{verificationError}</p><button className="button-secondary mt-2" type="button" disabled={verificationBusy} onClick={runVerification}>Retry verification</button></div>}
        {verificationBusy && <p role="status" className="text-sm text-[var(--muted)]">The selected original and repaired artifacts are being checked. No estimated progress is shown.</p>}
        {activeVerification && <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          <MetricCard label="Initial comparable findings" value={safeNumber(valueAt(activeVerification, 'comparable_findings_before'))?.toLocaleString()} />
          <MetricCard label="Verified resolved" value={safeNumber(valueAt(verifiedFindings, 'value'))?.toLocaleString()} note={String(valueAt(verifiedFindings, 'status') ?? 'Unavailable')} />
          <MetricCard label="Matched residual findings" value={safeNumber(valueAt(residualFindings, 'value'))?.toLocaleString()} note={`Unmatched scan findings: ${String(valueAt(residualFindings, 'unmatched_after_scan_findings') ?? 'Unavailable')}`} />
          <MetricCard label="Newly introduced" value={safeNumber(valueAt(newFindings, 'value'))?.toLocaleString()} note={String(valueAt(newFindings, 'status') ?? 'Unavailable')} />
          <MetricCard label="Post-repair scan findings" value={safeNumber(valueAt(activeVerification, 'residual_findings'))?.toLocaleString()} note="Scan count; not the matched residual count." />
          <MetricCard label="Comparable net finding reduction" value={safeNumber(valueAt(activeVerification, 'comparable_net_finding_reduction_rate')) === undefined ? undefined : `${(Number(valueAt(activeVerification, 'comparable_net_finding_reduction_rate')) * 100).toFixed(1)}%`} />
          <MetricCard label="Verification completed" value={String(valueAt(activeVerification, 'completed_at') ?? 'Not recorded')} />
          <MetricCard label="Verification status" value={String(valueAt(activeVerification, 'execution_status') ?? valueAt(activeVerification, 'status') ?? 'Not performed')} />
        </div>}
        {verification && Object.keys(verification).length === 0 && !verificationBusy && <p className="text-sm text-[var(--muted)]">No verification evidence is recorded for this selected artifact.</p>}
      </Section>
      <Section title="Findings by detector" description="Persisted findings and independent before/after scan evidence are separate measures.">
        <div className="grid gap-4 lg:grid-cols-2">
        <TableRegion label="Detector comparison" className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)]">
          <table className="w-full min-w-[760px] text-left text-xs">
            <thead className="bg-[var(--surface-soft)] text-[var(--muted)]">
              <tr>
                <th className="p-3 font-semibold">Detector</th>
                <th className="p-3 font-semibold">Persisted historical</th>
                <th className="p-3 font-semibold">Original scan</th>
                <th className="p-3 font-semibold">Repaired scan</th>
                <th className="p-3 font-semibold">Applicability</th>
                <th className="p-3 font-semibold">Comparison</th>
                <th className="p-3 font-semibold">Identity match</th>
              </tr>
            </thead>
            <tbody>
              {detectorEvidenceRows.length ? detectorEvidenceRows.map(row => (
                <tr key={row.detector} className="border-t border-[var(--line)] align-top">
                  <th scope="row" className="p-3 font-medium text-[var(--ink)]">{labelize(row.detector)}</th>
                  <td className="p-3 text-[var(--muted)]">{row.persisted === undefined ? 'Unavailable' : `${row.persisted.toLocaleString()} · recorded`}</td>
                  <td className="p-3 text-[var(--muted)]">{row.before?.toLocaleString() ?? 'Unavailable'} · {row.beforeScanStatus}</td>
                  <td className="p-3 text-[var(--muted)]">{row.after?.toLocaleString() ?? 'Unavailable'} · {row.afterScanStatus}</td>
                  <td className="p-3 text-[var(--muted)]">Original: {row.beforeApplicability}<br />Repaired: {row.afterApplicability}</td>
                  <td className="p-3 text-[var(--muted)]">{row.comparisonStatus}{row.matchReason && <span className="mt-1 block">{row.matchReason}</span>}</td>
                  <td className="p-3 text-[var(--muted)]">
                    <span>{row.matchStatus}</span>
                    {(row.resolved !== undefined || row.residual !== undefined || row.introduced !== undefined) && (
                      <span className="mt-1 block">Resolved {row.resolved?.toLocaleString() ?? 'Unavailable'} · residual {row.residual?.toLocaleString() ?? 'Unavailable'} · new {row.introduced?.toLocaleString() ?? 'Unavailable'}</span>
                    )}
                    {(row.unmatchedBefore !== undefined || row.unmatchedAfter !== undefined) && (
                      <span className="mt-1 block">Unmatched original {row.unmatchedBefore?.toLocaleString() ?? 'Unavailable'} · repaired {row.unmatchedAfter?.toLocaleString() ?? 'Unavailable'}</span>
                    )}
                    {row.matchReason && <span className="mt-1 block">{row.matchReason}</span>}
                  </td>
                </tr>
              )) : <tr><td colSpan={7} className="p-4 text-center text-[var(--muted)]">Detector evidence is unavailable for this scope.</td></tr>}
            </tbody>
          </table>
        </TableRegion>
          <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
            <h3 className="text-sm font-semibold">Persisted findings by severity</h3>
            {Object.keys(bySeverity).length ? <dl className="mt-3 space-y-2">{objectEntries(bySeverity).map(([severity, count]) => <div key={severity} className="flex justify-between gap-3 text-sm"><dt className="capitalize">{labelize(severity)}</dt><dd className="font-mono tabular-nums">{safeNumber(count)?.toLocaleString() ?? 'Unavailable'}</dd></div>)}</dl> : <p className="mt-2 text-sm text-[var(--muted)]">Severity evidence is unavailable.</p>}
          </div>
        </div>
        {detectorChartRows.length > 0 && <figure className="h-72 min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
          <figcaption className="mb-2 text-sm font-semibold">Independent verification scan findings by detector</figcaption>
          <ResponsiveContainer width="100%" height="90%"><BarChart data={detectorChartRows} margin={{ top: 8, right: 12, bottom: 8, left: 4 }}>
            <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" />
            <XAxis dataKey="detector" tick={{ fill: 'var(--muted)', fontSize: 10 }} interval={0} angle={-12} textAnchor="end" height={52} />
            <YAxis allowDecimals={false} tick={{ fill: 'var(--muted)', fontSize: 10 }} />
            <Tooltip contentStyle={chartTooltip} itemStyle={chartTooltipText} labelStyle={chartTooltipText} />
            <Bar isAnimationActive={false} dataKey="before" name="Original scan" fill="var(--chart-series-one)" radius={[3, 3, 0, 0]} />
            <Bar isAnimationActive={false} dataKey="after" name="Repaired scan" fill="var(--chart-series-two)" radius={[3, 3, 0, 0]} />
          </BarChart></ResponsiveContainer>
        </figure>}
        <p className="text-xs text-[var(--muted)]">Recorded workflow resolution is not independent verification. Inapplicable, unmatched and unavailable detector results are not classified as resolved; zero supported findings does not certify the dataset as leakage-free.</p>
      </Section>
    </div>;

    if (activeTab === 'quality') return <Section title="Dataset quality" description="Verified artifact counts are distinct from identity-verified record dispositions. Fewer rows or columns are not automatically an improvement.">
      {!repairId && <p className="rounded-lg border border-dashed border-[var(--line)] p-4 text-sm text-[var(--muted)]">Select a completed repair artifact to view before/after artifact measurements.</p>}
      <EvidenceTable rows={measureRows} />
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {[
          ['Columns before', valueAt(quality, 'columns_before')],
          ['Columns after', valueAt(quality, 'columns_after')],
          ['Missing values before', valueAt(quality, 'missing_values_before')],
          ['Missing values after', valueAt(quality, 'missing_values_after')],
          ['Missing-value rate before', valueAt(quality, 'missing_value_rate_before')],
          ['Missing-value rate after', valueAt(quality, 'missing_value_rate_after')],
          ['Duplicate rows before', valueAt(quality, 'duplicate_rows_before')],
          ['Duplicate rows after', valueAt(quality, 'duplicate_rows_after')],
        ].map(([label, value]) => <MetricCard key={String(label)} label={String(label)} value={safeNumber(value) === undefined ? undefined : String(label).toLowerCase().includes('rate') ? `${(Number(value) * 100).toFixed(2)}%` : Number(value).toLocaleString()} />)}
      </div>
      <div className="rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] p-3 text-xs text-[var(--muted)]">
        Removed and quarantined identities can overlap. {String(valueAt(valueAt(rows, 'removed_quarantined_overlap'), 'categories_overlap') === true ? 'The backend confirms quarantine is a subset of removed records for this lineage.' : 'No overlap relationship is assumed.' )}
        {' '}Net row-count change is not an exact removed-record count.
      </div>
    </Section>;

    if (activeTab === 'partition') {
      const before = record(valueAt(partition, 'before'));
      const after = record(valueAt(partition, 'after'));
      const classesBefore = record(valueAt(before, 'class_distribution'));
      const classesAfter = record(valueAt(after, 'class_distribution'));
      const byOriginalPartition = record(valueAt(transitions, 'dispositions_by_original_partition'));
      return <div className="space-y-5">
        <Section title="Partition composition" description={String(valueAt(partition, 'reason') ?? `Evidence status: ${String(valueAt(partition, 'status') ?? 'unavailable')}. Labels and partition column are read from the selected artifact evidence.`)}>
          <p className="text-xs text-[var(--muted)]">Configured partition column: {String(valueAt(partition, 'partition_column') ?? 'Not reported')} · Missing labels: {String(valueAt(before, 'missing_partition_labels') ?? 'Unavailable')} original / {String(valueAt(after, 'missing_partition_labels') ?? 'Unavailable')} selected</p>
          <div className="grid gap-4 lg:grid-cols-2">
            <PartitionChart title="Original artifact" counts={valueAt(before, 'partition_counts')} />
            <PartitionChart title="Selected repaired artifact" counts={valueAt(after, 'partition_counts')} />
          </div>
        </Section>
        <Section title="Verified record transitions" description="Transitions require identity-verified retained records; aggregate partition counts are not used to infer moves.">
          {valueAt(transitions, 'status') === 'measured' ? <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
            <MetricCard label="Reassigned records" value={safeNumber(valueAt(transitions, 'reassigned_records'))?.toLocaleString()} />
            <MetricCard label="Retained in original partition" value={safeNumber(valueAt(transitions, 'retained_in_original_partition'))?.toLocaleString()} />
            {Object.entries(byOriginalPartition).map(([name, detail]) => <MetricCard key={name} label={`${name} · original partition dispositions`} value={`retained ${String(valueAt(detail, 'retained_records') ?? '—')} / reassigned ${String(valueAt(detail, 'reassigned_records') ?? '—')} / removed ${String(valueAt(detail, 'removed_records') ?? '—')} / quarantined ${String(valueAt(detail, 'quarantined_records') ?? '—')}`} />)}
          </div> : <p className="rounded-lg border border-dashed border-[var(--line)] p-4 text-sm text-[var(--muted)]">{String(valueAt(transitions, 'reason') ?? 'Verified record-level partition transitions are unavailable for this artifact lineage.')}</p>}
          {Object.keys(transitionCounts).length > 0 && <ul className="grid gap-2 sm:grid-cols-2">{objectEntries(transitionCounts).map(([transition, count]) => <li key={transition} className="flex justify-between rounded-md border border-[var(--line)] p-3 text-sm"><span>{transition}</span><strong className="tabular-nums">{safeNumber(count)?.toLocaleString() ?? 'Unavailable'}</strong></li>)}</ul>}
        </Section>
        <Section title="Target-class distribution" description="Counts are reported only where the backend observed a configured target column.">
          <div className="grid gap-4 lg:grid-cols-2">{[
            ['Original', classesBefore], ['Selected artifact', classesAfter],
          ].map(([title, distributions]) => <article key={String(title)} className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
            <h3 className="text-sm font-semibold">{String(title)}</h3>
            {Object.keys(record(distributions)).length ? <div className="mt-3 space-y-3">{objectEntries(distributions).map(([partitionName, classes]) => <div key={partitionName}><h4 className="text-xs font-medium">{partitionName}</h4><dl className="mt-1 grid grid-cols-2 gap-1 text-xs">{objectEntries(classes).map(([className, count]) => <div key={className} className="flex justify-between gap-2"><dt className="truncate">{className}</dt><dd>{safeNumber(count)?.toLocaleString() ?? 'Unavailable'}</dd></div>)}</dl></div>)}</div> : <p className="mt-2 text-sm text-[var(--muted)]">Class distribution not reported.</p>}
          </article>)}</div>
          <p className="text-xs text-[var(--muted)]">Partition-integrity detector evidence is not inferred from a completed repair or from composition. {String(valueAt(valueAt(partition, 'integrity_assessment'), 'reason') ?? '')}</p>
        </Section>
      </div>;
    }

    if (activeTab === 'performance') return <div className="space-y-5">
      <Section title="Scientific model comparison" description="Comparison purpose is sent to the backend; only backend-qualified compatible results expose metric differences. Results are observational, not causal or statistical-significance claims.">
        {scopeError && <p role="alert" className="state-panel state-error">{scopeError}</p>}
        {evaluations.length === 0 ? <p className="rounded-lg border border-dashed border-[var(--line)] p-4 text-sm text-[var(--muted)]">No completed evaluation records are available for this dataset.</p> : <>
          <div className="grid gap-3 lg:grid-cols-3">
            <label className="grid gap-1 text-xs font-medium">Baseline evaluation<select className="min-h-10 rounded-md border border-[var(--line)] bg-[var(--surface)] px-3 text-sm" value={baselineId} onChange={event => { comparisonVersion.current += 1; setComparisonBusy(false); setBaselineId(event.target.value); setComparison(null); }}><option value="">Select evaluation</option>{evaluations.map(item => <option key={item.id} value={item.id}>{item.id.slice(0, 12)} · {item.evaluationType} · {item.modelArtifactId.slice(0, 10)}</option>)}</select></label>
            <label className="grid gap-1 text-xs font-medium">Corrected / comparison evaluation<select className="min-h-10 rounded-md border border-[var(--line)] bg-[var(--surface)] px-3 text-sm" value={correctedId} onChange={event => { comparisonVersion.current += 1; setComparisonBusy(false); setCorrectedId(event.target.value); setComparison(null); }}><option value="">Select evaluation</option>{evaluations.map(item => <option key={item.id} value={item.id}>{item.id.slice(0, 12)} · {item.evaluationType} · {item.modelArtifactId.slice(0, 10)}</option>)}</select></label>
            <label className="grid gap-1 text-xs font-medium">Comparison purpose<select className="min-h-10 rounded-md border border-[var(--line)] bg-[var(--surface)] px-3 text-sm" value={comparisonMode} onChange={event => { comparisonVersion.current += 1; setComparisonBusy(false); setComparisonMode(event.target.value); setComparison(null); }}>{comparisonModes.map(([mode, title]) => <option key={mode} value={mode}>{title}</option>)}</select></label>
          </div>
          <button type="button" className="button-primary min-h-10 disabled:opacity-50" disabled={!baselineId || !correctedId || baselineId === correctedId || comparisonBusy} onClick={runComparison}>{comparisonBusy ? 'Comparing…' : 'Compare selected evaluations'}</button>
          {comparisonError && <div role="alert" className="state-panel state-error"><p>{comparisonError}</p><button type="button" className="button-secondary mt-2" onClick={runComparison}>Retry comparison</button></div>}
          {comparisonBusy && <p role="status" className="text-sm text-[var(--muted)]">Checking evaluation scope, population identities and metric protocol.</p>}
          <div className="grid gap-3 lg:grid-cols-2">
            <EvaluationMetrics evaluation={selectedBaseline} label="Baseline evidence" />
            <EvaluationMetrics evaluation={selectedCorrected} label="Comparison evidence" />
          </div>
          {evalMetricRows.length > 0 && <p className="text-xs text-[var(--muted)]">The values above are independently recorded metrics. They are not a verified comparison unless the result below explicitly permits deltas.</p>}
          {comparison && <article className="space-y-3 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2"><h3 className="text-sm font-semibold">Backend comparison result</h3><span className="rounded-full bg-[var(--accent-soft)] px-2.5 py-1 text-xs font-medium capitalize">{String(valueAt(matchedEvidence, 'performance_assessment') ?? comparison.conclusion).replaceAll('_', ' ')}</span></div>
            <p className="text-sm">Compatibility: <strong>{String(valueAt(comparisonCompatibility, 'status') ?? 'Unavailable')}</strong> · Purpose: {String(valueAt(comparison.comparison, 'comparison_mode') ?? comparisonMode)}</p>
            {Array.isArray(valueAt(comparisonCompatibility, 'reasons')) && <ul className="list-disc space-y-1 pl-5 text-xs text-[var(--muted)]">{(valueAt(comparisonCompatibility, 'reasons') as unknown[]).filter((item): item is string => typeof item === 'string').map((reason, index) => <li key={index}>{reason}</li>)}</ul>}
            {Array.isArray(valueAt(comparisonCompatibility, 'warnings')) && <ul className="list-disc space-y-1 pl-5 text-xs text-[var(--muted)]">{(valueAt(comparisonCompatibility, 'warnings') as unknown[]).filter((item): item is string => typeof item === 'string').map((warning, index) => <li key={index}>{warning}</li>)}</ul>}
            {Object.keys(matchedEvidence).length > 0 && <div className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">
              <MetricCard label="Matched records" value={safeNumber(valueAt(matchedEvidence, 'matched_record_count'))?.toLocaleString()} />
              <MetricCard label="Population relationship" value={String(valueAt(matchedEvidence, 'population_relationship') ?? 'Unavailable')} />
              <MetricCard label="Baseline-only records" value={safeNumber(valueAt(matchedEvidence, 'baseline_only_record_count'))?.toLocaleString()} />
              <MetricCard label="Corrected-only records" value={safeNumber(valueAt(matchedEvidence, 'corrected_only_record_count'))?.toLocaleString()} />
              <MetricCard label="Baseline matched coverage" value={safeNumber(valueAt(matchedEvidence, 'baseline_population_coverage')) === undefined ? undefined : `${(Number(valueAt(matchedEvidence, 'baseline_population_coverage')) * 100).toFixed(1)}%`} />
              <MetricCard label="Corrected matched coverage" value={safeNumber(valueAt(matchedEvidence, 'corrected_population_coverage')) === undefined ? undefined : `${(Number(valueAt(matchedEvidence, 'corrected_population_coverage')) * 100).toFixed(1)}%`} />
              <MetricCard label="Matched evidence status" value={String(valueAt(matchedEvidence, 'status') ?? 'Unavailable')} />
            </div>}
            {valueAt(matchedEvidence, 'status') === 'verified' && <TableRegion label="Matched-record metrics" className="rounded-lg border border-[var(--line)]">
              <table className="w-full min-w-[32rem] text-left text-xs">
                <caption className="p-3 text-left font-semibold">Metrics recomputed on the verified matched subset only</caption>
                <thead className="bg-[var(--surface-soft)]"><tr><th className="p-2">Metric</th><th className="p-2">Baseline matched subset</th><th className="p-2">Corrected matched subset</th></tr></thead>
                <tbody className="divide-y divide-[var(--line)]">{[...new Set([
                  ...Object.keys(record(valueAt(matchedEvidence, 'baseline_metrics'))),
                  ...Object.keys(record(valueAt(matchedEvidence, 'corrected_metrics'))),
                ])].filter(key => safeNumber(valueAt(valueAt(matchedEvidence, 'baseline_metrics'), key)) !== undefined
                  || safeNumber(valueAt(valueAt(matchedEvidence, 'corrected_metrics'), key)) !== undefined).map(key => <tr key={key}>
                    <th className="p-2 capitalize">{labelize(key)}</th>
                    <td className="p-2 font-mono">{safeNumber(valueAt(valueAt(matchedEvidence, 'baseline_metrics'), key))?.toLocaleString(undefined, { maximumFractionDigits: 6 }) ?? 'Unavailable'}</td>
                    <td className="p-2 font-mono">{safeNumber(valueAt(valueAt(matchedEvidence, 'corrected_metrics'), key))?.toLocaleString(undefined, { maximumFractionDigits: 6 }) ?? 'Unavailable'}</td>
                  </tr>)}</tbody>
              </table>
            </TableRegion>}
            {valueAt(comparisonCompatibility, 'status') === 'COMPARABLE' && Object.keys(deltas).length > 0
              ? <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">{Object.entries(deltas).map(([metric, delta]) => {
                const assessment = record(valueAt(matchedEvidence, 'metric_performance'));
                const performance = record(assessment[metric]);
                const points = safeNumber(record(valueAt(comparison.comparison, 'percentage_point_differences'))[metric]);
                const metricBaseline = safeNumber(valueAt(valueAt(comparison.comparison, 'baseline_metrics'), metric));
                const metricCorrected = safeNumber(valueAt(valueAt(comparison.comparison, 'corrected_metrics'), metric));
                return <article key={metric} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
                  <h4 className="text-xs font-semibold capitalize">{labelize(metric)}</h4>
                  <p className="mt-2 font-mono text-lg tabular-nums">{safeNumber(delta) === undefined ? 'Unavailable' : `${Number(delta) > 0 ? '+' : ''}${Number(delta).toFixed(5)}`}</p>
                  {points !== undefined && <p className="text-xs text-[var(--muted)]">{points > 0 ? '+' : ''}{points.toFixed(2)} percentage points</p>}
                  <p className="mt-2 text-xs tabular-nums text-[var(--muted)]">{metricBaseline === undefined ? 'Unavailable' : metricBaseline.toFixed(5)} → {metricCorrected === undefined ? 'Unavailable' : metricCorrected.toFixed(5)}</p>
                  <p className="mt-1 text-xs capitalize">{String(metricDirections[metric] ?? 'Direction unavailable').replaceAll('_', ' ')}</p>
                  <p className="mt-1 text-xs capitalize text-[var(--muted)]">{String(valueAt(performance, 'status') ?? 'Inconclusive').replaceAll('_', ' ')}</p>
                </article>;
              })}</div>
              : <p className="rounded-md bg-[var(--surface-soft)] p-3 text-xs text-[var(--muted)]">Metric differences are withheld unless the backend confirms scientific compatibility. Equal sample counts alone do not establish the same population.</p>}
            <p className="text-xs text-[var(--muted)]">Matched-subset metrics, when present, describe only the verified intersection—not either full evaluation population. No causal or statistical-significance claim is made.</p>
          </article>}
        </>}
      </Section>
    </div>;

    return <Section title="Impact history" description="History is limited to records the current API actually persists. This endpoint returns the latest impact snapshot, not a paginated history of every analysis or verification run.">
      <article className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-4">
        <h3 className="text-sm font-semibold">Latest persisted impact snapshot</h3>
        {backendAnalysis.analysis_id || backendAnalysis.created_at ? <dl className="mt-3 grid gap-2 text-sm sm:grid-cols-[10rem_1fr]">
          <dt className="text-[var(--muted)]">Analysis ID</dt><dd className="break-all font-mono">{String(backendAnalysis.analysis_id ?? 'Not recorded')}</dd>
          <dt className="text-[var(--muted)]">Analysis timestamp</dt><dd>{String(backendAnalysis.created_at ?? 'Not recorded')}</dd>
          <dt className="text-[var(--muted)]">Selected repair</dt><dd>{selectedOperation ? operationLabel(selectedOperation) : 'No repair scope selected'}</dd>
          <dt className="text-[var(--muted)]">Verification</dt><dd>{String(valueAt(verification, 'completed_at') ?? valueAt(verification, 'status') ?? 'Not performed')}</dd>
        </dl> : <p className="mt-2 text-sm text-[var(--muted)]">No persisted analysis timestamp or identifier was returned.</p>}
      </article>
      <p className="text-xs text-[var(--muted)]">No prior entries are synthesized from current workflow state. Verification status is shown only when returned by the selected-scope backend response.</p>
    </Section>;
  };

  const operationsForDataset = operations.filter(item => item.datasetId === datasetId);
  const reportScope = new URLSearchParams();
  if (datasetId) reportScope.set('dataset_id', datasetId);
  if (repairId) reportScope.set('repair_operation_id', repairId);
  if (baselineId && correctedId) {
    reportScope.set('baseline_evaluation_id', baselineId);
    reportScope.set('corrected_evaluation_id', correctedId);
    reportScope.set('comparison_mode', comparisonMode);
  }
  return <div className="page-content min-w-0 space-y-5">
    <header className="page-heading flex-wrap">
      <div><p className="text-xs font-semibold uppercase tracking-[.14em] text-[var(--accent-ink)]">Evidence-driven assurance</p><h1>Impact analysis</h1><p>Inspect verified artifact changes, leakage findings and compatible model evaluation evidence.</p></div>
      <Link className="button-secondary" to={`/reports${reportScope.size ? `?${reportScope.toString()}` : ''}`}>Evidence reports</Link>
    </header>

    <section aria-label="Analysis scope" className="grid gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4 shadow-[var(--depth)] md:grid-cols-2">
      <label className="grid min-w-0 gap-1 text-xs font-semibold">Owned dataset
        <select aria-label="Owned dataset" className="min-h-10 min-w-0 rounded-md border border-[var(--line)] bg-[var(--surface)] px-3 text-sm font-normal" disabled={listLoading || !datasets.length} value={datasetId} onChange={event => { setDatasetId(event.target.value); setRepairId(''); }}>
          {!datasets.length && <option value="">No dataset available</option>}{datasets.map(item => <option key={item.id} value={item.id}>{item.name}</option>)}
        </select>
      </label>
      <label className="grid min-w-0 gap-1 text-xs font-semibold">Completed repaired artifact
        <select aria-label="Completed repaired artifact" className="min-h-10 min-w-0 rounded-md border border-[var(--line)] bg-[var(--surface)] px-3 text-sm font-normal" disabled={!datasetId || scopeLoading} value={repairId} onChange={event => { setRepairId(event.target.value); setVerificationResult(undefined); }}>
          <option value="">Original dataset / no repair selected</option>{operationsForDataset.map(item => <option key={item.id} value={item.id}>{operationLabel(item)}</option>)}
        </select>
      </label>
      {selectedOperation && <div className="md:col-span-2 flex flex-wrap items-center gap-x-5 gap-y-1 border-t border-[var(--line)] pt-3 text-xs text-[var(--muted)]">
        <span>Selected artifact: <strong className="text-[var(--ink)]">{selectedOperation.outputFilename ?? 'Verified output'}</strong></span>
        <span>Operation: <code>{selectedOperation.id}</code></span>
        <span>Type: {labelize(selectedOperation.operationType)}</span>
      </div>}
    </section>
    {error && <div role="alert" className="state-panel state-error"><p>{error}</p><Link to="/datasets" className="mt-2 inline-block underline">Open datasets</Link></div>}
    {scopeError && <div role="alert" className="state-panel state-error"><p>{scopeError}</p><button className="button-secondary mt-2" type="button" onClick={() => { setScopeError(''); setReloadKey(value => value + 1); }}>Retry scope loading</button></div>}
    {listLoading && <p role="status" className="text-sm text-[var(--muted)]">Loading owned datasets…</p>}
    {!listLoading && !datasets.length && !error && <section className="state-panel">No datasets available. <Link className="text-link" to="/datasets">Open datasets</Link></section>}
    {datasets.length > 0 && <>
      {(scopeLoading || analysisLoading) && <p role="status" className="text-sm text-[var(--muted)]">Loading selected-scope evidence…</p>}
      {!scopeLoading && !operations.length && datasetId && <p className="text-xs text-[var(--muted)]">No completed repaired artifacts are available. The original dataset remains selected; no repair artifact is substituted.</p>}
      <nav aria-label="Impact analysis sections" role="tablist" className="flex min-w-0 gap-1 overflow-x-auto border-b border-[var(--line)]">
        {tabs.map(([id, title]) => <button key={id} role="tab" aria-selected={activeTab === id} aria-controls="impact-analysis-panel" id={`impact-tab-${id}`} type="button" onClick={() => setActiveTab(id)} className={`shrink-0 border-b-2 px-3 py-2.5 text-sm font-medium ${activeTab === id ? 'border-[var(--brand)] text-[var(--accent-ink)]' : 'border-transparent text-[var(--muted)] hover:text-[var(--ink)]'}`}>{title}</button>)}
      </nav>
      <div role="tabpanel" id="impact-analysis-panel" aria-labelledby={`impact-tab-${activeTab}`} className="min-w-0">
        {analysis ? activeTabContent() : !scopeLoading && !analysisLoading && <div className="state-panel">Impact evidence is unavailable for this scope. Select another dataset or artifact, or retry the request.</div>}
      </div>
    </>}
  </div>;
}
