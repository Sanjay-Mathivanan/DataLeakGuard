import assert from 'node:assert/strict';
import test from 'node:test';
import { buildTensorVectors, collectOutputTensors } from './InferenceProvenancePage';

test('structured prediction inputs preserve exact tensor names, types, shapes, values and vector ID', () => {
  assert.deepEqual(buildTensorVectors('batch-A', [
    { name: 'features/x', dtype: 'float32', shape: '[1,2]', values: '[0.5,-2]' },
    { name: 'mask', dtype: 'bool', shape: '[2]', values: '[true,false]' },
  ]), [{
    id: 'batch-A',
    inputs: {
      'features/x': { dtype: 'float32', shape: [1, 2], values: [0.5, -2] },
      mask: { dtype: 'bool', shape: [2], values: [true, false] },
    },
  }]);
});

test('structured prediction input rejects mismatched shape and values', () => {
  assert.throws(() => buildTensorVectors('v1', [
    { name: 'X', dtype: 'int32', shape: '[1,2]', values: '[1]' },
  ]), /Shape and value count/);
});

test('structured prediction input rejects duplicate names and dtype mismatches', () => {
  assert.throws(() => buildTensorVectors('v1', [
    { name: 'X', dtype: 'float32', shape: '[1]', values: '[1]' },
    { name: 'X', dtype: 'float32', shape: '[1]', values: '[2]' },
  ]), /unique name/);
  assert.throws(() => buildTensorVectors('v1', [
    { name: 'X', dtype: 'bool', shape: '[1]', values: '[1]' },
  ]), /do not match/);
});

test('output presentation extracts only recorded tensor names, dtypes, shapes and raw values', () => {
  assert.deepEqual(collectOutputTensors({ dict: {
    logits: { dtype: 'float32', shape: [1, 2], values: [-0.5, 1.25] },
    label_index: { dtype: 'int64', shape: [], values: [1] },
  } }), [
    { name: 'logits', dtype: 'float32', shape: [1, 2], values: [-0.5, 1.25] },
    { name: 'label_index', dtype: 'int64', shape: [], values: [1] },
  ]);
});
