import assert from 'node:assert/strict';
import test from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { parseEntryList, parseTensorVectors, tensorEditorSummary, TensorVectorEditor } from './TensorVectorEditor';

test('tensor editor exposes structured fields and an advanced JSON mode', () => {
  const html = renderToStaticMarkup(<TensorVectorEditor onChange={() => undefined} />);
  assert.match(html, /Vector ID/);
  assert.match(html, /Tensor name/);
  assert.match(html, /Data type/);
  assert.match(html, /Dimensions/);
  assert.match(html, /Values/);
  assert.match(html, /Raw JSON/);
});

test('structured tensor lists accept comma-separated numeric dimensions and signed values', () => {
  assert.deepEqual(parseEntryList('1, 4', 'Dimensions'), [1, 4]);
  assert.deepEqual(parseEntryList('0.25, -3', 'Values'), [0.25, -3]);
  assert.deepEqual(parseEntryList('true, false'), [true, false]);
  assert.throws(() => parseEntryList('1, , 3', 'Values'), /empty entry/);
});

test('small scalar and matrix tensors expose bounded cell-editor summaries', () => {
  assert.deepEqual(tensorEditorSummary('', '-0.25'), {
    shape: [], count: 1, entered: 1, cellEditorAvailable: true,
  });
  assert.deepEqual(tensorEditorSummary('2, 2', '1, -2, 3, 4'), {
    shape: [2, 2], count: 4, entered: 4, cellEditorAvailable: true,
  });
  assert.deepEqual(tensorEditorSummary('100, 100', ''), {
    shape: [100, 100], count: 10_000, entered: 0, cellEditorAvailable: false,
  });
  assert.equal(tensorEditorSummary('1000, 1000', ''), null);
});

test('JSON tensor mode preserves vector IDs, names, dtype, shape and values', () => {
  assert.deepEqual(parseTensorVectors(JSON.stringify({
    vectors: [{ id: 'batch-7', inputs: { 'features/a': { dtype: 'float64', shape: [1, 2], values: [0.25, -3] } } }],
  })), [{
    id: 'batch-7',
    inputs: { 'features/a': { dtype: 'float64', shape: [1, 2], values: [0.25, -3] } },
  }]);
});
