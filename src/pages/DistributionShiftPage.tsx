import { WorkspaceViews } from '../components/common/WorkspaceViews';
import React, { useState, useEffect, useRef } from 'react';
import {
  GitCompare,
  AlertTriangle,
  Info,
  CheckCircle2,
  TrendingUp,
  Sliders,
  Layers,
  BarChart2,
} from 'lucide-react';
import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer
} from 'recharts';
import {
  createDistributionComparison, getDatasets, getDistributionComparisonHistory,
  mapDistributionComparisonRecord, type DistributionComparisonRecord,
} from '../services/api';
import { formatDateTime, shortIdentifier } from '../components/common/ListPagination';
import { Dataset } from '../types';
import { DistributionShift } from '../types';
import { StatusBadge } from '../components/common/StatusBadge';
import { CardSkeleton } from '../components/common/LoadingSkeleton';
import { LatestRequestGeneration, settleLatestRequest } from './latestRequest';

export const DistributionComparisonControls: React.FC<{
  datasets: Dataset[];
  referenceId: string;
  comparisonId: string;
  isComparing: boolean;
  onReferenceChange: (value: string) => void;
  onComparisonChange: (value: string) => void;
  onCompare: () => void;
}> = ({
  datasets,
  referenceId,
  comparisonId,
  isComparing,
  onReferenceChange,
  onComparisonChange,
  onCompare,
}) => (
  <section aria-label="Create distribution comparison" className="flex flex-wrap items-end gap-3 rounded-xl border border-slate-200 bg-white p-4 shadow-xs">
    <label className="min-w-56 flex-1 text-xs font-medium text-slate-700">
      Reference dataset
      <select aria-label="Reference dataset" value={referenceId}
        onChange={(event) => onReferenceChange(event.target.value)}
        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
        <option value="">Select a reference dataset</option>
        {datasets.map((dataset) => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
      </select>
    </label>
    <label className="min-w-56 flex-1 text-xs font-medium text-slate-700">
      Comparison dataset
      <select aria-label="Comparison dataset" value={comparisonId}
        onChange={(event) => onComparisonChange(event.target.value)}
        className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm">
        <option value="">Select a comparison dataset</option>
        {datasets.map((dataset) => <option key={dataset.id} value={dataset.id}>{dataset.name}</option>)}
      </select>
    </label>
    <button type="button"
      disabled={!referenceId || !comparisonId || referenceId === comparisonId || isComparing}
      onClick={onCompare}
      className="rounded-lg bg-blue-700 px-4 py-2 text-sm font-medium text-white disabled:cursor-not-allowed disabled:opacity-50">
      {isComparing ? 'Comparing…' : 'Compare datasets'}
    </button>
    <p className="basis-full text-xs text-slate-500">
      Comparisons use the selected datasets’ current registered source files. Missing or incompatible features remain unavailable.
    </p>
  </section>
);

export const DistributionShiftPage: React.FC = () => {
  const [shiftData, setShiftData] = useState<DistributionShift | null>(null);
  const [loading, setLoading] = useState(true);
  const [datasets, setDatasets] = useState<Dataset[]>([]);
  const [referenceId, setReferenceId] = useState('');
  const [comparisonId, setComparisonId] = useState('');
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [isComparing, setIsComparing] = useState(false);
  const [comparisonHistory, setComparisonHistory] = useState<DistributionComparisonRecord[]>([]);
  const [historySkip, setHistorySkip] = useState(0);
  const [historyLoading, setHistoryLoading] = useState(false);
  const historyGeneration = useRef(new LatestRequestGeneration());
  const comparisonGeneration = useRef(new LatestRequestGeneration());
  const historyLimit = 10;

  useEffect(() => {
    let active = true;
    async function load() {
      try {
        const ownedDatasets = await getDatasets();
        if (!active) return;
        setDatasets(ownedDatasets);
        setReferenceId((current) => current || ownedDatasets[0]?.id || '');
        setComparisonId((current) => current || ownedDatasets[1]?.id || ownedDatasets[0]?.id || '');
        const history = await getDistributionComparisonHistory({ limit: historyLimit });
        if (!active) return;
        setComparisonHistory(history);
        if (history[0]) setShiftData(mapDistributionComparisonRecord(history[0]));
      } finally {
        if (active) setLoading(false);
      }
    }
    void load().catch((loadError) => {
      if (active) {
        setErrorMessage(loadError instanceof Error ? loadError.message : 'Could not load distribution comparisons.');
      }
    });
    return () => {
      active = false;
      historyGeneration.current.invalidate();
      comparisonGeneration.current.invalidate();
    };
  }, []);

  async function loadHistoryPage(skip: number) {
    const generation = historyGeneration.current.begin();
    setHistoryLoading(true);
    try {
      const history = await getDistributionComparisonHistory({ skip, limit: historyLimit });
      if (!historyGeneration.current.isCurrent(generation)) return;
      setComparisonHistory(history);
      setHistorySkip(skip);
    } catch (loadError) {
      if (historyGeneration.current.isCurrent(generation)) {
        setErrorMessage(loadError instanceof Error ? loadError.message : 'Could not load comparison history.');
      }
    } finally {
      if (historyGeneration.current.isCurrent(generation)) setHistoryLoading(false);
    }
  }

  async function runComparison() {
    if (!referenceId || !comparisonId || referenceId === comparisonId || isComparing) return;
    const generation = comparisonGeneration.current.begin();
    const selectedReference = referenceId;
    const selectedComparison = comparisonId;
    setIsComparing(true);
    setErrorMessage(null);
    await settleLatestRequest(
      comparisonGeneration.current,
      generation,
      async () => {
        const created = await createDistributionComparison(selectedReference, selectedComparison);
        const history = await getDistributionComparisonHistory({ limit: historyLimit });
        return { created, history };
      },
      {
        onSuccess: ({ created, history }) => {
          setComparisonHistory([
            created,
            ...history.filter((item) => item.id !== created.id),
          ].slice(0, historyLimit));
          setHistorySkip(0);
          setShiftData(mapDistributionComparisonRecord(created));
        },
        onError: (comparisonError) => {
          setErrorMessage(comparisonError instanceof Error
            ? comparisonError.message : 'Could not compare datasets.');
        },
        onSettled: () => setIsComparing(false),
      }
    );
  }

  const comparisonControls = (
    <DistributionComparisonControls
      datasets={datasets}
      referenceId={referenceId}
      comparisonId={comparisonId}
      isComparing={isComparing}
      onReferenceChange={(value) => {
        comparisonGeneration.current.invalidate();
        setIsComparing(false);
        setReferenceId(value);
      }}
      onComparisonChange={(value) => {
        comparisonGeneration.current.invalidate();
        setIsComparing(false);
        setComparisonId(value);
      }}
      onCompare={() => void runComparison()}
    />
  );

  if (loading) {
    return (
      <div className="space-y-6">
        <CardSkeleton />
        <CardSkeleton />
      </div>
    );
  }

  if (!shiftData) {
    return (
      <div className="space-y-6">
        <h1 className="text-2xl font-bold text-slate-900">Distribution shift</h1>
        {errorMessage && <p role="alert" className="text-sm text-rose-700">{errorMessage}</p>}
        {comparisonControls}
      </div>
    );
  }

  // Class Balance Comparison Chart Data
  // PSI chart contains persisted numeric PSI values only.
  const featureData = shiftData.featureShifts.filter((f) => (
    f.metricKind === 'PSI' && typeof f.driftScore === 'number'
  )).map((f) => ({
    name: f.featureName,
    psi: f.driftScore as number
  }));
  const provenance = shiftData.provenance ?? {};
  const referencePopulationSize = provenance.reference_population_size;
  const comparisonPopulationSize = provenance.comparison_population_size;
  const referenceName = datasets.find((dataset) => dataset.id === shiftData.referenceDatasetId)?.name
    ?? shortIdentifier(shiftData.referenceDatasetId);
  const comparisonName = datasets.find((dataset) => dataset.id === shiftData.currentDatasetId)?.name
    ?? shortIdentifier(shiftData.currentDatasetId);

  return (
    <div className="space-y-6 animate-in fade-in duration-200">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div>
          <span className="text-xs font-mono text-blue-700 uppercase tracking-wider font-semibold">
            Recorded comparison
          </span>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 mt-1">
            Distribution Comparison
          </h1>
          <p className="text-xs text-slate-500 mt-1">
            Review the selected feature measurements. Missing, incompatible, unsupported, and insufficient metrics remain explicitly unavailable.
          </p>
        </div>

        <div className="flex items-center gap-2">
          <StatusBadge status={shiftData.shiftLevel} />
        </div>
      </div>

      {comparisonControls}
      {errorMessage && <p role="alert" className="rounded-lg border border-rose-200 bg-rose-50 p-3 text-sm text-rose-800">{errorMessage}</p>}

      <div className="p-5 rounded-xl border border-slate-200 bg-white flex flex-col md:flex-row md:items-center justify-between gap-4 shadow-xs">
        <div>
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-600">
            {shiftData.featureShifts.filter((feature) => feature.driftScore !== null).length.toLocaleString()} measured feature metrics
          </span>
          <h2 className="text-xl font-bold text-slate-900 mt-1">
            {shiftData.psiScore == null
              ? 'Numeric PSI: Not available'
              : `Mean numeric-column PSI: ${shiftData.psiScore.toFixed(3)}`}
          </h2>
          <p className="text-xs text-slate-600 mt-1 max-w-2xl leading-relaxed">
            Reference dataset <strong className="text-slate-900">{referenceName}</strong>
            {typeof referencePopulationSize === 'number' && ` (${referencePopulationSize.toLocaleString()} rows)`}
            {' '}versus comparison dataset <strong className="text-slate-900">{comparisonName}</strong>
            {typeof comparisonPopulationSize === 'number' && ` (${comparisonPopulationSize.toLocaleString()} rows)`}.
          </p>
        </div>

        <div className="flex items-center gap-4 shrink-0 bg-slate-50 p-3.5 rounded-lg border border-slate-200 text-xs">
          <div>
            <span className="text-slate-500 block text-[10px]">Wasserstein Dist</span>
                <span className="font-bold text-slate-800 tabular-nums">{shiftData.wassersteinDistance == null ? 'Not measured' : shiftData.wassersteinDistance.toFixed(3)}</span>
          </div>
          <div className="w-px h-8 bg-slate-200" />
          <div>
            <span className="text-slate-500 block text-[10px]">OOD Outlier Rate</span>
            <span className="font-bold text-slate-700 tabular-nums">{shiftData.oodRate == null ? 'Not measured' : `${shiftData.oodRate}%`}</span>
          </div>
        </div>
      </div>

      <details className="rounded-lg border border-slate-200 bg-white p-4 text-xs text-slate-600">
        <summary className="cursor-pointer font-medium text-slate-800">Source and measurement provenance</summary>
        <p className="mt-2">
          {provenance.status === 'verified_when_measured'
            ? 'Both registered source hashes were verified before and after analysis.'
            : 'This historical comparison has no captured source-hash provenance.'}
        </p>
        {typeof provenance.reference_source_sha256 === 'string'
          && <p className="mt-1 break-all">Reference SHA-256: {provenance.reference_source_sha256}</p>}
        {typeof provenance.comparison_source_sha256 === 'string'
          && <p className="mt-1 break-all">Comparison SHA-256: {provenance.comparison_source_sha256}</p>}
        <p className="mt-1">Numeric PSI uses pooled empirical-quantile bins with proportion smoothing; categorical delta is total variation.</p>
      </details>

      {/* Mandatory Explanation Box */}
      <div className="p-4 rounded-xl border border-slate-200 bg-slate-50/80 flex items-start gap-2.5 text-xs text-slate-600 shadow-xs">
        <Info className="w-4 h-4 text-blue-700 shrink-0 mt-0.5" />
        <p className="leading-relaxed">
          <strong className="text-slate-800">Interpretation Guidance:</strong>{' '}
            PSI and categorical total-variation measurements are descriptive. Distribution shift does not establish leakage, causality, concept drift, model degradation, or production failure. A zero score is not a leakage-free certification.
        </p>
      </div>

      <WorkspaceViews label="Comparison views" views={[
{title: "Charts", content: <>
      {/* Comparison Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* Chart 1: Feature Shift Scores (PSI) */}
        <div className="bg-white border border-slate-200 rounded-xl p-5 space-y-4 shadow-xs">
          <div className="flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold text-slate-900">
                Numeric Feature PSI
              </h3>
              <p className="text-xs text-slate-500">
                Persisted numeric PSI by column. No threshold classification is configured.
              </p>
            </div>
            <span className="text-xs font-mono text-slate-500">Configured per metric type</span>
          </div>

          {featureData.length === 0 ? (
            <div className="h-64 flex items-center justify-center text-sm text-slate-500">
              No persisted numeric PSI values are available.
            </div>
          ) : <div className="h-64 w-full">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={featureData} margin={{ top: 10, right: 10, left: -20, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="name" stroke="#64748b" fontSize={11} angle={-20} textAnchor="end" />
                <YAxis stroke="#64748b" fontSize={11} domain={[0, 'auto']} />
                <Tooltip
                  contentStyle={{ backgroundColor: '#ffffff', borderColor: '#e2e8f0', color: '#0f172a', borderRadius: '8px', fontSize: '12px', boxShadow: '0 4px 6px -1px rgb(0 0 0 / 0.1)' }}
                />
                <Bar dataKey="psi" fill="#0f766e" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>}
        </div>

      </div>

</>},
{title: "Feature measurements", content: <>
      {/* Feature Breakdown Table */}
      <div className="bg-white border border-slate-200 rounded-xl overflow-hidden shadow-xs">
        <div className="p-4 border-b border-slate-200 flex items-center justify-between">
          <h3 className="text-xs font-semibold text-slate-700 uppercase tracking-wider">
            Persisted Feature Distribution Metrics
          </h3>
          <span className="text-xs text-slate-500 font-mono">{shiftData.featureShifts.length} columns</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-slate-50 text-slate-500 font-mono uppercase tracking-wider border-b border-slate-200">
              <tr>
                <th className="px-5 py-3 font-semibold">Feature</th>
                <th className="px-5 py-3 font-semibold">Persisted Metric</th>
                <th className="px-5 py-3 font-semibold">Configured threshold</th>
                <th className="px-5 py-3 font-semibold">Measurement</th>
                <th className="px-5 py-3 font-semibold text-right">Interpretation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {shiftData.featureShifts.map((f) => (
                <tr key={f.featureName} className="hover:bg-slate-50/80">
                  <td className="px-5 py-3 font-mono font-semibold text-slate-900">
                    {f.featureName}
                  </td>
                  <td className="px-5 py-3 font-mono tabular-nums font-bold text-slate-800">
                    {f.driftScore === null ? 'Not measured' : `${f.metricKind}: ${f.driftScore.toFixed(3)}`}
                  </td>
                  <td className="px-5 py-3 font-mono tabular-nums text-slate-500">
                    {f.threshold == null ? 'Not configured' : f.threshold.toFixed(2)}
                  </td>
                  <td className="px-5 py-3 whitespace-nowrap">
                    <StatusBadge status={f.status} size="sm" />
                  </td>
                  <td className="px-5 py-3 text-right text-slate-600 text-[11px]">
                    {f.reason ?? (shiftData.provenance?.status === 'historical_provenance_unavailable'
                      ? 'Historical source hashes were not captured.'
                      : 'Descriptive comparison only; no threshold classification is configured.')}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
</>},
{title: "History", content: <>
      <section className="intelligence-panel overflow-hidden" aria-label="Persisted distribution comparisons">
        <div className="border-b border-slate-200 px-4 py-3">
          <h2 className="text-sm font-semibold text-slate-900">Comparison history</h2>
          <p className="mt-1 text-xs text-slate-600">Recorded comparisons for datasets owned by this account. Selecting one opens its persisted metrics.</p>
        </div>
        {comparisonHistory.length === 0 ? (
          <p className="p-4 text-sm text-slate-600">No comparisons on this page.</p>
        ) : (
          <ul className="divide-y divide-slate-100">
            {comparisonHistory.map((item) => (
              <li key={item.id}>
                <button
                  type="button"
                  aria-current={shiftData.id === item.id ? 'true' : undefined}
                  onClick={() => setShiftData(mapDistributionComparisonRecord(item))}
                  className="flex w-full flex-wrap items-center justify-between gap-3 px-4 py-3 text-left hover:bg-slate-50 focus-visible:outline focus-visible:outline-2 focus-visible:outline-blue-600"
                >
                  <span className="min-w-0">
                    <span className="block truncate text-sm font-medium text-slate-900">
                    {(datasets.find((dataset) => dataset.id === item.referenceDatasetId)?.name ?? shortIdentifier(item.referenceDatasetId))}
                      {' → '}
                      {(datasets.find((dataset) => dataset.id === item.comparisonDatasetId)?.name ?? shortIdentifier(item.comparisonDatasetId))}
                    </span>
                    <span className="mt-0.5 block text-xs text-slate-500">
                      {formatDateTime(item.createdAt)} · {Object.keys(item.metrics).length} recorded features
                    </span>
                  </span>
                  <span className="text-xs font-medium text-slate-600">Open comparison</span>
                </button>
              </li>
            ))}
          </ul>
        )}
        <div className="flex items-center justify-between border-t border-slate-200 px-4 py-3">
            <span className="text-xs text-slate-500">
            {comparisonHistory.length === 0 ? 'No recorded comparisons' : `${historySkip + 1}–${historySkip + comparisonHistory.length} · newest first`}
          </span>
          <div className="flex gap-2">
            <button type="button" className="button-secondary text-xs" disabled={historySkip === 0 || historyLoading} onClick={() => void loadHistoryPage(Math.max(0, historySkip - historyLimit))}>Previous</button>
            <button type="button" className="button-secondary text-xs" disabled={comparisonHistory.length < historyLimit || historyLoading} onClick={() => void loadHistoryPage(historySkip + historyLimit)}>{historyLoading ? 'Loading…' : 'Next'}</button>
          </div>
        </div>
      </section>
</>}]}/>
    </div>
  );
};
