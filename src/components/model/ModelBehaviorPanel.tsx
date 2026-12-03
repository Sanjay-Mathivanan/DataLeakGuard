import React, { useEffect, useState } from 'react';
import {
  getModelBehaviorRecords, runModelBehavior, ModelBehaviorAction, ModelBehaviorPayload,
  ModelBehaviorRecord, ModelGoldenSetRequest, ModelInferenceRequest,
} from '../../services/api';
import { Model } from '../../types';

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
export const ModelBehaviorPanel: React.FC<{ model: Model; models: Model[] }> = ({ model, models }) => {
  const [history, setHistory] = useState<ModelBehaviorRecord[]>([]);
  const [sets, setSets] = useState<ModelBehaviorRecord[]>([]);
  const [baselines, setBaselines] = useState<ModelBehaviorRecord[]>([]);
  const [reference, setReference] = useState(model.id);
  const [vectorSet, setVectorSet] = useState('');
  const [baseline, setBaseline] = useState('');
  const [inferenceJson, setInferenceJson] = useState('{\n  "architecture": null,\n  "vectors": []\n}');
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
    Promise.all([getModelBehaviorRecords(reference, 'golden-sets'), getModelBehaviorRecords(reference, 'fingerprints')])
      .then(([s, b]) => {
        if (active) { setSets(s); setBaselines(b); setVectorSet(s[0]?.id ?? ''); setBaseline(b[0]?.id ?? ''); }
      }).catch(e => { if (active) setError(e.message); });
    return () => { active = false; };
  }, [reference, refresh]);

  async function execute(action: ModelBehaviorAction) {
    setError(''); setBusy(action); setResult(undefined);
    try {
      let payload: ModelBehaviorPayload;
      if (action === 'inference') payload = parseModelJson<ModelInferenceRequest>(inferenceJson);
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
  const control = 'border border-slate-300 rounded p-2 text-xs disabled:opacity-50';
  const latest = history.find(r => r.kind === 'model_behavior_check' || r.kind === 'model_drift');
  const latestInference = history.find(r => r.kind === 'model_inference');
  return <section aria-label="Model behavioral verification" className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 text-xs">
    <h2 className="font-semibold text-base">Isolated inference &amp; behavioral verification</h2>
    <p>CPU execution requires an administrator-configured, pinned Docker worker. No host fallback.
      Registration is not proof of model compatibility. PyTorch supports only an explicit <code>linear-f32-v1</code> bare state dictionary.</p>
    <p data-testid="behavior-summary">{behaviorSummary(latest)}</p>
    <p data-testid="worker-summary">Last worker execution: {latestInference?.status ?? 'NOT_CHECKED'} {latestInference?.data.error ?? ''}</p>
    {error && <p role="alert" className="text-rose-700">{error}</p>}
    {busy && <p role="status">Running {busy}… Please wait for the persisted result.</p>}
    <details>
      <summary>Input/output contract (no automatic preprocessing)</summary>
      <p>Provide your model's exact input names. Each vector has an id and inputs mapping to tensors with dtype, shape and flat values.
        Maximum 8 vectors, 8 inputs per vector, 65,536 values per tensor, 2 MiB request.
        Example tensor only: <code>{'{"dtype":"float32","shape":[2,1],"values":[2,-1]}'}</code>.
        ONNX outputs use a named dict; TorchScript can return nested tensor trees. Inspect actual inference output before authoring expected outputs.</p>
      <p>Golden vectors require an expected normalized tensor tree for each input. Tolerances use absolute + relative × |expected|.
        Integers/bools are exact; shapes and dtypes must match. Empty drift_thresholds means NOT_CONFIGURED.
        Supported metrics: max_absolute, mean_absolute, max_relative, mean_relative, distribution_distance, discrete_change_fraction.
        Each threshold requires metric, threshold and direction (gt/gte). Use fixed representative inputs, not random probes.</p>
    </details>
    <label className="block">Inference request JSON
      <textarea aria-label="Inference request JSON" className={`${control} block w-full font-mono h-32`} value={inferenceJson}
        onChange={e => setInferenceJson(e.target.value)} disabled={!!busy} />
    </label>
    <button className={control} disabled={!!busy} onClick={() => execute('inference')}>Execute inference</button>
    <label className="block">Golden-vector set JSON
      <textarea aria-label="Golden-vector set JSON" className={`${control} block w-full font-mono h-40`} value={goldenJson}
        onChange={e => setGoldenJson(e.target.value)} disabled={!!busy} />
    </label>
    <label className="block">Approval reason
      <input aria-label="Approval reason" className={`${control} ml-2`} maxLength={500} value={reason} onChange={e => setReason(e.target.value)} disabled={!!busy} />
    </label>
    <label className="block"><input type="checkbox" checked={approved} onChange={e => setApproved(e.target.checked)} disabled={!!busy} />
      {' '}I explicitly approve this new vector set or baseline; prior versions remain unchanged.</label>
    <button className={control} disabled={!!busy || !approved || !reason.trim()} onClick={() => execute('golden-sets')}>Register golden-vector set</button>
    <label className="block">Reference model (explicit cross-version comparison)
      <select aria-label="Reference model" className={`${control} ml-2`} value={reference} disabled={!!busy} onChange={e => setReference(e.target.value)}>
        {models.filter(m => m.format === model.format).map(m => <option key={m.id} value={m.id}>{m.name} — {m.version}</option>)}
      </select>
    </label>
    <label className="block">Approved vector set
      <select aria-label="Approved vector set" className={`${control} ml-2`} value={vectorSet} disabled={!!busy} onChange={e => setVectorSet(e.target.value)}>
        <option value="">NOT_CONFIGURED</option>
        {sets.map(s => <option key={s.id} value={s.id}>{s.data.name} / {s.data.version} / {s.created_at}</option>)}
      </select>
    </label>
    <button className={control} disabled={!!busy || !vectorSet || reference !== model.id || !approved || !reason.trim()}
      onClick={() => execute('fingerprints')}>Generate approved fingerprint</button>
    <label className="block">Approved fingerprint baseline
      <select aria-label="Approved fingerprint baseline" className={`${control} ml-2`} value={baseline} disabled={!!busy} onChange={e => setBaseline(e.target.value)}>
        <option value="">NOT_CONFIGURED</option>
        {baselines.map(b => <option key={b.id} value={b.id}>{b.created_at} / {b.data.digest?.slice(0, 16)}</option>)}
      </select>
    </label>
    <div className="flex gap-3 flex-wrap">
      <button className={control} disabled={!!busy || !baseline} onClick={() => execute('behavior/verify')}>Verify golden vectors &amp; fingerprint</button>
      <button className={control} disabled={!!busy || !baseline} onClick={() => execute('drift')}>Run drift analysis</button>
      <button className={control} disabled={!!busy} onClick={() => { setError(''); setRefresh(n => n + 1); }}>Reload behavioral history</button>
    </div>
    {result && <div data-testid="behavior-result" className="space-y-2">
      <h3 className="font-semibold">Result: {result.status}</h3>
      <p>{behaviorSummary(result)}</p>
      <pre className="overflow-auto max-h-80 bg-slate-50 p-3">{JSON.stringify(result, null, 2)}</pre>
    </div>}
    {baselines.find(b => b.id === baseline) && <details><summary>Fingerprint details and reference outputs</summary>
      <pre className="overflow-auto max-h-80">{JSON.stringify(baselines.find(b => b.id === baseline), null, 2)}</pre>
    </details>}
    <details><summary>Runtime and input/output schema (last actual execution)</summary>
      <pre className="overflow-auto max-h-80">{JSON.stringify(latestInference?.data.runtime ?? 'NOT AVAILABLE', null, 2)}</pre>
    </details>
    <h3 className="font-semibold">Behavioral history (latest 100 records, including vector sets and inference)</h3>
    <div data-testid="behavior-history" className="space-y-1">
      {history.map(r => <details key={r.id}><summary>{r.created_at} · {r.kind} · {r.status}</summary>
        <pre className="overflow-auto max-h-80">{JSON.stringify(r, null, 2)}</pre>
      </details>)}
      {!history.length && <p>No behavioral records available.</p>}
    </div>
    <p>Vector inputs and outputs are stored in owner-scoped history. Do not submit secrets.
      Finite probe sets do not prove model safety or accuracy; a Docker boundary is not a guarantee against kernel vulnerabilities.</p>
  </section>;
};
