import { formatDateTime } from '../common/ListPagination';
import { WorkspaceViews } from '../common/WorkspaceViews';
import { TableRegion } from '../common/TableRegion';
import React, { useEffect, useState } from 'react';
import {
  getModelBehaviorRecords, runModelBehavior, ModelBehaviorAction, ModelBehaviorPayload,
  ModelBehaviorRecord, ModelGoldenSetRequest,
} from '../../services/api';
import { EvidenceDetails } from '../common/FeatureGuide';
import { TensorVectorEditor } from './TensorVectorEditor';
import { Model } from '../../types';
import type { ModelVector } from '../../services/api';

export function parseModelJson<T>(text: string): T {
  if (new TextEncoder().encode(text).length > 2 * 1024 * 1024) throw Error('Input exceeds 2 MiB.');
  const value = JSON.parse(text);
  if (!value || typeof value !== 'object' || Array.isArray(value)) throw Error('Enter a JSON object.');
  return value as T; // The authoritative schema/type/size validation is on the API.
}

export function behaviorSummary(record?: ModelBehaviorRecord) {
  if (!record) return 'NOT_CHECKED';
  const d = record.data;
  return `Overall: ${d.overall ?? record.status} | File: ${d.artifact_integrity ?? 'NOT_CHECKED'} | Runtime: ${d.runtime_status ?? 'NOT_CHECKED'} | Inference: ${d.inference ?? 'NOT_CONFIGURED'} | Golden: ${d.golden_vectors ?? 'NOT_CONFIGURED'} | Fingerprint: ${d.fingerprint ?? 'NOT_CONFIGURED'} | Drift: ${d.drift?.status ?? 'NOT_CONFIGURED'}`;
}

// Key this component by artifact ID: changing model cancels stale fetch updates
// and resets all inputs, reference selections, approvals and results.
export const ModelBehaviorPanel: React.FC<{ model: Model; models: Model[]; fileViews?: Array<{ title: string; content: React.ReactNode }> }> = ({ model, models, fileViews = [] }) => {
  const [history, setHistory] = useState<ModelBehaviorRecord[]>([]);
  const [sets, setSets] = useState<ModelBehaviorRecord[]>([]);
  const [baselines, setBaselines] = useState<ModelBehaviorRecord[]>([]);
  const [reference, setReference] = useState(model.id);
  const [view, setView] = useState(-fileViews.length);
  const referenceId = view === 2 ? model.id : reference;
  const [vectorSet, setVectorSet] = useState('');
  const [baseline, setBaseline] = useState('');
  const [inferenceVectors, setInferenceVectors] = useState<ModelVector[] | null>(null);
  const [inferenceArchitecture, setInferenceArchitecture] = useState('');
  const [goldenJson, setGoldenJson] = useState('{\n  "name": "",\n  "version": "",\n  "architecture": null,\n  "vectors": [],\n  "tolerance": {"absolute": 0, "relative": 0},\n  "drift_thresholds": []\n}');
  const [reason, setReason] = useState('');
  const [approved, setApproved] = useState(false);
  const [busy, setBusy] = useState('');
  const [error, setError] = useState('');
  const [result, setResult] = useState<ModelBehaviorRecord>();
  const [refresh, setRefresh] = useState(0);

  useEffect(() => {
    let active = true;
    getModelBehaviorRecords(model.id).then(rows => { if (active) setHistory(rows); })
      .catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [model.id, refresh]);

  useEffect(() => {
    let active = true;
    setSets([]); setBaselines([]); setVectorSet(''); setBaseline('');
    Promise.all([getModelBehaviorRecords(referenceId, 'golden-sets'), getModelBehaviorRecords(referenceId, 'fingerprints')])
      .then(([s, b]) => {
        if (active) { setSets(s); setBaselines(b); setVectorSet(s[0]?.id ?? ''); setBaseline(b[0]?.id ?? ''); }
      }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [referenceId, refresh]);

  async function execute(action: ModelBehaviorAction) {
    setError(''); setBusy(action); setResult(undefined);
    try {
      let payload: ModelBehaviorPayload;
      if (action === 'inference') {
        if (!inferenceVectors?.length) throw Error('Enter valid model input tensors.');
        if (model.format === 'PyTorch' && !inferenceArchitecture) throw Error('Select the supported PyTorch architecture.');
        payload = { architecture: model.format === 'PyTorch' ? inferenceArchitecture as 'linear-f32-v1' : null, vectors: inferenceVectors };
      }
      else if (action === 'golden-sets' || action === 'fingerprints') {
        if (!approved || !reason.trim()) throw Error('Explicit approval and a reason are required.');
        payload = action === 'golden-sets'
          ? { ...parseModelJson<ModelGoldenSetRequest>(goldenJson), approved: true, reason }
          : { vector_set_id: vectorSet, approved: true, reason };
      } else payload = { baseline_id: baseline, reference_artifact_id: reference };
      const record = await runModelBehavior(model.id, action, payload);
      setResult(record);
      if (action === 'golden-sets' || action === 'fingerprints') { setApproved(false); setReason(''); }
      setRefresh(n => n + 1);
    } catch (e) { setError(e instanceof Error ? e.message : 'Model operation failed.'); }
    finally { setBusy(''); }
  }
  const control = 'border border-slate-300 rounded-lg p-2 text-sm disabled:opacity-50';
  const latest = history.find(r => r.kind === 'model_behavior_check' || r.kind === 'model_drift');
  const latestInference = history.find(r => r.kind === 'model_inference');
  const evidenceRows = [
    ['Golden-set evidence', history.find(r => r.kind === 'model_golden_set')],
    ['Fingerprint evidence', history.find(r => r.kind === 'model_fingerprint')],
    ['Behavior verification', history.find(r => r.kind === 'model_behavior_check')],
    ['Behavioral drift', history.find(r => r.kind === 'model_drift')],
  ] as const;
  const approval = (label: string) => <fieldset className="space-y-2">
    <legend className="font-semibold">{label}</legend>
    <label className="block">Approval reason
      <input aria-label="Approval reason" className={`${control} ml-2`} maxLength={500} value={reason} onChange={e => setReason(e.target.value)} disabled={!!busy} />
    </label>
    <label className="block"><input type="checkbox" checked={approved} onChange={e => setApproved(e.target.checked)} disabled={!!busy} />
      {' '}I explicitly approve this new vector set or baseline; prior versions remain unchanged.</label>
  </fieldset>;
  const referenceControls = <div className="grid gap-3 sm:grid-cols-2">
    <label className="block">Reference model (explicit cross-version comparison)
      <select aria-label="Reference model" className={`${control} ml-2`} value={reference} disabled={!!busy} onChange={e => { setBaseline(''); setReference(e.target.value); }}>
        {models.filter(m => m.format === model.format).map(m => <option key={m.id} value={m.id}>{m.name} — {m.version}</option>)}
      </select>
    </label>
    <label className="block">Approved fingerprint baseline
      <select aria-label="Approved fingerprint baseline" className={`${control} ml-2`} value={baseline} disabled={!!busy} onChange={e => setBaseline(e.target.value)}>
        <option value="">Select an approved fingerprint</option>
        {baselines.map(b => <option key={b.id} value={b.id}>{formatDateTime(b.created_at)} / {b.data.digest?.slice(0, 16)}</option>)}
      </select>
    </label>
  </div>;
  const status = (value: string) => value.toLowerCase().replaceAll('_', ' ').replace(/^./, c => c.toUpperCase());
  const dimensions = (record: ModelBehaviorRecord) => {
    const d = record.data;
    return [['Overall', d.overall ?? record.status], ['File', d.artifact_integrity], ['Runtime', d.runtime_status], ['Inference', d.inference], ['Golden tests', d.golden_vectors], ['Fingerprint', d.fingerprint], ['Drift', d.drift?.status]];
  };
  const displayedInference = result?.kind === 'model_inference' ? result : latestInference;
  const inferenceOutput = displayedInference
    ? ['outputs', 'output', 'prediction', 'prediction_output'].map((key) => displayedInference.data[key]).find((value) => value !== undefined)
    : undefined;
  return <section aria-label="Model behavioral verification" className="space-y-4 text-sm">
    <p className="text-slate-600">Behavior checks run in the configured isolated Docker worker; there is no host fallback. A passing check applies only to its recorded vectors and configuration, not general accuracy or safety.</p>
    <section aria-label="Independent model evidence" className="overflow-hidden rounded-xl border border-[var(--line)]">
      <div className="border-b border-[var(--line)] px-4 py-3"><h3 className="font-semibold">Verification evidence</h3><p className="mt-1 text-xs text-slate-600">Each row reflects its own recorded evidence; a missing record is not a pass.</p></div>
      <ul className="divide-y divide-[var(--line)]">
        {evidenceRows.map(([label, record]) => <li key={label} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3">
          <span className="font-medium">{label}</span>
          <span className="text-xs text-slate-600">{record ? `${status(record.status)} · ${formatDateTime(record.created_at)}` : 'Not checked'}</span>
          {record && <details className="basis-full"><summary className="cursor-pointer text-xs text-[var(--accent-ink)]">View recorded evidence</summary><EvidenceDetails title={`${label} record`} value={record} /></details>}
        </li>)}
        <li className="flex flex-wrap items-center justify-between gap-2 px-4 py-3"><span className="font-medium">Current artifact file integrity</span><span className="text-xs text-slate-600">Shown separately in File integrity</span></li>
      </ul>
    </section>
    {error && <p role="alert" className="text-rose-700">{error}</p>}
    {busy && <p role="status">Running model operation…</p>}
    <WorkspaceViews label="Model behavior tasks" activeView={view + fileViews.length} onChange={index => { const next = index - fileViews.length; if (next !== view) { setApproved(false); setReason(''); } setView(next); }} views={[...fileViews,
      { title: 'Test prediction', content: <>
        {model.format === 'PyTorch' && <label className="block max-w-sm">Supported architecture
          <select aria-label="Supported architecture" className={`${control} mt-1 block w-full`} value={inferenceArchitecture} onChange={e => setInferenceArchitecture(e.target.value)} disabled={!!busy}>
            <option value="">Select supported architecture</option><option value="linear-f32-v1">linear-f32-v1</option>
          </select>
        </label>}
        <TensorVectorEditor onChange={setInferenceVectors} label="Test prediction inputs" />
        <button className="button-primary disabled:opacity-50" disabled={!!busy || !inferenceVectors?.length || (model.format === 'PyTorch' && !inferenceArchitecture)} onClick={() => execute('inference')}>Run test prediction</button>
        <details><summary>Last worker execution: {latestInference?.status ?? 'NOT_CHECKED'}</summary>
          <EvidenceDetails title="Runtime and input/output schema" value={latestInference?.data.runtime} />
          {latestInference?.data.error && <p>{latestInference.data.error}</p>}
        </details>
        {inferenceOutput !== undefined && <div><h3 className="text-sm font-semibold">Most recent model output</h3><pre className="mt-1 max-h-64 overflow-auto whitespace-pre-wrap break-words rounded-lg bg-slate-50 p-3 text-sm">{typeof inferenceOutput === 'string' ? inferenceOutput : JSON.stringify(inferenceOutput, null, 2)}</pre></div>}
    <details>
      <summary>Input format and limits</summary>
      <p>Provide your model's exact input names. Each vector has an id and inputs mapping to tensors with dtype, shape and flat values.
        Maximum 8 vectors, 8 inputs per vector, 65,536 values per tensor, 2 MiB request.
        Example tensor only: <code>{'{"dtype":"float32","shape":[2,1],"values":[2,-1]}'}</code>.
        ONNX outputs use a named dict; TorchScript can return nested tensor trees. Inspect actual inference output before authoring expected outputs.</p>

    </details>
      </> },
      { title: 'Golden tests', content: <>
        <p className="text-slate-600">Approved example inputs and expected outputs are immutable evidence for later checks.</p>
        <div className="space-y-2">{sets.map(set => <details key={set.id} className="rounded-lg border border-[var(--line)] px-3 py-2"><summary>{String(set.data.name ?? 'Golden set')} · {String(set.data.version ?? 'Version not recorded')} · {status(set.status)} · {formatDateTime(set.created_at)}</summary><EvidenceDetails title="Recorded cases and expected outputs" value={set.data} /></details>)}{!sets.length && <p className="text-xs text-slate-600">No golden sets are available for the selected model.</p>}</div>
    <label className="block">Golden-vector set JSON
      <textarea aria-label="Golden-vector set JSON" className={`${control} block w-full font-mono h-40`} value={goldenJson}
        onChange={e => setGoldenJson(e.target.value)} disabled={!!busy} />
    </label>
        {approval('Approve golden tests')}
        <button className="button-primary disabled:opacity-50" disabled={!!busy || !approved || !reason.trim()} onClick={() => execute('golden-sets')}>Register golden-vector set</button>
      </> },
      { title: 'Fingerprints', content: <>
        <div className="space-y-2">{baselines.map(item => <details key={item.id} className="rounded-lg border border-[var(--line)] px-3 py-2"><summary>{formatDateTime(item.created_at)} · {status(item.status)} · {String(item.data.digest ?? 'Fingerprint details unavailable').slice(0, 18)}</summary><EvidenceDetails title="Behavioral fingerprint record" value={item.data} /></details>)}{!baselines.length && <p className="text-xs text-slate-600">No fingerprints recorded for this reference.</p>}</div>
        {approval('Approve a fingerprint for this model')}
    <label className="block">Approved vector set
      <select aria-label="Approved vector set" className={`${control} ml-2`} value={vectorSet} disabled={!!busy} onChange={e => setVectorSet(e.target.value)}>
        <option value="">Select approved golden tests</option>
        {sets.map(s => <option key={s.id} value={s.id}>{s.data.name} / {s.data.version} / {formatDateTime(s.created_at)}</option>)}
      </select>
    </label>
    <button className="button-primary disabled:opacity-50" disabled={!!busy || !vectorSet || !approved || !reason.trim()}
      onClick={() => execute('fingerprints')}>Generate approved fingerprint</button>
      </> },
      { title: 'Behavior verification', content: <>{view === 3 && referenceControls}
        <button className="button-primary disabled:opacity-50" disabled={!!busy || !baseline} onClick={() => execute('behavior/verify')}>Verify golden vectors &amp; fingerprint</button>
      </> },
      { title: 'Drift', content: <>{view === 4 && referenceControls}
        <p>Compares observed outputs with the selected fingerprint and its saved thresholds. The result applies only to that reference and recorded check.</p>
        <button className="button-primary disabled:opacity-50" disabled={!!busy || !baseline} onClick={() => execute('drift')}>Run drift analysis</button>
      </> },
      { title: 'History', content: <>
        <button className={control} disabled={!!busy} onClick={() => { setError(''); setRefresh(n => n + 1); }}>Reload behavioral history</button>
    <div data-testid="behavior-history" className="space-y-1">
      {history.map(r => <details key={r.id} className="border-b border-[var(--line)] py-2"><summary className="cursor-pointer">{formatDateTime(r.created_at)} · {r.kind.replaceAll('_', ' ')} · {status(r.status)}</summary>
        <div className="mt-2 grid gap-2"><EvidenceDetails title="Recorded operation evidence" value={r.data} /><EvidenceDetails title="Record identifiers and metadata" value={{ id: r.id, kind: r.kind, status: r.status, created_at: r.created_at }} /></div>
      </details>)}
      {!history.length && <p>No behavioral records available.</p>}
    </div>
      </> },
    ]} />
    {view >= 0 && (result ?? latest) && <section aria-live="polite" className="border-t border-slate-200 pt-4">
      <h3 className="font-semibold">{result ? 'Operation result' : 'Last behavior or drift check'}</h3>
      <dl className="mt-2 grid gap-2 sm:grid-cols-3">{dimensions((result ?? latest)!).map(([label, value]) =>
        <div key={label}><dt className="text-xs text-slate-600">{label}</dt><dd>{value == null ? 'Not reported' : status(String(value))}</dd></div>)}
      </dl>
      {Array.isArray((result ?? latest)!.data.vector_results) && <TableRegion label="Recorded per-vector comparison" className="mt-4">
        <table className="w-full min-w-[36rem] text-left text-xs">
          <caption className="mb-2 text-left font-semibold">Recorded per-vector comparison</caption>
          <thead className="border-b border-[var(--line)] text-slate-600"><tr><th className="p-2">Vector</th><th className="p-2">Status</th><th className="p-2">Golden max absolute delta</th><th className="p-2">Behavior max absolute delta</th></tr></thead>
          <tbody>{((result ?? latest)!.data.vector_results as Array<Record<string, unknown>>).map((item, index) => {
            const golden = item.golden && typeof item.golden === 'object' ? (item.golden as Record<string, unknown>).metrics as Record<string, unknown> | undefined : undefined;
            const behavioral = item.behavioral && typeof item.behavioral === 'object' ? (item.behavioral as Record<string, unknown>).metrics as Record<string, unknown> | undefined : undefined;
            const printMetric = (value: unknown) => typeof value === 'number' && Number.isFinite(value) ? value.toPrecision(5) : 'Unavailable';
            return <tr key={String(item.id ?? index)} className="border-b border-[var(--line)]"><th scope="row" className="p-2 font-medium">{String(item.id ?? `Vector ${index + 1}`)}</th><td className="p-2">{String(item.status ?? 'Not reported')}</td><td className="p-2 font-mono">{printMetric(golden?.max_absolute)}</td><td className="p-2 font-mono">{printMetric(behavioral?.max_absolute)}</td></tr>;
          })}</tbody>
        </table>
        <p className="mt-2 text-xs text-slate-600">The stored behavior-check contract includes per-vector match status and deviation metrics, but does not return paired expected/observed tensors in this result.</p>
      </TableRegion>}
      <EvidenceDetails title="Raw operation result" value={result ?? latest} />
    </section>}
    {(view === 3 || view === 4) && baselines.find(b => b.id === baseline) && <EvidenceDetails title="Fingerprint details and reference outputs" value={baselines.find(b => b.id === baseline)} />}
  </section>;
};
