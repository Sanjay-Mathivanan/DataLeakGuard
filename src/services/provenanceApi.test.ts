import assert from 'node:assert/strict';
import { test } from 'node:test';
import { getInferenceRecords, runInference, verifyInferenceProvenance } from './api';

test('provenance API obtains a server challenge before sending inference and never supplies evidence hashes', async () => {
  const original = globalThis.fetch;
  const calls: Array<{ url: string; init?: RequestInit }> = [];
  globalThis.fetch = async (input, init) => {
    calls.push({ url: String(input), init });
    if (calls.length === 1) return new Response(JSON.stringify({ nonce_challenge: 'server-random-nonce-value-123456789' }), { status: 201 });
    return new Response(JSON.stringify({ id: 'record-1', prediction: [{ id: 'v1', output: { values: [3] } }] }), { status: 201 });
  };
  const request = {
    dataset_id: 'dataset-1', model_artifact_id: 'model-1',
    vectors: [{ id: 'v1', inputs: { X: { dtype: 'float32', shape: [1], values: [2] } } }],
  };
  try {
    const result = await runInference(request);
    assert.equal(result.id, 'record-1');
    assert.match(calls[0].url, /\/provenance\/challenges$/);
    assert.match(calls[1].url, /\/provenance\/infer$/);
    const submitted = JSON.parse(String(calls[1].init?.body));
    assert.equal(submitted.nonce_challenge, 'server-random-nonce-value-123456789');
    assert.deepEqual(submitted.vectors, request.vectors);
    assert.equal('input_sha256' in submitted, false);
    assert.equal('signature' in submitted, false);
  } finally { globalThis.fetch = original; }
});

test('verification endpoint result is returned from backend and legacy history is labeled unsigned', async () => {
  const original = globalThis.fetch;
  try {
    globalThis.fetch = async (input) => {
      assert.match(String(input), /\/provenance\/old-record\/verify$/);
      return new Response(JSON.stringify({ overall: 'NOT_VERIFIED', signature_validity: 'LEGACY_METADATA_ONLY' }));
    };
    assert.deepEqual(await verifyInferenceProvenance('old-record'), {
      overall: 'NOT_VERIFIED', signature_validity: 'LEGACY_METADATA_ONLY',
    });
    globalThis.fetch = async () => new Response(JSON.stringify([{
      id: 'legacy', dataset_id: 'dataset-1', metadata: { signature: 'caller value' },
      created_at: '2026-12-03T00:00:00Z', prediction_status: 'no_prediction',
    }]));
    const [legacy] = await getInferenceRecords();
    assert.equal(legacy.verificationStatus, 'LEGACY_METADATA_ONLY');
    assert.equal(legacy.inputHash, 'Not supplied');
    assert.equal(legacy.prediction.label, 'No prediction');
  } finally { globalThis.fetch = original; }
});
