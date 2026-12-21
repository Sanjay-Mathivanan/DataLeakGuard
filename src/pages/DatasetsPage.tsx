import { TableRegion } from '../components/common/TableRegion';
import React, { useState, useEffect, useRef } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { RecordActions } from '../components/common/RecordActions';
import {
  Database,
  Plus,
  Search,
  UploadCloud,
  FileSpreadsheet,
  FileArchive,
  Image,
  Eye,
  Play,
  Trash2,
  X,
  CheckCircle2,
} from 'lucide-react';
import { Dataset, DatasetType } from '../types';
import { getDatasets, uploadDataset, deleteDataset, getSupportedUploadDetails } from '../services/api';
import { StatusBadge } from '../components/common/StatusBadge';
import { ConfirmModal } from '../components/common/ConfirmModal';
import { TableSkeleton } from '../components/common/LoadingSkeleton';
import { EmptyState } from '../components/common/EmptyState';
import { useToast } from '../context/ToastContext';
import { CopyableId, formatDateTime, ListPagination } from '../components/common/ListPagination';

export function filterDatasets(
  datasets: Dataset[],
  search: string,
  typeFilter: 'all' | DatasetType
): Dataset[] {
  const query = search.trim().toLowerCase();
  return datasets.filter((dataset) => {
    const matchesSearch =
      dataset.name.toLowerCase().includes(query) ||
      (dataset.description ?? '').toLowerCase().includes(query) ||
      dataset.format.toLowerCase().includes(query);
    const matchesType = typeFilter === 'all' || dataset.type === typeFilter;
    return matchesSearch && matchesType;
  });
}

export function getDatasetListState(
  loading: boolean,
  loadError: string | null,
  datasetCount: number
): 'loading' | 'error' | 'empty' | 'ready' {
  if (loading) return 'loading';
  if (loadError) return 'error';
  return datasetCount === 0 ? 'empty' : 'ready';
}

export const DatasetsPage: React.FC = () => {
  const navigate = useNavigate();
  const { success, error } = useToast();

  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState<string | null>(null);
  const [search, setSearch] = useState('');
  const [typeFilter, setTypeFilter] = useState<'all' | DatasetType>('all');
  const [statusFilter, setStatusFilter] = useState('');
  const [sort, setSort] = useState('recent');
  const [page, setPage] = useState(1);
  const pageSize = 10;

  // Upload modal state
  const [uploadModalOpen, setUploadModalOpen] = useState(false);
  const [uploadName, setUploadName] = useState('');
  const [uploadType, setUploadType] = useState<DatasetType>('tabular');
  const [uploadFormat, setUploadFormat] = useState<'CSV' | 'XLSX' | 'ZIP'>('CSV');
  const [uploadDesc, setUploadDesc] = useState('');
  const [isUploading, setIsUploading] = useState(false);
  const [dragActive, setDragActive] = useState(false);
  const [uploadFile, setUploadFile] = useState<File | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const uploadDialog = useRef<HTMLDialogElement>(null);
  const uploadPending = useRef(false);
  useEffect(() => {
    if (uploadModalOpen && !uploadDialog.current?.open) uploadDialog.current?.showModal();
  }, [uploadModalOpen]);

  const handleFileInputClick = () => {
    fileInputRef.current?.click();
  };

  const selectUploadFile = (file: File) => {
    const details = getSupportedUploadDetails(file.name);
    if (!details) {
      setUploadFile(null);
      error('Unsupported file', 'Choose a CSV or XLSX table, or a ZIP image archive.');
      return;
    }

    setUploadFile(file);
    setUploadName(file.name.replace(/\.[^/.]+$/, ''));
    setUploadFormat(details.format);
    setUploadType(details.type);
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      selectUploadFile(file);
    }
    // Reset the input value to allow selecting the same file again
    e.target.value = '';
  };

  // Delete modal state
  const [deleteId, setDeleteId] = useState<string | null>(null);

  const fetchDatasets = async () => {
    setLoadError(null);
    try {
      const data = await getDatasets();
      setDatasets(data);
    } catch {
      setLoadError('Could not retrieve registered datasets.');
      error('Failed to load datasets', 'Could not retrieve registered datasets.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, []);

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (uploadPending.current) return;
    if (!uploadName.trim()) {
      error('Validation Error', 'Please provide a valid dataset name.');
      return;
    }

    uploadPending.current = true;
    setIsUploading(true);
    try {
      if (!uploadFile) {
        error('Validation Error', 'Please select a file to upload.');
        return;
      }
      const created = await uploadDataset({
        name: uploadName,
        type: uploadType,
        format: uploadFormat,
        description: uploadDesc || 'Custom dataset uploaded for integrity audit.',
        file: uploadFile
      });
      success('Dataset Registered', `${created.name} was uploaded and registered.`);
      setUploadModalOpen(false);
      setUploadFile(null);
      setUploadName('');
      setUploadDesc('');
      navigate(`/datasets/${created.id}?tab=profile`);
    } catch (reason) {
      error('Upload failed', reason instanceof Error ? reason.message : 'Failed to register dataset.');
    } finally {
      uploadPending.current = false;
      setIsUploading(false);
    }
  };

  const handleDelete = async () => {
    if (!deleteId) return;
    try {
      await deleteDataset(deleteId);
      success('Dataset Removed', 'The dataset has been detached from active registry.');
      setDeleteId(null);
      await fetchDatasets();
    } catch {
      error('Delete Failed', 'Failed to remove dataset.');
    }
  };

  const statuses = Array.from(new Set(datasets.map(dataset => dataset.status))).sort();
  const filteredDatasets = filterDatasets(datasets, search, typeFilter)
    .filter(dataset => !statusFilter || dataset.status === statusFilter)
    .sort((a,b) => sort === 'name' ? a.name.localeCompare(b.name) : (Date.parse(b.lastAnalysis ?? '') || 0) - (Date.parse(a.lastAnalysis ?? '') || 0));
  const pageCount = Math.max(1, Math.ceil(filteredDatasets.length / pageSize));
  const currentPage = Math.min(page, pageCount);
  const visibleDatasets = filteredDatasets.slice((currentPage - 1) * pageSize, currentPage * pageSize);
  const datasetListState = getDatasetListState(loading, loadError, filteredDatasets.length);

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Header */}
      <header className="page-heading">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900">
            Datasets
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            {!loading && !loadError ? `${datasets.length.toLocaleString()} registered datasets` : 'Manage registered datasets'}
          </p>
        </div>

        <button
          onClick={() => setUploadModalOpen(true)}
          className="px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors flex items-center gap-2 self-start sm:self-auto shadow-xs button-primary"
        >
          <Plus className="w-4 h-4" />
          <span>Upload dataset</span>
        </button>
      </header>

      {/* Filter and Search Bar */}
      <div className="bg-white border border-slate-200 rounded-xl p-4 flex flex-col md:flex-row items-stretch md:items-center justify-between gap-3 shadow-xs">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="search"
            aria-label="Search datasets"
            spellCheck={false}
            placeholder="Search datasets by name, format, or description..."
            value={search}
            onChange={(e) => { setSearch(e.target.value); setPage(1); }}
            className="w-full pl-9 pr-3 py-1.5 bg-slate-50 border border-slate-200 rounded-lg text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:border-blue-600 transition-colors"
          />
        </div>

        <div className="flex items-center gap-2 overflow-x-auto">
          {/* Type filter */}
          <div className="flex items-center p-1 bg-slate-100 border border-slate-200 rounded-lg shrink-0">
            <button
              onClick={() => { setTypeFilter('all'); setPage(1); }}
              className={`px-3 py-1 text-xs font-medium rounded-md transition-colors ${
                typeFilter === 'all'
                  ? 'bg-white text-slate-900 font-semibold shadow-2xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              All Types
            </button>
            <button
              onClick={() => { setTypeFilter('tabular'); setPage(1); }}
              className={`px-3 py-1 text-xs font-medium rounded-md transition-colors ${
                typeFilter === 'tabular'
                  ? 'bg-white text-blue-800 font-semibold shadow-2xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Tabular
            </button>
            <button
              onClick={() => { setTypeFilter('computer-vision'); setPage(1); }}
              className={`px-3 py-1 text-xs font-medium rounded-md transition-colors ${
                typeFilter === 'computer-vision'
                  ? 'bg-white text-blue-800 font-semibold shadow-2xs'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              Vision (CV)
            </button>
          </div>

        </div>
      </div>

      <div className="flex flex-wrap gap-3"><label className="grid gap-1">Status<select className="rounded border border-slate-200 bg-white px-2" value={statusFilter} onChange={event => {setStatusFilter(event.target.value); setPage(1);}}><option value="">All statuses</option>{statuses.map(status => <option key={status}>{status}</option>)}</select></label><label className="grid gap-1">Sort by<select className="rounded border border-slate-200 bg-white px-2" value={sort} onChange={event => {setSort(event.target.value); setPage(1);}}><option value="recent">Last scan</option><option value="name">Dataset name</option></select></label></div>
      {/* Dataset Table */}
      {datasetListState === 'loading' ? (
        <TableSkeleton rows={5} />
      ) : datasetListState === 'error' ? (
        <div role="alert" className="rounded-xl border border-rose-200 bg-rose-50 p-5 text-sm text-rose-800">
          <p>{loadError}</p>
          <button
            type="button"
            onClick={() => {
              setLoading(true);
              void fetchDatasets();
            }}
            className="mt-3 rounded border border-rose-300 bg-white px-3 py-1.5 text-xs font-semibold hover:bg-rose-100"
          >
            Retry loading datasets
          </button>
        </div>
      ) : datasetListState === 'empty' ? (
        <EmptyState
          title="No datasets found"
          description="No datasets matched your current search filters. You can upload a new dataset to begin."
          icon={Database}
          actionLabel="Upload Dataset"
          onAction={() => setUploadModalOpen(true)}
        />
      ) : (
        <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
          <TableRegion label="Dataset inventory">
            <table className="w-full text-left text-xs">
              <thead className="border-b border-slate-200">
                <tr>
                  <th className="px-5 py-3 font-semibold">Dataset</th>
                  <th className="hidden px-5 py-3 font-semibold sm:table-cell">Type / Format</th>
                  <th className="hidden px-5 py-3 font-semibold lg:table-cell">Samples</th>
                  <th className="hidden px-5 py-3 font-semibold md:table-cell">Status</th>
                  <th className="hidden px-5 py-3 font-semibold xl:table-cell">Findings</th>
                  <th className="hidden px-5 py-3 font-semibold sm:table-cell">Last scan</th>
                  <th className="px-5 py-3 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {visibleDatasets.map((ds) => (
                  <tr key={ds.id} className="hover:bg-slate-50/80 transition-colors">
                    <td className="px-5 py-3">
                      <div>
                        <Link
                          to={`/datasets/${ds.id}`} title={ds.name}
                          className="font-semibold text-slate-900 hover:text-blue-700 text-left transition-colors truncate max-w-xs block"
                        >
                          {ds.name}
                        </Link>
                        <p className="mt-1 text-xs text-slate-600">{ds.format} · {ds.id.slice(0,8)}</p>
                      </div>
                    </td>

                    <td className="hidden px-5 py-3 whitespace-nowrap sm:table-cell">
                      <div className="flex items-center gap-1.5">
                        {ds.type === 'tabular' ? (
                          <FileSpreadsheet className="w-3.5 h-3.5 text-slate-500" />
                        ) : (
                          <Image className="w-3.5 h-3.5 text-blue-600" />
                        )}
                        <span className="capitalize text-slate-700 font-medium">
                          {ds.type === 'computer-vision' ? 'CV' : 'Tabular'}
                        </span>
                        <span className="text-[10px] font-mono px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 border border-slate-200">
                          {ds.format}
                        </span>
                      </div>
                    </td>

                    <td className="hidden px-5 py-3 font-mono tabular-nums text-slate-700 whitespace-nowrap lg:table-cell">
                      {ds.sampleCount != null ? ds.sampleCount.toLocaleString() : '—'}
                    </td>

                    <td className="hidden px-5 py-3 whitespace-nowrap md:table-cell">
                      <StatusBadge status={ds.status} size="sm" />
                    </td>

                    <td className="hidden px-5 py-3 font-mono tabular-nums whitespace-nowrap xl:table-cell">
                      <button
                        type="button"
                        onClick={() => navigate(`/leakage-analysis/${ds.id}`)}
                        className="text-blue-700 hover:text-blue-900 underline underline-offset-2"
                      >
                        Open findings
                      </button>
                    </td>

                    <td className="hidden px-5 py-3 text-slate-500 text-xs whitespace-nowrap sm:table-cell">
                      {formatDateTime(ds.lastAnalysis)}
                    </td>

                    <td className="px-5 py-3 text-right whitespace-nowrap">
                      <RecordActions label={`Actions for ${ds.name}`}>
                        <button type="button" className="text-link" onClick={() => navigate(`/analysis-setup/${ds.id}`)}>Scan for leakage</button>
                        <button type="button" className="text-link" onClick={() => navigate(`/leakage-analysis/${ds.id}`)}>Findings</button>
                        <button type="button" className="text-link" onClick={() => navigate(`/repair/${ds.id}`)}>Repair</button>
                        <CopyableId value={ds.id} keepOpen />
                        <button type="button" className="text-left text-rose-700" onClick={() => setDeleteId(ds.id)}>Delete dataset</button>
                        {ds.description && <p className="break-words text-xs text-slate-600">{ds.description}</p>}
                      </RecordActions>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </TableRegion>
          <ListPagination page={currentPage} pages={pageCount} total={filteredDatasets.length} onPage={setPage} />
        </div>
      )}

      {/* Upload Dataset Modal */}
      {uploadModalOpen && (
        <dialog ref={uploadDialog} className="data-upload-dialog" aria-labelledby="dataset-upload-heading" onCancel={(event) => {
          event.preventDefault();
          if (!uploadPending.current) { setUploadModalOpen(false); setUploadFile(null); }
        }}>
            <button
              type="button" disabled={isUploading} aria-label="Close upload"
              onClick={() => {
                setUploadModalOpen(false);
                setUploadFile(null);
              }}
              className="absolute top-4 right-4 text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="flex items-center gap-2.5 mb-4">
              <div className="p-2 rounded-lg bg-blue-50 border border-blue-200 text-blue-700">
                <UploadCloud className="w-5 h-5" />
              </div>
              <div>
                <h2 id="dataset-upload-heading" className="text-base font-semibold text-slate-900">Upload dataset</h2>
              </div>
            </div>

            <form onSubmit={handleUpload} className="space-y-4">
              <input
                type="file"
                ref={fileInputRef}
                style={{ display: 'none' }}
                accept=".csv,.xlsx,.zip"
                onChange={handleFileChange}
              />
              {/* Drag and Drop Zone */}
              <button
                type="button"
                aria-label="Choose dataset file"
                disabled={isUploading}
                onDragOver={(e) => { e.preventDefault(); setDragActive(true); }}
                onDragLeave={() => setDragActive(false)}
                onDrop={(e) => {
                  e.preventDefault();
                  setDragActive(false);
                  if (!isUploading && e.dataTransfer.files?.[0]) {
                    selectUploadFile(e.dataTransfer.files[0]);
                  }
                }}
                onClick={handleFileInputClick}
                className={`w-full border-2 border-dashed rounded-xl p-6 text-center transition-colors ${
                  dragActive ? 'border-blue-500 bg-blue-50/50' : 'border-slate-300 bg-slate-50/70 hover:border-slate-400'
                }`}
              >
                <UploadCloud className="w-8 h-8 text-slate-400 mx-auto mb-2" />
                <p className="text-xs font-semibold text-slate-900">
                  Drag and drop files here, or click to browse
                </p>
                <p className="text-[11px] text-slate-500 mt-1">
                  Supported formats: CSV or XLSX tables, and ZIP image archives
                </p>
              </button>
              {uploadFile && <p role="status" className="text-sm break-words"><strong>{uploadFile.name}</strong> · {uploadFile.size.toLocaleString()} bytes</p>}

              <div>
                <label htmlFor="upload-dataset-name" className="block text-xs font-medium text-slate-700 mb-1">
                  Dataset name
                </label>
                <input
                  type="text"
                  required
                  id="upload-dataset-name"
                  placeholder="Enter a dataset name"
                  value={uploadName}
                  onChange={(e) => setUploadName(e.target.value)}
                  className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 focus:outline-none focus:border-blue-600"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">
                    Dataset Type
                  </label>
                  <select
                    value={uploadType}
                    onChange={(e) => {
                      const t = e.target.value as DatasetType;
                      setUploadType(t);
                      setUploadFile(null);
                      if (t === 'tabular') setUploadFormat('CSV');
                      else setUploadFormat('ZIP');
                    }}
                    className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 focus:outline-none focus:border-blue-600"
                  >
                    <option value="tabular">Tabular Data</option>
                    <option value="computer-vision">Computer Vision</option>
                  </select>
                </div>

                <div>
                  <label className="block text-xs font-medium text-slate-700 mb-1">
                    Format Specification
                  </label>
                  <select
                    value={uploadFormat}
                    disabled={uploadFile !== null}
                    onChange={(e) => setUploadFormat(e.target.value as 'CSV' | 'XLSX' | 'ZIP')}
                    className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 focus:outline-none focus:border-blue-600"
                  >
                    {uploadType === 'tabular' ? (
                      <>
                        <option value="CSV">CSV (.csv)</option>
                        <option value="XLSX">Excel Spreadsheet (.xlsx)</option>
                      </>
                    ) : (
                      <>
                        <option value="ZIP">Archive ZIP (images/)</option>
                      </>
                    )}
                  </select>
                </div>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-[11px] text-slate-600">
                Sample counts and profile metadata are derived from the uploaded file. Upload does
                not create train/test splits.
              </div>

              <div>
                <label className="block text-xs font-medium text-slate-700 mb-1">
                  Audit Notes / Description
                </label>
                <textarea
                  rows={2}
                  placeholder="Optional description of this dataset."
                  value={uploadDesc}
                  onChange={(e) => setUploadDesc(e.target.value)}
                  className="w-full px-3 py-2 bg-white border border-slate-200 rounded-lg text-xs text-slate-900 focus:outline-none focus:border-blue-600"
                />
              </div>

              <div className="flex items-center justify-end gap-3 pt-3 border-t border-slate-100">
                <button
                  type="button"
                  disabled={isUploading}
                  onClick={() => {
                    setUploadModalOpen(false);
                    setUploadFile(null);
                  }}
                  className="px-4 py-2 text-xs text-slate-500 hover:text-slate-700"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isUploading}
                  className="px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 disabled:opacity-50 text-white transition-colors shadow-xs button-primary"
                >
                  {isUploading ? 'Registering...' : 'Upload and profile'}
                </button>
              </div>
            </form>
        </dialog>
      )}

      {/* Delete Confirmation Modal */}
      <ConfirmModal
        isOpen={!!deleteId}
        title="Remove Dataset"
        message="Are you sure you want to remove this dataset from the assurance registry? Historical assurance reports referencing this dataset will retain static audit snapshots."
        confirmLabel="Remove Dataset"
        isDestructive
        onConfirm={handleDelete}
        onCancel={() => setDeleteId(null)}
      />
    </div>
  );
};
