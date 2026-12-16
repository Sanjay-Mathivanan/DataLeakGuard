import { CountBars, CountStack, detectorRows, findingStatusRows } from '../common/IntelligenceCharts';
import React, { useEffect, useState } from 'react';
import { DatasetFindingPage } from '../../types';
import { getFindingsPage } from '../../services/api';
import { Link } from 'react-router-dom';
import { getFindingTypeLabel } from '../../services/api';
import { FindingEvidencePanel } from './FindingEvidencePanel';
import { formatDateTime } from '../common/ListPagination';
import { SeverityBadge } from '../common/SeverityBadge';
import { StatusBadge } from '../common/StatusBadge';
import { TableSkeleton } from '../common/LoadingSkeleton';

const detectorOptions = [
  ['exact_duplicate', 'Exact duplicate detection'],
  ['entity_overlap', 'Entity overlap detection'],
  ['target_leakage', 'Target leakage detection'],
  ['temporal_leakage', 'Temporal leakage detection'],
  ['train_test_contamination', 'Train/test contamination detection'],
];

export const PersistedFindingsBrowser: React.FC<{ datasetId: string; initialType?: string; initialStatus?: string }> = ({ datasetId, initialType, initialStatus }) => {
  return <FindingsWorkspace key={JSON.stringify([datasetId, initialType, initialStatus])} datasetId={datasetId} initialType={initialType} initialStatus={initialStatus} />;
};

const FindingsWorkspace: React.FC<{ datasetId: string; initialType?: string; initialStatus?: string }> = ({ datasetId, initialType, initialStatus }) => {
  const [page, setPage] = useState<DatasetFindingPage | null>(null);
  const [selection, setSelection] = useState('');
  const [search, setSearch] = useState('');
  const [findingType, setFindingType] = useState(initialType ?? '');
  const [severity, setSeverity] = useState('');
  const [status, setStatus] = useState(initialStatus ?? '');
  const [limit, setLimit] = useState(25);
  const [skip, setSkip] = useState(0);
  const [loading, setLoading] = useState(true);
  const [loadError, setLoadError] = useState('');

  useEffect(() => {
    let active = true;
    setLoading(true);
    setLoadError('');
    const timer = window.setTimeout(() => {
      getFindingsPage(datasetId, {
        skip,
        limit,
        search,
        findingType: findingType || undefined,
        severity: severity || undefined,
        status: status || undefined,
      }).then((result) => {
        if (active) setPage(result);
      }).catch((error: unknown) => {
        if (active) {
          setLoadError(error instanceof Error ? error.message : 'Findings could not be loaded.');
          setPage(null);
        }
      }).finally(() => {
        if (active) setLoading(false);
      });
    }, search ? 250 : 0);
    return () => {
      active = false;
      window.clearTimeout(timer);
    };
  }, [datasetId, skip, limit, search, findingType, severity, status]);

  const updateFilter = (update: () => void) => {
    setSkip(0);
    update();
  };
  const summary = page?.datasetSummary;
  const statusRows = summary && findingStatusRows(summary);
  const matching = page?.matchingSummary;
  const pageStart = page && page.total > 0 ? page.skip + 1 : 0;
  const pageEnd = page ? Math.min(page.skip + page.items.length, page.total) : 0;
  const selected = page?.items.find((item) => item.id === selection) ?? page?.items[0];

  return (
    <div className="space-y-4">
      {summary && matching && (
        <section aria-label="Finding summary" className="space-y-2">
          <div>
            <h3 className="text-xs font-semibold text-slate-800">Dataset-wide totals</h3>
            <p className="text-[10px] text-slate-500">All persisted findings for this dataset, independent of filters.</p>
          </div>
          <div className="intelligence-grid">
            {summary.total > 0 && <CountBars title="Detector categories" rows={detectorRows(summary.detectorCounts)} selected={findingType} onSelect={key => updateFilter(() => setFindingType(findingType === key ? '' : key))} />}
            {summary.total > 0 && <div className="space-y-4">{statusRows && <CountStack title="Finding status" rows={statusRows} semanticStatus />}
            <CountStack title="Severity" rows={[{label:'Low',count:summary.low},{label:'Medium',count:summary.medium},{label:'High',count:summary.high},{label:'Other severity',count:summary.otherSeverity}]} /></div>}
          </div>
          <div className="flex flex-wrap items-center gap-x-3 gap-y-1 text-[10px] text-slate-500">
            <span>Filtered matches: <strong className="text-slate-800">{matching.total.toLocaleString()}</strong></span>
            <span>Open: {matching.open.toLocaleString()}</span>
            <span>Resolved: {matching.resolved.toLocaleString()}</span>
            <span>Low / medium / high: {matching.low.toLocaleString()} / {matching.medium.toLocaleString()} / {matching.high.toLocaleString()}</span>
            {matching.otherSeverity > 0 && <span>Other severity: {matching.otherSeverity.toLocaleString()}</span>}
          </div>
        </section>
      )}

      <section aria-label="Persisted finding filters" className="grid grid-cols-1 gap-2 rounded-xl border border-slate-200 bg-white p-3 sm:grid-cols-2 xl:grid-cols-5">
        <label className="sm:col-span-2 xl:col-span-1">
          <span className="sr-only">Search findings across all matching records</span>
          <input
            type="search"
            value={search}
            onChange={(event) => updateFilter(() => setSearch(event.target.value))}
            placeholder="Search ID, detector, description, evidence…"
            className="w-full rounded-md border border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-800"
          />
        </label>
        <label>
          <span className="sr-only">Filter by detector type</span>
          <select
            value={findingType}
            onChange={(event) => updateFilter(() => setFindingType(event.target.value))}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-2 text-xs"
          >
            <option value="">All detector types</option>
            {detectorOptions.map(([value, label]) => <option key={value} value={value}>{label}</option>)}
            <option value="other">Other / unknown detector</option>
          </select>
        </label>
        <label>
          <span className="sr-only">Filter by severity</span>
          <select
            value={severity}
            onChange={(event) => updateFilter(() => setSeverity(event.target.value))}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-2 text-xs"
          >
            <option value="">All severities</option>
            <option value="low">Low</option>
            <option value="medium">Medium</option>
            <option value="high">High</option>
            <option value="critical">Critical</option>
            <option value="other">Other / unclassified</option>
          </select>
        </label>
        <label>
          <span className="sr-only">Filter by status</span>
          <select
            value={status}
            onChange={(event) => updateFilter(() => setStatus(event.target.value))}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-2 text-xs"
          >
            <option value="">All statuses</option>
            <option value="open">Open</option>
            <option value="under_review">Under review</option>
            <option value="resolved">Resolved</option>
            <option value="false_positive">False positive</option>
          </select>
        </label>
        <label>
          <span className="sr-only">Findings per page</span>
          <select
            value={limit}
            onChange={(event) => {
              setSkip(0);
              setLimit(Number(event.target.value));
            }}
            className="w-full rounded-md border border-slate-300 bg-white px-2 py-2 text-xs"
          >
            {[10, 25, 50, 100].map((size) => <option key={size} value={size}>{size} per page</option>)}
          </select>
        </label>
      </section>

      {loading ? (
        <div role="status" aria-label="Loading findings">
          <TableSkeleton rows={4} />
        </div>
      ) : loadError ? (
        <p role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-4 text-xs text-rose-800">
          Unable to display persisted findings: {loadError}
        </p>
      ) : page ? (
        <>
          {page.total === 0 ? (
            <p className="rounded-lg border border-slate-200 bg-white p-4 text-xs text-slate-600">
              {summary?.total === 0
                ? 'No persisted findings are available. This does not establish that every detector has run.'
                : 'No persisted findings match the selected search and filters.'}
            </p>
          ) : (
            <div className="data-investigation">
              <section className="workspace-surface min-w-0" aria-label="Findings on this page">
                <ul className="divide-y divide-slate-200">
                  {page.items.map((item) => <li key={item.id}>
                    <button type="button" className="data-finding-row" aria-pressed={item.id === selected?.id} onClick={() => setSelection(item.id)}>
                      <span className="flex flex-wrap items-center justify-between gap-2"><strong>{getFindingTypeLabel(item.findingType)}</strong><SeverityBadge severity={item.severity} size="sm" /></span>
                      <span className="line-clamp-2 text-slate-700">{item.description}</span>
                      <span className="flex flex-wrap items-center justify-between gap-2"><StatusBadge status={item.status} size="sm" /><time className="text-slate-600">{formatDateTime(item.createdAt)}</time></span>
                    </button>
                  </li>)}
                </ul>
              </section>
              {selected && <aside className="workspace-surface data-finding-detail" aria-label="Selected finding">
                <FindingEvidencePanel key={selected.id} finding={selected} />
                {selected.status === 'open' && <Link className="button-secondary mt-4" to={`/repair/${datasetId}`}>Open dataset repair</Link>}
              </aside>}
            </div>
          )}
          <nav aria-label="Findings pagination" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-slate-200 bg-white px-3 py-2">
            <p className="text-xs text-slate-600">
              Showing {pageStart.toLocaleString()}–{pageEnd.toLocaleString()} of {page.total.toLocaleString()} matching findings
            </p>
            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => setSkip(Math.max(0, skip - limit))}
                disabled={skip === 0 || loading}
                className="rounded border border-slate-300 px-3 py-1.5 text-xs disabled:opacity-40"
              >
                Previous
              </button>
              <span className="text-[11px] text-slate-500">
                Page {page.total === 0 ? 0 : Math.floor(skip / limit) + 1} of {page.total === 0 ? 0 : Math.ceil(page.total / limit)}
              </span>
              <button
                type="button"
                onClick={() => setSkip(skip + limit)}
                disabled={skip + limit >= page.total || loading}
                className="rounded border border-slate-300 px-3 py-1.5 text-xs disabled:opacity-40"
              >
                Next
              </button>
            </div>
          </nav>
        </>
      ) : null}
    </div>
  );
};
