import assert from 'node:assert/strict';
import { test } from 'node:test';
import {
  getAnalysisSetupStorageKey,
  loadConfirmedAnalysisSetup,
} from './AnalysisSetupPage';

test('analysis setup uses a dataset-specific session key and does not invent unconfirmed configuration', () => {
  assert.equal(getAnalysisSetupStorageKey('dataset-17'), 'dataleakguard:analysis-setup:dataset-17');
  assert.equal(loadConfirmedAnalysisSetup('dataset-17'), null);
});

test('analysis setup reads generated split strategy with valid operation', () => {
  const originalWindow = globalThis.window;
  const store = new Map<string, string>();
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: {
      sessionStorage: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => store.set(key, value),
      },
    },
  });
  try {
    const key = getAnalysisSetupStorageKey('dataset-17');
    const generatedSplitOperation = {
      id: 'split-op-1',
      datasetId: 'dataset-17',
      operationType: 'split_generation',
      status: 'completed',
      splitColumn: '__dataleakguard_split__',
      testRatio: 0.25,
      randomSeed: 17,
      algorithm: 'sha256_seeded_row_order_v1',
      rowCount: 8,
      splitRowCounts: { train: 6, test: 2 },
      inputFileSha256: 'source-digest',
      outputFileSha256: 'output-digest',
      outputFilename: 'generated.csv',
      createdAt: '2026-11-03T10:00:00Z',
      completedAt: '2026-11-03T10:00:05Z',
      reused: false,
    };
    store.set(key, JSON.stringify({
      confirmed: true,
      targetColumn: 'readmitted_30d',
      entityColumn: 'patient_id',
      entityColumns: ['patient_id'],
      contaminationKeyColumns: ['sample reference'],
      splitColumn: '',
      timeColumn: 'admission_date',
      temporalObjective: 'future_prediction',
      splitStrategy: 'generated',
      splitRatio: 0.25,
      splitSeed: 17,
      splitOperation: generatedSplitOperation,
      confirmedAt: '2026-11-03T10:00:00Z',
    }));
    const loaded = loadConfirmedAnalysisSetup('dataset-17');
    assert.equal(loaded?.splitStrategy, 'generated');
    assert.deepEqual(loaded?.splitOperation, generatedSplitOperation);
    assert.equal(loaded?.splitOperation?.id, 'split-op-1');
  } finally {
    if (originalWindow === undefined) {
      Reflect.deleteProperty(globalThis, 'window');
    } else {
      Object.defineProperty(globalThis, 'window', { configurable: true, value: originalWindow });
    }
  }
});

test('analysis setup rejects a generated operation associated with another dataset', () => {
  const originalWindow = globalThis.window;
  const payload = {
    confirmed: true,
    targetColumn: '',
    entityColumn: '',
    splitColumn: '',
    timeColumn: '',
    splitStrategy: 'generated',
    splitRatio: 0.2,
    splitSeed: 42,
    splitOperation: {
      id: 'foreign-split-operation',
      datasetId: 'different-dataset',
      operationType: 'split_generation',
      status: 'completed',
    },
    confirmedAt: '2026-11-03T10:00:00Z',
  };
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: {
      sessionStorage: {
        getItem: () => JSON.stringify(payload),
      },
    },
  });
  try {
    assert.equal(loadConfirmedAnalysisSetup('dataset-17'), null);
  } finally {
    if (originalWindow === undefined) {
      Reflect.deleteProperty(globalThis, 'window');
    } else {
      Object.defineProperty(globalThis, 'window', { configurable: true, value: originalWindow });
    }
  }
});

test('analysis setup reads only explicitly confirmed, supported split strategies', () => {
  const originalWindow = globalThis.window;
  const store = new Map<string, string>();
  Object.defineProperty(globalThis, 'window', {
    configurable: true,
    value: {
      sessionStorage: {
        getItem: (key: string) => store.get(key) ?? null,
        setItem: (key: string, value: string) => store.set(key, value),
      },
    },
  });
  try {
    const key = getAnalysisSetupStorageKey('dataset-17');
    store.set(key, JSON.stringify({
      confirmed: true,
      targetColumn: 'readmitted_30d',
      entityColumn: 'patient_id',
      entityColumns: ['patient_id', 'clinic_code'],
      contaminationKeyColumns: ['sample reference'],
      splitColumn: '',
      timeColumn: 'admission_date',
      splitStrategy: 'none',
      splitRatio: 0.2,
      splitSeed: 42,
      splitOperation: null,
      confirmedAt: '2026-11-03T10:00:00Z',
    }));
    assert.equal(loadConfirmedAnalysisSetup('dataset-17')?.targetColumn, 'readmitted_30d');
    assert.deepEqual(
      loadConfirmedAnalysisSetup('dataset-17')?.entityColumns,
      ['patient_id', 'clinic_code'],
    );
    assert.deepEqual(
      loadConfirmedAnalysisSetup('dataset-17')?.contaminationKeyColumns,
      ['sample reference'],
    );
    assert.equal(
      loadConfirmedAnalysisSetup('dataset-17')?.temporalObjective,
      'future_prediction',
    );
    const repeatedKeyConfig = JSON.parse(store.get(key) ?? '{}') as Record<string, unknown>;
    repeatedKeyConfig.contaminationKeyColumns = ['same key', 'same key'];
    store.set(key, JSON.stringify(repeatedKeyConfig));
    assert.equal(loadConfirmedAnalysisSetup('dataset-17'), null);
    store.set(key, JSON.stringify({
      confirmed: true,
      targetColumn: 'outcome',
      entityColumn: '',
      contaminationKeyColumns: ['repeat', 'repeat'],
      splitColumn: '',
      timeColumn: 'observed_at',
      temporalObjective: 'unverified_objective',
      splitStrategy: 'none',
      splitRatio: 0.2,
      splitSeed: 42,
      splitOperation: null,
      confirmedAt: '2026-11-03T10:00:00Z',
    }));
    assert.equal(loadConfirmedAnalysisSetup('dataset-17'), null);
    store.set(key, JSON.stringify({ confirmed: false, splitStrategy: 'none' }));
    assert.equal(loadConfirmedAnalysisSetup('dataset-17'), null);
    store.set(key, JSON.stringify({ confirmed: true, splitStrategy: 'automatic_magic' }));
    assert.equal(loadConfirmedAnalysisSetup('dataset-17'), null);
  } finally {
    if (originalWindow === undefined) {
      Reflect.deleteProperty(globalThis, 'window');
    } else {
      Object.defineProperty(globalThis, 'window', { configurable: true, value: originalWindow });
    }
  }
});
