import assert from 'node:assert/strict';
import { test } from 'node:test';

import {
  buildPartitionCategoryChartData,
  formatPopulationShare,
  getPartitionDistributionContentState,
} from './PartitionDistributionPage';
import { LatestRequestGeneration, settleLatestRequest } from './latestRequest';

test('partition comparison UI distinguishes loading, missing configuration, empty, and ready states', () => {
  const base = {
    loading: false,
    datasetSelected: true,
    datasetAvailable: true,
    configuredSplit: true,
    analysisAvailable: true,
  };

  assert.equal(
    getPartitionDistributionContentState({ ...base, loading: true }),
    'loading'
  );
  assert.equal(
    getPartitionDistributionContentState({ ...base, datasetSelected: false }),
    'select_dataset'
  );
  assert.equal(
    getPartitionDistributionContentState({ ...base, datasetAvailable: false }),
    'dataset_unavailable'
  );
  assert.equal(
    getPartitionDistributionContentState({ ...base, configuredSplit: false }),
    'requires_configuration'
  );
  assert.equal(
    getPartitionDistributionContentState({ ...base, analysisAvailable: false }),
    'empty'
  );
  assert.equal(getPartitionDistributionContentState(base), 'ready');
});

test('target/category charts preserve backend proportions without using labels as keys', () => {
  assert.deepEqual(
    buildPartitionCategoryChartData(
      [
        {
          category: 'review',
          reference_percentage: 25,
          comparison_percentage: 75,
        },
        {
          category: 'stable',
          reference_percentage: 75,
          comparison_percentage: 25,
        },
      ]
    ),
    [
      {
        category: 'review',
        reference: 25,
        comparison: 75,
      },
      {
        category: 'stable',
        reference: 75,
        comparison: 25,
      },
    ]
  );
  const partial = buildPartitionCategoryChartData(
    [{ category: 'only-left', reference_percentage: 100, comparison_percentage: null }]
  );
  assert.deepEqual(partial, [{ category: 'only-left', reference: 100, comparison: null }]);
  assert.equal(
    buildPartitionCategoryChartData({ malformed: true }).length,
    0
  );
  assert.deepEqual(
    buildPartitionCategoryChartData([
      { category: 'category', reference_percentage: 0, comparison_percentage: 100 },
      { category: 'évaluation[futur].温度', reference_percentage: 100, comparison_percentage: 0 },
      { category: '__proto__', reference_percentage: null, comparison_percentage: null },
    ]),
    [
      { category: 'category', reference: 0, comparison: 100 },
      { category: 'évaluation[futur].温度', reference: 100, comparison: 0 },
      { category: '__proto__', reference: null, comparison: null },
    ],
  );
});

test('population percentage formatter always names its denominator and preserves unavailable values', () => {
  assert.equal(formatPopulationShare(75, 'selected pair'), '75.00% of selected pair');
  assert.equal(formatPopulationShare(60, 'dataset'), '60.00% of dataset');
  assert.equal(formatPopulationShare(null, 'dataset'), 'Unavailable');
  assert.equal(formatPopulationShare(Number.NaN, 'selected pair'), 'Unavailable');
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

function requestHandlers(state: {
  result: string | null;
  error: string | null;
  settled: number;
}) {
  return {
    onSuccess: (value: string) => { state.result = value; },
    onError: (error: unknown) => {
      state.error = error instanceof Error ? error.message : String(error);
    },
    onSettled: () => { state.settled += 1; },
  };
}

test('a delayed older partition comparison cannot overwrite a newer result', async () => {
  const guard = new LatestRequestGeneration();
  const older = deferred<string>();
  const newer = deferred<string>();
  const state = { result: null as string | null, error: null as string | null, settled: 0 };

  const olderRun = settleLatestRequest(
    guard, guard.begin(), () => older.promise, requestHandlers(state)
  );
  const newerRun = settleLatestRequest(
    guard, guard.begin(), () => newer.promise, requestHandlers(state)
  );
  newer.resolve('dataset A / holdout');
  await newerRun;
  older.resolve('dataset A / train');
  await olderRun;

  assert.equal(state.result, 'dataset A / holdout');
  assert.equal(state.error, null);
  assert.equal(state.settled, 1);
});

test('stale failures and successes cannot replace current success or failure state', async () => {
  const guard = new LatestRequestGeneration();
  const olderFailure = deferred<string>();
  const newerSuccess = deferred<string>();
  const successState = {
    result: null as string | null, error: null as string | null, settled: 0,
  };

  const oldFailureRun = settleLatestRequest(
    guard, guard.begin(), () => olderFailure.promise, requestHandlers(successState)
  );
  const newSuccessRun = settleLatestRequest(
    guard, guard.begin(), () => newerSuccess.promise, requestHandlers(successState)
  );
  newerSuccess.resolve('new result');
  await newSuccessRun;
  olderFailure.reject(new Error('stale failure'));
  await oldFailureRun;
  assert.deepEqual(successState, { result: 'new result', error: null, settled: 1 });

  const olderSuccess = deferred<string>();
  const newerFailure = deferred<string>();
  const failureState = {
    result: null as string | null, error: null as string | null, settled: 0,
  };
  const oldSuccessRun = settleLatestRequest(
    guard, guard.begin(), () => olderSuccess.promise, requestHandlers(failureState)
  );
  const newFailureRun = settleLatestRequest(
    guard, guard.begin(), () => newerFailure.promise, requestHandlers(failureState)
  );
  newerFailure.reject(new Error('current request failed'));
  await newFailureRun;
  olderSuccess.resolve('stale success');
  await oldSuccessRun;
  assert.deepEqual(failureState, {
    result: null, error: 'current request failed', settled: 1,
  });
});

test('selection changes and component unmount invalidate in-flight comparison callbacks', async () => {
  const guard = new LatestRequestGeneration();
  const pending = deferred<string>();
  const state = { result: null as string | null, error: null as string | null, settled: 0 };
  const run = settleLatestRequest(
    guard, guard.begin(), () => pending.promise, requestHandlers(state)
  );

  guard.invalidate();
  pending.resolve('stale');
  await run;

  assert.deepEqual(state, { result: null, error: null, settled: 0 });
});
