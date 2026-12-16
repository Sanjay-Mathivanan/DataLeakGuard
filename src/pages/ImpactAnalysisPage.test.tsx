import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { EvidenceValue, operationalCounts } from './ImpactAnalysisPage';
import type { ImpactAnalysis } from '../types';

test('impact evidence values preserve legitimate zero and never convert unavailable values to zero', () => {
  const zero = renderToStaticMarkup(<EvidenceValue evidence={{ value: 0, status: 'measured' }} />);
  assert.match(zero, />0</);
  assert.match(zero, /measured/);

  const unavailable = renderToStaticMarkup(<EvidenceValue evidence={{ value: null, status: 'unavailable', reason: 'Identity mapping absent' }} />);
  assert.match(unavailable, /Unavailable/);
  assert.match(unavailable, /unavailable/);
  assert.doesNotMatch(unavailable, />0</);

  const percent = renderToStaticMarkup(<EvidenceValue evidence={{ value: 0.875, status: 'measured' }} suffix="%" />);
  assert.match(percent, /87\.5%/);
});

test('legacy operational totals retain only their recorded metric semantics', () => {
  const legacy = {
    metrics: [
      { metric: 'Findings', contaminated: 0, corrected: 0, difference: 0, percentageInflation: 0 },
      { metric: 'Affected rows', contaminated: 4, corrected: 4, difference: 0, percentageInflation: 0 },
    ],
  } as ImpactAnalysis;
  assert.deepEqual(operationalCounts(legacy).map(row => row.count), [0, undefined, undefined, undefined, 4]);
});
