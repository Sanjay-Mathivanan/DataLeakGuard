import { useEffect, useId, useRef, useState, type KeyboardEvent } from 'react';
import { Link } from 'react-router-dom';
import { ArrowRight, ArrowUpRight, Check, ChevronDown, Database, ScanLine, Search, ShieldCheck, Wrench } from 'lucide-react';
import { getAccountHistory, getDashboardSummary, getDatasetById, getFindingsPage, getModels } from '../services/api';
import type { DashboardSummary } from '../services/api';
import type { Dataset, FindingCounts, Model } from '../types';
import { CountBars, detectorRows, findingStatusRows, SplitDistribution, StatusDonut } from '../components/common/IntelligenceCharts';
import { formatDateTime } from '../components/common/ListPagination';

const readable = (value: unknown) => String(value ?? 'Not reported').replaceAll('_', ' ').toLowerCase().replace(/^./, (letter) => letter.toUpperCase());

export function workspaceMetrics(summary: DashboardSummary) {
  return [
    ['Datasets', summary.datasetCount],
    ['Persisted findings', summary.findingCount],
    ['Open findings', summary.openFindingCount],
    ['Registered models', summary.models.available ? summary.models.count : undefined],
  ] as const;
}

function RecentDatasetPicker({ datasets, value, onChange }: { datasets: DashboardSummary['recentDatasets']; value: string; onChange: (id: string) => void }) {
  const id = useId();
  const root = useRef<HTMLDivElement>(null);
  const [open, setOpen] = useState(false);
  const [query, setQuery] = useState('');
  const [active, setActive] = useState(0);
  const selected = datasets.find((dataset) => dataset.id === value);
  const filtered = datasets.filter((dataset) => `${dataset.name} ${dataset.id}`.toLowerCase().includes(query.trim().toLowerCase()));
  useEffect(() => {
    const outside = (event: PointerEvent) => { if (!root.current?.contains(event.target as Node)) setOpen(false); };
    document.addEventListener('pointerdown', outside);
    return () => document.removeEventListener('pointerdown', outside);
  }, []);
  const choose = (dataset: DashboardSummary['recentDatasets'][number]) => {
    if (dataset.id !== value) onChange(dataset.id);
    setQuery(dataset.name);
    setOpen(false);
  };
  const onKeyDown = (event: KeyboardEvent<HTMLInputElement>) => {
    if (event.key === 'ArrowDown' || event.key === 'ArrowUp') {
      event.preventDefault();
      setOpen(true);
      setActive((index) => Math.max(0, Math.min(filtered.length - 1, index + (event.key === 'ArrowDown' ? 1 : -1))));
    } else if (event.key === 'Enter' && open && filtered[active]) {
      event.preventDefault();
      choose(filtered[active]);
    } else if (event.key === 'Escape') {
      setOpen(false);
      setQuery(selected?.name ?? '');
    }
  };
  return <div className="dataset-picker" ref={root}>
    <label htmlFor={`${id}-input`}>Recent datasets</label>
    <div className="dataset-picker-control">
      <Search size={16} aria-hidden="true" />
      <input id={`${id}-input`} role="combobox" aria-autocomplete="list" aria-expanded={open} aria-controls={`${id}-list`} aria-activedescendant={open && filtered[active] ? `${id}-option-${active}` : undefined}
        value={open ? query : selected?.name ?? ''} title={selected?.name} placeholder="Search recent datasets" autoComplete="off" spellCheck={false}
        onBlur={() => setOpen(false)}
        onFocus={() => { setQuery(''); setOpen(true); setActive(0); }}
        onChange={(event) => { setQuery(event.target.value); setOpen(true); setActive(0); }}
        onKeyDown={onKeyDown} />
      <ChevronDown size={15} aria-hidden="true" />
    </div>
    {open && <ul id={`${id}-list`} role="listbox" className="dataset-picker-menu">
      {filtered.length ? filtered.map((dataset, index) => <li key={dataset.id} id={`${id}-option-${index}`} role="option" aria-selected={dataset.id === value} className={index === active ? 'is-highlighted' : ''}
        onPointerMove={() => setActive(index)} onMouseDown={(event) => event.preventDefault()} onClick={() => choose(dataset)}>
          <span className="dataset-option-mark">{dataset.id === value ? <Check size={15} aria-hidden="true" /> : <Database size={15} aria-hidden="true" />}</span>
          <span className="dataset-option-copy"><strong title={dataset.name}>{dataset.name}</strong><small>{dataset.lastAnalysis ? `Analyzed ${formatDateTime(dataset.lastAnalysis)}` : `ID · ${dataset.id.slice(0, 8)}`}</small></span>
          {dataset.id === value && <span className="sr-only">Selected</span>}
      </li>) : <li className="dataset-picker-empty">No matching recent datasets</li>}
    </ul>}
  </div>;
}

export function DashboardPage() {
  const [summary, setSummary] = useState<DashboardSummary>();
  const [error, setError] = useState('');
  const [datasetId, setDatasetId] = useState('');
  const [findings, setFindings] = useState<{ id: string; counts: FindingCounts }>();
  const [profile, setProfile] = useState<{ id: string; dataset: Dataset }>();
  const [scopeErrors, setScopeErrors] = useState({ findings: false, profile: false });
  const [models, setModels] = useState<Model[]>();
  const [events, setEvents] = useState<Awaited<ReturnType<typeof getAccountHistory>>>();
  const [modelError, setModelError] = useState(false);
  const [activityError, setActivityError] = useState(false);

  useEffect(() => {
    let active = true;
    getDashboardSummary()
      .then((value) => { if (active) { setSummary(value); setDatasetId((current) => current || value.recentDatasets[0]?.id || ''); } })
      .catch(() => { if (active) setError('Workspace counts could not be loaded.'); });
    getModels().then((value) => { if (active) setModels(value); }).catch(() => { if (active) setModelError(true); });
    getAccountHistory(6).then((value) => { if (active) setEvents(value); }).catch(() => { if (active) setActivityError(true); });
    return () => { active = false; };
  }, []);

  useEffect(() => {
    if (!datasetId) return;
    let active = true;
    getFindingsPage(datasetId, { limit: 1 })
      .then((value) => { if (active) setFindings({ id: datasetId, counts: value.datasetSummary }); })
      .catch(() => { if (active) setScopeErrors((current) => ({ ...current, findings: true })); });
    getDatasetById(datasetId)
      .then((dataset) => {
        if (!active) return;
        if (dataset) setProfile({ id: datasetId, dataset });
        else setScopeErrors((current) => ({ ...current, profile: true }));
      })
      .catch(() => { if (active) setScopeErrors((current) => ({ ...current, profile: true })); });
    return () => { active = false; };
  }, [datasetId]);

  const counts = findings?.id === datasetId ? findings.counts : undefined;
  const bars = counts ? detectorRows(counts.detectorCounts) : [];
  const dataset = profile?.id === datasetId ? profile.dataset : undefined;
  const status = counts && findingStatusRows(counts);
  const selectedDataset = summary?.recentDatasets.find((item) => item.id === datasetId);
  const findingsPath = `/leakage-analysis/${datasetId}`;
  const entityNames = new Map([...summary?.recentDatasets ?? [], ...models ?? []].map((item) => [item.id, item.name]));

  return <div className="page-content dashboard-page">
    <header className="page-heading dashboard-heading">
      <div><span className="dashboard-eyebrow">Workspace overview</span><h1>Security overview</h1>
        <p>{summary?.latestAnalysisAt ? <>Latest recorded analysis <time dateTime={summary.latestAnalysisAt}>{formatDateTime(summary.latestAnalysisAt)}</time></> : 'A concise view of your data and model security activity.'}</p></div>
      <Link to="/datasets" className="button-primary">Open datasets <ArrowUpRight size={16} aria-hidden="true" /></Link>
    </header>

    {summary ? <section className="dashboard-inventory" aria-label="Account-wide inventory">
      <div className="dashboard-inventory-label">Account-wide inventory</div>
      <dl className="intelligence-metrics">{workspaceMetrics(summary).map(([name, count]) =>
        <div key={name}><dt>{name}</dt><dd>{count?.toLocaleString() ?? 'Unavailable'}</dd></div>)}</dl>
      <p className="dashboard-scope-note"><strong>{summary.highOrCriticalFindingCount?.toLocaleString() ?? 'Unavailable'}</strong> high or critical findings <span>· all statuses</span></p>
    </section> : <p role={error ? 'alert' : 'status'}>{error || 'Loading workspace inventory…'}</p>}

    <section className="dashboard-dataset-toolbar" aria-label="Dataset analysis scope">
      <div><span className="dashboard-eyebrow">Dataset analysis</span><strong>{selectedDataset?.name ?? (datasetId ? 'Loading dataset…' : 'Select a dataset')}</strong></div>
      <div className="dashboard-dataset-tools">
        {summary?.recentDatasets.length ? <RecentDatasetPicker datasets={summary.recentDatasets} value={datasetId} onChange={(id) => {
          setFindings(undefined); setProfile(undefined); setScopeErrors({ findings: false, profile: false }); setDatasetId(id);
        }} /> : <span className="dataset-picker-empty">{summary ? 'No recent datasets' : 'Loading dataset list…'}</span>}
        <Link to="/datasets" className="text-link">All datasets <ArrowRight size={14} aria-hidden="true" /></Link>
      </div>
    </section>

    <div className="dashboard-intelligence">
      <section className="workspace-surface dashboard-chart-panel" aria-label="Dataset leakage analytics">
        <div className="section-heading"><div><span className="dashboard-eyebrow">Selected dataset · persisted findings</span><h2>Leakage by detector</h2></div>
          {datasetId && <Link to={findingsPath} className="text-link">Explore findings <ArrowRight size={14} aria-hidden="true" /></Link>}</div>
        {counts ? bars.some(({count}) => count > 0)
          ? <CountBars title="Finding count by detector" rows={bars} link={(key) => `${findingsPath}?findingType=${key}`} />
          : <p className="workspace-empty">{counts.total === 0 ? 'No persisted findings. This does not indicate scan coverage.' : 'No recorded counts for these detector categories.'}</p>
          : <p role={scopeErrors.findings ? 'alert' : 'status'}>{scopeErrors.findings ? 'Finding counts could not be loaded.' : datasetId ? 'Loading detector counts…' : 'Choose a dataset to view its findings.'}</p>}
      </section>

      <div className="dashboard-supporting">
        <section className="workspace-surface dashboard-support-panel">
          {counts && status ? <StatusDonut rows={status} /> : <><h2>Finding status</h2><p role={scopeErrors.findings ? 'alert' : 'status'}>{scopeErrors.findings ? 'Status counts unavailable.' : counts ? 'Finding status totals are inconsistent.' : 'Status summary appears when counts load.'}</p></>}
        </section>
        <section className="workspace-surface dashboard-support-panel">
          {dataset && Object.keys(dataset.profile?.splitRowCounts ?? {}).length
            ? <SplitDistribution scope="Observed partition rows" column={dataset.profile?.splitColumn} counts={dataset.profile?.splitRowCounts ?? {}} />
            : <><h2>Dataset partitions</h2><p role={scopeErrors.profile ? 'alert' : 'status'}>{scopeErrors.profile ? 'Partition profile could not be loaded.' : dataset ? 'No observed partition counts recorded.' : 'Partition data unavailable.'}</p></>}
        </section>
      </div>
    </div>

    <section className="dashboard-actions-panel workspace-surface" aria-label="Next actions">
      <div className="dashboard-action-intro"><span className="dashboard-eyebrow">Continue your work</span><h2>Next actions</h2></div>
      <nav className="dashboard-action-links" aria-label="Security actions">
        {datasetId ? <>
          <Link to={`${findingsPath}?status=open`}><ShieldCheck size={17} aria-hidden="true" /><span>Review open findings{counts ? <small>{counts.open.toLocaleString()} on selected dataset</small> : null}</span><ArrowRight size={15} aria-hidden="true" /></Link>
          <Link to={`/analysis-setup/${datasetId}`}><ScanLine size={17} aria-hidden="true" /><span>Scan dataset</span><ArrowRight size={15} aria-hidden="true" /></Link>
          <Link to={`/repair/${datasetId}`}><Wrench size={17} aria-hidden="true" /><span>Plan a repair</span><ArrowRight size={15} aria-hidden="true" /></Link>
        </> : <Link to="/datasets"><Database size={17} aria-hidden="true" /><span>Select a dataset</span><ArrowRight size={15} aria-hidden="true" /></Link>}
        <Link to="/model-integrity"><ShieldCheck size={17} aria-hidden="true" /><span>Verify a model</span><ArrowRight size={15} aria-hidden="true" /></Link>
      </nav>
    </section>

    <div className="dashboard-records workspace-surface">
      <section className="workspace-list-section">
        <div className="section-heading"><h2>Recent datasets</h2><Link to="/datasets" className="text-link">All datasets</Link></div>
        {summary?.recentDatasets.length ? <ul className="dashboard-recent-list">{summary.recentDatasets.slice(0, 4).map((item) =>
          <li key={item.id}><Link to={`/datasets/${item.id}`}><Database size={15} aria-hidden="true" /><span title={item.name}><strong>{item.name}</strong>{item.lastAnalysis && <small>Analyzed {formatDateTime(item.lastAnalysis)}</small>}</span><ArrowRight size={14} aria-hidden="true" /></Link></li>)}</ul>
          : <div className="state-empty"><p>{summary ? 'No datasets yet.' : error ? 'Dataset list unavailable.' : 'Loading recent datasets…'}</p><Link className="text-link" to="/datasets">Open datasets</Link></div>}
      </section>
      <section className="workspace-list-section">
        <div className="section-heading"><h2>Model file checks</h2><Link to="/model-integrity" className="text-link">Models</Link></div>
        {models?.length ? <ul className="dashboard-model-list">{models.slice(0, 4).map((model) =>
          <li key={model.id} className="dashboard-model-row"><span className="min-w-0"><strong>{model.name}</strong><small>{model.version} · {model.id.slice(0, 8)}</small></span><strong>{readable(model.artifactIntegrity)}</strong></li>)}</ul>
          : <p>{modelError ? 'Model checks unavailable.' : models ? 'No registered models.' : 'Loading models…'}</p>}
      </section>
      <section className="workspace-list-section">
        <div className="section-heading"><h2>Recent activity</h2><Link className="text-link" to="/account#activity">History</Link></div>
        {events?.length ? <ol className="dashboard-activity-list">{events.map((event, index) =>
          <li key={String(event.id ?? index)}><div><strong>{readable(event.eventType)}</strong><span>{readable(event.outcome)}</span></div>
            <p>{String(event.datasetName ?? event.modelName ?? entityNames.get(String(event.datasetId ?? event.modelArtifactId ?? '')) ?? '')}</p>
            <time>{formatDateTime(typeof event.createdAt === 'string' ? event.createdAt : undefined)}</time></li>)}</ol>
          : <p>{activityError ? 'Activity unavailable.' : events ? 'No recorded activity.' : 'Loading activity…'}</p>}
      </section>
    </div>
  </div>;
}
