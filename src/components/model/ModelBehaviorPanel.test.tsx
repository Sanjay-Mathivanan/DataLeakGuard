import assert from 'node:assert/strict';
import { test } from 'node:test';
import React from 'react';
import { renderToStaticMarkup } from 'react-dom/server';
import { ModelBehaviorPanel, behaviorSummary, parseModelJson } from './ModelBehaviorPanel';
import { getModelBehaviorRecords, runModelBehavior, ModelBehaviorRecord } from '../../services/api';
import { Model } from '../../types';

test('behavior UI starts unconfigured and never invents a successful check', () => {
  const model = { id: 'model-a', name: 'A', format: 'PyTorch', version: '1' } as Model;
  const html = renderToStaticMarkup(<ModelBehaviorPanel model={model} models={[model]} />);
  assert.match(html, /Last worker execution: NOT_CHECKED/);
  assert.match(html, /linear-f32-v1/);
  assert.match(html, /Explicit|explicitly/);
  assert.match(html, /disabled="">Generate approved fingerprint/);
  assert.doesNotMatch(html, /Result: VERIFIED/);
  assert.equal(behaviorSummary(), 'NOT_CHECKED');
});

test('behavior JSON is bounded and does not infer a model architecture', () => {
  assert.throws(() => parseModelJson('[]'), /JSON object/);
  assert.throws(() => parseModelJson('null'), /JSON object/);
  assert.throws(() => parseModelJson('x'.repeat(2 * 1024 * 1024 + 1)), /2 MiB/);
  assert.deepEqual(parseModelJson('{"vectors":[]}'), { vectors: [] });
});

test('behavior API preserves named inputs and explicit baseline references', async () => {
  const original = globalThis.fetch;
  const record = { id: 'run', artifact_id: 'model/a', kind: 'model_inference', created_at: '2026-12-02', status: 'PARTIAL', data: { inference: 'PASS' } };
  const requests: Array<{ url: string; init?: RequestInit }> = [];
  globalThis.fetch = async (input, init) => {
    requests.push({ url: String(input), init });
    return new Response(JSON.stringify(record), { status: 200 });
  };
  try {
    const payload = { architecture: null, vectors: [{ id: 'probe', inputs: { MixedCase_input: { dtype: 'float32' as const, shape: [1], values: [2] } } }] };
    assert.deepEqual(await runModelBehavior('model/a', 'inference', payload), record);
    assert.equal(requests[0].url, '/api/v1/model-artifacts/model%2Fa/inference');
    assert.equal(requests[0].init?.credentials, 'include');
    assert.deepEqual(JSON.parse(String(requests[0].init?.body)), payload);
    await runModelBehavior('new', 'drift', { baseline_id: 'baseline-old', reference_artifact_id: 'old' });
    assert.deepEqual(JSON.parse(String(requests[1].init?.body)), { baseline_id: 'baseline-old', reference_artifact_id: 'old' });
    await getModelBehaviorRecords('model/a', 'fingerprints');
    assert.match(requests[2].url, /model%2Fa\/fingerprints\?limit=100$/);
  } finally { globalThis.fetch = original; }
});

test('failed baseline creation displays actual inference failure; API errors propagate', async () => {
  const original = globalThis.fetch;
  const failed: ModelBehaviorRecord = { id: 'failed', artifact_id: 'a', kind: 'model_inference', created_at: '', status: 'ERROR', data: { inference: 'ERROR', error: 'TIMEOUT' } };
  try {
    globalThis.fetch = async () => new Response(JSON.stringify({ status: 'ERROR', inference_run: failed }), { status: 200 });
    assert.deepEqual(await runModelBehavior('a', 'fingerprints', { vector_set_id: 'v', approved: true, reason: 'Reviewed' }), failed);
    assert.match(behaviorSummary(failed), /Inference: ERROR/);
    globalThis.fetch = async () => new Response(JSON.stringify({ detail: 'Model record not found' }), { status: 404 });
    await assert.rejects(() => getModelBehaviorRecords('a'), /Model record not found/);
    await assert.rejects(() => runModelBehavior('a', 'behavior/verify', { baseline_id: 'x' }), /Model record not found/);
  } finally { globalThis.fetch = original; }
});
