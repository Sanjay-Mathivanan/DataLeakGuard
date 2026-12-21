import { chartTooltip, chartTooltipText } from '../components/common/chartPresentation';
import { formatDateTime } from '../components/common/ListPagination';
import { WorkspaceViews } from '../components/common/WorkspaceViews';
import React, { useEffect, useMemo, useState } from 'react';
import { AlertCircle, Play, ShieldCheck } from 'lucide-react';
import { InferenceRecord, Model } from '../types';
import {
  getInferenceRecords, getInferenceChecks, getDatasets, getModels, runInference,
  verifyInferenceProvenance,
} from '../services/api';
import { useToast } from '../context/ToastContext';

import { EvidenceDetails } from '../components/common/FeatureGuide';
import { TensorVectorEditor } from '../components/model/TensorVectorEditor';
import type { ModelVector } from '../services/api';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

type TensorInputRow = { name: string; dtype: 'float32' | 'float64' | 'int32' | 'int64' | 'bool'; shape: string; values: string };
type OutputTensor = { name: string; dtype: string; shape: number[]; values: unknown[] };

export function collectOutputTensors(value: unknown, path = 'Output'): OutputTensor[] {
  if (!value || typeof value !== 'object' || Array.isArray(value)) return [];
  const record = value as Record<string, unknown>;
  if (typeof record.dtype === 'string' && Array.isArray(record.shape) && Array.isArray(record.values)) {
    return [{ name: path, dtype: record.dtype, shape: record.shape.filter((item): item is number => typeof item === 'number'), values: record.values }];
  }
  if (record.dict && typeof record.dict === 'object' && !Array.isArray(record.dict)) {
    return Object.entries(record.dict as Record<string, unknown>).flatMap(([name, item]) => collectOutputTensors(item, name));
  }
  if (Array.isArray(record.list) || Array.isArray(record.tuple)) {
    const children = (record.list ?? record.tuple) as unknown[];
    return children.flatMap((item, index) => collectOutputTensors(item, `${path}[${index}]`));
  }
  return [];
}

function OutputTensorView({ output }: { output: unknown }) {
  const tensors = collectOutputTensors(output);
  if (!tensors.length) return <pre className="mt-2 max-h-72 overflow-auto whitespace-pre-wrap rounded-lg bg-[var(--surface-soft)] p-3 font-mono text-sm text-[var(--ink)] [overflow-wrap:anywhere]">{JSON.stringify(output, null, 2)}</pre>;
  return <div className="mt-2 space-y-3">{tensors.map(tensor => {
    const numeric = tensor.values.length <= 32 && tensor.values.length > 1
      && tensor.values.every(value => typeof value === 'number' && Number.isFinite(value));
    return <section key={tensor.name} className="rounded-lg border border-[var(--line)] p-3">
      <div className="flex flex-wrap justify-between gap-2 text-xs"><strong className="break-all">{tensor.name}</strong><span>{tensor.dtype} · shape [{tensor.shape.join(', ')}] · {tensor.values.length} values</span></div>
      {numeric && <div role="img" aria-label={`${tensor.name} raw output tensor values by flat index`} className="mt-2 h-40">
        <ResponsiveContainer width="100%" height="100%"><BarChart data={tensor.values.map((value, index) => ({ index, value }))} margin={{ left: 0, right: 8, top: 4, bottom: 4 }}>
          <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" /><XAxis dataKey="index" tick={{ fill: 'var(--muted)', fontSize: 10 }} /><YAxis tick={{ fill: 'var(--muted)', fontSize: 10 }} /><Tooltip contentStyle={chartTooltip} itemStyle={chartTooltipText} labelStyle={chartTooltipText} formatter={value => String(value)} /><Bar isAnimationActive={false} dataKey="value" fill="var(--chart-series-one)" />
        </BarChart></ResponsiveContainer>
      </div>}
      <details className="mt-2"><summary className="cursor-pointer text-xs text-[var(--accent-ink)]">{tensor.values.length > 64 ? 'Inspect first 64 of recorded flat values' : 'Inspect recorded flat values'}</summary><pre className="mt-2 max-h-56 overflow-auto whitespace-pre-wrap break-words rounded bg-[var(--surface-soft)] p-2 text-xs text-[var(--ink)]">{JSON.stringify(tensor.values.slice(0, 64))}</pre></details>
    </section>;
  })}</div>;
}

export function buildTensorVectors(vectorId: string, inputs: TensorInputRow[]) {
  if (!vectorId.trim()) throw new Error('Enter a vector ID.');
  if (!inputs.length || inputs.some(input => !input.name.trim())) throw new Error('Enter a name for each model input.');
  const names = inputs.map(input => input.name.trim());
  if (new Set(names).size !== names.length) throw new Error('Each model input must have a unique name.');
  return [{
    id: vectorId.trim(),
    inputs: Object.fromEntries(inputs.map(input => {
      let shape: unknown;
      let values: unknown;
      try { shape = JSON.parse(input.shape); } catch { throw new Error(`Shape for ${input.name} must be a JSON array.`); }
      try { values = JSON.parse(input.values); } catch { throw new Error(`Values for ${input.name} must be a JSON array.`); }
      if (!Array.isArray(shape) || !shape.every(dimension => Number.isInteger(dimension) && dimension >= 0)) throw new Error(`Shape for ${input.name} must contain non-negative integers.`);
      if (!Array.isArray(values) || !values.every(value => typeof value === 'number' && Number.isFinite(value) || typeof value === 'boolean')) throw new Error(`Values for ${input.name} must be finite numbers or booleans.`);
      const expectedLength = shape.reduce<number>((size, dimension) => size * dimension, 1);
      if (values.length !== expectedLength) throw new Error(`Shape and value count do not match for ${input.name}.`);
      if (input.dtype === 'bool' ? !values.every(value => typeof value === 'boolean') : !values.every(value => typeof value === 'number' && (input.dtype.startsWith('float') || Number.isInteger(value)))) throw new Error(`Values do not match the ${input.dtype} type for ${input.name}.`);
      return [input.name.trim(), { dtype: input.dtype, shape, values }];
    })),
  }];
}

const exampleInput = JSON.stringify({
  vectors: [{
    id: 'vector-1',
    inputs: { X: { dtype: 'float32', shape: [1, 4], values: [1, 2, 3, 4] } },
  }],
}, null, 2);

export const InferenceProvenancePage: React.FC = () => {
  const { error } = useToast();
  const [records, setRecords] = useState<InferenceRecord[]>([]);
  const [models, setModels] = useState<Model[]>([]);
  const [datasets, setDatasets] = useState<Awaited<ReturnType<typeof getDatasets>>>([]);
  const [datasetId, setDatasetId] = useState('');
  const [modelId, setModelId] = useState('');
  const [architecture, setArchitecture] = useState('');
  const [inputJson, setInputJson] = useState('');
  const [inputMode, setInputMode] = useState<'structured' | 'json'>('structured');
  const [structuredVectors, setStructuredVectors] = useState<ModelVector[] | null>(null);
  const [preprocessingJson, setPreprocessingJson] = useState('{}');
  const [latestResult, setLatestResult] = useState<Record<string, unknown> | null>(null);
  const [verifications, setVerifications] = useState<Record<string, Record<string, unknown>>>({});
  const [selected, setSelected] = useState<InferenceRecord | null>(null);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [errorMessage, setErrorMessage] = useState('');
  const [checkHistory, setCheckHistory] = useState<{ id: string; rows: Awaited<ReturnType<typeof getInferenceChecks>> }>();
  const [checkVersion, setCheckVersion] = useState(0);
  const [historyError, setHistoryError] = useState('');
  const [activeView, setActiveView] = useState(0);
  const currentRun = activeView === 0 ? latestResult : null;
  const historyRecord = activeView === 1 ? selected : null;
  const recordId = String(currentRun?.id ?? historyRecord?.id ?? '');
  const signed = Boolean(currentRun?.evidence ?? historyRecord?.evidence?.signature);
  const legacyRecord = historyRecord?.verificationStatus === 'LEGACY_METADATA_ONLY';
  const checks = checkHistory?.id === recordId ? checkHistory.rows : [];
  useEffect(() => {
    let active = true;
    setHistoryError('');
    if (recordId && signed) getInferenceChecks(recordId).then(items => { if (active) setCheckHistory({ id: recordId, rows: items }); })
      .catch(() => { if (active) setHistoryError('Past checks could not be loaded.'); });
    return () => { active = false; };
  }, [recordId, signed, checkVersion]);

  const refresh = async () => {
    const [history, ownedModels, ownedDatasets] = await Promise.all([
      getInferenceRecords(), getModels(), getDatasets(),
    ]);
    setRecords(history);
    setModels(ownedModels);
    setDatasets(ownedDatasets);
    setSelected((current) => current ? history.find((r) => r.id === current.id) ?? current : null);
    if (!datasetId) setDatasetId(ownedDatasets[0]?.id ?? '');
  };

  useEffect(() => {
    refresh().catch((cause: unknown) => setErrorMessage(cause instanceof Error ? cause.message : 'Could not load provenance data'))
      .finally(() => setLoading(false));
  }, []);

  const selectedModel = useMemo(() => models.find((model) => model.id === modelId), [models, modelId]);
  const selectedModelSupportsInference = Boolean(selectedModel
    && ['onnx', 'pytorch', 'torchscript'].includes(selectedModel.format.toLowerCase()));

  const submit = async () => {
    setBusy(true);
    setErrorMessage('');
    setLatestResult(null);
    try {
      if (!datasetId || !modelId) throw new Error('Choose a dataset and a model.');
      if (selectedModel?.format === 'PyTorch' && !architecture) throw new Error('Select the supported PyTorch architecture.');
      let vectors: unknown;
      if (inputMode === 'structured') {
        if (!structuredVectors?.length) throw new Error('Enter valid model input tensors.');
        vectors = structuredVectors;
      }
      else {
        let submitted: { vectors?: unknown };
        try { submitted = JSON.parse(inputJson); }
        catch { throw new Error('Enter valid JSON for the model inputs.'); }
        vectors = submitted?.vectors;
      }
      const preprocessing = JSON.parse(preprocessingJson) as Record<string, unknown>;
      if (!preprocessing || typeof preprocessing !== 'object' || Array.isArray(preprocessing)) throw new Error('Preprocessing metadata must be a JSON object.');
      if (!Array.isArray(vectors) || !vectors.length) throw new Error('Enter at least one model input vector.');
      const result = await runInference({
        dataset_id: datasetId,
        model_artifact_id: modelId,
        ...(architecture ? { architecture: architecture as 'linear-f32-v1' } : {}),
        vectors: vectors as Parameters<typeof runInference>[0]['vectors'],
        preprocessing,
      });
      setLatestResult(result);
      setSelected(null);
      setActiveView(0);
      await refresh().catch(() => setErrorMessage('Inference saved, but history could not refresh. Reload to see the saved record.'));
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Inference provenance failed.';
      setErrorMessage(message);
      error('Inference provenance failed', message);
    } finally {
      setBusy(false);
    }
  };

  const verify = async (recordId: string) => {
    setBusy(true);
    setErrorMessage('');
    try {
      const response = await verifyInferenceProvenance(recordId);
      setVerifications(previous => ({ ...previous, [recordId]: response }));
      setCheckVersion(value => value + 1);
    } catch (cause) {
      const message = cause instanceof Error ? cause.message : 'Verification failed.';
      setErrorMessage(message);
      error('Provenance verification failed', message);
    } finally {
      setBusy(false);
    }
  };

  const evidence = (currentRun?.evidence ?? historyRecord?.evidence ?? {}) as Record<string, unknown>;
  const payload = (evidence.signed_payload ?? {}) as Record<string, unknown>;
  const result = verifications[recordId] ?? checks[0]?.result;
  const prediction = currentRun ? currentRun.prediction : historyRecord?.predictionOutput;
  let prerequisite = '';
  if (!datasetId) prerequisite = 'Select a dataset to associate with this prediction.';
  else if (!selectedModel) prerequisite = 'Select a registered model.';
  else if (!selectedModelSupportsInference) prerequisite = `Inference does not support the registered ${selectedModel.format} format.`;
  else if (selectedModel.format === 'PyTorch' && !architecture) prerequisite = 'Select the supported PyTorch architecture.';
  else if (inputMode === 'structured' && !structuredVectors?.length) prerequisite = 'Complete a vector ID and valid tensor names, shapes and values.';
  else if (inputMode === 'json' && !inputJson.trim()) prerequisite = 'Enter the tensor vectors as JSON.';
  const evidenceFlow: Array<[string, string]> = [
    ['Model artifact', String(payload.model_artifact_id ?? currentRun?.model_artifact_id ?? historyRecord?.modelId ?? 'Unavailable')],
    ['Dataset association', payload.dataset_id || currentRun?.dataset_id ? `${String(payload.dataset_id ?? currentRun?.dataset_id)} · context only` : 'Not recorded'],
    ['Input digest', typeof payload.input_sha256 === 'string' ? `Recorded · ${payload.input_sha256.slice(0, 12)}…` : 'Unavailable'],
    ['Worker inference', String(evidence.inference_execution ?? (prediction != null ? 'Output recorded' : 'Not reported')).replaceAll('_', ' ')],
    ['Output digest', typeof payload.output_sha256 === 'string' ? `Recorded · ${payload.output_sha256.slice(0, 12)}…` : 'Unavailable'],
    ['Canonical payload', typeof evidence.payload_sha256 === 'string' ? `Digest recorded · ${String(evidence.payload_sha256).slice(0, 12)}…` : 'Unavailable'],
    ['Digital signature', signed ? `${String(evidence.signature_algorithm ?? 'Signature recorded')} · not yet verified` : legacyRecord ? 'Unsigned legacy metadata' : 'Unavailable'],
    ['Verification', result?.overall ? String(result.overall).replaceAll('_', ' ') : 'Not checked'],
  ];
  const dimensions = [['Inference execution', 'inference_execution'], ['Model file integrity', 'artifact_integrity'], ['Digital signature', 'signature_validity'], ['One-time code and replay check', 'replay_protection'], ['Overall evidence verification', 'overall']];
  const evidenceFields: Array<[string, unknown]> = [
    ['Input SHA-256', payload.input_sha256], ['Output SHA-256', payload.output_sha256],
    ['Model artifact SHA-256', payload.artifact_sha256], ['Configuration SHA-256', payload.configuration_sha256],
    ['Nonce', payload.nonce], ['Created at', payload.created_at],
    ['Signature algorithm', evidence.signature_algorithm], ['Signing key ID', evidence.signing_key_id],
    ['Digital signature', evidence.signature], ['Inference run ID', payload.inference_run_id],
    ['Inference record ID', recordId], ['Model version', payload.model_version], ['Model format', payload.model_format],
  ];

  const historyList = (
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b p-4 font-semibold">Saved predictions ({records.length})</div>
        {loading ? <div className="p-4 text-sm text-slate-500">Loading persisted history…</div> : records.length === 0
          ? <div className="p-4 text-sm text-slate-500">No provenance records.</div>
          : <div className="divide-y">{records.map((record) => <button key={record.id} disabled={busy} aria-pressed={selected?.id === record.id} onClick={() => { setSelected(record); setErrorMessage(''); }}
            className="block w-full p-4 text-left hover:bg-slate-50">
            <span className="font-semibold">{record.modelName}</span>
            <span className="ml-3 text-xs text-slate-500">{formatDateTime(record.timestamp)}</span>
            <span className="ml-3 rounded bg-slate-100 px-2 py-1 text-xs">{record.verificationStatus === 'LEGACY_METADATA_ONLY' ? 'Legacy metadata only' : record.verificationStatus}</span>
            <span className="mt-1 block font-mono text-xs text-slate-600">{record.id.slice(0, 12)}…</span>
          </button>)}</div>}
      </section>
  );

  return (
    <div className="space-y-6">
      <header>

        <h1 className="mt-1 text-2xl font-bold text-slate-900">Predictions</h1>
        <p className="mt-2 text-sm text-slate-600">
          Run a model and review its saved evidence.
        </p>
      </header>

      <div className="prediction-workspace-grid">
      <div className="min-w-0">
      <WorkspaceViews label="Prediction workspace" activeView={activeView} onChange={setActiveView} views={[{title: "New prediction", content: <>
      <section className="panel space-y-4">
        <h2 className="font-semibold text-slate-900">Choose a dataset and model</h2>
        <p className="text-sm text-slate-600">The dataset is linked for context only. Only the tensors you enter below are sent to the model.</p>
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-3">
          <label className="text-xs text-slate-700">Owned dataset
            <select className="mt-1 w-full rounded border p-2" value={datasetId} onChange={(e) => { setDatasetId(e.target.value); setLatestResult(null); setSelected(null); setActiveView(0); }}>
              <option value="">Select dataset</option>
              {datasets.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.id.slice(0, 8)}</option>)}
            </select>
          </label>
          <label className="text-xs text-slate-700">Registered model
            <select className="mt-1 w-full rounded border p-2" value={modelId} onChange={(e) => { setModelId(e.target.value); setArchitecture(''); setStructuredVectors(null); setInputJson(''); setLatestResult(null); setSelected(null); setActiveView(0); }}>
              <option value="">Select model</option>
              {models.map((item) => <option key={item.id} value={item.id}>{item.name} · {item.version || 'Version not recorded'} · {item.format} · {item.id.slice(0, 8)}</option>)}
            </select>
          </label>
          {selectedModel?.format === 'PyTorch' && <label className="text-xs text-slate-700">Supported architecture
            <select className="mt-1 w-full rounded border p-2" value={architecture} onChange={(e) => setArchitecture(e.target.value)}>
              <option value="">Select architecture</option>
              <option value="linear-f32-v1">linear-f32-v1</option>
            </select>
            <span className="mt-1 block text-xs text-slate-600">Only the linear-f32-v1 bare state dictionary is supported.</span>
          </label>}
        </div>
        {selectedModel && <section className="border-t border-slate-200 pt-4">
          <h2 className="font-semibold">Model inputs</h2>
          <p className="mt-2 text-sm text-slate-600">Enter the exact names, dtypes and dimensions expected by your model. The registry API does not currently expose a stored input signature, so this editor will not guess one.</p>
          <div className="mt-3 flex flex-wrap items-center gap-3" role="group" aria-label="Input editor format">
            <button type="button" aria-pressed={inputMode === 'structured'} className={inputMode === 'structured' ? 'button-primary' : 'button-secondary'} onClick={() => setInputMode('structured')}>Input fields</button>
            <button type="button" aria-pressed={inputMode === 'json'} className={inputMode === 'json' ? 'button-primary' : 'button-secondary'} onClick={() => setInputMode('json')}>Raw JSON</button>
          </div>
          {inputMode === 'structured' ? <div className="mt-4">
            <TensorVectorEditor key={modelId || 'no-model'} onChange={setStructuredVectors} />
          </div> : <div className="mt-4 space-y-2">
            <details><summary>Insert generic example</summary><pre className="mt-2 max-w-full overflow-auto text-xs">{exampleInput}</pre><button type="button" className="text-link mt-2" onClick={() => setInputJson(exampleInput)}>Use this generic example</button><p className="text-xs text-slate-500">Not based on the selected model.</p></details>
            <label className="block text-sm">Tensor vectors (JSON)<textarea aria-label="Tensor vectors JSON" className="mt-1 min-h-36 w-full rounded border p-3 font-mono text-xs" value={inputJson} onChange={e => setInputJson(e.target.value)} placeholder='{"vectors":[...]}' /></label>
          </div>}
        </section>}
        <details><summary>Optional preprocessing notes</summary><label className="mt-2 block text-xs text-slate-700">Preprocessing metadata JSON (evidence only; no preprocessing is executed)
          <textarea aria-label="Preprocessing metadata JSON" className="mt-1 min-h-16 w-full rounded border p-3 font-mono text-xs" value={preprocessingJson} onChange={(e) => setPreprocessingJson(e.target.value)} />
        </label></details>

        <button onClick={submit} disabled={busy || Boolean(prerequisite)} aria-describedby={prerequisite ? 'prediction-prerequisite' : undefined} className="button-primary disabled:opacity-50">
          <Play className="h-4 w-4" />{busy ? 'Running prediction…' : 'Run prediction'}
        </button>
        {prerequisite && <p id="prediction-prerequisite" className="text-sm text-slate-600">{prerequisite}</p>}
      </section>
      </>}, {title: "History", content: <>
        {historyList}
      </>}]}/>
      </div>
      <div className="min-w-0 space-y-4">

      {errorMessage && <div role="alert" className="rounded border border-red-200 bg-red-50 p-3 text-sm text-red-800"><AlertCircle className="mr-2 inline h-4 w-4" />{errorMessage}</div>}

      {((activeView === 0 && latestResult) || (activeView === 1 && selected)) ? <section className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5 space-y-4">
        <h2 className="font-semibold">Prediction result</h2>
        <ol aria-label="Provenance evidence flow" className="grid gap-2 sm:grid-cols-2 xl:grid-cols-4">{evidenceFlow.map(([step,state]) => <li key={String(step)} className="min-w-0 border-s-2 border-[var(--line)] px-3 py-2"><strong className="block text-xs">{String(step)}</strong><span className="mt-1 block break-words text-xs text-slate-600">{String(state)}</span></li>)}</ol>
        <p className="text-xs text-slate-600">A dataset reference is contextual metadata; the recorded named tensors are the actual inference inputs. A valid signature verifies the signed evidence contract, not prediction correctness.</p>
        <p className="font-mono text-xs text-slate-600">Record {recordId.slice(0, 12)}…</p>
        {prediction != null ? <>
          <div><h3 className="text-sm font-semibold">Actual worker output</h3>
            <p className="mt-1 text-xs text-slate-600">Raw outputs are shown without assuming class labels, probabilities, or prediction correctness.</p>
            {Array.isArray(prediction) ? <div className="mt-2 space-y-2">{prediction.map((item, index) => {
              const vector = item && typeof item === 'object' ? item as Record<string, unknown> : null;
              const output = vector && 'output' in vector ? vector.output : item;
              return <details key={String(vector?.id ?? index)} className="rounded-lg border border-[var(--line)] p-3">
                <summary className="cursor-pointer text-sm font-medium">Input set {String(vector?.id ?? index + 1)}</summary>
                <OutputTensorView output={output} />
              </details>;
            })}</div> : <OutputTensorView output={prediction} />}
          </div>
          <EvidenceDetails title="Copy full prediction output" value={prediction} />
        </> : <p className="text-sm">{legacyRecord ? 'Legacy metadata only. No prediction output or signed evidence is available.' : 'Prediction output is not available for this record.'}</p>}
        <div className="border-t border-slate-200 pt-4">
          <h2 className="font-semibold">Evidence checks</h2>
          {signed ? <button type="button" disabled={busy} onClick={() => verify(recordId)} className="button-primary mt-3 disabled:opacity-50"><ShieldCheck size={16} />Verify evidence</button> : <p className="mt-2 text-sm text-slate-600">{legacyRecord ? 'Legacy metadata is unsigned and cannot be verified.' : 'Signed evidence is unavailable for this prediction.'}</p>}
          {signed && <dl aria-live="polite" className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
            {dimensions.map(([label, key]) => <div key={key} className="rounded-lg bg-slate-50 p-3"><dt className="text-xs text-slate-600">{label}</dt><dd className="mt-1 font-semibold">{String(result?.[key] ?? 'Not checked').replaceAll('_', ' ')}</dd></div>)}
          </dl>}
        </div>
        {signed && <details><summary>Technical evidence</summary><div className="mt-2 grid min-w-0 gap-2 sm:grid-cols-2">{evidenceFields.map(([label, value]) => <EvidenceDetails key={`${recordId}-${label}`} title={label} value={value} />)}</div></details>}
        {signed && <section><details><summary>Verification history</summary>{historyError ? <p role="alert">{historyError}</p> : checks.length ? <ul className="mt-2 space-y-2">{checks.map(check => <li key={check.id}><EvidenceDetails title={`${formatDateTime(check.created_at)} - ${check.outcome}`} value={check.result} /></li>)}</ul> : <p className="mt-1 text-sm text-slate-600">No past checks shown.</p>}</details></section>}
      </section> : <section className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-5">
        <p className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-ink)]">Inference output</p>
        <h2 className="mt-1 text-lg font-semibold">Results and evidence</h2>
        <p className="mt-2 text-sm text-slate-600">{busy ? 'Inference is running in the isolated worker. Waiting for the actual response…' : 'Select the model, associate an owned dataset for context, enter model tensors, and run inference to populate this evidence panel.'}</p>
      </section>}


      </div>
      </div>
    </div>
  );
};
