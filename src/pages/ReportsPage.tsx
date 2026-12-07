import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Plus,
  Download,
  Trash2,
  Eye,
  Search,
} from 'lucide-react';
import { AssuranceReport, Dataset } from '../types';
import { getDatasets, getReports, deleteReport, downloadReport, generateAssuranceReport } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { ConfirmModal } from '../components/common/ConfirmModal';
import { TableSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';
import { CopyableId, formatDateTime, ListPagination } from '../components/common/ListPagination';
import { RecordActions } from '../components/common/RecordActions';

export const ReportsPage: React.FC = () => {
  const navigate = useNavigate();
  const { success, error } = useToast();

  const [reports, setReports] = useState<AssuranceReport[]>([]);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');
  const [datasetLoadError, setDatasetLoadError] = useState('');
  const [search, setSearch] = useState('');
  const [page, setPage] = useState(1);
  const pageSize = 10;
  const [deleteId, setDeleteId] = useState<string | null>(null);
  const [isGenerating, setIsGenerating] = useState(false);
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

  const handleGenerate = async () => {
    setIsGenerating(true);
    try {
      if (!datasets.some(dataset => dataset.id === selectedDatasetId)) throw new Error('Select an available owned dataset this report should describe.');
      const created = await generateAssuranceReport(selectedDatasetId, '');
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
      setIsGenerating(false);
    }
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

        <div className="flex w-full flex-col gap-2 sm:w-auto sm:flex-row">
          <label className="text-xs text-slate-600">
            Report dataset
            <select
              aria-label="Report dataset"
              value={selectedDatasetId}
              onChange={(event) => setSelectedDatasetId(event.target.value)}
              className="mt-1 block min-w-56 rounded-lg border border-slate-300 bg-white px-3 py-2"
            >
              <option value="">Select an owned dataset</option>
              {datasets.map((dataset) => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
            </select>
          </label>
          <button
            onClick={handleGenerate}
            disabled={isGenerating || !datasets.some(dataset => dataset.id === selectedDatasetId)}
            className="self-end rounded-lg bg-blue-700 px-4 py-2 text-xs font-semibold text-white transition-colors hover:bg-blue-800 disabled:opacity-50 sm:self-end button-primary"
          >
            <span className="flex items-center gap-2">
              <Plus className="h-4 w-4" />
              {isGenerating ? 'Generating…' : 'Generate Report'}
            </span>
          </button>
        </div>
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
          <div className="w-full overflow-x-auto">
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
          </div>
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
