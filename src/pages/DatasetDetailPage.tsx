import { TableRegion } from '../components/common/TableRegion';
import { DatasetWorkflowNav } from '../components/dataset/DatasetWorkflowNav';
import { CopyableId, formatDateTime } from '../components/common/ListPagination';
import { SplitDistribution } from '../components/common/IntelligenceCharts';
import React, { useState, useEffect } from 'react';
import { useParams, useNavigate, useSearchParams } from 'react-router-dom';
import {
  Database,
  Play,
  Search,
  Wrench,
  FileSpreadsheet,
  Image,
  Layers,
  CheckCircle2,
  Calendar,
  Tag,
  ArrowRight,
  Info
} from 'lucide-react';
import { Dataset } from '../types';
import { getDatasetById, getFindingsPage, refreshDatasetProfiling } from '../services/api';
import { PersistedFindingsBrowser } from '../components/leakage/PersistedFindingsBrowser';
import { DatasetHistoryTimeline } from '../components/history/DatasetHistoryTimeline';
import { FeatureProfiles } from '../components/dataset/FeatureProfiles';
import { StatusBadge } from '../components/common/StatusBadge';
import { StatCard } from '../components/common/StatCard';
import { CardSkeleton, TableSkeleton } from '../components/common/LoadingSkeleton';
import { useToast } from '../context/ToastContext';

export function formatDimensionRange(min: number | null | undefined, max: number | null | undefined): string {
  if (typeof min !== 'number' && typeof max !== 'number') return '—';
  const minLabel = typeof min === 'number' ? min.toLocaleString() : '—';
  const maxLabel = typeof max === 'number' ? max.toLocaleString() : '—';
  return `${minLabel}–${maxLabel}`;
}

export const DatasetDetailPage: React.FC = () => {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const { error, success } = useToast();

  const [dataset, setDataset] = useState<Dataset | null>(null);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState(false);
  const requestedTab = searchParams.get('tab');
  const initialTab = ['overview', 'profile', 'integrity', 'distribution', 'history'].includes(requestedTab ?? '')
    ? requestedTab as 'overview' | 'profile' | 'integrity' | 'distribution' | 'history'
    : 'overview';
  const activeTab = initialTab;
  const [findingTotal, setFindingTotal] = useState<number | null>(null);
  const [refreshingProfile, setRefreshingProfile] = useState(false);

  useEffect(() => {
    async function load() {
      if (!id) {
        setLoadError(true);
        setLoading(false);
        return;
      }
      try {
        const found = await getDatasetById(id);
        if (found) {
          setDataset(found);
          try {
            const findingsPage = await getFindingsPage(id, { limit: 1 });
            setFindingTotal(findingsPage.datasetSummary.total);
          } catch {
            setFindingTotal(null);
          }
        } else {
          error('Dataset Not Found', `Dataset with ID ${id} does not exist.`);
        }
      } catch {
        setLoadError(true);
        error('Error', 'Failed to retrieve dataset details.');
      } finally {
        setLoading(false);
      }
    }
    load();
  }, [id, error]);

  if (loading) {
    return (
      <div className="space-y-6">
        <CardSkeleton />
        <TableSkeleton rows={4} />
      </div>
    );
  }

  if (!dataset) {
    return (
      <div className="p-8 text-center bg-white rounded-xl border border-slate-200 shadow-xs">
        <p className="text-slate-600">
          {loadError ? 'Dataset details could not be loaded.' : 'Dataset not found.'}
        </p>
        <button
          onClick={() => navigate('/datasets')}
          className="mt-4 px-4 py-2 text-xs font-semibold rounded-lg bg-blue-700 hover:bg-blue-800 text-white transition-colors shadow-xs button-primary"
        >
          Return to Datasets
        </button>
      </div>
    );
  }

  const isCV = dataset.type === 'computer-vision';

  const refreshProfile = async () => {
    setRefreshingProfile(true);
    try {
      await refreshDatasetProfiling(dataset.id);
      const refreshedDataset = await getDatasetById(dataset.id);
      if (refreshedDataset) setDataset(refreshedDataset);
      success('Profile Refreshed', 'Detailed statistics were recomputed from the verified uploaded source.');
    } catch (profileError) {
      error(
        'Profiling Error',
        profileError instanceof Error ? profileError.message : 'Could not refresh the detailed profile.'
      );
    } finally {
      setRefreshingProfile(false);
    }
  };

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Top Header Card */}
      <header className="data-detail-heading">
        <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
          <div className="space-y-1">
            <div className="flex items-center gap-2">
              <span className="text-xs font-mono text-blue-700 uppercase tracking-wider font-semibold">
                {dataset.format} · {dataset.type === 'computer-vision' ? 'Computer Vision Cohort' : 'Tabular Dataset'}
              </span>
              <StatusBadge status={dataset.status} size="sm" />
            </div>
            <h1 className="text-2xl font-bold tracking-tight text-slate-900">
              {dataset.name}
            </h1>
            <p className="text-xs text-slate-500 max-w-2xl leading-relaxed">
              {dataset.description}
            </p>
          </div>

          {/* Action CTAs */}
          <div className="flex flex-wrap items-center gap-2 self-start lg:self-auto">
            <button type="button" onClick={() => navigate(`/analysis-setup/${dataset.id}`)} className="button-primary">
              <Play size={16} aria-hidden="true" /> Scan for leakage
            </button>
          </div>
        </div>
        <details className="text-sm text-slate-600"><summary>Technical details</summary><CopyableId value={dataset.id} /></details>
      </header>
      <DatasetWorkflowNav datasetId={dataset.id} />

      {/* Tab 1: Overview */}
      {activeTab === 'overview' && (
        <div className="space-y-6">
          <dl className="flex flex-wrap gap-x-8 gap-y-3 border-b border-slate-200 pb-4 text-sm">
            <div><dt className="text-xs text-slate-500">{isCV ? 'Images' : 'Rows'}</dt><dd className="font-semibold tabular-nums">{(dataset.sampleCount ?? (isCV ? dataset.profile?.imageCount : null))?.toLocaleString() ?? 'Unavailable'}</dd></div>
            <div><dt className="text-xs text-slate-500">{isCV ? 'Format' : 'Columns'}</dt><dd className="font-semibold">{isCV ? dataset.profile?.format ?? 'Unavailable' : dataset.featureCount ?? 'Unavailable'}</dd></div>
            <div><dt className="text-xs text-slate-500">Findings</dt><dd><button type="button" className="text-link" onClick={() => navigate(`/leakage-analysis/${dataset.id}`)}>{findingTotal !== null ? findingTotal.toLocaleString() : 'View'} findings</button></dd></div>
            <div><dt className="text-xs text-slate-500">Last scan</dt><dd className="font-medium">{dataset.lastAnalysis != null ? formatDateTime(dataset.lastAnalysis) : 'Not scanned'}</dd></div>
          </dl>

          {/* Tabular vs CV Sample Preview Cards */}
          {isCV ? (
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs">
              <h3 className="text-sm font-semibold text-slate-900 mb-2">Image ZIP Profile</h3>
              <p className="text-xs text-slate-500 mb-4">
                Basic archive and sampled image-dimension metadata returned by the backend profiler.
                This is not label, patient, or duplicate analysis.
              </p>
              {dataset.profile?.error && (
                <p role="alert" className="mb-4 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-800">
                  The backend returned a profile error: {dataset.profile.error}
                </p>
              )}
              <dl className="grid grid-cols-1 gap-3 sm:grid-cols-2">
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Images in ZIP</dt>
                  <dd className="mt-1 font-mono text-sm text-slate-900">
                    {dataset.profile?.imageCount?.toLocaleString() ?? '—'}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Image format</dt>
                  <dd className="mt-1 font-mono text-sm text-slate-900">
                    {dataset.profile?.format ?? '—'}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Sampled width range</dt>
                  <dd className="mt-1 font-mono text-sm text-slate-900">
                    {formatDimensionRange(dataset.profile?.widthMin, dataset.profile?.widthMax)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Sampled height range</dt>
                  <dd className="mt-1 font-mono text-sm text-slate-900">
                    {formatDimensionRange(dataset.profile?.heightMin, dataset.profile?.heightMax)}
                  </dd>
                </div>
                <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                  <dt className="text-xs text-slate-500">Images sampled for dimensions</dt>
                  <dd className="mt-1 font-mono text-sm text-slate-900">
                    {dataset.profile?.sampledImages?.toLocaleString() ?? '—'}
                  </dd>
                </div>
              </dl>
              {!dataset.profile && (
                <p className="mt-4 text-xs text-slate-500">
                  No image profile metadata was returned for this dataset.
                </p>
              )}
              </div>
          ) : (
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-xs">
              <div className="flex items-center justify-between mb-3">
                <h3 className="text-sm font-semibold text-slate-900">Data preview · up to 6 sample rows</h3>
                <span className="text-[11px] font-mono text-slate-500">
                  {dataset.columns?.length ?? dataset.featureCount ?? '—'} columns
                </span>
              </div>

              <TableRegion label="Dataset preview" className="data-preview-table border border-slate-200 rounded-lg">
                <table className="w-full text-left text-sm">
                  <thead className="sticky top-0 bg-slate-50 text-slate-600">
                    <tr>
                      <th scope="col">Row</th>
                      {dataset.columns?.map((col) => (
                        <th key={col.name} className="px-3 py-2.5 whitespace-nowrap">
                          {col.name}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {dataset.previewRows?.slice(0, 6).map((row, idx) => (
                      <tr key={idx} className="hover:bg-slate-50/80"><th scope="row">{idx + 1}</th>
                        {dataset.columns?.map((col) => (
                          <td key={col.name} className="max-w-[240px] px-3 py-2 text-slate-700 whitespace-normal break-words">
                            {row[col.name] == null ? <span className='text-slate-500'>Missing</span> : String(row[col.name])}
                          </td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </TableRegion>
            </div>
          )}
        </div>
      )}

      {/* Tab 2: Profile */}
      {activeTab === 'profile' && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                {isCV ? 'Image ZIP Profile' : 'Column profile'}
              </h3>
              <p className="text-xs text-slate-500">
                {isCV
                  ? 'The current ZIP profiler does not extract annotations, classes, or patient identifiers.'
                  : 'Profiled column names, types, missing values, and unique-value counts from the uploaded file.'}
              </p>
            </div>
            <span className="text-xs font-mono text-slate-500">Backend profile fields</span>
          </div>

          {isCV ? (
            <p className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
              Image archive counts and sampled dimensions, when available, are shown in the Overview.
              No annotation or label analysis is returned by this upload profiler.
            </p>
          ) : (
            <>
              <div className="flex flex-wrap justify-end gap-2">
                <button
                  type="button"
                  onClick={() => navigate(`/distribution-analysis?datasetId=${encodeURIComponent(dataset.id)}`)}
                  className="rounded-lg border border-slate-300 px-3 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Compare configured partitions
                </button>
                <button
                  type="button"
                  onClick={() => void refreshProfile()}
                  disabled={refreshingProfile}
                  className="rounded-lg bg-blue-700 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-800 disabled:opacity-50 button-primary"
                >
                  {refreshingProfile ? 'Profiling…' : 'Refresh detailed profile'}
                </button>
              </div>
              <FeatureProfiles dataset={dataset} />
            </>
          )}
        </div>
      )}

      {/* Tab 3: Integrity */}
      {activeTab === 'integrity' && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">Findings</h3>
              <p className="text-xs text-slate-500">
                Findings are filtered and paginated by the backend. Counts summarize persisted records, not detector execution coverage.
              </p>
            </div>
            <button
              onClick={() => navigate(`/leakage-analysis/${dataset.id}`)}
              className="px-3 py-1.5 text-xs font-semibold rounded bg-blue-700 hover:bg-blue-800 text-white transition-colors shadow-xs button-primary"
            >
              Open Leakage Workspace
            </button>
          </div>
          <PersistedFindingsBrowser datasetId={dataset.id} />
        </div>
      )}

      {/* Tab 4: Distribution & Splits */}
      {activeTab === 'distribution' && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
          <h3 className="text-sm font-semibold text-slate-900">Distribution &amp; Split Information</h3>
          <button
            type="button"
            onClick={() => navigate(`/distribution-analysis?datasetId=${encodeURIComponent(dataset.id)}`)}
            className="rounded-lg bg-blue-700 px-3 py-2 text-xs font-semibold text-white hover:bg-blue-800 button-primary"
          >
            Analyze configured partitions
          </button>
          {dataset.profile?.splitColumn && dataset.profile.splitRowCounts ? (
            <SplitDistribution scope="Observed partition rows" column={dataset.profile.splitColumn} counts={dataset.profile.splitRowCounts} />
          ) : (
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 text-xs text-slate-600">
              Split counts are unavailable. Run analysis with an explicit split column to persist its observed row counts. No distribution-shift detector is implemented here.
            </div>
          )}
        </div>
      )}

      {/* Tab 5: History */}
      {activeTab === 'history' && (
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-3 shadow-xs">
          <h3 className="text-sm font-semibold text-slate-900">Persisted dataset history</h3>
          <DatasetHistoryTimeline datasetId={dataset.id} />
        </div>
      )}
    </div>
  );
};
