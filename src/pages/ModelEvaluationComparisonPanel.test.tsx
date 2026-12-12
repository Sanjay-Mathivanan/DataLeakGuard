import assert from 'node:assert/strict';
import { test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import type { ModelEvaluation, ModelEvaluationComparison } from '../types';
import { ModelEvaluationComparisonPanel } from './ModelEvaluationComparisonPanel';

const evaluation = (id: string, metrics: Record<string, unknown>): ModelEvaluation => ({
  id,
  modelArtifactId: 'model-1',
  datasetId: 'dataset-1',
  evaluationType: id === 'baseline' ? 'baseline' : 'post_remediation',
  splitStrategy: 'existing',
  splitConfig: {},
  targetColumn: 'target',
  metrics,
  status: 'completed',
  createdAt: '2026-12-07T00:00:00Z',
});

const result = (comparison: ModelEvaluationComparison['comparison']): ModelEvaluationComparison => ({
  id: 'comparison-1',
  baselineEvaluationId: 'baseline',
  correctedEvaluationId: 'repaired',
  datasetId: 'dataset-1',
  conclusion: 'inconclusive',
  createdAt: '2026-12-07T00:00:00Z',
  comparison,
});

const renderPanel = (props: Partial<React.ComponentProps<typeof ModelEvaluationComparisonPanel>> = {}) =>
  renderToStaticMarkup(<ModelEvaluationComparisonPanel
    result={null}
    baseline={undefined}
    corrected={undefined}
    loading={false}
    error=""
    onRetry={() => undefined}
    {...props}
  />);

test('comparison panel initial state renders without comparison evidence', () => {
  assert.match(renderPanel(), /Select two completed evaluations/);
});

test('compatible classification comparison renders recorded metric deltas', () => {
  const markup = renderPanel({
    result: result({
      compatibility: { status: 'COMPARABLE', reasons: [], causalClaimSupported: false },
      metricDeltas: { accuracy: -0.01 },
      percentagePointDifferences: { accuracy: -1 },
      baselineMetrics: { accuracy: 0.96 },
      correctedMetrics: { accuracy: 0.95 },
      metricDirections: { accuracy: 'higher_is_better' },
    }),
  });
  assert.match(markup, /backend marked these evaluation scopes comparable/);
  assert.match(markup, /-1\.00 percentage points/);
});

test('different held-out populations show both actual records and withhold deltas', () => {
  const markup = renderPanel({
    baseline: evaluation('baseline', { accuracy: 0.96, evaluatedSamples: 25, confusionMatrix: [[14, 1], [0, 10]] }),
    corrected: evaluation('repaired', { accuracy: 0.95, evaluatedSamples: 20, confusionMatrix: [[13, 1], [0, 6]] }),
    result: result({
      compatibility: { status: 'DESCRIPTIVE_ONLY', reasons: ['Evaluated populations differ'] },
      metricDeltas: { accuracy: null },
      baselineMetrics: { accuracy: 0.96 },
      correctedMetrics: { accuracy: 0.95 },
    }),
  });
  assert.match(markup, /25 evaluated samples/);
  assert.match(markup, /20 evaluated samples/);
  assert.match(markup, /Evaluated populations differ/);
  assert.doesNotMatch(markup, /percentage points/);
  assert.match(markup, /Differences do not establish leakage causation/);
});

test('missing compatibility or comparison payload reproduces and contains the formerly crashing state', () => {
  assert.match(renderPanel({ result: result({ metricDeltas: { accuracy: null } }) }), /Compatibility evidence is unavailable/);
  assert.match(renderPanel({ result: { ...result(undefined), comparison: undefined } }), /Comparison details are unavailable/);
});

test('comparison loading and failed request expose status and recovery action', () => {
  assert.match(renderPanel({ loading: true }), /Comparing the selected evaluations/);
  assert.match(renderPanel({ error: 'Temporary comparison failure' }), /Retry comparison/);
});

test('regression metrics remain renderable when supported comparison evidence is present', () => {
  const markup = renderPanel({
    result: result({
      taskType: 'regression',
      compatibility: { status: 'COMPARABLE', reasons: [] },
      metricDeltas: { mae: -0.2, rmse: null },
      baselineMetrics: { mae: 1.2, rmse: 2 },
      correctedMetrics: { mae: 1, rmse: 2 },
      metricDirections: { mae: 'lower_is_better', rmse: 'lower_is_better' },
    }),
  });
  assert.match(markup, /mae/);
  assert.match(markup, /rmse/);
  assert.match(markup, /Unavailable/);
});
