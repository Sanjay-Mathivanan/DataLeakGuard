import { useEffect, useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { CountBars } from '../components/common/IntelligenceCharts';
import { getDatasets, getImpactAnalysis } from '../services/api';
import type { Dataset, ImpactAnalysis } from '../types';

const metricLabels: Record<string, string> = {
  findings_total: 'Persisted findings',
  findings_open: 'Open findings',
  findings_high_severity: 'High-severity findings',
  operations_total: 'Recorded repair operations',
  operations_completed: 'Completed repair operations',
  affected_rows: 'Rows reported as affected by operations',
};

export function operationalCounts(data: ImpactAnalysis) {
  const raw = data.recordedMetrics;
  if (raw) return Object.entries(raw)
    .filter(([, count]) => Number.isSafeInteger(count) && count >= 0)
    .map(([key, count]) => ({ key, label: metricLabels[key] ?? key.replaceAll('_', ' '), count }));
  // Compatibility for older callers that only have the legacy metric shape.
  const legacyLabels = [
    ['Findings', 'Persisted findings'],
    ['Open findings', 'Open findings'],
    ['High severity', 'High-severity findings'],
    ['Operations', 'Recorded operations'],
    ['Affected rows', 'Affected rows'],
  ];
  return legacyLabels.map(([key, label]) => {
    const count = data.metrics.find(metric => metric.metric === key)?.contaminated;
    return { key, label, count: typeof count === 'number' ? count : undefined };
  });
}

export function ImpactAnalysisPage() {
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [id, setId] = useState('');
  const [data, setData] = useState<ImpactAnalysis>();
  const [listLoading, setListLoading] = useState(true);
  const [loadingMetrics, setLoadingMetrics] = useState(false);
  const [listError, setListError] = useState('');
  const [error, setError] = useState('');

  useEffect(() => {
    let active = true;
    getDatasets().then(rows => {
      if (active) {
        setDatasets(rows);
        setId(rows[0]?.id ?? '');
      }
    }).catch(() => { if (active) setListError('Datasets could not be loaded.'); })
      .finally(() => { if (active) setListLoading(false); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!id) {
      setData(undefined);
      setLoadingMetrics(false);
      return;
    }
    let active = true;
    setData(undefined);
    setError('');
    setLoadingMetrics(true);
    getImpactAnalysis(id).then(result => {
      if (active) setData(result);
    }).catch((cause: unknown) => {
      if (active) setError(cause instanceof Error ? cause.message : 'Persisted impact counts could not be loaded.');
    }).finally(() => { if (active) setLoadingMetrics(false); });
    return () => { active = false; };
  }, [id]);

  const counts = useMemo(() => data ? operationalCounts(data) : [], [data]);
  const findings = counts.filter(item => ['findings_total', 'findings_open', 'findings_high_severity'].includes(item.key));
  const operations = counts.filter(item => ['operations_total', 'operations_completed'].includes(item.key));
  const affectedRows = counts.find(item => item.key === 'affected_rows');
  const missingMeasures = ['Resolved findings', 'Affected entities', 'Rows retained', 'Rows removed', 'Rows quarantined'];

  return <main className="page-content space-y-5">
    <header className="page-heading">
      <div><p className="text-xs font-semibold uppercase tracking-wider text-[var(--accent-ink)]">Operational evidence</p><h1>Impact analysis</h1><p>Persisted finding and repair counts for one owned dataset. These are not model-performance or causal-impact estimates.</p></div>
      <Link className="button-secondary" to="/reports">Open evidence reports</Link>
    </header>

    {listError ? <p role="alert" className="state-panel state-error">{listError}</p>
      : listLoading ? <p role="status">Loading datasets…</p>
        : !datasets.length ? <section className="state-panel">No datasets available. <Link className="text-link" to="/datasets">Open datasets</Link></section>
          : <label className="grid max-w-lg gap-1 text-sm">Dataset scope
            <select className="rounded-lg border border-[var(--line)] bg-[var(--surface)] px-3 py-2 text-[var(--ink)]" value={id} onChange={event => setId(event.target.value)}>
              {datasets.map(dataset => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
            </select>
          </label>}

    {error && <p role="alert" className="state-panel state-error">{error}</p>}
    {loadingMetrics && <p role="status">Loading persisted metric snapshot…</p>}
    {data && <>
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] pb-3 text-sm">
        <strong>{datasets.find(dataset => dataset.id === id)?.name ?? 'Selected dataset'}</strong>
        <Link className="text-xs text-[var(--accent-ink)] underline" to={`/datasets/${id}`}>Open dataset workspace · {id.slice(0, 8)}…</Link>
      </div>
      <div className="grid gap-4 lg:grid-cols-2">
        <CountBars title="Finding counts (recorded)" rows={findings.map(item => ({ key: item.key, label: item.label, count: item.count ?? 0 }))} />
        <CountBars title="Repair operations (recorded)" rows={operations.map(item => ({ key: item.key, label: item.label, count: item.count ?? 0 }))} />
      </div>
      <section className="rounded-xl border border-[var(--line)] bg-[var(--surface)] p-4">
        <h2 className="text-sm font-semibold">Rows reported as affected</h2>
        <p className="mt-1 text-xs text-slate-600">This is the persisted sum associated with repair operations, not a before/after comparison or a unique-row guarantee.</p>
        <strong className="mt-3 block text-3xl tabular-nums">{affectedRows?.count?.toLocaleString() ?? 'Not reported'}</strong>
      </section>
      <section className="rounded-xl border border-[var(--line)] bg-[var(--surface-soft)] p-4">
        <h2 className="text-sm font-semibold">Not provided by this metric contract</h2>
        <p className="mt-1 text-xs text-slate-600">The current API returns totals for findings, open/high findings, repair operations, completed operations, and affected rows. It does not provide compatible measures for:</p>
        <ul className="mt-2 flex flex-wrap gap-x-5 gap-y-1 text-xs text-slate-600">{missingMeasures.map(item => <li key={item}>{item}</li>)}</ul>
        <p className="mt-3 text-xs text-slate-600">No resolved/removed percentage, model improvement, or business savings is inferred.</p>
      </section>
    </>}
  </main>;
}
