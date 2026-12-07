import { Link } from 'react-router-dom';
import type { FindingCounts } from '../../types';

export const detectors = [
  ['exact_duplicate', 'Exact duplicates'], ['entity_overlap', 'Entity overlap'],
  ['target_leakage', 'Target leakage'], ['temporal_leakage', 'Temporal leakage'],
  ['train_test_contamination', 'Train/test contamination'],
] as const;
export type ChartCount = { label: string; count: number };
const validCount = (count: number) => Number.isSafeInteger(count) && count >= 0;

export function countAxis(counts: number[]): number[] {
  const max = counts.reduce((largest, count) => validCount(count) ? Math.max(largest, count) : largest, 0);
  if (max <= 4) return Array.from({ length: max + 1 }, (_, index) => index);
  const magnitude = 10 ** Math.floor(Math.log10(max / 4));
  const step = ([1, 2, 5, 10].find((value) => value * magnitude >= max / 4) ?? 10) * magnitude;
  return Array.from({ length: Math.ceil(max / step) + 1 }, (_, index) => index * step);
}
export function detectorRows(counts: Record<string, number>) {
  return detectors.map(([key, label]) => ({ key, label, count: Number.isFinite(counts[key]) ? Math.max(0, counts[key]) : 0 }));
}
export function findingStatusRows(summary: FindingCounts): ChartCount[] | null {
  if (![summary.total, summary.open, summary.resolved].every((value) => Number.isFinite(value) && value >= 0)) return null;
  const other = summary.total - summary.open - summary.resolved;
  if (other < 0) return null;
  return [{ label: 'Open', count: summary.open }, { label: 'Resolved', count: summary.resolved }, ...(other ? [{ label: 'Other statuses', count: other }] : [])];
}
const colors = ['var(--chart-series-one, #625acb)', 'var(--chart-series-two, #ab8de5)', 'var(--chart-series-three, #657a9d)', 'var(--chart-series-four, #97a7bc)'];
const statusColor = (label: string) => label === 'Open' ? 'var(--chart-open, #b45309)' : label === 'Resolved' ? 'var(--chart-resolved, #15803d)' : 'var(--chart-series-three, #657a9d)';

export function CountStack({ title, rows, semanticStatus }: { title: string; rows: ChartCount[]; semanticStatus?: boolean }) {
  const total = rows.reduce((sum, row) => sum + row.count, 0);
  const colorFor = (label: string, index: number) => semanticStatus ? statusColor(label) : colors[index % colors.length];
  return <figure className="chart-summary">
    <figcaption className="chart-title">{title}</figcaption>
    {total > 0 ? <div className="chart-track" role="img" aria-label={`${title}: ${rows.map(({label,count}) => `${label} ${count.toLocaleString()}`).join(', ')}`}>
      {rows.map(({label,count},i) => <span key={label} aria-hidden="true" style={{width:`${count / total * 100}%`,background:colorFor(label,i)}} />)}
    </div> : <p className="chart-unavailable">No counts recorded.</p>}
    {rows.length > 0 && <ul className="chart-legend">{rows.map(({label,count},i) => <li key={label}><i aria-hidden="true" style={{background:colorFor(label,i)}} />{label}: {count.toLocaleString()}{total > 0 && ` (${(count / total * 100).toFixed(1)}%)`}</li>)}</ul>}
  </figure>;
}

export function SplitDistribution({ counts, column, scope }: { counts: Record<string, number>; column?: string | null; scope: string }) {
  const rows = Object.entries(counts).filter(([, count]) => Number.isFinite(count) && count >= 0).map(([label,count]) => ({ label, count }));
  return <CountStack title={column ? `${scope} · ${column}` : scope} rows={rows} />;
}

export function CountBars({ title, rows, selected, onSelect, link }: { title: string; rows: Array<ChartCount & { key: string }>; selected?: string; onSelect?: (key: string) => void; link?: (key: string) => string }) {
  const ticks = countAxis(rows.map(row => row.count));
  const max = ticks.at(-1) || 1;
  const position = (value: number) => `${value / max * 100}%`;
  return <figure className="leakage-chart">
    <figcaption className="chart-title">{title}</figcaption>
    <div className="chart-axis" aria-hidden="true"><div>{ticks.map((tick) => <span key={tick} style={{ insetInlineStart: position(tick) }}>{tick.toLocaleString()}</span>)}</div></div>
    <ul>{rows.map(({key,label,count}) => {
      const content = <><span className="chart-category">{label}</span><span aria-hidden="true" className="chart-track chart-grid">{ticks.slice(1,-1).map((tick) => <i key={tick} style={{ insetInlineStart: position(tick) }} />)}<span className="chart-mark" style={{width:position(validCount(count) ? count : 0)}} /></span><strong className="text-right tabular-nums">{validCount(count) ? count.toLocaleString() : '—'}</strong></>;
      return <li key={key}>{link ? <Link to={link(key)} className="chart-row">{content}</Link> : onSelect ? <button type="button" className="chart-row" aria-pressed={selected === key} onClick={() => onSelect(key)}>{content}</button> : <div className="chart-row">{content}</div>}</li>;
    })}</ul>
  </figure>;
}

export function StatusDonut({ rows }: { rows: ChartCount[] }) {
  const total = rows.reduce((sum, row) => sum + row.count, 0);
  const radius = 39;
  const circumference = 2 * Math.PI * radius;
  let offset = 0;
  return <figure className="status-donut">
    <figcaption className="chart-title">Finding status</figcaption>
    {total > 0 ? <div className="status-donut-layout">
      <svg viewBox="0 0 100 100" role="img" aria-label={`Finding status: ${rows.map(({label,count}) => `${label} ${count.toLocaleString()}`).join(', ')}`}>
        <circle cx="50" cy="50" r={radius} fill="none" stroke="var(--line)" strokeWidth="12" />
        {rows.filter(({count}) => count > 0).map(({label,count}) => {
          const length = count / total * circumference;
          const segment = <circle key={label} cx="50" cy="50" r={radius} fill="none" stroke={statusColor(label)} strokeWidth="12" strokeDasharray={`${length} ${circumference - length}`} strokeDashoffset={-offset} transform="rotate(-90 50 50)" />;
          offset += length;
          return segment;
        })}
        <text x="50" y="48" textAnchor="middle" className="donut-total">{total.toLocaleString()}</text>
        <text x="50" y="61" textAnchor="middle" className="donut-caption">findings</text>
      </svg>
      <ul className="donut-legend">{rows.map(({label,count}) => <li key={label}><span><i aria-hidden="true" style={{background:statusColor(label)}} />{label}</span><strong>{count.toLocaleString()}</strong></li>)}</ul>
    </div> : <p className="chart-unavailable">No findings recorded for this dataset.</p>}
  </figure>;
}
