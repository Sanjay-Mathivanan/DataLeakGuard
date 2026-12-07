import { WorkspaceViews } from '../components/common/WorkspaceViews';
import { CopyableId, formatDateTime } from '../components/common/ListPagination';
import React, { useState, useEffect } from 'react';
import {
  Cpu,
  ShieldCheck,
  AlertTriangle,
  Info,
  ArrowRight,
  Play,
  RotateCcw,
  CheckCircle2,
  XCircle,
  GitCompare,
} from 'lucide-react';
import { Model, Dataset, ModelEvaluation, ModelEvaluationComparison, ModelEvaluationCreateRequest, EvaluationType, EvaluationStatus, ComparisonConclusion } from '../types';
import { getModels, getDatasets, getModelEvaluations, createModelEvaluation, executeModelEvaluation, compareModelEvaluations } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { TableSkeleton, CardSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';
import { Link } from 'react-router-dom';

function MetricComparisonChart({ name, baseline, corrected }: { name: string; baseline: number; corrected: number }) {
  const data = [{ run: 'Baseline', value: baseline }, { run: 'Post-remediation', value: corrected }];
  return <figure className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
    <figcaption className="mb-2 text-xs font-semibold capitalize">{name.replaceAll('_', ' ')} · recorded metric values</figcaption>
    <div className="h-28" role="img" aria-label={`${name} comparison: baseline ${baseline}, post-remediation ${corrected}`}>
      <ResponsiveContainer width="100%" height="100%">
        <BarChart data={data} layout="vertical" margin={{ left: 8, right: 14, top: 2, bottom: 2 }}>
          <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" />
          <XAxis type="number" tick={{ fill: 'var(--muted)', fontSize: 10 }} />
          <YAxis type="category" dataKey="run" width={96} tick={{ fill: 'var(--muted)', fontSize: 10 }} />
          <Tooltip formatter={(value) => typeof value === 'number' ? value.toPrecision(5) : String(value)} />
          <Bar dataKey="value" fill="var(--chart-series-one)" radius={[0, 4, 4, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
    <p className="sr-only">Baseline {baseline}; post-remediation {corrected}.</p>
  </figure>;
}

function ConfusionMatrixTable({ matrix }: { matrix: number[][] }) {
  const valid = matrix.length > 0 && matrix.length <= 50 && matrix.every(row => Array.isArray(row)
    && row.length === matrix.length
    && row.every(value => Number.isSafeInteger(value) && value >= 0));
  if (!valid) return <p className="text-xs text-slate-600">Confusion matrix is unavailable or not a valid square count matrix.</p>;
  const maximum = Math.max(1, ...matrix.flat());
  return <div className="mt-3">
    <p className="mb-2 text-xs text-slate-600">Rows are actual class indices; columns are predicted class indices. The record contains no class names.</p>
    <div className="max-w-full overflow-auto">
      <table className="w-auto border-separate border-spacing-1 text-xs">
        <caption className="sr-only">Recorded confusion matrix by class index</caption>
        <thead><tr><th scope="col" className="p-2">Actual ↓ / Predicted →</th>{matrix.map((_, column) => <th scope="col" key={column} className="p-2">Class {column}</th>)}</tr></thead>
        <tbody>{matrix.map((row, rowIndex) => <tr key={rowIndex}><th scope="row" className="p-2 text-left">Class {rowIndex}</th>{row.map((value, columnIndex) => <td key={columnIndex} aria-label={`Actual class ${rowIndex}, predicted class ${columnIndex}: ${value}`} className="min-w-14 rounded p-2 text-center font-semibold tabular-nums" style={{ backgroundColor: `color-mix(in srgb, var(--chart-series-one) ${Math.round(value / maximum * 55 + 8)}%, var(--surface))` }}>{value.toLocaleString()}</td>)}</tr>)}</tbody>
      </table>
    </div>
  </div>;
}

const LIMITATION_NOTICE =
  'Model evaluation execution requires an ML runtime (ONNX Runtime, PyTorch, TensorFlow) ' +
  'which is not configured in this deployment. Evaluation configuration has been persisted ' +
  'for external execution.';

export const ModelEvaluationPage: React.FC = () => {
  const { success, warning, error, info } = useToast();

  const [models, setModels] = useState<Model[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [evaluations, setEvaluations] = useState<ModelEvaluation[]>([]);

  const [selectedModelId, setSelectedModelId] = useState('');
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [evaluationType, setEvaluationType] = useState<EvaluationType>('baseline');
  const [splitStrategy, setSplitStrategy] = useState<'existing' | 'generated'>('existing');
  const [targetColumn, setTargetColumn] = useState('');
  const [splitConfig, setSplitConfig] = useState<Record<string, unknown>>({});

  const [loading, setLoading] = useState(true);
  const [evaluationLoadError, setEvaluationLoadError] = useState('');
  const [creating, setCreating] = useState(false);
  const [executingId, setExecutingId] = useState<string | null>(null);
  const [comparing, setComparing] = useState(false);
  const [comparisonResult, setComparisonResult] = useState<ModelEvaluationComparison | null>(null);

  const [baselineEvaluationId, setBaselineEvaluationId] = useState('');
  const [correctedEvaluationId, setCorrectedEvaluationId] = useState('');

  useEffect(() => {
    async function load() {
      try {
        const [mdls, dts] = await Promise.all([getModels(), getDatasets()]);
        setModels(mdls);
        setDatasets(dts);
        if (mdls.length > 0) setSelectedModelId(mdls[0].id);
        if (dts.length > 0) setSelectedDatasetId(dts[0].id);
      } catch (failure) {
        setEvaluationLoadError(failure instanceof Error ? failure.message : 'Models or datasets could not be loaded.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  useEffect(() => {
    if (!selectedModelId || !selectedDatasetId) {
      setEvaluations([]);
      return;
    }
    let active = true;
    setEvaluations([]);
    setComparisonResult(null);
    setBaselineEvaluationId('');
    setCorrectedEvaluationId('');
    setEvaluationLoadError('');
    getModelEvaluations(selectedModelId, selectedDatasetId).then(data => {
      if (active) setEvaluations(data);
    }).catch((failure: unknown) => {
      if (active) setEvaluationLoadError(failure instanceof Error ? failure.message : 'Could not load saved evaluations.');
    });
    return () => { active = false; };
  }, [selectedModelId, selectedDatasetId]);

  const handleCreateEvaluation = async () => {
    if (!selectedModelId || !selectedDatasetId || !targetColumn.trim()) {
      error('Configuration Required', 'Select a model, dataset, and target column.');
      return;
    }
    setCreating(true);
    try {
      const request: ModelEvaluationCreateRequest = {
        modelArtifactId: selectedModelId,
        datasetId: selectedDatasetId,
        evaluationType,
        splitStrategy,
        splitConfig: {
          ...splitConfig,
          split_column: splitConfig.split_column || '',
          train_label: splitConfig.train_label || 'train',
          test_label: splitConfig.test_label || 'test',
        },
        targetColumn,
        configurationConfirmed: true,
      };
      const newEval = await createModelEvaluation(request);
      setEvaluations((prev) => [newEval, ...prev]);
      success('Evaluation Configuration Created', `Persisted as ${newEval.id} with status: pending`);
    } catch (e) {
      error('Creation Failed', e instanceof Error ? e.message : 'Could not create evaluation configuration.');
    } finally {
      setCreating(false);
    }
  };

  const handleExecuteEvaluation = async (evaluationId: string) => {
    setExecutingId(evaluationId);
    try {
      const updated = await executeModelEvaluation(evaluationId);
      setEvaluations((prev) => prev.map((e) => (e.id === evaluationId ? updated : e)));
      if (updated.status === 'failed' && updated.errorInfo?.requiresExternalExecution) {
        warning('Execution Not Available', LIMITATION_NOTICE);
      } else if (updated.status === 'completed') {
        success('Evaluation Completed', 'Metrics have been recorded.');
      }
    } catch (e) {
      error('Execution Failed', e instanceof Error ? e.message : 'Could not execute evaluation.');
    } finally {
      setExecutingId(null);
    }
  };

  const handleCompare = async () => {
    if (!baselineEvaluationId || !correctedEvaluationId) {
      error('Selection Required', 'Select both baseline and corrected evaluations.');
      return;
    }
    if (baselineEvaluationId === correctedEvaluationId) {
      error('Invalid Selection', 'Baseline and corrected evaluations must be different.');
      return;
    }
    setComparing(true);
    try {
      const result = await compareModelEvaluations(baselineEvaluationId, correctedEvaluationId);
      setComparisonResult(result);
      success('Comparison Created', `Conclusion: ${result.conclusion}`);
    } catch (e) {
      error('Comparison Failed', e instanceof Error ? e.message : 'Could not compare evaluations. Both must be completed with actual metrics.');
    } finally {
      setComparing(false);
    }
  };

  const getEvaluationStatusBadge = (status: EvaluationStatus) => {
    const statusMap: Record<EvaluationStatus, { label: string; variant: 'success' | 'warning' | 'error' | 'info' | 'default' }> = {
      pending: { label: 'Pending', variant: 'info' },
      running: { label: 'Running', variant: 'warning' },
      completed: { label: 'Completed', variant: 'success' },
      failed: { label: 'Failed', variant: 'error' },
    };
    const { label, variant } = statusMap[status];
    return <StatusBadge status={label} size="sm" />;
  };

  const getComparisonConclusionBadge = (conclusion: ComparisonConclusion) => {
    const conclusionMap: Record<ComparisonConclusion, { label: string; variant: 'success' | 'warning' | 'error' | 'info' | 'default' }> = {
      improved: { label: 'Improved', variant: 'success' },
      degraded: { label: 'Degraded', variant: 'error' },
      no_change: { label: 'No Change', variant: 'info' },
      inconclusive: { label: 'Inconclusive', variant: 'warning' },
    };
    const { label, variant } = conclusionMap[conclusion];
    return <StatusBadge status={label} size="sm" />;
  };

  const targetColumns = selectedDatasetId
    ? datasets.find((d) => d.id === selectedDatasetId)?.columns?.map((c) => c.name).filter(Boolean) || []
    : [];
  const completedEvaluations = evaluations.filter((evaluation) => evaluation.status === 'completed');
  const completedWithMetrics = completedEvaluations.filter(evaluation => Object.keys(evaluation.metrics ?? {}).length > 0);
  const sameEvaluationScope = (left: ModelEvaluation, right: ModelEvaluation) =>
    left.targetColumn === right.targetColumn
    && left.splitStrategy === right.splitStrategy
    && JSON.stringify(left.splitConfig) === JSON.stringify(right.splitConfig);
  const baselineCandidates = completedWithMetrics.filter(evaluation => evaluation.evaluationType === 'baseline'
    && completedWithMetrics.some(other => other.evaluationType === 'post_remediation' && sameEvaluationScope(evaluation, other)));
  const selectedBaseline = completedWithMetrics.find(evaluation => evaluation.id === baselineEvaluationId);
  const correctedCandidates = completedWithMetrics.filter(evaluation => evaluation.evaluationType === 'post_remediation'
    && (!selectedBaseline || sameEvaluationScope(selectedBaseline, evaluation)));

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-ink)]">Evaluation evidence</p>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">Model evaluation</h1>
          <p className="text-sm text-slate-600 mt-1">Configure an evaluation, then review and compare recorded results.</p>
        </div>
      </div>

      {/* Limitation Notice */}
      <section className="rounded-xl border border-[var(--line)] bg-[var(--surface-soft)] px-4 py-3 text-sm">
        <p className="font-semibold">Execution boundary</p>
        <p className="mt-1 text-xs text-slate-600">{LIMITATION_NOTICE} This workspace does not currently provide an external-result import action; it displays metrics only when actual completed records are returned.</p>
      </section>
      {evaluationLoadError && <p role="alert" className="state-panel state-error">{evaluationLoadError}</p>}
      <div className="grid gap-3 sm:grid-cols-2 text-xs">
        <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3"><span className="text-slate-500">Model context</span><strong className="mt-1 block">{models.find(item => item.id === selectedModelId)?.name ?? 'Select a model'}</strong></div>
        <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3"><span className="text-slate-500">Dataset context</span><strong className="mt-1 block">{datasets.find(item => item.id === selectedDatasetId)?.name ?? 'Select a dataset'}</strong>{selectedDatasetId && <Link className="mt-1 inline-block text-[var(--accent-ink)] underline" to={`/datasets/${selectedDatasetId}`}>Open dataset</Link>}</div>
      </div>

      <WorkspaceViews label="Evaluation views" views={[{ title: "Configure", content: <>      {/* Configuration Section */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Evaluation setup</h3>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Dataset</label>
            <select
              value={selectedDatasetId}
              onChange={(e) => {
                setSelectedDatasetId(e.target.value);
                setTargetColumn('');
              }}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select dataset</option>
              {datasets.map((dataset) => (
                <option key={dataset.id} value={dataset.id}>
                  {dataset.name} ({dataset.format})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Registered Model</label>
            <select
              value={selectedModelId}
              onChange={(e) => setSelectedModelId(e.target.value)}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select model</option>
              {models.map((model) => (
                <option key={model.id} value={model.id}>
                  {model.name} ({model.format}) - {model.version}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Evaluation Type</label>
            <div className="flex gap-3">
              {(['baseline', 'post_remediation'] as EvaluationType[]).map((type) => (
                <label key={type} className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    value={type}
                    checked={evaluationType === type}
                    onChange={() => setEvaluationType(type)}
                    className="w-3 h-3 text-blue-600 border-slate-300 focus:ring-teal-500"
                  />
                  <span className="text-xs text-slate-700 capitalize">{type.replace('_', ' ')}</span>
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Split Strategy</label>
            <div className="flex gap-3">
              {(['existing', 'generated'] as const).map((strategy) => (
                <label key={strategy} className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    value={strategy}
                    checked={splitStrategy === strategy}
                    onChange={() => setSplitStrategy(strategy)}
                    className="w-3 h-3 text-blue-600 border-slate-300 focus:ring-teal-500"
                  />
                  <span className="text-xs text-slate-700 capitalize">{strategy}</span>
                </label>
              ))}
            </div>
          </div>

          <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-700 mb-1">Target Column</label>
            <select
              value={targetColumn}
              onChange={(e) => setTargetColumn(e.target.value)}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
              disabled={targetColumns.length === 0}
            >
              <option value="">Select target column</option>
              {targetColumns.map((col) => (
                <option key={col} value={col}>{col}</option>
              ))}
              {targetColumns.length === 0 && <option value="" disabled>No columns available - profile dataset first</option>}
            </select>
          </div>

          {splitStrategy === 'existing' && <div className="md:col-span-2">
            <label className="block text-xs font-medium text-slate-700 mb-1">Split Configuration</label>
            <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
              <input
                type="text"
                placeholder="Split column (e.g., split)"
                value={(splitConfig.split_column as string) || ''}
                onChange={(e) => setSplitConfig({ ...splitConfig, split_column: e.target.value })}
                className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
              />
              <input
                type="text"
                placeholder="Train label (e.g., train)"
                value={(splitConfig.train_label as string) || 'train'}
                onChange={(e) => setSplitConfig({ ...splitConfig, train_label: e.target.value })}
                className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
              />
              <input
                type="text"
                placeholder="Test label (e.g., test)"
                value={(splitConfig.test_label as string) || 'test'}
                onChange={(e) => setSplitConfig({ ...splitConfig, test_label: e.target.value })}
                className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
              />
            </div>
          </div>}
        </div>

        <div className="flex justify-end pt-2">
          <button
            onClick={handleCreateEvaluation}
            disabled={creating || !selectedModelId || !selectedDatasetId || !targetColumn.trim()}
            className="px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white transition-colors flex items-center gap-2 shadow-xs button-primary"
          >
            {creating ? (
              <>
                <RotateCcw className="w-3.5 h-3.5 animate-spin" />
                <span>Creating Configuration...</span>
              </>
            ) : (
              <>
                <ShieldCheck className="w-3.5 h-3.5" />
                <span>Save evaluation setup</span>
              </>
            )}
          </button>
        </div>
      </div>

</> },{ title: "Saved evaluations", content: <>      {/* Evaluation History Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
            Evaluation History
          </h3>
          <span className="text-xs text-slate-500 font-mono">
            {evaluations.length} Configurations
          </span>
        </div>

        {loading ? (
          <TableSkeleton rows={4} />
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 font-mono uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3 font-semibold">ID</th>
                  <th className="px-5 py-3 font-semibold">Type</th>
                  <th className="px-5 py-3 font-semibold">Split Strategy</th>
                  <th className="px-5 py-3 font-semibold">Target Column</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Created</th>
                  <th className="px-5 py-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {evaluations.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-5 py-8 text-center text-slate-500 text-xs">
                      No evaluation configurations yet. Create one above.
                    </td>
                  </tr>
                ) : (
                  evaluations.map((evaluation) => {
                    const metricEntries = Object.entries(evaluation.metrics ?? {}).filter((entry): entry is [string, number] => typeof entry[1] === 'number' && Number.isFinite(entry[1]));
                    return <React.Fragment key={evaluation.id}><tr className="hover:bg-slate-50/80">
                      <td className="px-5 py-3 whitespace-nowrap">
                        <CopyableId value={evaluation.id} />
                      </td>
                      <td className="px-5 py-3 whitespace-nowrap">
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200 capitalize">
                          {evaluation.evaluationType.replace('_', ' ')}
                        </span>
                      </td>
                      <td className="px-5 py-3 font-mono text-slate-600">{evaluation.splitStrategy}</td>
                      <td className="px-5 py-3 font-mono text-slate-600">{evaluation.targetColumn}</td>
                      <td className="px-5 py-3 whitespace-nowrap">
                        {getEvaluationStatusBadge(evaluation.status)}
                      </td>
                      <td className="px-5 py-3 text-slate-600 text-xs whitespace-nowrap">
                        {formatDateTime(evaluation.createdAt)}
                      </td>
                      <td className="px-5 py-3 text-right whitespace-nowrap">
                        {evaluation.status === 'pending' && (
                          <button
                            onClick={() => handleExecuteEvaluation(evaluation.id)}
                            disabled={executingId === evaluation.id}
                            className="px-2.5 py-1 text-xs font-semibold rounded bg-blue-700 hover:bg-blue-800 text-white transition-colors shadow-2xs button-primary"
                          >
                            {executingId === evaluation.id ? (
                              <>
                                <RotateCcw className="w-3.5 h-3.5 animate-spin inline-block mr-1" />
                                Executing...
                              </>
                            ) : (
                              <>
                                <Play className="w-3.5 h-3.5 inline-block mr-1" />
                                Execute
                              </>
                            )}
                          </button>
                        )}
                        {evaluation.status === 'failed' && evaluation.errorInfo?.requiresExternalExecution && (
                          <span className="ml-2 px-2 py-1 text-[10px] font-mono text-amber-700 bg-amber-50 border border-amber-200 rounded">
                            External execution required
                          </span>
                        )}
                        {evaluation.status === 'completed' && <span className="ml-2 px-2 py-1 text-[10px] font-mono text-emerald-700 bg-emerald-50 border border-emerald-200 rounded">Completed</span>}
                      </td>
                    </tr>
                    {evaluation.status === 'completed' && <tr><td colSpan={7} className="px-5 pb-3">
                      <details className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
                        <summary className="cursor-pointer text-xs font-semibold">Inspect actual recorded results</summary>
                        {metricEntries.length ? <dl className="mt-3 grid gap-2 sm:grid-cols-3">{metricEntries.map(([metric, value]) => <div key={metric} className="rounded border border-[var(--line)] p-2"><dt className="text-xs capitalize text-slate-600">{metric.replaceAll('_', ' ')}</dt><dd className="mt-1 font-mono font-semibold">{value.toLocaleString(undefined, { maximumFractionDigits: 6 })}</dd></div>)}</dl> : <p className="mt-3 text-xs text-slate-600">No scalar metric values are present in this completed record.</p>}
                        {Array.isArray(evaluation.metrics?.confusionMatrix) && <ConfusionMatrixTable matrix={evaluation.metrics.confusionMatrix as number[][]} />}
                        <details className="mt-3"><summary className="cursor-pointer text-xs text-[var(--accent-ink)]">Technical metric payload</summary><pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs">{JSON.stringify(evaluation.metrics, null, 2)}</pre></details>
                      </details>
                    </td></tr>}
                    </React.Fragment>;
                  })
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

</> },{ title: "Compare", content: <>      {/* Comparison Section */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Before/After Comparison</h3>
          <span className="text-xs font-mono text-blue-700 font-medium">Compare baseline vs. post-remediation</span>
        </div>

        {(baselineCandidates.length === 0 || correctedCandidates.length === 0) && <p className="text-sm text-slate-600">No compatible completed baseline/post-remediation pair with recorded metrics is available. Comparisons are limited to the selected model and dataset, matching target and split configuration.</p>}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Baseline Evaluation</label>
            <select
              value={baselineEvaluationId}
              onChange={(e) => { setBaselineEvaluationId(e.target.value); setComparisonResult(null); }}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select baseline</option>
              {baselineCandidates
                .map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.id.slice(0, 12)}... ({e.splitStrategy}, {e.targetColumn})
                  </option>
                ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Corrected Evaluation</label>
            <select
              value={correctedEvaluationId}
              onChange={(e) => { setCorrectedEvaluationId(e.target.value); setComparisonResult(null); }}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select corrected</option>
              {correctedCandidates
                .map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.id.slice(0, 12)}... ({e.splitStrategy}, {e.targetColumn})
                  </option>
                ))}
            </select>
          </div>

          <div className="flex items-end">
            <button
              onClick={handleCompare}
              disabled={comparing || !baselineEvaluationId || !correctedEvaluationId}
              className="w-full px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white transition-colors flex items-center justify-center gap-2 shadow-xs button-primary"
            >
              {comparing ? (
                <>
                  <RotateCcw className="w-3.5 h-3.5 animate-spin" />
                  <span>Comparing...</span>
                </>
              ) : (
                <>
                  <GitCompare className="w-3.5 h-3.5" />
                  <span>Compare Evaluations</span>
                </>
              )}
            </button>
          </div>
        </div>

        {evaluations.filter((e) => e.status !== 'completed').length > 0 && (
          <div className="p-3 rounded-lg border border-slate-200 bg-slate-50/80 text-xs text-slate-600">
            <Info className="w-4 h-4 text-blue-700 shrink-0 mt-0.5 inline-block mr-1" />
            <span>
              Comparison requires both evaluations to have <strong>status: completed</strong> with actual metrics.
              Evaluations with status 'failed' or 'pending' cannot be compared.
            </span>
          </div>
        )}

        {/* Comparison Results */}
        {comparisonResult && (
          <div className="space-y-4 pt-4 border-t border-slate-200">
            <div className="flex items-center justify-between">
              <h4 className="text-sm font-semibold text-slate-900">Comparison Result</h4>
              <div className="flex items-center gap-2">
                <span className="text-xs font-mono text-slate-500">Conclusion:</span>
                {getComparisonConclusionBadge(comparisonResult.conclusion)}
              </div>
            </div>

            {/* Metric Deltas */}
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
              {Object.entries(comparisonResult.comparison.metricDeltas || {}).map(([metric, delta]) => (
                <div key={metric} className="p-3 rounded-lg border border-slate-200 bg-white">
                  <span className="text-xs font-semibold text-slate-700 capitalize">{metric.replace('_', ' ')}</span>
                  <div className="mt-1 flex items-baseline justify-between">
                    <span className="text-lg font-bold font-mono text-slate-900 tabular-nums">
                      {delta !== null ? (delta > 0 ? '+' : '') + delta.toFixed(4) : 'N/A'}
                    </span>
                    <span className="text-xs font-mono text-slate-500">
                      {comparisonResult.comparison.percentageChanges?.[metric] !== null &&
                      comparisonResult.comparison.percentageChanges?.[metric] !== undefined
                        ? `(${comparisonResult.comparison.percentageChanges?.[metric] > 0 ? '+' : ''}${comparisonResult.comparison.percentageChanges?.[metric].toFixed(2)}%)`
                        : ''}
                    </span>
                  </div>
                  <div className="mt-2 text-[10px] text-slate-500 font-mono">
                    Baseline: {typeof comparisonResult.comparison.baselineMetrics?.[metric] === 'number' ? comparisonResult.comparison.baselineMetrics[metric].toFixed(4) : 'N/A'}{' '}
                    → Corrected: {typeof comparisonResult.comparison.correctedMetrics?.[metric] === 'number' ? comparisonResult.comparison.correctedMetrics[metric].toFixed(4) : 'N/A'}
                  </div>
                </div>
              ))}
            </div>

            <div className="grid gap-3 sm:grid-cols-2">{Object.entries(comparisonResult.comparison.metricDeltas ?? {}).map(([metric]) => {
              const baseline = comparisonResult.comparison.baselineMetrics?.[metric];
              const corrected = comparisonResult.comparison.correctedMetrics?.[metric];
              return typeof baseline === 'number' && typeof corrected === 'number' && Number.isFinite(baseline) && Number.isFinite(corrected)
                ? <MetricComparisonChart key={metric} name={metric} baseline={baseline} corrected={corrected} /> : null;
            })}</div>
            {/* Confusion Matrix Comparison */}
            {comparisonResult.comparison.confusionMatrixComparison && (
              <div className="p-3 rounded-lg border border-slate-200 bg-slate-50">
                <span className="text-xs font-semibold text-slate-700">Confusion Matrix Delta</span>
                <pre className="mt-1 text-[10px] font-mono text-slate-600 overflow-auto">
                  {JSON.stringify(comparisonResult.comparison.confusionMatrixComparison, null, 2)}
                </pre>
              </div>
            )}

            {/* Comparison Metadata */}
            <div className="p-3 rounded-lg border border-slate-200 bg-slate-50 text-xs text-slate-600">
              Compared at: {comparisonResult.createdAt}
              <br />
              Baseline: {comparisonResult.baselineEvaluationId.slice(0, 16)}... → Corrected: {comparisonResult.correctedEvaluationId.slice(0, 16)}...
            </div>
          </div>
        )}
      </div>

</> }]}/>
      {/* External Execution Guidance */}
      <details className="rounded-lg border border-slate-200 bg-white p-4">
        <summary className="text-sm font-semibold text-slate-800">External execution guidance</summary>
        <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs text-slate-600 leading-relaxed">
          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
            <span className="text-slate-900 font-semibold block mb-1">1. Export Artifacts</span>
            <p>Download the model artifact (SHA-256 verified) and the dataset CSV/XLSX from their respective pages.</p>
          </div>
          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
            <span className="text-slate-900 font-semibold block mb-1">2. Run Evaluation Externally</span>
            <p>Use your ML runtime (ONNX Runtime, PyTorch, TensorFlow, scikit-learn) to load the model, split data per configuration, and compute metrics.</p>
          </div>
          <div className="p-3 bg-slate-50 rounded-lg border border-slate-200">
            <span className="text-slate-900 font-semibold block mb-1">3. Submit Results</span>
            <p>Use the API to update the evaluation record with actual metrics, then compare baseline vs. corrected evaluations.</p>
          </div>
        </div>
      </details>
    </div>
  );
};
