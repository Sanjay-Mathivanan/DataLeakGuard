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
  ExternalLink,
  GitCompare,
} from 'lucide-react';
import { Model, Dataset, ModelEvaluation, ModelEvaluationComparison, ModelEvaluationCreateRequest, EvaluationType, EvaluationStatus, ComparisonConclusion } from '../types';
import { getModels, getDatasets, getModelEvaluations, createModelEvaluation, executeModelEvaluation, compareModelEvaluations } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { TableSkeleton, CardSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';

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
        await loadEvaluations();
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  const loadEvaluations = async () => {
    if (!selectedModelId || !selectedDatasetId) return;
    try {
      const data = await getModelEvaluations(selectedModelId, selectedDatasetId);
      setEvaluations(data);
    } catch {
      setEvaluations([]);
    }
  };

  useEffect(() => {
    loadEvaluations();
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

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-mono text-teal-700 uppercase tracking-wider font-semibold">
            Model Evaluation Workflow
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 font-mono mt-1">
            Baseline → Remediation → Comparison
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Persist evaluation configurations, execute externally, compare before/after metrics.
          </p>
        </div>
      </div>

      {/* Limitation Notice */}
      <div className="p-4 rounded-xl border border-amber-200 bg-amber-50/80 flex items-start gap-3 text-xs text-amber-800">
        <AlertTriangle className="w-4 h-4 text-amber-600 shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong className="text-amber-900">Execution Limitation:</strong>{' '}
          {LIMITATION_NOTICE}
        </p>
      </div>

      {/* Configuration Section */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Create Evaluation Configuration</h3>
          <span className="text-xs font-mono text-teal-700 font-medium">Configuration Registry</span>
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
                    className="w-3 h-3 text-teal-600 border-slate-300 focus:ring-teal-500"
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
                    className="w-3 h-3 text-teal-600 border-slate-300 focus:ring-teal-500"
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

          <div className="md:col-span-2">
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
          </div>
        </div>

        <div className="flex justify-end pt-2">
          <button
            onClick={handleCreateEvaluation}
            disabled={creating || !selectedModelId || !selectedDatasetId || !targetColumn.trim()}
            className="px-4 py-2 text-xs font-semibold rounded-lg bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white transition-colors flex items-center gap-2 shadow-xs"
          >
            {creating ? (
              <>
                <RotateCcw className="w-3.5 h-3.5 animate-spin" />
                <span>Creating Configuration...</span>
              </>
            ) : (
              <>
                <ShieldCheck className="w-3.5 h-3.5" />
                <span>Persist Evaluation Configuration</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Evaluation History Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider font-mono">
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
                  evaluations.map((evaluation) => (
                    <tr key={evaluation.id} className="hover:bg-slate-50/80">
                      <td className="px-5 py-3 font-mono text-teal-800 whitespace-nowrap truncate max-w-[120px]">
                        {evaluation.id}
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
                      <td className="px-5 py-3 text-slate-500 font-mono text-[11px] whitespace-nowrap">
                        {evaluation.createdAt}
                      </td>
                      <td className="px-5 py-3 text-right whitespace-nowrap">
                        {evaluation.status === 'pending' && (
                          <button
                            onClick={() => handleExecuteEvaluation(evaluation.id)}
                            disabled={executingId === evaluation.id}
                            className="px-2.5 py-1 text-xs font-semibold rounded bg-teal-700 hover:bg-teal-800 text-white transition-colors shadow-2xs"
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
                        {evaluation.status === 'completed' && (
                          <span className="ml-2 px-2 py-1 text-[10px] font-mono text-emerald-700 bg-emerald-50 border border-emerald-200 rounded">
                            Metrics available
                          </span>
                        )}
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Comparison Section */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Before/After Comparison</h3>
          <span className="text-xs font-mono text-teal-700 font-medium">Compare baseline vs. post-remediation</span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Baseline Evaluation</label>
            <select
              value={baselineEvaluationId}
              onChange={(e) => setBaselineEvaluationId(e.target.value)}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select baseline</option>
              {evaluations
                .filter((e) => e.evaluationType === 'baseline' && e.status === 'completed')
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
              onChange={(e) => setCorrectedEvaluationId(e.target.value)}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select corrected</option>
              {evaluations
                .filter((e) => e.evaluationType === 'post_remediation' && e.status === 'completed')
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
              className="w-full px-4 py-2 text-xs font-semibold rounded-lg bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white transition-colors flex items-center justify-center gap-2 shadow-xs"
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
            <Info className="w-4 h-4 text-teal-700 shrink-0 mt-0.5 inline-block mr-1" />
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

      {/* External Execution Guidance */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-xs">
        <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-800 font-mono flex items-center gap-2">
          <ExternalLink className="w-4 h-4 text-teal-700" />
          <span>External Execution Guidance</span>
        </h4>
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
      </div>
    </div>
  );
};