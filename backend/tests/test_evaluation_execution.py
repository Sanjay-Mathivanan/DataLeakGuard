import pytest
from fastapi import HTTPException
from types import SimpleNamespace

from app.services.evaluation_execution import (
    _classification_metrics,
    _regression_metrics,
    _tensor_output,
    train_controlled_linear,
)
from app.services.evaluation_service import (
    _assess_verified_comparison_purpose,
    assess_evaluation_compatibility,
)
from app.services.evaluation_service import _compute_metric_comparison, _determine_conclusion


def test_classification_metrics_are_computed_from_aligned_labels():
    result = _classification_metrics(
        ["no", "yes", "yes", "no"],
        ["no", "yes", "no", "no"],
        ["no", "yes"],
    )
    assert result["evaluated_samples"] == 4
    assert result["correct_predictions"] == 3
    assert result["confusion_matrix"] == [[2, 0], [1, 1]]
    assert result["accuracy"] == pytest.approx(0.75)
    assert result["per_class_metrics"]["yes"]["recall"] == pytest.approx(0.5)


def test_undefined_class_metrics_remain_unavailable_not_zero():
    result = _classification_metrics(["a", "a"], ["a", "a"], ["a", "b"])
    assert result["per_class_metrics"]["b"]["precision"] is None
    assert result["per_class_metrics"]["b"]["recall"] is None
    assert result["per_class_metrics"]["b"]["f1"] is None


def test_regression_metrics_and_constant_target_r2_semantics():
    result = _regression_metrics([2.0, 4.0, 6.0], [1.0, 5.0, 6.0])
    assert result["mae"] == pytest.approx(2 / 3)
    assert result["mse"] == pytest.approx(2 / 3)
    assert result["diagnostic_sample_count"] == 3
    constant = _regression_metrics([3.0, 3.0], [3.0, 4.0])
    assert constant["r2"] is None
    assert constant["r2_unavailable_reason"]


def test_worker_tensor_output_must_be_aligned_and_finite():
    assert _tensor_output(
        {"dtype": "float32", "shape": [2], "values": [1.0, -2.0]}, None
    )["values"] == [1.0, -2.0]
    with pytest.raises(ValueError):
        _tensor_output({"dtype": "float32", "shape": [2], "values": [1.0]}, None)
    with pytest.raises(ValueError):
        _tensor_output({"dtype": "float32", "shape": [1], "values": ["nan"]}, None)


def test_named_output_selection_rejects_ambiguous_multiple_outputs():
    outputs = {"dict": {
        "left": {"dtype": "float32", "shape": [1], "values": [1.0]},
        "right": {"dtype": "float32", "shape": [1], "values": [2.0]},
    }}
    with pytest.raises(ValueError, match="multiple outputs"):
        _tensor_output(outputs, None)
    assert _tensor_output(outputs, "right")["values"] == [2.0]


def test_comparison_is_descriptive_when_evaluated_populations_differ():
    scope = {
        "model_id": "same-model", "dataset_id": "dataset", "target_column": "label",
        "partition_column": "split", "evaluation_label": "test",
        "feature_columns": ["a", "b"], "task_type": "regression",
        "output_interpretation": "regression_scalar", "preprocessing": "none",
        "source": {"sha256": "original"},
    }
    result = assess_evaluation_compatibility(
        {"evaluation_evidence": scope},
        {"evaluation_evidence": {**scope, "source": {"sha256": "repaired"}}},
    )
    assert result["status"] == "DESCRIPTIVE_ONLY"
    assert result["causal_claim_supported"] is False
    assert any("populations" in reason for reason in result["reasons"])


def test_compatibility_handles_malformed_optional_evidence_without_crashing():
    result = assess_evaluation_compatibility(
        {"evaluation_evidence": None},
        {"evaluation_evidence": {"source": None}},
        "strict_identical_population",
    )
    assert result["status"] == "DESCRIPTIVE_ONLY"
    assert "purpose_specific_verified_evidence" in result["failed_conditions"]
    assert result["causal_claim_supported"] is False


def test_comparison_rejects_different_evidence_and_repair_operations():
    scope = {
        "model_id": "model", "model_sha256": "model-hash", "dataset_id": "dataset",
        "evaluated_samples": 10, "target_column": "target", "partition_column": "split",
        "evaluation_label": "test", "feature_columns": ["x"], "task_type": "classification",
        "output_interpretation": "direct_class_labels", "preprocessing": "none",
        "class_labels": ["no", "yes"], "positive_class": None, "decision_threshold": 0.5,
        "metric_definitions": {"averages": "macro"},
        "evidence_origin": "locally_executed_evaluation",
        "source": {"kind": "repair_artifact", "operation_id": "repair-a", "sha256": "same-bytes"},
    }
    base = {"evaluation_evidence": scope, "accuracy": 0.8}
    for altered in (
        {**scope, "source": {"kind": "repair_artifact", "operation_id": "repair-b", "sha256": "same-bytes"}},
        {**scope, "class_labels": ["yes", "no"]},
        {**scope, "metric_definitions": {"averages": "weighted"}},
        {**scope, "evidence_origin": "externally_reported_metrics"},
        {**scope, "source": {"kind": "original_dataset", "operation_id": None, "sha256": "same-bytes"}},
    ):
        result = assess_evaluation_compatibility(
            base, {"evaluation_evidence": altered, "accuracy": 0.9}
        )
        assert result["status"] == "DESCRIPTIVE_ONLY"
        assert result["causal_claim_supported"] is False
        assert result["reasons"]


def test_model_comparison_modes_allow_model_changes_only_on_verified_common_scope():
    evidence = {
        "model_id": "model-before",
        "model_sha256": "1" * 64,
        "dataset_id": "dataset",
        "evaluated_samples": 12,
        "target_column": "label",
        "partition_column": "fold",
        "evaluation_label": "holdout",
        "feature_columns": ["measurement"],
        "task_type": "classification",
        "output_interpretation": "direct_class_labels",
        "preprocessing": "none",
        "class_labels": ["negative", "positive"],
        "positive_class": "positive",
        "decision_threshold": 0.5,
        "metric_definitions": {"averages": "macro"},
        "evidence_origin": "locally_executed_evaluation",
        "source": {
            "kind": "repair_artifact",
            "operation_id": "selected-source",
            "sha256": "a" * 64,
        },
    }
    before = {"evaluation_evidence": evidence, "accuracy": 0.75}
    after_evidence = {
        **evidence,
        "model_id": "model-after",
        "model_sha256": "2" * 64,
    }
    after = {"evaluation_evidence": after_evidence, "accuracy": 0.83}

    strict = assess_evaluation_compatibility(before, after)
    assert strict["status"] == "DESCRIPTIVE_ONLY"
    model_comparison = assess_evaluation_compatibility(
        before, after, "model_versus_model"
    )
    assert model_comparison["status"] == "DESCRIPTIVE_ONLY"
    assert "Purpose-specific verified prediction" in model_comparison["reasons"][0]
    assert model_comparison["causal_claim_supported"] is False

    different_population = {
        "evaluation_evidence": {
            **after_evidence,
            "source": {**after_evidence["source"], "sha256": "b" * 64},
        },
        "accuracy": 0.83,
    }
    assert assess_evaluation_compatibility(
        before, different_population, "retraining_impact"
    )["status"] == "DESCRIPTIVE_ONLY"
    assert assess_evaluation_compatibility(
        before, after, "verified_matched_record"
    )["status"] == "MATCHED_COMPARISON_UNAVAILABLE"


def _purpose_fixture():
    left_protocol = {
        "task_type": "classification",
        "target_column": "outcome",
        "output_interpretation": "direct_class_labels",
        "metric_definitions": {"averages": "macro"},
        "class_labels": ["no", "yes"],
        "positive_class": "yes",
        "decision_threshold": 0.5,
        "feature_columns": ["feature_a"],
        "preprocessing": "none",
        "partition_column": "fold",
        "evaluation_label": "holdout",
    }
    right_protocol = dict(left_protocol)
    left = {
        "model_id": "model-a",
        "model_sha256": "a" * 64,
        "original_sha256": "d" * 64,
        "identity_scope": "original_dataset",
        "source": {"kind": "original_dataset", "operation_id": None, "sha256": "d" * 64},
        "protocol": left_protocol,
    }
    right = {
        **left,
        "model_id": "model-b",
        "model_sha256": "b" * 64,
        "source": {"kind": "repair_artifact", "operation_id": "repair-1", "sha256": "e" * 64},
        "protocol": right_protocol,
    }
    matched = {
        "status": "verified",
        "population_relationship": "partially_overlapping",
        "matched_record_count": 7,
    }
    return left, right, matched


def _fake_evaluation(model_id):
    return SimpleNamespace(model_artifact_id=model_id)


def test_all_comparison_purposes_apply_purpose_specific_eligibility():
    left, right, matched = _purpose_fixture()
    baseline, corrected = _fake_evaluation("model-a"), _fake_evaluation("model-b")

    strict = _assess_verified_comparison_purpose(
        "strict_identical_population", baseline, baseline, left, left,
        {**matched, "population_relationship": "identical"},
    )
    assert strict["status"] == "COMPARABLE"

    matched_only = _assess_verified_comparison_purpose(
        "verified_matched_record", baseline, corrected, left, right, matched,
    )
    assert matched_only["status"] == "COMPARABLE"
    assert "verified_matched_subset_metrics" in matched_only["permitted_calculations"]

    remediation = _assess_verified_comparison_purpose(
        "remediation_impact", baseline, baseline, left, {**right, "model_id": "model-a", "model_sha256": "a" * 64}, matched,
    )
    assert remediation["status"] == "COMPARABLE"

    same_model = _assess_verified_comparison_purpose(
        "model_versus_model", baseline, baseline, left, left,
        {**matched, "population_relationship": "identical"},
    )
    assert same_model["status"] == "DESCRIPTIVE_ONLY"
    assert "distinct_model_provenance" in same_model["failed_conditions"]

    model_comparison = _assess_verified_comparison_purpose(
        "model_versus_model", baseline, corrected, left, right,
        {**matched, "population_relationship": "identical"},
    )
    assert model_comparison["status"] == "COMPARABLE"

    no_retraining_provenance = _assess_verified_comparison_purpose(
        "retraining_impact", baseline, corrected, left, right,
        {**matched, "population_relationship": "identical"},
    )
    assert no_retraining_provenance["status"] == "DESCRIPTIVE_ONLY"
    assert "training_run_provenance" in no_retraining_provenance["failed_conditions"]

    left_run = {**left, "protocol": {**left["protocol"], "training_run_id": "run-a"}}
    right_run = {**right, "protocol": {**right["protocol"], "training_run_id": "run-b"}}
    retraining = _assess_verified_comparison_purpose(
        "retraining_impact", baseline, corrected, left_run, right_run,
        {**matched, "population_relationship": "identical"},
    )
    assert retraining["status"] == "COMPARABLE"

    partition = _assess_verified_comparison_purpose(
        "partition_impact", baseline, corrected, left, right, matched,
    )
    assert partition["status"] == "DESCRIPTIVE_ONLY"
    assert "partition_membership_semantics" in partition["failed_conditions"]

    descriptive = _assess_verified_comparison_purpose(
        "descriptive", baseline, corrected, left, right, matched,
    )
    assert descriptive["status"] == "DESCRIPTIVE_ONLY"


def test_generic_classification_aliases_are_not_copied_from_macro_values():
    from app.services.evaluation_execution import _classification_metrics

    metrics = _classification_metrics(
        ["a", "a", "b"], ["a", "b", "b"], ["a", "b"]
    )
    assert "precision" not in metrics
    assert "recall" not in metrics
    assert "f1" not in metrics
    assert "precision_macro" in metrics
    assert "generic precision alias is ambiguous" in metrics["unavailable_metrics"]["precision"]
    comparison = _compute_metric_comparison(
        {**metrics, "precision": 0.7},
        {**metrics, "precision": 0.8},
    )
    assert "precision" not in comparison["metric_deltas"]


def test_metric_comparison_is_task_aware_and_rejects_non_finite_values():
    classification = _compute_metric_comparison(
        {"task_type": "classification", "accuracy": 0.0, "mae": 9.0},
        {"task_type": "classification", "accuracy": 0.1, "mae": 2.0},
    )
    assert classification["metric_deltas"]["accuracy"] == pytest.approx(0.1)
    assert "mae" not in classification["metric_deltas"]

    regression = _compute_metric_comparison(
        {"task_type": "regression", "mae": -1.0, "accuracy": 0.9},
        {"task_type": "regression", "mae": -2.0, "accuracy": 1.0},
    )
    assert regression["metric_deltas"]["mae"] == -1.0
    assert "accuracy" not in regression["metric_deltas"]

    malformed = _compute_metric_comparison(
        {"task_type": "regression", "mae": float("nan")},
        {"task_type": "regression", "mae": 1.0},
    )
    assert malformed["metric_deltas"]["mae"] is None


def test_controlled_training_fails_closed_when_worker_gate_is_off(monkeypatch):
    monkeypatch.setenv("MODEL_WORKER_TRAINING_ENABLED", "false")
    with pytest.raises(HTTPException) as failure:
        train_controlled_linear(None, "owner", SimpleNamespace())
    assert failure.value.status_code == 503


def test_evaluation_capabilities_reflect_explicit_training_gate(client, monkeypatch):
    endpoint = "/api/v1/model-evaluations/capabilities"

    monkeypatch.setenv("MODEL_WORKER_TRAINING_ENABLED", "false")
    disabled = client.get(endpoint)
    assert disabled.status_code == 200
    assert disabled.json()["controlled_training"] is False

    monkeypatch.setenv("MODEL_WORKER_TRAINING_ENABLED", "true")
    enabled = client.get(endpoint)
    assert enabled.status_code == 200
    assert enabled.json()["controlled_training"] is True
    assert enabled.json()["supported_training_estimators"] == [
        "logistic_regression",
        "linear_regression",
    ]


def test_metric_comparison_reports_percentage_points_and_regression_direction():
    result = _compute_metric_comparison(
        {"task_type": "classification", "accuracy": 0.7, "f1_macro": 0.6},
        {"task_type": "classification", "accuracy": 0.75, "f1_macro": 0.62},
    )
    assert result["metric_deltas"]["accuracy"] == 0.05
    assert result["percentage_point_differences"]["accuracy"] == 5.0
    regression = _compute_metric_comparison(
        {"task_type": "regression", "mae": 4.0, "rmse": 5.0},
        {"task_type": "regression", "mae": 3.0, "rmse": 4.0},
    )
    assert regression["metric_directions"]["mae"] == "lower_is_better"
    assert _determine_conclusion(regression) == "improved"
