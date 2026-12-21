import { chartTooltip, chartTooltipText } from '../components/common/chartPresentation';
import React from 'react';
import type { ModelEvaluation, ModelEvaluationComparison } from '../types';
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts';

function MetricComparisonChart({ name, baseline, corrected }: { name: string; baseline: number; corrected: number }) {
  const data = [{ run: 'Baseline', value: baseline }, { run: 'Post-remediation', value: corrected }];
  return <figure className="mt-3 h-28 min-w-0" aria-label={`${name} metric values`}>
    <figcaption className="sr-only">{name} recorded metric values for baseline and post-remediation evaluations</figcaption>
    <ResponsiveContainer width="100%" height="100%">
      <BarChart data={data} layout="vertical" margin={{ left: 8, right: 14, top: 2, bottom: 2 }}>
        <CartesianGrid stroke="var(--line)" strokeDasharray="3 3" />
        <XAxis type="number" tick={{ fill: 'var(--muted)', fontSize: 10 }} />
        <YAxis type="category" dataKey="run" width={96} tick={{ fill: 'var(--muted)', fontSize: 10 }} />
        <Tooltip contentStyle={chartTooltip} itemStyle={chartTooltipText} labelStyle={chartTooltipText} formatter={(value) => typeof value === 'number' ? value.toPrecision(5) : String(value)} />
        <Bar isAnimationActive={false} dataKey="value" fill="var(--chart-series-one)" radius={[0, 4, 4, 0]} />
      </BarChart>
    </ResponsiveContainer>
  </figure>;
}

type Props = {
  result: ModelEvaluationComparison | null;
  baseline: ModelEvaluation | undefined;
  corrected: ModelEvaluation | undefined;
  loading: boolean;
  error: string;
  onRetry: () => void;
};

function EvaluationEvidence({ label, evaluation }: { label: string; evaluation: ModelEvaluation | undefined }) {
  const metrics = evaluation?.metrics ?? {};
  const sampleCount = [
    metrics.evaluatedSamples,
    metrics.evaluated_samples,
    metrics.sampleCount,
    metrics.sample_count,
  ].find((value) => typeof value === 'number' && Number.isSafeInteger(value) && value >= 0);
  const values = Object.entries(metrics).filter(([, value]) => typeof value === 'number' && Number.isFinite(value));

  return (
    <section className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
      <h5 className="text-xs font-semibold">{label}</h5>
      {!evaluation ? <p className="mt-2 text-xs text-[var(--muted)]">Evaluation details unavailable.</p> : <>
        <p className="mt-2 text-xs text-[var(--muted)]">
          {typeof sampleCount === 'number' ? `${sampleCount.toLocaleString()} evaluated samples` : 'Sample count unavailable'}
          {' · '}{String(metrics.evidenceOrigin ?? 'Legacy / unspecified evidence origin')}
        </p>
        <dl className="mt-2 grid grid-cols-2 gap-2 text-xs sm:grid-cols-3">
          {values.map(([name, value]) => <div key={name} className="rounded border border-[var(--line)] p-2">
            <dt className="capitalize text-[var(--muted)]">{name.replaceAll('_', ' ')}</dt>
            <dd className="mt-1 font-mono tabular-nums">{Number(value).toLocaleString(undefined, { maximumFractionDigits: 6 })}</dd>
          </div>)}
        </dl>
      </>}
    </section>
  );
}

export function ModelEvaluationComparisonPanel({ result, baseline, corrected, loading, error, onRetry }: Props) {
  const comparison = result?.comparison;
  const compatibility = comparison?.compatibility;
  const comparable = compatibility?.status === 'COMPARABLE';

  return (
    <section aria-live="polite" className="space-y-4">
      {baseline || corrected ? <div className="grid gap-3 sm:grid-cols-2">
        <EvaluationEvidence label="Baseline evidence" evaluation={baseline} />
        <EvaluationEvidence label="Post-remediation evidence" evaluation={corrected} />
      </div> : null}

      {loading && <p role="status" className="rounded-lg border border-[var(--line)] p-3 text-xs">Comparing the selected evaluations…</p>}
      {error && <div role="alert" className="rounded-lg border border-red-300 bg-red-50 p-3 text-xs text-red-900">
        <p>{error}</p><button type="button" onClick={onRetry} className="mt-2 rounded border border-current px-3 py-1 font-semibold">Retry comparison</button>
      </div>}
      {!loading && !error && !result && <p className="rounded-lg border border-[var(--line)] p-3 text-xs text-[var(--muted)]">
        Select two completed evaluations, then compare to inspect their recorded evidence.
      </p>}

      {!loading && result && <div className="space-y-3 border-t border-[var(--line)] pt-4">
        <h4 className="text-sm font-semibold">Comparison result</h4>
        {!comparison && <p role="status" className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
          Comparison details are unavailable in this saved record. No compatibility or metric-delta claim is made.
        </p>}
        {comparison && !compatibility && <p role="status" className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
          Compatibility evidence is unavailable for this record. Metric deltas are withheld.
        </p>}
        {compatibility && !comparable && <section className="rounded-lg border border-amber-300 bg-amber-50 p-3 text-xs text-amber-900">
          <strong>Descriptive comparison only</strong>
          {compatibility.reasons.length > 0
            ? <ul className="mt-2 list-disc pl-5">{compatibility.reasons.map((reason, index) => <li key={index}>{reason}</li>)}</ul>
            : <p className="mt-2">The recorded compatibility evidence does not permit metric deltas.</p>}
          <p className="mt-2">Differences do not establish leakage causation or model improvement.</p>
        </section>}
        {comparable && comparison && <div className="space-y-3">
          <p className="text-xs text-emerald-800">The backend marked these evaluation scopes comparable. This comparison alone does not establish causation.</p>
          {Object.keys(comparison.metricDeltas ?? {}).length === 0
            ? <p className="text-xs text-[var(--muted)]">No metric deltas are available.</p>
            : <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
              {Object.entries(comparison.metricDeltas ?? {}).map(([metric, delta]) => {
                const before = comparison.baselineMetrics?.[metric];
                const after = comparison.correctedMetrics?.[metric];
                const points = comparison.percentagePointDifferences?.[metric];
                const percent = comparison.percentageChanges?.[metric];
                return <div key={metric} className="rounded-lg border border-[var(--line)] bg-[var(--surface)] p-3">
                  <h5 className="text-xs font-semibold capitalize">{metric.replaceAll('_', ' ')}</h5>
                  <p className="mt-1 font-mono text-lg tabular-nums">
                    {typeof delta === 'number' && Number.isFinite(delta) ? `${delta > 0 ? '+' : ''}${delta.toFixed(4)}` : 'Unavailable'}
                  </p>
                  {typeof points === 'number' && Number.isFinite(points) && <p className="text-xs">{points > 0 ? '+' : ''}{points.toFixed(2)} percentage points</p>}
                  {typeof points !== 'number' && typeof percent === 'number' && Number.isFinite(percent) && <p className="text-xs">{percent > 0 ? '+' : ''}{percent.toFixed(2)}%</p>}
                  <p className="mt-1 text-[10px] text-[var(--muted)]">
                    {typeof before === 'number' && Number.isFinite(before) ? before.toFixed(4) : 'Unavailable'}
                    {' → '}
                    {typeof after === 'number' && Number.isFinite(after) ? after.toFixed(4) : 'Unavailable'}
                    {' · '}{comparison.metricDirections?.[metric]?.replaceAll('_', ' ') ?? 'direction unavailable'}
                  </p>
                  {typeof before === 'number' && Number.isFinite(before)
                    && typeof after === 'number' && Number.isFinite(after)
                    && <MetricComparisonChart name={metric} baseline={before} corrected={after} />}
                </div>;
              })}
            </div>}
        </div>}
        <p className="text-[10px] text-[var(--muted)]">Recorded conclusion: {result.conclusion}. Treat it as descriptive unless compatibility evidence explicitly permits deltas.</p>
      </div>}
    </section>
  );
}
