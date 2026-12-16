import assert from 'node:assert/strict';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { test } from 'node:test';
import { LatestRequestGeneration, settleLatestRequest } from './latestRequest';

import { DistributionComparisonControls } from './DistributionShiftPage';
import type { Dataset } from '../types';

const datasets = [
  { id: 'dataset-reference', name: 'Reference fixture' },
  { id: 'dataset-comparison', name: 'Comparison fixture' },
] as unknown as Dataset[];

test('distribution comparison controls remain usable after a prior result is selected', () => {
  const markup = renderToStaticMarkup(
    <DistributionComparisonControls
      datasets={datasets}
      referenceId="dataset-reference"
      comparisonId="dataset-comparison"
      isComparing={false}
      onReferenceChange={() => undefined}
      onComparisonChange={() => undefined}
      onCompare={() => undefined}
    />
  );

  assert.match(markup, /aria-label="Create distribution comparison"/);
  assert.match(markup, /aria-label="Reference dataset"/);
  assert.match(markup, /aria-label="Comparison dataset"/);
  assert.match(markup, /Reference fixture/);
  assert.match(markup, /Comparison fixture/);
  assert.match(markup, /Compare datasets/);
  assert.doesNotMatch(markup, /<button[^>]+disabled=""/);
});

test('distribution comparison controls prevent comparing a dataset with itself', () => {
  const markup = renderToStaticMarkup(
    <DistributionComparisonControls
      datasets={datasets}
      referenceId="dataset-reference"
      comparisonId="dataset-reference"
      isComparing={false}
      onReferenceChange={() => undefined}
      onComparisonChange={() => undefined}
      onCompare={() => undefined}
    />
  );
  assert.match(markup, /<button[^>]+disabled=""/);
});

function deferred<T>() {
  let resolve!: (value: T) => void;
  let reject!: (reason?: unknown) => void;
  const promise = new Promise<T>((resolvePromise, rejectPromise) => {
    resolve = resolvePromise;
    reject = rejectPromise;
  });
  return { promise, resolve, reject };
}

test('distribution comparison request generation rejects stale success, failure, and cleanup callbacks', async () => {
  const guard = new LatestRequestGeneration();
  const state = { result: '', error: '', loading: false };
  const handlers = {
    onSuccess: (value: string) => { state.result = value; state.error = ''; },
    onError: (error: unknown) => {
      state.error = error instanceof Error ? error.message : String(error);
    },
    onSettled: () => { state.loading = false; },
  };

  const olderFailure = deferred<string>();
  const newerSuccess = deferred<string>();
  state.loading = true;
  const oldFailureRun = settleLatestRequest(
    guard, guard.begin(), () => olderFailure.promise, handlers
  );
  state.loading = true;
  const newSuccessRun = settleLatestRequest(
    guard, guard.begin(), () => newerSuccess.promise, handlers
  );
  newerSuccess.resolve('reference-2/comparison-2');
  await newSuccessRun;
  olderFailure.reject(new Error('obsolete failure'));
  await oldFailureRun;
  assert.deepEqual(state, {
    result: 'reference-2/comparison-2', error: '', loading: false,
  });

  const olderSuccess = deferred<string>();
  const newerFailure = deferred<string>();
  state.loading = true;
  const oldSuccessRun = settleLatestRequest(
    guard, guard.begin(), () => olderSuccess.promise, handlers
  );
  state.loading = true;
  const newFailureRun = settleLatestRequest(
    guard, guard.begin(), () => newerFailure.promise, handlers
  );
  newerFailure.reject(new Error('current pair failed'));
  await newFailureRun;
  olderSuccess.resolve('obsolete pair');
  await oldSuccessRun;
  assert.deepEqual(state, {
    result: 'reference-2/comparison-2',
    error: 'current pair failed',
    loading: false,
  });

  const pendingHistory = deferred<string>();
  state.loading = true;
  const pendingRun = settleLatestRequest(
    guard, guard.begin(), () => pendingHistory.promise, handlers
  );
  state.loading = false;
  guard.invalidate(); // The page cleanup and dataset/history scope changes use this.
  pendingHistory.resolve('obsolete history selection');
  await pendingRun;
  assert.deepEqual(state, {
    result: 'reference-2/comparison-2',
    error: 'current pair failed',
    loading: false,
  });
});
