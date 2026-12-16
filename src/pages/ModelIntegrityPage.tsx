import { CopyableId, formatDateTime } from '../components/common/ListPagination';
import { EvidenceDetails } from '../components/common/FeatureGuide';

function readableVerificationStatus(value?: string | null) {
  if (!value || value === 'NOT_CHECKED') return 'Not checked yet';
  return value.toLowerCase().replaceAll('_', ' ').replace(/^./, character => character.toUpperCase());
}
import React, { useState, useEffect } from 'react';
import { Upload, Search } from 'lucide-react';
import { Model } from '../types';
import { downloadModelArtifact, getModels, getModelChecks, ModelByteCheck, uploadModelArtifact, verifyModel } from '../services/api';
import { TableSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { ModelBehaviorPanel } from '../components/model/ModelBehaviorPanel';

export const ModelIntegrityPage: React.FC = () => {
  const { success, warning, error } = useToast();
  const [models, setModels] = useState<Model[]>([]);
  const [selectedModel, setSelectedModel] = useState<Model | null>(null);
  const [loading, setLoading] = useState(true);
  const [isVerifying, setIsVerifying] = useState(false);
  const [checks, setChecks] = useState<ModelByteCheck[]>([]);
  const [historyError, setHistoryError] = useState(false);
  const [listError, setListError] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [artifactFile, setArtifactFile] = useState<File | null>(null);
  const [artifactName, setArtifactName] = useState('');
  const [artifactVersion, setArtifactVersion] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [query, setQuery] = useState('');
  const [formatFilter, setFormatFilter] = useState('all');

  useEffect(() => {
    async function load() {
      try {
        const data = await getModels();
        setModels(data);
        if (data.length > 0) {
          setSelectedModel(data[0]);
        }
      } catch {
        setListError(true);
      } finally {
        setLoading(false);
      }
    }
    load();
  }, []);

  useEffect(() => {
    let active = true;
    setChecks([]);
    setHistoryError(false);
    if (selectedModel) getModelChecks(selectedModel.id)
      .then(rows => { if (active) setChecks(rows); })
      .catch(() => { if (active) setHistoryError(true); });
    return () => { active = false; };
  }, [selectedModel]);

  const handleVerify = async (modelId: string) => {
    setIsVerifying(true);
    try {
      const result = await verifyModel(modelId);
      if (result.verified) {
        success('File hash matches', 'No behavioral checks were run.');
      } else {
        warning('File hash check did not pass', result.reason ?? 'Stored bytes differ from the registered hash.');
      }
      const updatedList = await getModels();
      setModels(updatedList);
      const updatedCurrent = updatedList.find((m) => m.id === modelId);
      if (updatedCurrent) setSelectedModel(current => current?.id === modelId ? updatedCurrent : current);
    } catch {
      error('Verification Error', 'Failed to communicate with verification node.');
    } finally {
      setIsVerifying(false);
    }
  };

  const handleUpload = async () => {
    if (!artifactFile || !artifactName.trim()) {
      error('Artifact Required', 'Select a file and provide an artifact name.');
      return;
    }
    setIsUploading(true);
    try {
      const artifact = await uploadModelArtifact(artifactFile, artifactName.trim(), artifactVersion.trim() || undefined);
      setModels((current) => [artifact, ...current]);
      setSelectedModel(artifact);
      setUploadModalOpen(false);
      setArtifactFile(null);
      setArtifactName('');
      setArtifactVersion('');
      success('Model Artifact Registered', `SHA-256 ${artifact.sha256} was persisted.`);
    } catch (uploadError) {
      error('Artifact Upload Failed', uploadError instanceof Error ? uploadError.message : 'Could not register artifact.');
    } finally {
      setIsUploading(false);
    }
  };

  const visibleModels = models.filter(model => {
    const matchesFormat = formatFilter === 'all' || model.format.toLowerCase() === formatFilter;
    const text = `${model.name} ${model.version ?? ''} ${model.format} ${model.id}`.toLowerCase();
    return matchesFormat && text.includes(query.trim().toLowerCase());
  });

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs uppercase tracking-wider font-semibold text-[var(--accent-ink)]">
            Model security
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 mt-1">
            Models
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Manage registered artifacts and review independent integrity and behavior evidence.
          </p>
        </div>

        <button
          onClick={() => setUploadModalOpen(true)}
          className="px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors flex items-center gap-2 self-start sm:self-auto shadow-xs button-primary"
        >
          <Upload className="w-4 h-4" />
          <span>Register model</span>
        </button>
      </div>

      {/* Model Table */}
      {listError && <p role="alert">Could not load registered models. Refresh to retry.</p>}
      {loading ? (
        <TableSkeleton rows={4} />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--surface)] shadow-xs">
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] p-4">
            <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
              Model inventory
            </h3>
            <span className="text-xs text-slate-500 font-mono">
              {visibleModels.length} of {models.length}
            </span>
          </div>
          <div className="grid gap-2 border-b border-[var(--line)] p-3 sm:grid-cols-[minmax(12rem,1fr)_12rem]">
            <label className="relative">
              <span className="sr-only">Search models</span><Search aria-hidden="true" className="absolute left-3 top-2.5 h-4 w-4 text-slate-500" />
              <input value={query} onChange={event => setQuery(event.target.value)} placeholder="Search name, version or identifier" className="w-full rounded-lg border border-[var(--line)] bg-[var(--surface)] py-2 pl-9 pr-3 text-sm text-[var(--ink)]" />
            </label>
            <label className="sr-only" htmlFor="model-format-filter">Filter by format</label>
            <select id="model-format-filter" value={formatFilter} onChange={event => setFormatFilter(event.target.value)} className="rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-sm text-[var(--ink)]">
              <option value="all">All formats</option>
              {[...new Set(models.map(model => model.format.toLowerCase()))].map(format => <option key={format} value={format}>{format.toUpperCase()}</option>)}
            </select>
          </div>
          {visibleModels.length ? <ul className="divide-y divide-[var(--line)]" aria-label="Registered models">
            {visibleModels.map(model => <li key={model.id}>
              <button type="button" aria-pressed={selectedModel?.id === model.id} onClick={() => setSelectedModel(model)} className="grid w-full gap-2 px-4 py-3 text-left transition-colors hover:bg-[var(--surface-hover)] aria-pressed:bg-[var(--accent-soft)] sm:grid-cols-[minmax(0,1fr)_auto] sm:items-center">
                <span className="min-w-0">
                  <strong className="block truncate text-sm">{model.name}</strong>
                  <small className="mt-1 block text-xs text-slate-600">{model.format} · {model.version || 'Version not recorded'} · Registered {formatDateTime(model.uploadedAt)} · ID {model.id.slice(0,8)}</small>
                </span>
                <span className="text-xs text-slate-700">File integrity · {readableVerificationStatus(model.artifactIntegrity)}</span>
              </button>
            </li>)}
          </ul> : <p className="p-5 text-sm text-slate-600">{models.length ? 'No models match these filters.' : 'No models yet. Register a model to begin.'}</p>}
        </div>
      )}
      {selectedModel && <section className="panel space-y-4">
        <h2 className="break-words text-lg font-semibold">{selectedModel.name}</h2>
        <ModelBehaviorPanel key={selectedModel.id} model={selectedModel} models={models} fileViews={[
          {title: 'File integrity', content: <>
            <div className="flex flex-wrap items-center justify-between gap-3">
              <div><p className="font-semibold">{selectedModel.artifactIntegrity === 'PASS' ? 'File matches its registered fingerprint' : selectedModel.artifactIntegrity === 'FAIL' ? 'File fingerprint does not match' : readableVerificationStatus(selectedModel.artifactIntegrity)}</p><p className="text-sm text-slate-600">Last check: {formatDateTime(selectedModel.lastVerified)}</p></div>
              <button type="button" onClick={() => handleVerify(selectedModel.id)} disabled={isVerifying} className="button-primary disabled:opacity-50">{isVerifying ? 'Checking file...' : 'Verify file'}</button>
            </div>
            <p className="text-sm text-slate-600">A file match does not prove model safety, accuracy, or behavior.</p>
            <EvidenceDetails title="File fingerprint (SHA-256)" value={selectedModel.sha256} />
            <details><summary>Registration details</summary><dl className="mt-3 grid gap-3 text-sm sm:grid-cols-2"><div><dt>Architecture</dt><dd>{selectedModel.architecture}</dd></div><div><dt>Parameters</dt><dd>{selectedModel.parameters}</dd></div><div><dt>Framework</dt><dd>{selectedModel.framework}</dd></div><div><dt>Registered</dt><dd>{formatDateTime(selectedModel.uploadedAt)}</dd></div><div><dt>Artifact ID</dt><dd><CopyableId value={selectedModel.id} /></dd></div></dl></details>
            <button type="button" className="text-link" onClick={() => downloadModelArtifact(selectedModel.id).catch(reason => error('Download Error', reason instanceof Error ? reason.message : 'Could not download artifact.'))}>Download model file</button>
          </>},
          {title: 'File check history', content: <>
            {historyError && <p role="alert">Could not load check history.</p>}
            {!historyError && !checks.some(c => c.artifact_id === selectedModel.id) && <p>No file checks recorded.</p>}
            <ul className="divide-y divide-slate-200 text-sm">{checks.filter(c => c.artifact_id === selectedModel.id).map(c => <li className="py-3" key={c.id}>{formatDateTime(c.checked_at)} · File: {readableVerificationStatus(c.artifact_integrity)} · Overall: {readableVerificationStatus(c.overall)} <EvidenceDetails title="Technical verification record" value={c} /></li>)}</ul>
          </>},
        ]}/>
      </section>}

      {/* Upload Model Modal */}
      {uploadModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs animate-in fade-in duration-150">
          <div className="bg-white border border-slate-200 rounded-2xl max-w-md w-full p-6 shadow-2xl relative">
            <h3 className="text-base font-bold text-slate-900 mb-2">Register model</h3>
            <p className="text-xs text-slate-500 mb-4">Supported formats: ONNX (.onnx), PyTorch (.pt, .pth), TorchScript (.torchscript)</p>
            <label className="border-2 border-dashed border-slate-300 rounded-xl p-6 text-center mb-4 bg-slate-50/50 block cursor-pointer">
              <Upload className="w-6 h-6 text-slate-400 mx-auto mb-2" />
              <p className="text-xs font-semibold text-slate-900">{artifactFile?.name ?? 'Select model binary'}</p>
              <p className="text-[10px] text-slate-500 mt-1">Automatic SHA-256 digest computation</p>
              <input
                type="file"
                accept=".onnx,.pt,.pth,.torchscript"
                className="sr-only"
                onChange={(event) => setArtifactFile(event.target.files?.[0] ?? null)}
              />
            </label>
            <div className="grid grid-cols-2 gap-3 mb-4">
              <input value={artifactName} onChange={(event) => setArtifactName(event.target.value)} placeholder="Artifact name" className="px-3 py-2 border border-slate-200 rounded-lg text-xs" />
              <input value={artifactVersion} onChange={(event) => setArtifactVersion(event.target.value)} placeholder="Version (optional)" className="px-3 py-2 border border-slate-200 rounded-lg text-xs" />
            </div>
            <div className="flex justify-end gap-2">
              <button
                onClick={() => setUploadModalOpen(false)}
                className="px-3 py-1.5 text-xs text-slate-500 hover:text-slate-700"
              >
                Cancel
              </button>
              <button
                onClick={handleUpload}
                disabled={isUploading}
                className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors shadow-xs button-primary"
              >
                {isUploading ? 'Registering…' : 'Register model'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
