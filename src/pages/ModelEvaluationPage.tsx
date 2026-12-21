import { chartTooltip, chartTooltipText } from '../components/common/chartPresentation';
import { TableRegion } from '../components/common/TableRegion';
import { WorkspaceViews } from '../components/common/WorkspaceViews';
import { CopyableId, formatDateTime } from '../components/common/ListPagination';
import React, { useState, useEffect, useRef } from 'react';
import { ShieldCheck, Info, Play, RotateCcw, GitCompare } from 'lucide-react';
import { Model, Dataset, ModelEvaluation, ModelEvaluationComparison, ModelEvaluationCreateRequest, EvaluationType, EvaluationStatus, RemediationPlanRecord } from '../types';
import { getModels, getDatasets, getModelEvaluations, createModelEvaluation, executeModelEvaluation, compareModelEvaluations, getModelCapabilities, getRemediationPlans, getEvaluationCapabilities, trainAndEvaluateModel, ModelCapabilities, getExternalEvaluationImportTemplate, validateExternalEvaluationImport, confirmExternalEvaluationImport } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { TableSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, Scatter, ScatterChart, ReferenceLine } from 'recharts';
import { Link } from 'react-router-dom';
import { ModelEvaluationComparisonPanel } from './ModelEvaluationComparisonPanel';
import { buildControlledTrainingRequest } from './controlledTrainingConfig';

function ConfusionMatrixTable({ matrix, labels }: { matrix: number[][]; labels?: string[] }) {
  const valid = matrix.length > 0 && matrix.length <= 50 && matrix.every(row => Array.isArray(row)
    && row.length === matrix.length
    && row.every(value => Number.isSafeInteger(value) && value >= 0));
  if (!valid) return <p className="text-xs text-slate-600">Confusion matrix is unavailable or not a valid square count matrix.</p>;
  const maximum = Math.max(1, ...matrix.flat());
  const names = labels?.length === matrix.length ? labels : matrix.map((_, index) => `Class ${index}`);
  return <div className="mt-3">
    <p className="mb-2 text-xs text-slate-600">Rows are actual classes; columns are predicted classes. Values are recorded counts.</p>
    <p className="mb-2 text-xs text-slate-600">Class order: {names.join(', ')}</p>
    <TableRegion label="Recorded confusion matrix" className="max-w-full">
      <table className="w-auto border-separate border-spacing-1 text-xs">
        <caption className="sr-only">Recorded confusion matrix by class index</caption>
        <thead><tr><th scope="col" className="p-2">Actual ↓ / Predicted →</th>{matrix.map((_, column) => <th scope="col" key={column} className="p-2">Class {column}</th>)}</tr></thead>
        <tbody>{matrix.map((row, rowIndex) => <tr key={rowIndex}><th scope="row" className="p-2 text-left">Class {rowIndex}</th>{row.map((value, columnIndex) => <td key={columnIndex} aria-label={`Actual class ${rowIndex}, predicted class ${columnIndex}: ${value}`} className="min-w-14 rounded p-2 text-center font-semibold tabular-nums" style={{ backgroundColor: `color-mix(in srgb, var(--chart-series-one) ${Math.round(value / maximum * 55 + 8)}%, var(--surface))` }}>{value.toLocaleString()}</td>)}</tr>)}</tbody>
      </table>
    </TableRegion>
  </div>;
}

function RegressionDiagnostics({ metrics }: { metrics: Record<string, unknown> }) {
  const actual = metrics.actualSample;
  const predicted = metrics.predictedSample;
  const residuals = metrics.residualSample;
  if (!Array.isArray(actual) || !Array.isArray(predicted) || !Array.isArray(residuals)
      || actual.length !== predicted.length || actual.length !== residuals.length || actual.length === 0) {
    return <p className="mt-3 text-xs text-[var(--muted)]">No aligned regression diagnostic samples were recorded.</p>;
  }
  const points = actual.map((value, index) => ({
    actual: value, predicted: predicted[index], residual: residuals[index],
  })).filter(point => [point.actual, point.predicted, point.residual].every(
    value => typeof value === 'number' && Number.isFinite(value),
  ));
  return <div className="mt-4 grid gap-4 lg:grid-cols-2">
    <figure className="h-64 rounded-lg border border-[var(--line)] p-3">
      <figcaption className="mb-2 text-xs font-semibold">Actual vs predicted · {String(metrics.diagnosticSampleCount ?? points.length)} diagnostic samples</figcaption>
      <ResponsiveContainer width="100%" height="90%"><ScatterChart margin={{ top: 8, right: 16, bottom: 18, left: 4 }}>
        <CartesianGrid stroke="var(--line)" /><XAxis type="number" dataKey="actual" name="Actual" tick={{ fill: 'var(--muted)', fontSize: 10 }} label={{ value: 'Actual', position: 'insideBottom', fill: 'var(--muted)' }} />
        <YAxis type="number" dataKey="predicted" name="Predicted" tick={{ fill: 'var(--muted)', fontSize: 10 }} label={{ value: 'Predicted', angle: -90, position: 'insideLeft', fill: 'var(--muted)' }} />
        <Tooltip contentStyle={chartTooltip} itemStyle={chartTooltipText} labelStyle={chartTooltipText} cursor={{ strokeDasharray: '3 3' }} /><Scatter isAnimationActive={false} data={points} fill="var(--chart-series-one)" />
      </ScatterChart></ResponsiveContainer>
    </figure>
    <figure className="h-64 rounded-lg border border-[var(--line)] p-3">
      <figcaption className="mb-2 text-xs font-semibold">Residuals · diagnostic sample only</figcaption>
      <ResponsiveContainer width="100%" height="90%"><ScatterChart margin={{ top: 8, right: 16, bottom: 18, left: 4 }}>
        <CartesianGrid stroke="var(--line)" /><XAxis type="number" dataKey="predicted" name="Predicted" tick={{ fill: 'var(--muted)', fontSize: 10 }} label={{ value: 'Predicted', position: 'insideBottom', fill: 'var(--muted)' }} />
        <YAxis type="number" dataKey="residual" name="Residual" tick={{ fill: 'var(--muted)', fontSize: 10 }} label={{ value: 'Residual', angle: -90, position: 'insideLeft', fill: 'var(--muted)' }} />
        <ReferenceLine y={0} stroke="var(--muted)" strokeDasharray="3 3" /><Tooltip contentStyle={chartTooltip} itemStyle={chartTooltipText} labelStyle={chartTooltipText} cursor={{ strokeDasharray: '3 3' }} /><Scatter isAnimationActive={false} data={points} fill="var(--chart-series-two)" />
      </ScatterChart></ResponsiveContainer>
    </figure>
  </div>;
}

export function RecordedEvaluationSummary({
  label,
  evaluation,
}: {
  label: string;
  evaluation: ModelEvaluation | undefined;
}) {
  if (!evaluation) {
    return <section className="rounded-lg border border-[var(--line)] p-3 text-xs text-[var(--muted)]">{label}: evaluation details unavailable.</section>;
  }
  const metrics = evaluation.metrics ?? {};
  const evaluatedSamples = [
    metrics.evaluatedSamples,
    metrics.evaluated_samples,
    metrics.sampleCount,
    metrics.sample_count,
  ].find((value) => typeof value === 'number' && Number.isSafeInteger(value) && value >= 0);
  const metricNames = ['accuracy', 'balancedAccuracy', 'precision', 'recall', 'f1', 'mae', 'mse', 'rmse', 'r2'];
  const recordedMetrics = metricNames.filter((key) =>
    typeof metrics[key] === 'number' && Number.isFinite(metrics[key] as number));
  return (
    <section className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
      <h5 className="text-xs font-semibold">{label}</h5>
      <dl className="mt-2 grid gap-x-4 gap-y-1 text-xs sm:grid-cols-2">
        <dt className="text-[var(--muted)]">Evaluation ID</dt><dd className="break-all font-mono">{evaluation.id}</dd>
        <dt className="text-[var(--muted)]">Evaluated samples</dt><dd>{typeof evaluatedSamples === 'number' ? evaluatedSamples.toLocaleString() : 'Unavailable'}</dd>
        <dt className="text-[var(--muted)]">Task</dt><dd>{String(metrics.taskType ?? 'Legacy / unavailable')}</dd>
        <dt className="text-[var(--muted)]">Evidence origin</dt><dd>{String(metrics.evidenceOrigin ?? 'Legacy / unavailable')}</dd>
        {recordedMetrics.map((key) => (
          <React.Fragment key={key}>
            <dt className="text-[var(--muted)]">{key.replaceAll('_', ' ')}</dt>
            <dd className="tabular-nums">{Number(metrics[key]).toFixed(4)}</dd>
          </React.Fragment>
        ))}
      </dl>
      {Array.isArray(metrics.confusionMatrix) && (
        <ConfusionMatrixTable
          matrix={metrics.confusionMatrix as number[][]}
          labels={Array.isArray(metrics.classLabels) ? metrics.classLabels as string[] : undefined}
        />
      )}
    </section>
  );
}

const ModelEvaluationWorkspace: React.FC = () => {
  const { success, error } = useToast();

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
  const [training, setTraining] = useState(false);
  const trainingInFlight = useRef(false);
  const [trainingEnabled, setTrainingEnabled] = useState(false);
  const [executingId, setExecutingId] = useState<string | null>(null);
  const [comparing, setComparing] = useState(false);
  const [comparisonResult, setComparisonResult] = useState<ModelEvaluationComparison | null>(null);
  const [comparisonError, setComparisonError] = useState('');
  const comparisonRequestSequence = useRef(0);
  const [capabilities, setCapabilities] = useState<ModelCapabilities | null>(null);
  const [capabilityError, setCapabilityError] = useState('');
  const [architecture, setArchitecture] = useState('');
  const [featureColumns, setFeatureColumns] = useState<string[]>([]);
  const [taskType, setTaskType] = useState<'binary_classification' | 'multiclass_classification' | 'regression'>('binary_classification');
  const [outputInterpretation, setOutputInterpretation] = useState('binary_probability');
  const [inputDtype, setInputDtype] = useState('float32');
  const [inputName, setInputName] = useState('');
  const [outputName, setOutputName] = useState('');
  const [classLabelsText, setClassLabelsText] = useState('0, 1');
  const [positiveClass, setPositiveClass] = useState('1');
  const [repairArtifacts, setRepairArtifacts] = useState<RemediationPlanRecord[]>([]);
  const [selectedRepairId, setSelectedRepairId] = useState('');

  const [baselineEvaluationId, setBaselineEvaluationId] = useState('');
  const [correctedEvaluationId, setCorrectedEvaluationId] = useState('');
  const [externalJson, setExternalJson] = useState('');
  const [externalValidation, setExternalValidation] = useState<Record<string, unknown> | null>(null);
  const [externalBusy, setExternalBusy] = useState(false);
  const [externalError, setExternalError] = useState('');
  const [historyQuery, setHistoryQuery] = useState('');
  const [historyStatus, setHistoryStatus] = useState('all');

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
    let active = true;
    getEvaluationCapabilities().then(value => {
      if (active) setTrainingEnabled(value.controlledTraining);
    }).catch(() => { if (active) setTrainingEnabled(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    comparisonRequestSequence.current += 1;
    setComparing(false);
    setComparisonResult(null);
    setComparisonError('');
    if (!selectedModelId || !selectedDatasetId) {
      setEvaluations([]);
      return;
    }
    let active = true;
    setEvaluations([]);
    setBaselineEvaluationId('');
    setCorrectedEvaluationId('');
    setEvaluationLoadError('');
    getModelEvaluations(undefined, selectedDatasetId).then(data => {
      if (active) setEvaluations(data);
    }).catch((failure: unknown) => {
      if (active) setEvaluationLoadError(failure instanceof Error ? failure.message : 'Could not load saved evaluations.');
    });
    return () => { active = false; };
  }, [selectedModelId, selectedDatasetId]);

  useEffect(() => {
    if (!selectedModelId) {
      setCapabilities(null);
      return;
    }
    let active = true;
    setCapabilities(null);
    setCapabilityError('');
    const selected = models.find(model => model.id === selectedModelId);
    const selectedArchitecture = selected?.format === 'PyTorch' ? (architecture || 'linear-f32-v1') : undefined;
    getModelCapabilities(selectedModelId, selectedArchitecture).then(value => {
      if (active) {
        setCapabilities(value);
        const runtimeType = value.signature?.inputs?.[0]?.type;
        const dtype = ({ 'tensor(float)': 'float32', 'tensor(double)': 'float64',
          'tensor(int32)': 'int32', 'tensor(int64)': 'int64' } as Record<string, string>)[runtimeType ?? ''];
        if (dtype) setInputDtype(dtype);
      }
    }).catch(failure => {
      if (active) setCapabilityError(failure instanceof Error ? failure.message : 'Capability inspection failed.');
    });
    return () => { active = false; };
  }, [selectedModelId, architecture, models]);

  useEffect(() => {
    if (!selectedDatasetId) {
      setRepairArtifacts([]);
      setSelectedRepairId('');
      return;
    }
    let active = true;
    setRepairArtifacts([]);
    setSelectedRepairId('');
    getRemediationPlans(selectedDatasetId, { limit: 50 }).then(page => {
      if (active) setRepairArtifacts(page.items.filter(item =>
        item.status === 'completed' && item.outputFilename && item.outputFileSha256
      ));
    }).catch(() => { if (active) setRepairArtifacts([]); });
    return () => { active = false; };
  }, [selectedDatasetId]);

  const handleCreateEvaluation = async () => {
    if (!selectedModelId || !selectedDatasetId || !targetColumn.trim() || featureColumns.length === 0) {
      error('Configuration Required', 'Select a model, dataset, target, and ordered features.');
      return;
    }
    if (featureColumns.includes(targetColumn)) {
      error('Invalid Mapping', 'The target column cannot also be a model feature.');
      return;
    }
    if (evaluationType === 'post_remediation' && !selectedRepairId) {
      error('Repair Artifact Required', 'Select an owned, completed repair artifact for post-remediation evaluation.');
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
          feature_columns: featureColumns,
          input_name: inputName || capabilities?.signature?.inputs?.[0]?.name || '',
          output_name: outputName || undefined,
          input_dtype: inputDtype,
          task_type: taskType,
          output_interpretation: outputInterpretation,
          class_labels: classLabelsText.split(',').map(value => value.trim()).filter(Boolean),
          positive_class: positiveClass,
          architecture: models.find(item => item.id === selectedModelId)?.format === 'PyTorch'
            ? (architecture || 'linear-f32-v1') : undefined,
          batch_size: 64,
          preprocessing: { method: 'none', reason: 'Only already model-ready numeric values are accepted.' },
          source_operation_id: evaluationType === 'post_remediation' ? selectedRepairId : undefined,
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
      if (updated.status === 'completed') {
        success('Evaluation Completed', 'Metrics have been recorded.');
      }
    } catch (e) {
      error('Execution Failed', e instanceof Error ? e.message : 'Could not execute evaluation.');
    } finally {
      setExecutingId(null);
    }
  };

  const handleTrain = async () => {
    if (trainingInFlight.current) return;
    if (!trainingEnabled) {
      error('Controlled training disabled', 'Training is available only when an operator enables the reviewed worker.');
      return;
    }
    const normalized = buildControlledTrainingRequest({
      datasetId: selectedDatasetId,
      sourceOperationId: selectedRepairId,
      postRemediation: evaluationType === 'post_remediation',
      targetColumn,
      featureColumns,
      splitConfig,
      taskType,
      classLabelsText,
    });
    if (!normalized.request) {
      error(normalized.error.title, normalized.error.message);
      return;
    }
    trainingInFlight.current = true;
    setTraining(true);
    try {
      const result = await trainAndEvaluateModel(normalized.request);
      setModels(current => [result.model, ...current.filter(model => model.id !== result.model.id)]);
      setEvaluations(current => [result.evaluation, ...current.filter(item => item.id !== result.evaluation.id)]);
      setSelectedModelId(result.model.id);
      success('Training experiment saved', result.evaluation.status === 'completed'
        ? 'A new immutable model artifact and held-out evaluation were recorded.'
        : 'The trained model was preserved; held-out evaluation failed. Review its recorded status.');
    } catch (failure) {
      error('Training unavailable', failure instanceof Error ? failure.message : 'Controlled worker training failed.');
    } finally {
      trainingInFlight.current = false;
      setTraining(false);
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
    const requestedBaselineId = baselineEvaluationId;
    const requestedCorrectedId = correctedEvaluationId;
    const requestSequence = ++comparisonRequestSequence.current;
    setComparing(true);
    setComparisonError('');
    setComparisonResult(null);
    try {
      const result = await compareModelEvaluations(requestedBaselineId, requestedCorrectedId);
      if (requestSequence !== comparisonRequestSequence.current) return;
      if (result.baselineEvaluationId !== requestedBaselineId
        || result.correctedEvaluationId !== requestedCorrectedId) {
        throw new Error('The comparison response does not match the selected evaluations. Retry the comparison.');
      }
      setComparisonResult(result);
      success('Comparison Created', `Conclusion: ${result.conclusion}`);
    } catch (e) {
      if (requestSequence !== comparisonRequestSequence.current) return;
      const message = e instanceof Error ? e.message : 'Could not compare evaluations. Both must be completed with actual metrics.';
      setComparisonError(message);
      error('Comparison Failed', message);
    } finally {
      if (requestSequence === comparisonRequestSequence.current) setComparing(false);
    }
  };

  const clearComparison = () => {
    comparisonRequestSequence.current += 1;
    setComparisonResult(null);
    setComparisonError('');
    setComparing(false);
  };

  const handleExternalValidation = async () => {
    setExternalError('');
    setExternalValidation(null);
    let payload: Record<string, unknown>;
    try {
      const parsed: unknown = JSON.parse(externalJson);
      if (!parsed || typeof parsed !== 'object' || Array.isArray(parsed)) throw new Error('The JSON root must be an object.');
      payload = parsed as Record<string, unknown>;
    } catch (failure) {
      setExternalError(failure instanceof Error ? failure.message : 'Enter valid JSON.');
      return;
    }
    setExternalBusy(true);
    try {
      setExternalValidation(await validateExternalEvaluationImport(payload));
    } catch (failure) {
      setExternalError(failure instanceof Error ? failure.message : 'Import validation failed.');
    } finally {
      setExternalBusy(false);
    }
  };

  const handleExternalConfirm = async () => {
    const validationDigest = externalValidation?.validationDigest;
    if (typeof validationDigest !== 'string') return;
    setExternalBusy(true);
    setExternalError('');
    try {
      const payload = JSON.parse(externalJson) as Record<string, unknown>;
      const imported = await confirmExternalEvaluationImport(payload, validationDigest);
      setEvaluations(current => [imported, ...current.filter(item => item.id !== imported.id)]);
      setExternalValidation(null);
      success('External evaluation imported', 'Evidence origin and verification limits are recorded in evaluation history.');
    } catch (failure) {
      setExternalError(failure instanceof Error ? failure.message : 'Import confirmation failed. Validate again.');
      setExternalValidation(null);
    } finally {
      setExternalBusy(false);
    }
  };

  const handleTemplate = async () => {
    try {
      const template = await getExternalEvaluationImportTemplate();
      setExternalJson(JSON.stringify(template.payloadTemplate ?? template, null, 2));
      setExternalValidation(null);
      setExternalError('');
    } catch (failure) {
      setExternalError(failure instanceof Error ? failure.message : 'Could not load the template.');
    }
  };

  const handleImportFile = async (file?: File) => {
    if (!file) return;
    if (file.size > 1024 * 1024) {
      setExternalError('Import file exceeds the 1 MiB limit.');
      return;
    }
    setExternalJson(await file.text());
    setExternalValidation(null);
    setExternalError('');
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

  const targetColumns = selectedDatasetId
    ? datasets.find((d) => d.id === selectedDatasetId)?.columns?.map((c) => c.name).filter(Boolean) || []
    : [];
  const completedEvaluations = evaluations.filter((evaluation) => evaluation.status === 'completed');
  const completedWithMetrics = completedEvaluations.filter(evaluation => Object.keys(evaluation.metrics ?? {}).length > 0);
  const baselineCandidates = completedWithMetrics.filter(evaluation => evaluation.evaluationType === 'baseline');
  const visibleEvaluations = evaluations.filter(evaluation => {
    const query = historyQuery.trim().toLowerCase();
    const matchesQuery = !query || [
      evaluation.id, evaluation.targetColumn, evaluation.splitStrategy,
      String(evaluation.metrics?.evidenceOrigin ?? ''),
    ].some(value => value.toLowerCase().includes(query));
    return matchesQuery && (historyStatus === 'all' || evaluation.status === historyStatus);
  });
  const selectedBaseline = completedWithMetrics.find(evaluation => evaluation.id === baselineEvaluationId);
  const correctedCandidates = completedWithMetrics.filter(evaluation => evaluation.evaluationType === 'post_remediation'
    && (!selectedBaseline || evaluation.datasetId === selectedBaseline.datasetId));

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
        <p className="font-semibold">Fixed-model evaluation</p>
        <p className="mt-1 text-xs text-slate-600">Bounded numeric batches run through the isolated CPU inference worker. No retraining or fitted preprocessing is performed.</p>
      </section>
      {capabilityError && <p role="alert" className="state-panel state-error">{capabilityError}</p>}
      {selectedModelId && <section className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3 text-xs">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <strong>Model capability: {capabilities?.status ?? 'Inspecting'}</strong>
          <span className="text-[var(--muted)]">Dataset evaluation: {String(capabilities?.capabilities.datasetEvaluation ?? 'checking')}</span>
        </div>
        {capabilities?.signature && <div className="mt-2 space-y-1">
          {capabilities.signature.inputs.map((input, index) => <p key={`${input.name}-${index}`}>Input <code>{input.name ?? 'unnamed'}</code> · {input.type ?? 'type unavailable'} · shape {JSON.stringify(input.shape ?? 'unknown')}</p>)}
          {capabilities.signature.outputs.map((output, index) => typeof output === 'string'
            ? <p key={`output-${index}`}>Output signature: {output}</p>
            : <p key={`${output.name}-${index}`}>Output <code>{output.name ?? 'unnamed'}</code> · {output.type ?? 'type unavailable'} · shape {JSON.stringify(output.shape ?? 'unknown')}</p>)}
        </div>}
        {capabilities?.reasonCode && <p className="mt-1 text-amber-700">Signature unavailable ({capabilities.reasonCode}); enter a verified manual input mapping.</p>}
        {models.find(model => model.id === selectedModelId)?.format === 'PyTorch' && <label className="mt-2 block">Supported architecture
          <select className="ml-2 rounded border border-[var(--line)] bg-[var(--surface)] p-1" value={architecture || 'linear-f32-v1'} onChange={event => setArchitecture(event.target.value)}>
            <option value="linear-f32-v1">linear-f32-v1</option>
          </select>
        </label>}
      </section>}
      {evaluationLoadError && <p role="alert" className="state-panel state-error">{evaluationLoadError}</p>}
      <div className="grid gap-3 sm:grid-cols-2 text-xs">
        <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3"><span className="text-slate-500">Model context</span><strong className="mt-1 block">{models.find(item => item.id === selectedModelId)?.name ?? 'Select a model'}</strong></div>
        <div className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3"><span className="text-slate-500">Dataset context</span><strong className="mt-1 block">{datasets.find(item => item.id === selectedDatasetId)?.name ?? 'Select a dataset'}</strong>{selectedDatasetId && <Link className="mt-1 inline-block text-[var(--accent-ink)] underline" to={`/datasets/${selectedDatasetId}`}>Open dataset</Link>}</div>
      </div>

      <WorkspaceViews label="Evaluation views" views={[{ title: "Configure", content: <>      {/* Configuration Section */}
      <div className="border border-[var(--line)] bg-[var(--surface)] rounded-xl p-5 space-y-4 shadow-xs">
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
                setFeatureColumns([]);
                setSplitConfig({});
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
              onChange={(e) => {
                setSelectedModelId(e.target.value);
                setInputName('');
                setOutputName('');
              }}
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

          {evaluationType === 'post_remediation' && <div className="md:col-span-2">
            <label htmlFor="evaluation-repair-artifact" className="block text-xs font-medium text-slate-700 mb-1">Completed repair artifact</label>
            <select id="evaluation-repair-artifact" value={selectedRepairId} onChange={event => {
              setSelectedRepairId(event.target.value);
              setTargetColumn('');
              setFeatureColumns([]);
              setSplitConfig({});
            }}
              className="w-full rounded-lg border border-[var(--line)] bg-[var(--surface)] p-2 text-xs">
              <option value="">Select an owned, hash-verified repair output</option>
              {repairArtifacts.map(item => <option key={item.id} value={item.id}>
                {item.createdAt ? formatDateTime(item.createdAt) : item.id.slice(0, 8)} · {item.operationType} · {item.id.slice(0, 8)}
              </option>)}
            </select>
            {repairArtifacts.length === 0 && <p className="mt-1 text-[11px] text-[var(--muted)]">No completed repair artifacts are available on this dataset.</p>}
          </div>}

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Split Strategy</label>
            <div className="flex gap-3">
              {(['existing', 'generated'] as const).map((strategy) => (
                <label key={strategy} className="flex items-center gap-1.5 cursor-pointer">
                  <input
                    type="radio"
                    value={strategy}
                    checked={splitStrategy === strategy}
                    disabled={strategy === 'generated'}
                    onChange={() => setSplitStrategy(strategy)}
                    className="w-3 h-3 text-blue-600 border-slate-300 focus:ring-teal-500"
                  />
                  <span className="text-xs text-slate-700 capitalize">{strategy}{strategy === 'generated' ? ' (unavailable)' : ''}</span>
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
            <label htmlFor="evaluation-features" className="block text-xs font-medium text-slate-700 mb-1">Ordered numeric feature columns (Ctrl/Cmd-click to select)</label>
            <select id="evaluation-features" multiple value={featureColumns}
              onChange={event => {
                const selected = Array.from(event.currentTarget.selectedOptions, option => option.value);
                setFeatureColumns(current => [
                  ...current.filter(value => selected.includes(value)),
                  ...selected.filter(value => !current.includes(value)),
                ]);
              }}
              className="min-h-28 w-full rounded-lg border border-[var(--line)] bg-[var(--surface)] p-2 text-xs">
              {targetColumns.filter(name => name !== targetColumn).map(name => <option key={name} value={name}>{name}</option>)}
            </select>
            <p className="mt-1 text-[11px] text-[var(--muted)]">Order here must match the model input feature order. Categorical encoding and automatic preprocessing are not performed.</p>
            {featureColumns.length > 0 && <ol aria-label="Model input feature order" className="mt-2 flex flex-wrap gap-2">
              {featureColumns.map((feature, index) => <li key={feature} className="inline-flex items-center gap-1 rounded border border-[var(--line)] px-2 py-1">
                <span className="text-[11px]">{index + 1}. {feature}</span>
                <button type="button" aria-label={`Move ${feature} up`} disabled={index === 0}
                  onClick={() => setFeatureColumns(current => current.map((value, position) =>
                    position === index ? current[index - 1] : position === index - 1 ? current[index] : value))}
                  className="rounded px-1 disabled:opacity-40">↑</button>
                <button type="button" aria-label={`Move ${feature} down`} disabled={index === featureColumns.length - 1}
                  onClick={() => setFeatureColumns(current => current.map((value, position) =>
                    position === index ? current[index + 1] : position === index + 1 ? current[index] : value))}
                  className="rounded px-1 disabled:opacity-40">↓</button>
              </li>)}
            </ol>}
          </div>
          <div>
            <label htmlFor="evaluation-input-name" className="block text-xs font-medium text-slate-700 mb-1">Model input name</label>
            <input id="evaluation-input-name" value={inputName || capabilities?.signature?.inputs?.[0]?.name || ''}
              onChange={event => setInputName(event.target.value)} className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs" />
          </div>
          <div>
            <label htmlFor="evaluation-input-dtype" className="block text-xs font-medium text-slate-700 mb-1">Numeric input dtype</label>
            <select id="evaluation-input-dtype" value={inputDtype} onChange={event => setInputDtype(event.target.value)}
              className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs">
              <option value="float32">float32</option><option value="float64">float64</option>
              <option value="int32">int32</option><option value="int64">int64</option>
            </select>
          </div>
          {(capabilities?.signature?.outputs.length ?? 0) > 1 && <div>
            <label htmlFor="evaluation-output-name" className="block text-xs font-medium text-slate-700 mb-1">Output tensor</label>
            <select id="evaluation-output-name" value={outputName} onChange={event => setOutputName(event.target.value)}
              className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs">
              <option value="">Select output tensor</option>
              {capabilities?.signature?.outputs.map((output, index) => typeof output === 'object' && output.name
                ? <option key={`${output.name}-${index}`} value={output.name}>{output.name}</option> : null)}
            </select>
          </div>}
          <div>
            <label htmlFor="evaluation-task" className="block text-xs font-medium text-slate-700 mb-1">Declared task</label>
            <select id="evaluation-task" value={taskType} onChange={event => {
              const value = event.target.value as typeof taskType;
              setTaskType(value);
              setOutputInterpretation(value === 'regression' ? 'regression_scalar' : value === 'multiclass_classification' ? 'multiclass_logits' : 'binary_probability');
            }} className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs">
              <option value="binary_classification">Binary classification</option>
              <option value="multiclass_classification">Multiclass classification</option>
              <option value="regression">Single-output regression</option>
            </select>
          </div>
          <div>
            <label htmlFor="evaluation-output-mode" className="block text-xs font-medium text-slate-700 mb-1">Output interpretation</label>
            <select id="evaluation-output-mode" value={outputInterpretation} onChange={event => setOutputInterpretation(event.target.value)}
              className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs">
              {(taskType === 'regression' ? ['regression_scalar'] : taskType === 'binary_classification'
                ? ['direct_class_labels', 'binary_probability', 'binary_logit', 'multiclass_probabilities', 'multiclass_logits']
                : ['direct_class_labels', 'multiclass_probabilities', 'multiclass_logits']).map(value => <option key={value} value={value}>{value.replaceAll('_', ' ')}</option>)}
            </select>
          </div>
          {taskType !== 'regression' && <div>
            <label htmlFor="evaluation-labels" className="block text-xs font-medium text-slate-700 mb-1">Ordered class labels (comma-separated)</label>
            <input id="evaluation-labels" value={classLabelsText} onChange={event => setClassLabelsText(event.target.value)}
              className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs" />
          </div>}
          {['binary_probability', 'binary_logit'].includes(outputInterpretation) && <div>
            <label htmlFor="evaluation-positive-class" className="block text-xs font-medium text-slate-700 mb-1">Positive class</label>
            <input id="evaluation-positive-class" value={positiveClass} onChange={event => setPositiveClass(event.target.value)}
              className="w-full rounded border border-[var(--line)] bg-[var(--surface)] p-2 text-xs" />
          </div>}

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
                value={String(splitConfig.train_label ?? 'train')}
                onChange={(e) => setSplitConfig({ ...splitConfig, train_label: e.target.value })}
                className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
              />
              <input
                type="text"
                placeholder="Test label (e.g., test)"
                value={String(splitConfig.test_label ?? 'test')}
                onChange={(e) => setSplitConfig({ ...splitConfig, test_label: e.target.value })}
                className="px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
              />
            </div>
          </div>}
        </div>

        <div className="flex justify-end pt-2">
          <div className="flex flex-wrap justify-end gap-2">
          <button
            onClick={handleCreateEvaluation}
            disabled={creating || !selectedModelId || !selectedDatasetId || !targetColumn.trim() || featureColumns.length === 0}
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
          <button type="button" onClick={handleTrain}
            disabled={!trainingEnabled || training || !selectedDatasetId || !targetColumn || !featureColumns.length}
            className="button-secondary rounded-lg border border-[var(--line)] px-4 py-2 text-xs font-semibold disabled:opacity-50">
            {training ? 'Training in isolated worker…' : trainingEnabled
              ? `Train ${taskType === 'regression' ? 'linear regression' : 'logistic regression'} + evaluate`
              : 'Controlled training unavailable'}
          </button>
          </div>
          {!trainingEnabled && <p className="text-right text-[11px] text-[var(--muted)]">Training requires operator enablement of the reviewed immutable worker image.</p>}
        </div>
      </div>

</> },{ title: "Saved evaluations", content: <>      {/* Evaluation History Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
            Evaluation History
          </h3>
          <span className="text-xs text-slate-500 font-mono">
            {visibleEvaluations.length} shown · {evaluations.length} loaded
          </span>
        </div>
        <div className="flex flex-col gap-2 border-b border-[var(--line)] p-3 sm:flex-row">
          <label className="sr-only" htmlFor="evaluation-history-search">Search evaluation history</label>
          <input id="evaluation-history-search" value={historyQuery} onChange={event => setHistoryQuery(event.target.value)}
            placeholder="Search ID, target, split, or evidence origin" className="min-w-0 flex-1 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-xs" />
          <label className="sr-only" htmlFor="evaluation-history-status">Filter evaluation status</label>
          <select id="evaluation-history-status" value={historyStatus} onChange={event => setHistoryStatus(event.target.value)}
            className="rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-xs">
            <option value="all">All statuses</option><option value="completed">Completed</option>
            <option value="pending">Pending</option><option value="failed">Failed</option><option value="running">Running</option>
          </select>
        </div>

        {loading ? (
          <TableSkeleton rows={4} />
        ) : (
          <TableRegion label="Evaluation history">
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
                {visibleEvaluations.length === 0 ? (
                  <tr>
                    <td colSpan={7} className="px-5 py-8 text-center text-slate-500 text-xs">
                      No evaluation configurations yet. Create one above.
                    </td>
                  </tr>
                ) : (
                  visibleEvaluations.map((evaluation) => {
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
                        <p className="mt-2 text-xs text-[var(--muted)]">Evidence origin: {typeof evaluation.metrics?.evidenceOrigin === 'string' ? evaluation.metrics.evidenceOrigin : 'Legacy or unspecified'}. A verified artifact identity does not independently verify external prediction origin.</p>
                        {metricEntries.length ? <dl className="mt-3 grid gap-2 sm:grid-cols-3">{metricEntries.map(([metric, value]) => <div key={metric} className="rounded border border-[var(--line)] p-2"><dt className="text-xs capitalize text-slate-600">{metric.replaceAll('_', ' ')}</dt><dd className="mt-1 font-mono font-semibold">{value.toLocaleString(undefined, { maximumFractionDigits: 6 })}</dd></div>)}</dl> : <p className="mt-3 text-xs text-slate-600">No scalar metric values are present in this completed record.</p>}
                        {Array.isArray(evaluation.metrics?.confusionMatrix) && <ConfusionMatrixTable matrix={evaluation.metrics.confusionMatrix as number[][]} labels={Array.isArray(evaluation.metrics.classLabels) ? evaluation.metrics.classLabels as string[] : undefined} />}
                        {evaluation.metrics.taskType === 'classification' && evaluation.metrics.perClassMetrics
                          && <TableRegion label="Per-class evaluation metrics" className="mt-3"><table className="w-full text-left text-xs">
                            <caption className="mb-2 text-left font-semibold">Per-class metrics from recorded evaluation</caption>
                            <thead><tr>{['Class', 'Support', 'Precision', 'Recall', 'F1'].map(label => <th key={label} className="border-b border-[var(--line)] p-2">{label}</th>)}</tr></thead>
                            <tbody>{Object.entries(evaluation.metrics.perClassMetrics as Record<string, Record<string, unknown>>).map(([label, values]) =>
                              <tr key={label}><th scope="row" className="border-b border-[var(--line)] p-2">{label}</th>
                                {['support', 'precision', 'recall', 'f1'].map(key => <td key={key} className="border-b border-[var(--line)] p-2 tabular-nums">
                                  {typeof values[key] === 'number' ? Number(values[key]).toLocaleString(undefined, { maximumFractionDigits: 5 }) : 'Unavailable'}
                                </td>)}</tr>)}</tbody>
                          </table></TableRegion>}
                        {evaluation.metrics.taskType === 'regression' && <RegressionDiagnostics metrics={evaluation.metrics as Record<string, unknown>} />}
                        <details className="mt-3"><summary className="cursor-pointer text-xs text-[var(--accent-ink)]">Technical metric payload</summary><pre className="mt-2 max-h-64 overflow-auto whitespace-pre-wrap break-words text-xs">{JSON.stringify(evaluation.metrics, null, 2)}</pre></details>
                      </details>
                    </td></tr>}
                    </React.Fragment>;
                  })
                )}
              </tbody>
            </table>
          </TableRegion>
        )}
      </div>

</> },{ title: "Compare", content: <>      {/* Comparison Section */}
      <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
        <div className="flex items-center justify-between pb-3 border-b border-slate-200">
          <h3 className="text-sm font-semibold text-slate-900">Before/After Comparison</h3>
          <span className="text-xs font-mono text-blue-700 font-medium">Compare baseline vs. post-remediation</span>
        </div>

        {(baselineCandidates.length === 0 || correctedCandidates.length === 0) && <p className="text-sm text-slate-600">No completed baseline/post-remediation pair with metrics is available in this selected model and dataset scope. When results are selected, the server checks target, model, artifact, population, metric definitions and evidence origin before calculating differences.</p>}
        <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Baseline Evaluation</label>
            <select
              value={baselineEvaluationId}
              onChange={(e) => { clearComparison(); setBaselineEvaluationId(e.target.value); }}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select baseline</option>
              {baselineCandidates
                .map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.id.slice(0, 12)}... · {models.find(model => model.id === e.modelArtifactId)?.name ?? e.modelArtifactId.slice(0, 8)} · {String(e.metrics?.evidenceOrigin ?? 'legacy')}
                  </option>
                ))}
            </select>
          </div>

          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Corrected Evaluation</label>
            <select
              value={correctedEvaluationId}
              onChange={(e) => { clearComparison(); setCorrectedEvaluationId(e.target.value); }}
              className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs"
            >
              <option value="">Select corrected</option>
              {correctedCandidates
                .map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.id.slice(0, 12)}... · {models.find(model => model.id === e.modelArtifactId)?.name ?? e.modelArtifactId.slice(0, 8)} · {String(e.metrics?.evidenceOrigin ?? 'legacy')}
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

        <ModelEvaluationComparisonPanel
          result={comparisonResult}
          baseline={evaluations.find(item => item.id === baselineEvaluationId)}
          corrected={evaluations.find(item => item.id === correctedEvaluationId)}
          loading={comparing}
          error={comparisonError}
          onRetry={() => void handleCompare()}
        />
      </div>

</> }, { title: "Import results", content: <>
  <section className="space-y-4 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5">
    <div>
      <h2 className="text-base font-semibold">Import external evaluation evidence</h2>
      <p className="mt-1 max-w-3xl text-sm text-[var(--muted)]">
        JSON only; no scripts or serialized objects are executed. Prediction-level imports have targets checked against the selected immutable dataset partition and metrics recalculated. Metrics-only imports remain externally reported and unverified.
      </p>
    </div>
    <div className="flex flex-wrap items-center gap-2">
      <button type="button" onClick={() => void handleTemplate()} className="button-secondary rounded-lg border border-[var(--line)] px-3 py-2 text-xs font-semibold">Load schema guide</button>
      <label className="cursor-pointer rounded-lg border border-[var(--line)] px-3 py-2 text-xs font-semibold">
        Choose JSON file
        <input aria-label="Choose external evaluation JSON file" className="sr-only" type="file" accept=".json,application/json" onChange={event => void handleImportFile(event.target.files?.[0])} />
      </label>
      <span className="text-xs text-[var(--muted)]">Selected workspace context: {models.find(item => item.id === selectedModelId)?.name ?? 'no model'} · {datasets.find(item => item.id === selectedDatasetId)?.name ?? 'no dataset'}</span>
    </div>
    <label className="block text-xs font-semibold" htmlFor="external-evaluation-json">Versioned evaluation JSON</label>
    <textarea id="external-evaluation-json" value={externalJson} onChange={event => {
      setExternalJson(event.target.value);
      setExternalValidation(null);
      setExternalError('');
    }} rows={14} spellCheck={false} className="w-full rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] p-3 font-mono text-xs" placeholder='{"schema_version":"1.0", ...}' />
    {externalError && <p role="alert" className="state-panel state-error">{externalError}</p>}
    <div className="flex flex-wrap gap-2">
      <button type="button" onClick={() => void handleExternalValidation()} disabled={externalBusy || !externalJson.trim()} className="button-primary rounded-lg px-4 py-2 text-xs font-semibold disabled:opacity-50">
        {externalBusy ? 'Validating…' : 'Validate import'}
      </button>
      {externalValidation && <button type="button" onClick={() => void handleExternalConfirm()} disabled={externalBusy} className="button-secondary rounded-lg border border-[var(--line)] px-4 py-2 text-xs font-semibold disabled:opacity-50">Confirm and save</button>}
    </div>
    {externalValidation && <section aria-live="polite" className="rounded-lg border border-[var(--line)] bg-[var(--surface-soft)] p-4">
      <h3 className="text-sm font-semibold">Validation preview</h3>
      <dl className="mt-3 grid gap-3 text-xs sm:grid-cols-2 lg:grid-cols-4">
        <div><dt className="text-[var(--muted)]">Evidence origin</dt><dd className="mt-1 font-semibold">{String(externalValidation.evidenceOrigin ?? 'external')}</dd></div>
        <div><dt className="text-[var(--muted)]">Mode</dt><dd className="mt-1 font-semibold">{String(externalValidation.mode ?? '—')}</dd></div>
        <div><dt className="text-[var(--muted)]">Samples</dt><dd className="mt-1 font-semibold">{String(externalValidation.sampleCount ?? '—')}</dd></div>
        <div><dt className="text-[var(--muted)]">Local worker run</dt><dd className="mt-1 font-semibold">No</dd></div>
      </dl>
      <p className="mt-3 text-xs text-[var(--muted)]">Artifact identity checks do not verify prediction origin. Confirmation is bound to this validated payload; changing it requires re-validation.</p>
      {typeof externalValidation.recalculatedMetrics === 'object' && externalValidation.recalculatedMetrics !== null && <pre className="mt-3 max-h-56 overflow-auto rounded border border-[var(--line)] bg-[var(--surface)] p-3 text-xs">{JSON.stringify(externalValidation.recalculatedMetrics, null, 2)}</pre>}
    </section>}
  </section>
</> }, { title: "Overview", content: <>
  <section className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5">
    <h2 className="text-base font-semibold">Evaluation overview</h2>
    <dl className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
      <div className="rounded-lg bg-[var(--surface-soft)] p-3"><dt className="text-xs text-[var(--muted)]">Recorded in selected scope</dt><dd className="mt-1 text-xl font-semibold">{evaluations.length}</dd></div>
      <div className="rounded-lg bg-[var(--surface-soft)] p-3"><dt className="text-xs text-[var(--muted)]">Completed</dt><dd className="mt-1 text-xl font-semibold">{completedEvaluations.length}</dd></div>
      <div className="rounded-lg bg-[var(--surface-soft)] p-3"><dt className="text-xs text-[var(--muted)]">Failed</dt><dd className="mt-1 text-xl font-semibold">{evaluations.filter(item => item.status === 'failed').length}</dd></div>
      <div className="rounded-lg bg-[var(--surface-soft)] p-3"><dt className="text-xs text-[var(--muted)]">External evidence</dt><dd className="mt-1 text-xl font-semibold">{evaluations.filter(item => typeof item.metrics?.evidenceOrigin === 'string' && item.metrics.evidenceOrigin.startsWith('external')).length}</dd></div>
    </dl>
    <p className="mt-3 text-xs text-[var(--muted)]">Counts reflect the currently selected model and dataset only. No trend or causal impact is inferred.</p>
  </section>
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

type ModelEvaluationBoundaryState = { failed: boolean };

class ModelEvaluationErrorBoundary extends React.Component<React.PropsWithChildren, ModelEvaluationBoundaryState> {
  state: ModelEvaluationBoundaryState = { failed: false };

  static getDerivedStateFromError(): ModelEvaluationBoundaryState {
    return { failed: true };
  }

  render() {
    if (this.state.failed) {
      return <section role="alert" className="state-panel state-error">
        <h2 className="font-semibold">Model Evaluation could not be displayed</h2>
        <p className="mt-1 text-sm">The workspace encountered an unexpected rendering error. Saved evaluations have not been changed.</p>
        <button type="button" className="button-secondary mt-3 rounded-lg border border-[var(--line)] px-3 py-2 text-xs font-semibold"
          onClick={() => window.location.reload()}>Reload Model Evaluation</button>
      </section>;
    }
    return this.props.children;
  }
}

export const ModelEvaluationPage: React.FC = () => (
  <ModelEvaluationErrorBoundary><ModelEvaluationWorkspace /></ModelEvaluationErrorBoundary>
);
