import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { CountBars, countAxis, detectorRows, findingStatusRows, SplitDistribution, StatusDonut } from './IntelligenceCharts';
import { operationalCounts } from '../../pages/ImpactAnalysisPage';
import { workspaceMetrics } from '../../pages/DashboardPage';
import type { DashboardSummary } from '../../services/api';
import type { ImpactAnalysis } from '../../types';
import { parseRecordedTime } from './ListPagination';

test('count axis uses unique integer ticks that cover the data', () => {
  assert.deepEqual(countAxis([0, 0]), [0]);
  assert.deepEqual(countAxis([NaN, Infinity, -1, 0.5]), [0]);
  assert.deepEqual(countAxis([1]), [0, 1]);
  assert.deepEqual(countAxis([3]), [0, 1, 2, 3]);
  assert.deepEqual(countAxis([3501]), [0, 1000, 2000, 3000, 4000]);
});

test('timestamp formatter interprets naive API datetimes as UTC and respects explicit offsets', () => {
  assert.equal(parseRecordedTime('2026-12-05T12:00:00')?.toISOString(), '2026-12-05T12:00:00.000Z');
  assert.equal(parseRecordedTime('2026-12-05T17:30:00+05:30')?.toISOString(), '2026-12-05T12:00:00.000Z');
  assert.equal(parseRecordedTime('not-a-timestamp'), null);
  assert.equal(parseRecordedTime(undefined), null);
});

test('status chart does not count other statuses as resolved', () => {
  const base = { total: 9, open: 5, resolved: 2, low: 0, medium: 0, high: 0, otherSeverity: 9, statusCounts: {}, detectorCounts: {} };
  assert.deepEqual(findingStatusRows(base)?.map(row => row.count), [5, 2, 2]);
  assert.equal(findingStatusRows({ ...base, total: 6 }), null);
});
test('interactive detector bars use stable filter keys and actual counts', () => {
  const rows = detectorRows({ temporal_leakage: 4 });
  assert.equal(rows.find(row => row.key === 'temporal_leakage')?.count, 4);
  const html = renderToStaticMarkup(<CountBars title="Findings" rows={rows} selected="temporal_leakage" onSelect={() => {}} />);
  assert.match(html, /aria-pressed="true"[^>]*>.*Temporal leakage/);
  const split = renderToStaticMarkup(<SplitDistribution scope="Observed" counts={{train: 181, test: 61}} />);
  assert.match(split, /74.8%/);
  const donut = renderToStaticMarkup(<StatusDonut rows={findingStatusRows({ total: 9, open: 5, resolved: 2, low: 0, medium: 0, high: 0, otherSeverity: 9, statusCounts: {}, detectorCounts: {} })!} />);
  assert.match(donut, /Other statuses/);
  assert.match(donut, /Finding status: Open 5, Resolved 2, Other statuses 2/);
});
test('inventory keeps open and all findings distinct, and reports missing model counts', () => {
  const metrics = workspaceMetrics({ datasetCount: 2, findingCount: 9, openFindingCount: 5, highOrCriticalFindingCount: 7, models: { available: false } } as DashboardSummary);
  assert.deepEqual(metrics.map(([,count]) => count), [2,9,5,undefined]);
});
test('impact counts are independent and matched by metric name, not position', () => {
  const impact = { metrics: [{ metric: 'Affected rows', contaminated: 0 }, { metric: 'Findings', contaminated: 3 }] } as ImpactAnalysis;
  assert.deepEqual(operationalCounts(impact).map(row => row.count), [3,undefined,undefined,undefined,0]);
});
test('impact workspace uses raw persisted counts without inventing comparison deltas', () => {
  const impact = { recordedMetrics: { findings_total: 7, findings_open: 2, operations_completed: 1, affected_rows: 0 }, metrics: [] } as unknown as ImpactAnalysis;
  assert.deepEqual(operationalCounts(impact), [
    { key: 'findings_total', label: 'Persisted findings', count: 7 },
    { key: 'findings_open', label: 'Open findings', count: 2 },
    { key: 'operations_completed', label: 'Completed repair operations', count: 1 },
    { key: 'affected_rows', label: 'Rows reported as affected by operations', count: 0 },
  ]);
});
