import assert from 'node:assert/strict';
import test from 'node:test';
import {
  buildControlledTrainingRequest,
  type ControlledTrainingDraft,
} from './controlledTrainingConfig';

const base = {
  datasetId: 'dataset-a',
  targetColumn: 'outcome',
  featureColumns: ['income', 'score'],
  splitConfig: { split_column: 'partition' },
  taskType: 'binary_classification' as const,
  classLabelsText: 'declined, approved',
  postRemediation: false,
};

test('normalizes the displayed default train/test labels before validation and request creation', () => {
  const result = buildControlledTrainingRequest(base);
  assert.ok(result.request);
  assert.equal(result.request.trainLabel, 'train');
  assert.equal(result.request.testLabel, 'test');
  assert.equal(result.request.partitionColumn, 'partition');
  assert.deepEqual(result.request.featureColumns, ['income', 'score']);
});

test('preserves arbitrary schema names, partition values, order, task and selected repair artifact', () => {
  const result = buildControlledTrainingRequest({
    ...base,
    datasetId: 'dataset-b',
    sourceOperationId: 'repair-b',
    postRemediation: true,
    targetColumn: 'net_result',
    featureColumns: ['signal_z', 'signal_a', 'signal_m'],
    splitConfig: {
      split_column: 'data_group',
      train_label: 'development',
      test_label: 'holdout',
    },
    taskType: 'regression',
  });
  assert.ok(result.request);
  assert.equal(result.request.sourceOperationId, 'repair-b');
  assert.equal(result.request.partitionColumn, 'data_group');
  assert.equal(result.request.trainLabel, 'development');
  assert.equal(result.request.testLabel, 'holdout');
  assert.deepEqual(result.request.featureColumns, ['signal_z', 'signal_a', 'signal_m']);
  assert.equal(result.request.estimator, 'linear_regression');
  assert.equal(result.request.classLabels, undefined);
});

test('keeps original-dataset training independent of repair selection', () => {
  const result = buildControlledTrainingRequest({
    ...base,
    sourceOperationId: 'stale-repair',
    postRemediation: false,
    splitConfig: { split_column: 'fold_type', train_label: 'fit', test_label: 'validation' },
  });
  assert.ok(result.request);
  assert.equal(result.request.sourceOperationId, undefined);
  assert.equal(result.request.trainLabel, 'fit');
  assert.equal(result.request.testLabel, 'validation');
});

test('reports actionable errors for missing and incompatible configuration', () => {
  const invalid = [
    [{ ...base, datasetId: '' }, 'Dataset required'],
    [{ ...base, targetColumn: '' }, 'Target required'],
    [{ ...base, featureColumns: [] }, 'Features required'],
    [{ ...base, splitConfig: {} }, 'Partition column required'],
    [{ ...base, splitConfig: { split_column: 'group', train_label: '', test_label: 'v' } }, 'Training label required'],
    [{ ...base, splitConfig: { split_column: 'group', train_label: 'fit', test_label: '' } }, 'Testing label required'],
    [{ ...base, splitConfig: { split_column: 'group', train_label: 'fit', test_label: 'fit' } }, 'Invalid partition labels'],
    [{ ...base, featureColumns: ['outcome'] }, 'Invalid features'],
    [{ ...base, featureColumns: ['partition'], splitConfig: { split_column: 'partition' } }, 'Invalid features'],
    [{ ...base, postRemediation: true }, 'Repair artifact required'],
    [{ ...base, classLabelsText: 'same, same' }, 'Invalid class configuration'],
  ] as Array<[ControlledTrainingDraft, string]>;

  for (const [draft, title] of invalid) {
    const result = buildControlledTrainingRequest(draft);
    assert.equal(result.error?.title, title);
  }
});
