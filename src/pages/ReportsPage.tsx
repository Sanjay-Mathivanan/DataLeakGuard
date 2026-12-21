import { TableRegion } from '../components/common/TableRegion';
import React, { useState, useEffect, useRef } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Plus,
  Download,
  Trash2,
  Eye,
  Search,
} from 'lucide-react';
import { AssuranceReport, Dataset } from '../types';
import {
  getDatasets, getReports, deleteReport, downloadReport, generateAssuranceReport,
  getDatasetOperationHistory, getModelEvaluations,
  AssuranceComparisonMode,
} from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { ConfirmModal } from '../components/common/ConfirmModal';
import { TableSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { CopyableId, formatDateTime, ListPagination } from '../components/common/ListPagination';
import { RecordActions } from '../components/common/RecordActions';

function savedEvidenceScope(report: AssuranceReport): string | null {
  const snapshot = report.persistedContent?.snapshot;
  const scope = snapshot?.scope && typeof snapshot.scope === 'object'
    ? snapshot.scope as Record<string, unknown>
    : {};
  const repairId = typeof scope.repair_operation_id === 'string'
    ? scope.repair_operation_id
    : undefined;
  const comparisonMode = typeof scope.comparison_mode === 'string'
    ? scope.comparison_mode.replaceAll('_', ' ')
    : undefined;
  const selected = [
    repairId ? `Repair ${repairId.slice(0, 12)}` : undefined,
    comparisonMode ? `Comparison: ${comparisonMode}` : undefined,
  ].filter((value): value is string => Boolean(value));
  return selected.length ? selected.join(' · ') : null;
}

export const ReportsPage: React.FC = () => {
  const navigate = useNavigate();
  const { success, error } = useToast();

  const [reports, setReports] = useState<AssuranceReport[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const initialScope = new URLSearchParams(window.location.search);
  const supportedComparisonModes: AssuranceComparisonMode[] = [
    'strict_identical_population', 'verified_matched_record', 'remediation_impact',
    'retraining_impact', 'model_versus_model', 'partition_impact', 'descriptive',
  ];
  const requestedComparisonMode = initialScope.get('comparison_mode');
  const [selectedDatasetId, setSelectedDatasetId] = useState(initialScope.get('dataset_id') ?? '');
  const [operations, setOperations] = useState<Awaited<ReturnType<typeof getDatasetOperationHistory>>>([]);
  const [evaluations, setEvaluations] = useState<Awaited<ReturnType<typeof getModelEvaluations>>>([]);
  const [selectedRepairId, setSelectedRepairId] = useState(initialScope.get('repair_operation_id') ?? '');
  const [baselineEvaluationId, setBaselineEvaluationId] = useState(initialScope.get('baseline_evaluation_id') ?? '');
  const [correctedEvaluationId, setCorrectedEvaluationId] = useState(initialScope.get('corrected_evaluation_id') ?? '');
  const [comparisonMode, setComparisonMode] = useState<AssuranceComparisonMode>(
    supportedComparisonModes.includes(requestedComparisonMode as AssuranceComparisonMode)
      ? requestedComparisonMode as AssuranceComparisonMode
      : 'strict_identical_population',
  );
  const [scopeLoadError, setScopeLoadError] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [datasetLoadError, setDatasetLoadError] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 10;
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
  const generationInFlight = useRef(false);
  const [dispositionFilter, setDispositionFilter] = useState('all');

  const fetchReports = async () => {
    setLoadError('');
    setDatasetLoadError('');
    const reportsTask = getReports().then(setReports).catch((fetchError: unknown) => {
      setLoadError(fetchError instanceof Error ? fetchError.message : 'Could not load persisted reports.');
    });
    const datasetsTask = getDatasets().then(ownedDatasets => {
      setDatasets(ownedDatasets);
      setSelectedDatasetId(current => ownedDatasets.some(dataset => dataset.id === current) ? current : '');
    }).catch((fetchError: unknown) => {
      setDatasetLoadError(fetchError instanceof Error ? fetchError.message : 'Owned datasets could not be loaded.');
    });
    await Promise.all([reportsTask, datasetsTask]);
    setLoading(false);
  };

  useEffect(() => {
    fetchReports();
  }, []);

  useEffect(() => {
    setOperations([]);
    setEvaluations([]);
    setSelectedRepairId('');
    setBaselineEvaluationId('');
    setCorrectedEvaluationId('');
    setScopeLoadError('');
    if (!selectedDatasetId || !datasets.some(dataset => dataset.id === selectedDatasetId)) return;
    let active = true;
    Promise.all([
      getDatasetOperationHistory(selectedDatasetId),
      getModelEvaluations(undefined, selectedDatasetId, 0, 100),
    ]).then(([operationRows, evaluationRows]) => {
      if (!active) return;
      const completedOperations = operationRows.filter(
        operation => operation.status.toLowerCase() === 'completed' && Boolean(operation.outputFilename),
      );
      const completedEvaluations = evaluationRows.filter(evaluation => evaluation.status === 'completed');
      setOperations(completedOperations);
      setEvaluations(completedEvaluations);
      const requestedOperation = new URLSearchParams(window.location.search).get('repair_operation_id');
      const requestedBaseline = new URLSearchParams(window.location.search).get('baseline_evaluation_id');
      const requestedCorrected = new URLSearchParams(window.location.search).get('corrected_evaluation_id');
      setSelectedRepairId(current => completedOperations.some(item => item.id === (current || requestedOperation)) ? (current || requestedOperation || '') : '');
      const baseline = completedEvaluations.some(item => item.id === (baselineEvaluationId || requestedBaseline))
        ? baselineEvaluationId || requestedBaseline || ''
        : '';
      const correctedCandidate = completedEvaluations.some(item => item.id === (correctedEvaluationId || requestedCorrected))
        ? correctedEvaluationId || requestedCorrected || ''
        : '';
      setBaselineEvaluationId(baseline);
      setCorrectedEvaluationId(correctedCandidate === baseline ? '' : correctedCandidate);
    }).catch((scopeError: unknown) => {
      if (active) setScopeLoadError(scopeError instanceof Error ? scopeError.message : 'Repair/evaluation scope could not be loaded.');
    });
    return () => { active = false; };
  }, [selectedDatasetId, datasets]);

  const handleGenerate = async () => {
    if (generationInFlight.current) return;
    generationInFlight.current = true;
    setIsGenerating(true);
    try {
      if (!datasets.some(dataset => dataset.id === selectedDatasetId)) throw new Error('Select an available owned dataset this report should describe.');
      const created = await generateAssuranceReport(selectedDatasetId, '', {
        ...(selectedRepairId ? { repairOperationId: selectedRepairId } : {}),
        ...(baselineEvaluationId && correctedEvaluationId
          ? { baselineEvaluationId, correctedEvaluationId, comparisonMode }
          : {}),
      });
      success('Report generated', `Saved snapshot: ${created.title}.`);
      // Navigate first to avoid re-render interrupting navigation
      navigate(`/reports/${created.id}`);
      // Refresh reports list in background (don't await)
      fetchReports();
    } catch (generationError) {
      error(
        'Report Generation Error',
        generationError instanceof Error ? generationError.message : 'Could not compile the persisted report.'
      );
    } finally {
      generationInFlight.current = false;
      setIsGenerating(false);
    }
  };

  const operationLabel = (operation: (typeof operations)[number]) => {
    const metadata = operation.operationMetadata && typeof operation.operationMetadata === 'object'
      ? operation.operationMetadata as unknown as Record<string, unknown>
      : {};
    const lineage = metadata.artifact_lineage && typeof metadata.artifact_lineage === 'object'
      ? metadata.artifact_lineage as Record<string, unknown>
      : null;
    const branch = lineage
      ? (typeof lineage.parent_operation_id === 'string' ? 'Parent operation recorded' : 'No parent operation recorded')
      : 'Lineage metadata unavailable';
    return `${operation.operationType.replaceAll('_', ' ')} · ${branch} · ${operation.id.slice(0, 12)}`;
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await deleteReport(deleteId);
      success('Report Deleted', 'Report removed from repository.');
      setDeleteId(null);
      await fetchReports();
    } catch {
      error('Delete Error', 'Could not remove report.');
    }
  };

  const handleDownloadReport = async (reportId: string, title: string, format: 'json' | 'html' | 'csv' | 'pdf') => {
    try {
      await downloadReport(reportId, format);
      success('Report Downloaded', `${title} was downloaded as ${format.toUpperCase()}.`);
    } catch (downloadError) {
      error(
        'Download Error',
        downloadError instanceof Error ? downloadError.message : 'Could not download the persisted report.'
      );
    }
  };

  const filteredReports = reports.filter(
    (r) =>
      r.id.toLowerCase().includes(search.toLowerCase()) ||
      r.title.toLowerCase().includes(search.toLowerCase()) ||
      r.datasetName.toLowerCase().includes(search.toLowerCase()) ||
      r.modelName.toLowerCase().includes(search.toLowerCase())
  );
  const visibleReports = filteredReports.filter(report => dispositionFilter === 'all' || report.disposition === dispositionFilter);
  const pageCount = Math.max(1, Math.ceil(visibleReports.length / pageSize));
  const currentPage = Math.min(page, pageCount);

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-ink)]">Evidence library</p>
          <h1 className="mt-1 text-2xl font-bold tracking-tight text-slate-900">Reports</h1>
          <p className="mt-1 text-sm text-slate-600">Historical snapshots of persisted dataset evidence.</p>
        </div>

      <div className="grid w-full gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4 sm:grid-cols-2 xl:grid-cols-4">
          <label className="grid gap-1 text-xs text-[var(--muted)]">
            Report dataset
            <select
              aria-label="Report dataset"
              value={selectedDatasetId}
              onChange={(event) => setSelectedDatasetId(event.target.value)}
              className="block min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[var(--ink)]"
            >
              <option value="">Select an owned dataset</option>
              {datasets.map((dataset) => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
            </select>
          </label>
          <label className="grid gap-1 text-xs text-[var(--muted)]">
            Completed repair artifact
            <select aria-label="Completed repair artifact" value={selectedRepairId} onChange={event => setSelectedRepairId(event.target.value)} disabled={!selectedDatasetId} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[var(--ink)]">
              <option value="">Dataset-only scope</option>
              {operations.map(operation => <option key={operation.id} value={operation.id}>{operationLabel(operation)}</option>)}
            </select>
          </label>
          <label className="grid gap-1 text-xs text-[var(--muted)]">
            Baseline evaluation
            <select aria-label="Baseline evaluation" value={baselineEvaluationId} onChange={event => setBaselineEvaluationId(event.target.value)} disabled={!selectedDatasetId} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[var(--ink)]">
              <option value="">Not selected</option>
              {evaluations.filter(evaluation => evaluation.id !== correctedEvaluationId).map(evaluation => <option key={evaluation.id} value={evaluation.id}>{evaluation.evaluationType} · {evaluation.id.slice(0, 12)}</option>)}
            </select>
          </label>
          <label className="grid gap-1 text-xs text-[var(--muted)]">
            Corrected evaluation
            <select aria-label="Corrected evaluation" value={correctedEvaluationId} onChange={event => setCorrectedEvaluationId(event.target.value)} disabled={!selectedDatasetId} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[var(--ink)]">
              <option value="">Not selected</option>
              {evaluations.filter(evaluation => evaluation.id !== baselineEvaluationId).map(evaluation => <option key={evaluation.id} value={evaluation.id}>{evaluation.evaluationType} · {evaluation.id.slice(0, 12)}</option>)}
            </select>
          </label>
          <label className="grid gap-1 text-xs text-[var(--muted)]">
            Comparison purpose
            <select aria-label="Comparison purpose" value={comparisonMode} onChange={event => setComparisonMode(event.target.value as AssuranceComparisonMode)} disabled={!baselineEvaluationId || !correctedEvaluationId} className="min-w-0 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[var(--ink)]">
              <option value="strict_identical_population">Identical population</option>
              <option value="verified_matched_record">Verified matched records</option>
              <option value="remediation_impact">Remediation impact</option>
              <option value="retraining_impact">Retraining impact</option>
              <option value="model_versus_model">Model versus model</option>
              <option value="partition_impact">Partition impact</option>
              <option value="descriptive">Descriptive only</option>
            </select>
          </label>
          <div className="flex items-end">
            <button onClick={handleGenerate} disabled={isGenerating || !datasets.some(dataset => dataset.id === selectedDatasetId)} className="w-full rounded-lg bg-[var(--accent)] px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-[var(--accent-hover)] disabled:opacity-50 button-primary">
              <span className="flex items-center justify-center gap-2"><Plus className="h-4 w-4" />{isGenerating ? 'Generating…' : 'Generate evidence snapshot'}</span>
            </button>
          </div>
        </div>
      {scopeLoadError && <p role="alert" className="state-panel state-warning">Dataset scope is selected, but repair/evaluation options could not be loaded: {scopeLoadError}</p>}
      {Boolean(baselineEvaluationId) !== Boolean(correctedEvaluationId) && <p role="status" className="text-xs text-[var(--muted)]">Choose both baseline and corrected evaluations to include a scientific comparison; otherwise comparison evidence remains unavailable.</p>}
      </div>
      {datasetLoadError && <p role="alert" className="state-panel state-warning">Reports remain available, but dataset selection is unavailable: {datasetLoadError}</p>}

      {/* Search Input */}
      <div className="flex flex-wrap items-end gap-3 rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
        <div className="relative min-w-[min(100%,18rem)] flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            placeholder="Search reports by ID, dataset, or model name..."
            aria-label="Search saved reports"
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            className="w-full pl-9 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:border-blue-600"
          />
        </div>
        <label className="grid gap-1 text-xs text-slate-600">Recorded disposition
          <select value={dispositionFilter} onChange={event => { setDispositionFilter(event.target.value); setPage(1); }} className="min-w-40 rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-sm text-[var(--ink)]">
            <option value="all">All dispositions</option>
            {[...new Set(reports.map(report => report.disposition))].map(disposition => <option key={disposition} value={disposition}>{disposition.replaceAll('_', ' ')}</option>)}
          </select>
        </label>
      </div>

      {/* Reports Table */}
      {loadError ? (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-5 text-sm text-rose-800">{loadError}</div>
      ) : loading ? (
        <TableSkeleton rows={3} />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[var(--line)] bg-[var(--surface)] shadow-xs">
          <TableRegion label="Saved reports" className="w-full">
            <table className="w-full table-fixed text-left text-sm"><caption className="sr-only">Saved reports matching the current search</caption>
              <thead className="bg-slate-50 text-slate-500 font-mono uppercase tracking-wider border-b border-slate-200">
                <tr>
                  <th className="w-[30%] px-3 py-3 font-semibold">Report</th>
                  <th className="w-[28%] px-3 py-3 font-semibold">Dataset / model</th>
                  <th className="w-[18%] px-3 py-3 font-semibold">Created</th>
                  <th className="w-[12%] px-3 py-3 font-semibold">Disposition</th>
                  <th className="w-[12%] px-3 py-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visibleReports.length === 0 ? (
                  <tr>
                    <td colSpan={5} className="px-5 py-8 text-center text-slate-500">
                      {reports.length === 0 ? 'No persisted reports yet. Generate a snapshot from an owned dataset.' : 'No reports match the current search and filter.'}
                    </td>
                  </tr>
                ) : visibleReports.slice((currentPage - 1) * pageSize, currentPage * pageSize).map((rep) => (
                  <tr key={rep.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-3 py-3">
                      <button
                        onClick={() => navigate(`/reports/${rep.id}`)}
                        className="block max-w-full truncate text-left font-semibold text-slate-900 hover:text-blue-700"
                      >
                        {rep.title}
                      </button>
                      <CopyableId value={rep.id} />
                    </td>

                    <td className="px-3 py-3">
                      <p className="truncate text-slate-800 font-medium" title={rep.datasetName}>{rep.datasetName.split('(')[0]}</p>
                      <p className="truncate text-xs text-slate-500" title={rep.modelName}>{rep.modelName.split('(')[0]}</p>
                      {savedEvidenceScope(rep) && <p className="truncate text-[10px] text-[var(--muted)]" title={savedEvidenceScope(rep) ?? undefined}>{savedEvidenceScope(rep)}</p>}
                    </td>

                    <td className="px-3 py-3 text-xs text-slate-600">
                      {formatDateTime(rep.createdAt)}
                    </td>

                    <td className="px-3 py-3">
                      <StatusBadge status={rep.disposition} size="sm" />
                    </td>
                    <td className="px-3 py-3 text-right">
                      <RecordActions label={`Actions for ${rep.title}`}>
                        <button type="button" onClick={() => navigate(`/reports/${rep.id}`)}><Eye size={15} />Open report</button>
                        <button type="button" onClick={() => void handleDownloadReport(rep.id, rep.title, 'json')}><Download size={15} />Download JSON</button>
                        <button type="button" onClick={() => void handleDownloadReport(rep.id, rep.title, 'html')}><Download size={15} />Download HTML</button>
                        <button type="button" onClick={() => void handleDownloadReport(rep.id, rep.title, 'csv')}><Download size={15} />Download CSV</button>
                        <button type="button" onClick={() => void handleDownloadReport(rep.id, rep.title, 'pdf')}><Download size={15} />Download PDF</button>
                        <button type="button" onClick={() => setDeleteId(rep.id)}><Trash2 size={15} />Delete snapshot</button>
                      </RecordActions>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableRegion>
          <ListPagination page={currentPage} pages={pageCount} total={visibleReports.length} onPage={setPage} />
        </div>
      )}

      {/* Confirmation Modal */}
      <ConfirmModal
        isOpen={!!deleteId}
        title="Delete Assurance Report"
        message="Are you sure you want to permanently delete this persisted report snapshot?"
        confirmLabel="Delete Report"
        isDestructive
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
};
