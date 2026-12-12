import type { ControlledTrainingRequest } from '../services/api';

type TrainingTask = ControlledTrainingRequest['taskType'];

export type ControlledTrainingDraft = {
  datasetId: string;
  sourceOperationId?: string;
  postRemediation: boolean;
  targetColumn: string;
  featureColumns: string[];
  splitConfig: Record<string, unknown>;
  taskType: TrainingTask;
  classLabelsText: string;
};

export type ControlledTrainingConfigResult =
  | { request: ControlledTrainingRequest; error?: never }
  | { request?: never; error: { title: string; message: string } };

/**
 * Normalize the visible form defaults and validate the exact request that will
 * be sent. Keeping this as one operation prevents UI fallback values from
 * differing from the values checked by the submit handler.
 */
export function buildControlledTrainingRequest(
  draft: ControlledTrainingDraft,
): ControlledTrainingConfigResult {
  if (!draft.datasetId) {
    return { error: { title: 'Dataset required', message: 'Select a dataset.' } };
  }
  if (draft.postRemediation && !draft.sourceOperationId) {
    return {
      error: {
        title: 'Repair artifact required',
        message: 'Select a completed repair artifact before training on repaired data.',
      },
    };
  }

  const targetColumn = draft.targetColumn;
  if (!targetColumn.trim()) {
    return { error: { title: 'Target required', message: 'Select a target column.' } };
  }
  if (draft.featureColumns.length === 0) {
    return {
      error: {
        title: 'Features required',
        message: 'Select at least one supported numeric feature.',
      },
    };
  }
  if (new Set(draft.featureColumns).size !== draft.featureColumns.length) {
    return {
      error: { title: 'Invalid features', message: 'Feature selections must be unique.' },
    };
  }

  const splitConfig = draft.splitConfig;
  const partitionColumn = String(splitConfig.split_column ?? '').trim();
  if (!partitionColumn) {
    return {
      error: { title: 'Partition column required', message: 'Enter the partition column.' },
    };
  }

  // These are the same defaults shown by the controlled train/test inputs.
  // Normalize once so validation and request construction cannot disagree.
  const trainLabel = String(splitConfig.train_label ?? 'train');
  const testLabel = String(splitConfig.test_label ?? 'test');
  if (!trainLabel.trim()) {
    return {
      error: { title: 'Training label required', message: 'Enter the training partition label.' },
    };
  }
  if (!testLabel.trim()) {
    return {
      error: { title: 'Testing label required', message: 'Enter the testing partition label.' },
    };
  }
  if (trainLabel === testLabel) {
    return {
      error: {
        title: 'Invalid partition labels',
        message: 'Training and testing labels must differ.',
      },
    };
  }
  if (draft.featureColumns.includes(targetColumn)) {
    return {
      error: { title: 'Invalid features', message: 'The target column cannot be a model feature.' },
    };
  }
  if (draft.featureColumns.includes(partitionColumn)) {
    return {
      error: { title: 'Invalid features', message: 'The partition column cannot be a model feature.' },
    };
  }

  const classLabels = draft.taskType === 'regression'
    ? undefined
    : draft.classLabelsText.split(',').map((label) => label.trim()).filter(Boolean);
  if (classLabels && (classLabels.length < 2 || new Set(classLabels).size !== classLabels.length)) {
    return {
      error: {
        title: 'Invalid class configuration',
        message: 'Provide at least two distinct ordered class labels for classification.',
      },
    };
  }

  return {
    request: {
      datasetId: draft.datasetId,
      sourceOperationId: draft.postRemediation ? draft.sourceOperationId : undefined,
      featureColumns: [...draft.featureColumns],
      targetColumn,
      partitionColumn,
      trainLabel,
      testLabel,
      taskType: draft.taskType,
      estimator: draft.taskType === 'regression' ? 'linear_regression' : 'logistic_regression',
      classLabels,
      preprocessing: 'standardize',
      seed: 17,
      iterations: 200,
      learningRate: 0.03,
    },
  };
}
