import React, { useState, useEffect } from 'react';
import {
  Cpu,
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  Upload,
  CheckCircle2,
  XCircle,
  RotateCcw,
  Copy,
  Info,
  Layers,
  FileCode,
  Check,
  AlertCircle
} from 'lucide-react';
import { Model } from '../types';
import { downloadModelArtifact, getModels, getModelChecks, ModelByteCheck, uploadModelArtifact, verifyModel } from '../services/api';
import { TableSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { ModelBehaviorPanel } from '../components/model/ModelBehaviorPanel';

export const ModelIntegrityPage: React.FC = () => {
  const { success, warning, error, info } = useToast();
  const [models, setModels] = useState<Model[]>([]);
  const [selectedModel, setSelectedModel] = useState<Model | null>(null);
  const [loading, setLoading] = useState(true);
  const [isVerifying, setIsVerifying] = useState(false);
  const [checks, setChecks] = useState<ModelByteCheck[]>([]);
  const [historyError, setHistoryError] = useState(false);
  const [listError, setListError] = useState(false);
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [copiedHash, setCopiedHash] = useState(false);
  const [artifactFile, setArtifactFile] = useState<File | null>(null);
  const [artifactName, setArtifactName] = useState('');
  const [artifactVersion, setArtifactVersion] = useState('');
  const [isUploading, setIsUploading] = useState(false);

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

  const copyToClipboard = (text: string) => {
    navigator.clipboard.writeText(text);
    setCopiedHash(true);
    setTimeout(() => setCopiedHash(false), 2000);
    info('Copied', 'Hash copied to clipboard.');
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

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Disclaimer Banner */}
      <div className="flex items-start gap-3 p-4 bg-amber-50 border border-amber-200 rounded-lg">
        <AlertCircle className="w-5 h-5 text-amber-600 flex-shrink-0 mt-0.5" />
        <div className="text-sm text-amber-800">
          <p className="font-semibold">Verification scope:</p>
          <p className="mt-1">
            File hash checks and behavioral checks are separate. Inference requires the restricted Docker worker.
            Missing configuration or failed execution never counts as verified.
          </p>
        </div>
      </div>

      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-mono text-teal-700 uppercase tracking-wider font-semibold">
            Model Assurance Node
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 font-mono mt-1">
            Model Integrity & Fingerprinting
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Register artifacts, check SHA-256, and verify real predictions against explicitly approved baselines.
          </p>
        </div>

        <button
          onClick={() => setUploadModalOpen(true)}
          className="px-4 py-2 text-xs font-semibold rounded-lg bg-teal-700 hover:bg-teal-800 text-white transition-colors flex items-center gap-2 self-start sm:self-auto shadow-xs"
        >
          <Upload className="w-4 h-4" />
          <span>Upload Model Artifact</span>
        </button>
      </div>

      {/* Model Table */}
      {listError && <p role="alert">Could not load registered models. Refresh to retry.</p>}
      {loading ? (
        <TableSkeleton rows={4} />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
          <div className="p-4 border-b border-slate-200 flex items-center justify-between">
            <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider font-mono">
              Registered Model Artifacts
            </h3>
            <span className="text-xs text-slate-500 font-mono">
              {models.length} Models in Vault
            </span>
          </div>

          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs">
              <thead className="bg-slate-50 text-slate-500 font-mono uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3 font-semibold">Model</th>
                  <th className="px-5 py-3 font-semibold">Version</th>
                  <th className="px-5 py-3 font-semibold">Format</th>
                  <th className="px-5 py-3 font-semibold">SHA-256 Checksum</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Last file check</th>
                  <th className="px-5 py-3 font-semibold text-right">Action</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {models.map((m) => {
                  const isSelected = selectedModel?.id === m.id;
                  return (
                    <tr
                      key={m.id}
                      onClick={() => setSelectedModel(m)}
                      className={`cursor-pointer transition-colors ${
                        isSelected
                          ? 'bg-teal-50/60 border-l-2 border-l-teal-600'
                          : 'hover:bg-slate-50/80'
                      }`}
                    >
                      <td className="px-5 py-3 font-semibold text-slate-900">
                        {m.name}
                      </td>
                      <td className="px-5 py-3 font-mono text-slate-600">
                        {m.version}
                      </td>
                      <td className="px-5 py-3 whitespace-nowrap">
                        <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                          {m.format}
                        </span>
                      </td>
                      <td className="px-5 py-3 font-mono text-slate-600 truncate max-w-[150px]">
                        {m.sha256}
                      </td>
                      <td className="px-5 py-3 whitespace-nowrap">
                        <span>File: {m.artifactIntegrity}</span><br />
                        <span>File-only overall: {m.overall}</span>
                      </td>
                      <td className="px-5 py-3 text-slate-500 font-mono text-[11px] whitespace-nowrap">
                        {m.lastVerified}
                      </td>
                      <td className="px-5 py-3 text-right whitespace-nowrap">
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            setSelectedModel(m);
                            handleVerify(m.id);
                          }}
                          disabled={isVerifying}
                          className="px-2.5 py-1 text-xs font-semibold rounded bg-teal-700 hover:bg-teal-800 text-white transition-colors shadow-2xs"
                        >
                          Verify
                        </button>
                        <button
                          onClick={(e) => {
                            e.stopPropagation();
                            downloadModelArtifact(m.id).catch((downloadError) =>
                              error('Download Error', downloadError instanceof Error ? downloadError.message : 'Could not download artifact.')
                            );
                          }}
                          className="ml-2 px-2.5 py-1 text-xs font-semibold rounded border border-slate-300 text-slate-700 hover:bg-slate-50"
                        >
                          Download
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Selected Model Details & Deep Verification Inspection */}
      {selectedModel && (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          {/* Metadata & Architecture */}
          <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
            <div className="flex items-center justify-between pb-3 border-b border-slate-200">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider text-teal-700 font-semibold">
                  Model Architecture Spec
                </span>
                <h3 className="text-base font-bold font-mono text-slate-900">
                  {selectedModel.name}
                </h3>
              </div>
              <span>{selectedModel.overall}</span>
            </div>

            <div className="space-y-2 text-xs">
              <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg space-y-1">
                <span className="text-[11px] text-slate-500 block">Cryptographic Hash (SHA-256)</span>
                <div className="flex items-center justify-between gap-2">
                  <span className="font-mono text-teal-800 break-all text-[11px] font-medium">
                    {selectedModel.sha256}
                  </span>
                  <button
                    onClick={() => copyToClipboard(selectedModel.sha256)}
                    className="p-1 text-slate-400 hover:text-slate-700 shrink-0"
                    title="Copy SHA-256"
                  >
                    {copiedHash ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5" />}
                  </button>
                </div>
              </div>

              <div className="p-3 bg-slate-50 border border-slate-200 rounded-lg space-y-2">
                <div className="flex justify-between">
                  <span className="text-slate-500">Architecture:</span>
                  <span className="text-slate-800 text-right font-medium max-w-[180px]">{selectedModel.architecture}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Parameters:</span>
                  <span className="font-mono text-slate-800">{selectedModel.parameters}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Framework:</span>
                  <span className="font-mono text-slate-800">{selectedModel.framework}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-slate-500">Registered At:</span>
                  <span className="text-slate-500 text-[11px] font-mono">{selectedModel.uploadedAt}</span>
                </div>
              </div>
            </div>

            <button
              onClick={() => handleVerify(selectedModel.id)}
              disabled={isVerifying}
              className="w-full py-2.5 px-4 text-xs font-semibold rounded-lg bg-teal-700 hover:bg-teal-800 disabled:opacity-50 text-white transition-colors flex items-center justify-center gap-2 shadow-xs"
            >
              <RotateCcw className={`w-3.5 h-3.5 ${isVerifying ? 'animate-spin' : ''}`} />
              <span>{isVerifying ? 'Checking bytes...' : 'Verify file SHA-256'}</span>
            </button>
          </div>

          {/* Hash verification status */}
          <div className="lg:col-span-2 space-y-4">
            <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
              <div className="flex items-center justify-between pb-3 border-b border-slate-200">
                <h3 className="text-sm font-semibold text-slate-900">
                  Artifact Verification
                </h3>
                <span className="text-xs font-mono text-slate-500">
                  SHA-256 only
                </span>
              </div>

              <div className="grid grid-cols-1 gap-3">
                {/* Check 1 */}
                <div className="p-3.5 bg-slate-50 border border-slate-200 rounded-lg space-y-1.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[11px] font-mono text-slate-500">Check 01</span>
                    {selectedModel.artifactIntegrity === 'PASS' ? (
                      <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    ) : selectedModel.artifactIntegrity === 'FAIL' ? (
                      <XCircle className="w-4 h-4 text-rose-600" />
                    ) : null}
                  </div>
                  <h4 className="text-xs font-semibold text-slate-900">Last recorded file hash check</h4>
                  <p className="text-[11px] text-slate-600 leading-normal">
                    {selectedModel.artifactIntegrity}
                  </p>
                </div>

              </div>

              <div className="pt-2 text-xs text-slate-600">
                <h4>File check history (latest 50)</h4>
                {historyError && <p role="alert">Could not load check history.</p>}
                {checks.filter(c => c.artifact_id === selectedModel.id).map(c =>
                  <p key={c.id}>{c.checked_at} · {c.artifact_integrity} · Overall: {c.overall}</p>)}
                These are file-only checks. Behavioral verification is shown separately below.
              </div>
            </div>

            {/* Mandatory Limitations Box */}
            <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/80 flex items-start gap-3 text-xs text-slate-600">
              <Info className="w-4 h-4 text-teal-700 shrink-0 mt-0.5" />
              <p className="leading-relaxed">
                <strong className="text-slate-800">Methodology Limitations:</strong>{' '}
                SHA-256 verification confirms that the stored bytes match the registered digest. It does not prove model safety, accuracy, or behavioral integrity.
              </p>
            </div>
          </div>
        </div>
      )}

      {selectedModel && <ModelBehaviorPanel key={selectedModel.id} model={selectedModel} models={models} />}

      {/* Upload Model Modal */}
      {uploadModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-900/40 backdrop-blur-xs animate-in fade-in duration-150">
          <div className="bg-white border border-slate-200 rounded-2xl max-w-md w-full p-6 shadow-2xl relative">
            <h3 className="text-base font-bold text-slate-900 font-mono mb-2">Register New Model Artifact</h3>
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
                className="px-4 py-1.5 text-xs font-semibold rounded-lg bg-teal-700 hover:bg-teal-800 text-white transition-colors shadow-xs"
              >
                {isUploading ? 'Registering...' : 'Register Artifact'}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
