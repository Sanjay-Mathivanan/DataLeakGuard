import hashlib

import numpy as np
import pandas as pd
import pytest

from app.db.models import Dataset
from app.services.partition_distribution_service import (
    compare_dataset_partitions,
    partition_configuration_sha256,
)
from app.services import partition_distribution_service
from app.services.profiling_service import profile_dataframe


def _dataset(storage, frame, *, name, stem, split, target):
    filename = stem if stem.endswith(".xlsx") else f"{stem}.csv"
    original_directory = next(
        value for source, value in storage.items() if source.name == "original"
    )
    path = original_directory / filename
    if path.suffix == ".xlsx":
        frame.to_excel(path, index=False)
    else:
        frame.to_csv(path, index=False)
    profile = profile_dataframe(frame, path, dataset_name=name)
    profile["analysis_columns"] = {
        "split_column": split,
        "target_column": target,
    }
    profile["split_strategy"] = {"strategy": "existing"}
    return Dataset(
        id=f"dataset-{stem}",
        name=name,
        type="tabular",
        format="XLSX" if path.suffix == ".xlsx" else "CSV",
        storage_filename=filename,
        file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        profile=profile,
        sample_count=len(frame),
        feature_count=len(frame.columns),
    )


@pytest.mark.parametrize(
    ("name", "schema"),
    [
        (
            "Manufacturing records",
            {
                "vibration_level": [1, 2, 3, 4, 5, 6, 20, 21, 22, 23, 24, 25],
                "production_line": ["a"] * 6 + ["b"] * 6,
                "quality_state": ["ok", "ok", "review"] * 4,
                "fold_name": ["development"] * 6 + ["holdout"] * 6,
            },
        ),
        (
            "Education records",
            {
                "assessment_points": [40, 42, 43, 44, 46, 48, 80, 82, 83, 84, 86, 88],
                "campus_category": ["north"] * 6 + ["south"] * 6,
                "completion_flag": ["yes", "no"] * 6,
                "evaluation_group": ["learn"] * 6 + ["validate"] * 6,
            },
        ),
    ],
)
def test_partition_comparison_uses_generic_schema_and_user_selected_labels(
    isolated_storage, name, schema
):
    frame = pd.DataFrame(schema)
    split = "fold_name" if "fold_name" in frame else "evaluation_group"
    target = "quality_state" if "quality_state" in frame else "completion_flag"
    labels = sorted(frame[split].unique())
    dataset = _dataset(
        isolated_storage,
        frame,
        name=name,
        stem=f"fixture-{len(frame.columns)}-{labels[0]}",
        split=split,
        target=target,
    )

    result = compare_dataset_partitions(
        dataset,
        reference_partition=labels[0],
        comparison_partition=labels[1],
    )

    assert result["split_column"] == split
    assert result["reference_partition"] == labels[0]
    assert result["comparison_partition"] == labels[1]
    assert result["partition_row_counts"] == {labels[0]: 6, labels[1]: 6}
    assert set(result["features"]) == {
        column for column in frame.columns if column not in {split, target}
    }
    assert result["summary"]["feature_count"] == 2
    assert result["features"][next(
        column for column in result["features"] if frame[column].dtype.kind in "iu"
    )]["kolmogorov_smirnov_statistic"] > 0
    assert result["target"]["status"] == "analyzed"
    assert result["target"]["column"] == target


def test_population_percentages_expose_full_and_selected_denominators(
    isolated_storage,
):
    frame = pd.DataFrame({
        "measurement": range(100),
        "split": ["train"] * 50 + ["test"] * 20 + ["validation"] * 20 + [None] * 10,
    })
    dataset = _dataset(
        isolated_storage, frame, name="Population fixture", stem="population",
        split="split", target=None,
    )

    result = compare_dataset_partitions(
        dataset, reference_partition="train", comparison_partition="test"
    )
    population = result["population_summary"]

    assert population["total_dataset_rows"] == 100
    assert population["assigned_rows"] == 90
    assert population["unassigned_rows"] == 10
    assert population["selected_rows"] == 70
    assert population["outside_selected_rows"] == 30
    full_shares = {
        item["label"]: item["percentage"]
        for item in population["partition_populations"]
    }
    assert full_shares == {
        "train": 50.0, "test": 20.0, "validation": 20.0,
    }
    selected_shares = {
        item["label"]: item["percentage"]
        for item in population["selected_partition_populations"]
    }
    assert selected_shares["train"] == pytest.approx(50 / 70 * 100)
    assert selected_shares["test"] == pytest.approx(20 / 70 * 100)
    assert population["percentage_unit"] == "percent_0_to_100"


def test_legacy_label_selection_rejects_colliding_typed_display_values(
    isolated_storage, monkeypatch,
):
    source_frame = pd.DataFrame({
        "measurement": [1, 2, 3, 4],
        "split": pd.Series([1, "1", 2, "2"], dtype=object),
    })
    dataset = _dataset(
        isolated_storage, source_frame, name="Typed collision",
        stem="typed-collision", split="split", target=None,
    )
    monkeypatch.setattr(
        partition_distribution_service,
        "read_tabular_frame",
        lambda _path: source_frame,
    )

    with pytest.raises(ValueError, match="ambiguous after display conversion"):
        compare_dataset_partitions(
            dataset, reference_partition="1", comparison_partition="2"
        )


def test_partition_comparison_reads_xlsx_with_unicode_schema(isolated_storage):
    frame = pd.DataFrame({
        "mesure_μ": [1.0, 2.0, 11.0, 12.0],
        "partition": ["développement", "développement", "holdout/β", "holdout/β"],
    })
    dataset = _dataset(
        isolated_storage, frame, name="Spreadsheet fixture",
        stem="spreadsheet.xlsx", split="partition", target=None,
    )

    result = compare_dataset_partitions(
        dataset,
        reference_partition="développement",
        comparison_partition="holdout/β",
    )

    assert result["partition_row_counts"] == {
        "développement": 2, "holdout/β": 2,
    }
    assert result["features"]["mesure_μ"]["reference"]["mean"] == 1.5


def test_partition_comparison_requires_saved_split_configuration(isolated_storage, tmp_path):
    source = tmp_path / "unconfigured.csv"
    frame = pd.DataFrame({"measurement": [1, 2], "partition": ["a", "b"]})
    frame.to_csv(source, index=False)
    dataset = Dataset(
        id="without-config",
        name="Unconfigured",
        type="tabular",
        format="CSV",
        storage_filename=source.name,
        profile=profile_dataframe(frame, source),
    )
    # The generic file resolver is storage-scoped; the missing configuration
    # must be rejected before an attempt is made to read this external path.
    with pytest.raises(ValueError, match="persisted split-column configuration"):
        compare_dataset_partitions(
            dataset,
            reference_partition="a",
            comparison_partition="b",
        )


def test_partition_comparison_rejects_missing_and_identical_partition_labels(isolated_storage):
    frame = pd.DataFrame({
        "metric": [1, 2, 3, 4],
        "partition_label": ["alpha", "alpha", "beta", "beta"],
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Arbitrary partitions",
        stem="partition-labels",
        split="partition_label",
        target=None,
    )
    with pytest.raises(ValueError, match="must be different"):
        compare_dataset_partitions(
            dataset,
            reference_partition="alpha",
            comparison_partition="alpha",
        )
    with pytest.raises(ValueError, match="not present"):
        compare_dataset_partitions(
            dataset,
            reference_partition="alpha",
            comparison_partition="not-a-partition",
        )


def test_small_samples_are_marked_insufficient_not_passed(isolated_storage):
    frame = pd.DataFrame({
        "numeric_value": [1, 100],
        "split_marker": ["left", "right"],
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Small fixture",
        stem="small-partitions",
        split="split_marker",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="left",
        comparison_partition="right",
    )
    assert result["features"]["numeric_value"]["status"] == "insufficient_data"
    assert result["summary"]["status"] == "insufficient_data"
    assert result["target"]["status"] == "skipped"


def test_partition_labels_are_not_normalized_into_same_membership(isolated_storage):
    frame = pd.DataFrame({
        "measurement": [1, 2, 9, 10],
        "partition_marker": ["train", "train", " train ", " train "],
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Whitespace-distinct labels",
        stem="whitespace-labels",
        split="partition_marker",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition=" train ",
    )
    assert result["partition_row_counts"] == {"train": 2, " train ": 2}
    assert result["partition_provenance"]["record_identity_status"] == "not_verified"
    assert result["summary"]["status"] != "significant_distribution_difference"


def test_partition_approximate_ks_does_not_claim_significance(isolated_storage):
    frame = pd.DataFrame({
        "metric": list(range(20)) + list(range(100, 120)),
        "fold_marker": ["development"] * 20 + ["holdout"] * 20,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Exploratory test",
        stem="exploratory-ks",
        split="fold_marker",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="development",
        comparison_partition="holdout",
    )
    metric = result["features"]["metric"]
    assert metric["kolmogorov_smirnov_p_value_approximate"] is not None
    assert metric["status"] == "potential_distribution_shift"
    assert result["summary"]["significant_difference_count"] == 0
    assert result["summary"]["review_threshold_exceedance_count"] == 1
    assert "multiple feature testing" in " ".join(metric["method_limitations"])


def test_partition_comparison_preserves_numeric_target_semantics(isolated_storage):
    frame = pd.DataFrame({
        "measurement": [0, 1, 10, 11],
        "response_measure": [1.0, 2.0, 9.0, 10.0],
        "fold_marker": ["development", "development", "holdout", "holdout"],
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Numeric target fixture",
        stem="numeric-target",
        split="fold_marker",
        target="response_measure",
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="development",
        comparison_partition="holdout",
    )
    assert result["target"]["status"] == "analyzed"
    assert result["target"]["kind"] == "numeric"
    assert result["target"]["reference"]["mean"] == 1.5
    assert result["target"]["comparison"]["mean"] == 9.5
    assert result["target"]["mean_difference"] == 8.0


def _independent_psi(reference, comparison, *, bins=10, smoothing=1e-6):
    """Test oracle for the documented pooled-quantile PSI, independent of app code."""
    reference = np.asarray(reference, dtype=float)
    comparison = np.asarray(comparison, dtype=float)
    edges = np.unique(np.quantile(
        np.concatenate((reference, comparison)),
        np.linspace(0, 1, bins + 1),
    ))
    if len(edges) == 1:
        edges = np.array([np.nextafter(edges[0], -np.inf), np.nextafter(edges[0], np.inf)])
    else:
        edges[0] = np.nextafter(edges[0], -np.inf)
        edges[-1] = np.nextafter(edges[-1], np.inf)
    left = np.histogram(reference, bins=edges)[0] / len(reference)
    right = np.histogram(comparison, bins=edges)[0] / len(comparison)
    left = (left + smoothing) / (1 + smoothing * len(left))
    right = (right + smoothing) / (1 + smoothing * len(right))
    return float(np.sum((right - left) * np.log(right / left)))


def test_partition_counts_and_unselected_population_are_accounted_for(isolated_storage):
    frame = pd.DataFrame({
        "measurement": list(range(100)),
        "partition marker": ["development"] * 60 + ["calibration"] * 20 + ["holdout"] * 20,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Uneven partitions",
        stem="uneven-partitions",
        split="partition marker",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="development",
        comparison_partition="holdout",
    )
    assert len(frame) == 100
    assert result["partition_row_counts"] == {"development": 60, "holdout": 20}
    assert result["rows_with_other_or_missing_partition"] == 20
    assert 60 / len(frame) == pytest.approx(0.60)
    assert 20 / len(frame) == pytest.approx(0.20)
    assert 60 / (60 + 20) == pytest.approx(0.75)
    assert 20 / (60 + 20) == pytest.approx(0.25)
    # The response intentionally supplies counts, not an ambiguous percentage denominator.
    assert "partition_percentages" not in result


def test_equal_normalized_distributions_with_unequal_partition_sizes(isolated_storage):
    values = list(range(1, 101))
    frame = pd.DataFrame({
        "measurement": values + values + values,
        "segment": (["A"] * 50 + ["B"] * 50)
        + (["A"] * 50 + ["B"] * 50) * 2,
        "fold": ["train"] * 100 + ["test"] * 200,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Unequal but equivalent distributions",
        stem="unequal-equivalent",
        split="fold",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    assert result["partition_row_counts"] == {"train": 100, "test": 200}
    numeric = result["features"]["measurement"]
    categorical = result["features"]["segment"]
    assert numeric["population_stability_index"] == 0
    assert numeric["histogram_overlap"] == 1
    assert categorical["total_variation_distance"] == 0
    categories = {row["category"]: row for row in categorical["categories"]}
    assert categories["A"]["reference_percentage"] == 50
    assert categories["A"]["comparison_percentage"] == 50
    assert categories["B"]["reference_percentage"] == 50
    assert categories["B"]["comparison_percentage"] == 50


def test_known_numeric_and_categorical_shift_match_independent_oracles(isolated_storage):
    frame = pd.DataFrame({
        "measurement": list(range(1, 101)) + list(range(101, 201)),
        "segment": ["A"] * 50 + ["B"] * 50 + ["A"] * 80 + ["B"] * 20,
        "fold": ["train"] * 100 + ["test"] * 100,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Known shift",
        stem="known-shift",
        split="fold",
        target=None,
    )
    forward = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    reverse = compare_dataset_partitions(
        dataset,
        reference_partition="test",
        comparison_partition="train",
    )
    numeric = forward["features"]["measurement"]
    assert numeric["reference"]["mean"] == pytest.approx(50.5)
    assert numeric["comparison"]["mean"] == pytest.approx(150.5)
    assert numeric["mean_difference"] == pytest.approx(100)
    expected_psi = _independent_psi(range(1, 101), range(101, 201))
    assert numeric["population_stability_index"] == pytest.approx(expected_psi, abs=1e-12)
    assert reverse["features"]["measurement"]["mean_difference"] == pytest.approx(-100)
    assert reverse["features"]["measurement"]["population_stability_index"] == pytest.approx(
        expected_psi, abs=1e-12
    )

    categorical = forward["features"]["segment"]
    assert categorical["total_variation_distance"] == pytest.approx(0.30, abs=1e-15)
    assert reverse["features"]["segment"]["total_variation_distance"] == pytest.approx(
        0.30, abs=1e-15
    )
    assert categorical["status"] == "potential_distribution_shift"


def test_new_categories_use_union_and_target_types_follow_profile_semantics(isolated_storage):
    frame = pd.DataFrame({
        "segment": ["A"] * 50 + ["B"] * 50 + ["A"] * 50 + ["C"] * 50,
        "classification label": ["negative"] * 70 + ["positive"] * 30
        + ["negative"] * 40 + ["positive"] * 60,
        "regression value": list(range(1, 101)) + list(range(101, 201)),
        "fold": ["train"] * 100 + ["test"] * 100,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Target and category semantics",
        stem="target-semantics",
        split="fold",
        target="classification label",
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    assert result["features"]["segment"]["total_variation_distance"] == pytest.approx(
        0.5, abs=1e-15
    )
    assert result["features"]["segment"]["unseen_category_count"] == 2
    assert result["target"]["kind"] == "categorical"
    assert result["target"]["total_variation_distance"] == pytest.approx(0.30, abs=1e-15)
    # The API contract has no explicit task_type field: numeric targets are
    # numeric and string targets categorical according to the persisted profile.
    profile = dict(dataset.profile)
    profile["analysis_columns"] = {
        "split_column": "fold",
        "target_column": "regression value",
    }
    dataset.profile = profile
    regression = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    assert regression["target"]["kind"] == "numeric"
    assert regression["target"]["reference"]["mean"] == pytest.approx(50.5)
    assert regression["target"]["comparison"]["mean"] == pytest.approx(150.5)
    assert regression["target"]["mean_difference"] == pytest.approx(100)
    assert "task_type" not in regression["target"]


def test_multiclass_target_distribution_and_low_cardinality_numeric_target(isolated_storage):
    frame = pd.DataFrame({
        "class label": ["A"] * 50 + ["B"] * 30 + ["C"] * 20
        + ["A"] * 20 + ["B"] * 50 + ["C"] * 30,
        "integer response": [0] * 50 + [1] * 50 + [0] * 30 + [1] * 70,
        "fold": ["train"] * 100 + ["test"] * 100,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Multiclass and integer target",
        stem="multiclass-integer-target",
        split="fold",
        target="class label",
    )
    multiclass = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    assert multiclass["target"]["kind"] == "categorical"
    assert multiclass["target"]["total_variation_distance"] == pytest.approx(
        0.30, abs=1e-15
    )
    categories = {row["category"]: row for row in multiclass["target"]["categories"]}
    assert categories["A"]["reference_percentage"] == 50
    assert categories["B"]["comparison_percentage"] == 50
    assert categories["C"]["comparison_percentage"] == 30

    dataset.profile["analysis_columns"]["target_column"] = "integer response"
    integer_target = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    assert integer_target["target"]["kind"] == "numeric"
    assert integer_target["target"]["reference"]["mean"] == pytest.approx(0.5)
    assert integer_target["target"]["comparison"]["mean"] == pytest.approx(0.7)
    assert integer_target["target"]["mean_difference"] == pytest.approx(0.2)


def test_partition_label_identity_preserves_case_whitespace_and_unicode(isolated_storage):
    labels = ["train", "Train", "TRAIN", "train ", "développement", "holdout/β"]
    frame = pd.DataFrame({
        "measurement": list(range(len(labels) * 2)),
        "fold label": [label for label in labels for _ in range(2)],
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Exact label identity",
        stem="exact-labels",
        split="fold label",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="train ",
    )
    assert result["partition_row_counts"] == {"train": 2, "train ": 2}
    unicode_result = compare_dataset_partitions(
        dataset,
        reference_partition="développement",
        comparison_partition="holdout/β",
    )
    assert unicode_result["partition_row_counts"] == {
        "développement": 2,
        "holdout/β": 2,
    }


def test_partition_configuration_fingerprint_tracks_target_and_profile_kinds():
    original = {
        "analysis_columns": {"split_column": "fold", "target_column": "target_a"},
        "split_strategy": {"strategy": "existing"},
        "column_profiles": [
            {"name": "fold", "kind": "categorical"},
            {"name": "target_a", "kind": "numeric"},
        ],
    }
    baseline = partition_configuration_sha256(original)
    changed_target = {
        **original,
        "analysis_columns": {"split_column": "fold", "target_column": "target_b"},
    }
    changed_kind = {
        **original,
        "column_profiles": [
            {"name": "fold", "kind": "categorical"},
            {"name": "target_a", "kind": "categorical"},
        ],
    }
    assert partition_configuration_sha256(changed_target) != baseline
    assert partition_configuration_sha256(changed_kind) != baseline


def test_missing_split_column_and_all_null_split_fail_without_fake_comparison(isolated_storage):
    missing_column_frame = pd.DataFrame({"measurement": [1, 2], "fold": ["a", "b"]})
    missing_column_dataset = _dataset(
        isolated_storage,
        missing_column_frame,
        name="Missing configured split",
        stem="missing-configured-split",
        split="absent-column",
        target=None,
    )
    with pytest.raises(ValueError, match="not present in the source dataset"):
        compare_dataset_partitions(
            missing_column_dataset,
            reference_partition="a",
            comparison_partition="b",
        )

    all_null_frame = pd.DataFrame({
        "measurement": [1, 2],
        "fold": pd.Series([None, None], dtype="object"),
    })
    all_null_dataset = _dataset(
        isolated_storage,
        all_null_frame,
        name="Null split",
        stem="null-split",
        split="fold",
        target=None,
    )
    with pytest.raises(ValueError, match="not present"):
        compare_dataset_partitions(
            all_null_dataset,
            reference_partition="a",
            comparison_partition="b",
        )


def test_constant_nullable_and_all_null_features_preserve_measurement_states(isolated_storage):
    frame = pd.DataFrame({
        "constant signal": [7.0] * 8,
        "nullable signal": [1.0, 2.0, np.nan, 4.0] * 2,
        "empty signal": [None] * 8,
        "fold": ["train"] * 4 + ["test"] * 4,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Degenerate feature states",
        stem="degenerate-feature-states",
        split="fold",
        target=None,
    )
    result = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )
    constant = result["features"]["constant signal"]
    assert constant["population_stability_index"] == 0
    assert constant["histogram_overlap"] == 1
    nullable = result["features"]["nullable signal"]
    assert nullable["reference_missing"] == 1
    assert nullable["comparison_missing"] == 1
    assert nullable["reference_non_missing"] == 3
    assert nullable["comparison_non_missing"] == 3
    assert nullable["population_stability_index"] == 0
    empty = result["features"]["empty signal"]
    assert empty["status"] == "insufficient_data"
    assert empty.get("population_stability_index") is None


def test_target_profile_kind_is_respected_and_datetime_target_is_not_mislabeled_categorical(
    isolated_storage,
):
    frame = pd.DataFrame({
        "encoded response": [0, 0, 1, 1, 0, 1, 1, 1],
        "timestamp response": [
            "2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04",
            "2026-02-01", "2026-02-02", "2026-02-03", "2026-02-04",
        ],
        "fold": ["train"] * 4 + ["test"] * 4,
    })
    dataset = _dataset(
        isolated_storage,
        frame,
        name="Target semantic types",
        stem="target-semantic-types",
        split="fold",
        target="encoded response",
    )
    profiles = list(dataset.profile["column_profiles"])
    for item in profiles:
        if item.get("name") == "encoded response":
            item["kind"] = "categorical"
    dataset.profile["column_profiles"] = profiles

    categorical_target = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )["target"]
    assert categorical_target["kind"] == "categorical"
    assert categorical_target["total_variation_distance"] == pytest.approx(0.25)

    dataset.profile["analysis_columns"]["target_column"] = "timestamp response"
    datetime_target = compare_dataset_partitions(
        dataset,
        reference_partition="train",
        comparison_partition="test",
    )["target"]
    assert datetime_target["status"] == "unsupported"
    assert datetime_target["kind"] == "datetime"
    assert "no classification/regression distribution was inferred" in datetime_target["reason"]
