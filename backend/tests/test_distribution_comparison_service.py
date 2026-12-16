import hashlib

import numpy as np
import pandas as pd

from app.db.models import Dataset
from app.services.profiling_service import profile_dataframe
from app.services.workflow_service import distribution_comparison_evidence, distribution_metrics


def _dataset(storage, frame, *, dataset_id, file_name):
    original = next(path for source, path in storage.items() if source.name == "original")
    path = original / file_name
    if path.suffix.lower() == ".xlsx":
        frame.to_excel(path, index=False)
    else:
        frame.to_csv(path, index=False)
    return Dataset(
        id=dataset_id,
        name=dataset_id,
        type="tabular",
        format="XLSX" if path.suffix.lower() == ".xlsx" else "CSV",
        storage_filename=file_name,
        file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        profile=profile_dataframe(frame, path, dataset_name=dataset_id),
        sample_count=len(frame),
        feature_count=len(frame.columns),
    )


def test_distribution_comparison_aligns_schema_and_preserves_unavailable_features(isolated_storage):
    reference = _dataset(
        isolated_storage,
        pd.DataFrame({
            "signal": [0.0, 1.0, 2.0, 3.0],
            "segment": ["north", "north", "south", "south"],
            "reference_only": ["a", "b", "a", "b"],
        }),
        dataset_id="reference",
        file_name="reference.csv",
    )
    comparison = _dataset(
        isolated_storage,
        pd.DataFrame({
            "signal": [0.0, 1.0, 2.0, 3.0] * 2,
            "segment": ["north", "north", "north", "south"] * 2,
            "comparison_only": ["x"] * 8,
        }),
        dataset_id="comparison",
        file_name="comparison.csv",
    )

    evidence = distribution_comparison_evidence(reference, comparison)
    assert evidence["reference_population_size"] == 4
    assert evidence["comparison_population_size"] == 8
    assert evidence["features"]["signal"]["status"] == "measured"
    assert evidence["features"]["signal"]["psi"] == 0.0
    # TVD = 1/2 * (|1/2-3/4| + |1/2-1/4|) = 1/4.
    assert evidence["features"]["segment"]["distribution_delta"] == 0.25
    assert evidence["features"]["reference_only"]["status"] == "not_comparable"
    assert evidence["features"]["reference_only"]["distribution_delta"] is None
    assert evidence["features"]["comparison_only"]["status"] == "not_comparable"
    assert distribution_metrics(reference, comparison) == evidence["features"]


def test_distribution_comparison_rejects_type_mismatch_and_does_not_call_empty_numeric_zero(
    isolated_storage,
):
    reference = _dataset(
        isolated_storage,
        pd.DataFrame({
            "shared": [1.0, 2.0, 3.0],
            "empty_numeric": [np.nan, np.nan, np.nan],
        }),
        dataset_id="numeric",
        file_name="numeric.csv",
    )
    comparison = _dataset(
        isolated_storage,
        pd.DataFrame({
            "shared": ["1", "2", "3"],
            "empty_numeric": [np.nan, np.nan, np.nan],
        }),
        dataset_id="categorical",
        file_name="categorical.csv",
    )
    metrics = distribution_metrics(reference, comparison)
    assert metrics["shared"]["status"] == "incompatible_types"
    assert metrics["shared"]["kind"] == "unavailable"
    assert metrics["shared"]["psi"] is None
    assert metrics["empty_numeric"]["status"] == "insufficient_data"
    assert metrics["empty_numeric"]["psi"] is None


def test_distribution_comparison_excludes_non_finite_numeric_values_and_reports_invalid_rates(
    isolated_storage,
):
    reference = _dataset(
        isolated_storage,
        pd.DataFrame({"measurement": [1.0, np.inf, 2.0]}),
        dataset_id="non-finite-reference",
        file_name="non-finite-reference.csv",
    )
    comparison = _dataset(
        isolated_storage,
        pd.DataFrame({"measurement": [1.0, 2.0, 3.0]}),
        dataset_id="finite-comparison",
        file_name="finite-comparison.csv",
    )
    metric = distribution_metrics(reference, comparison)["measurement"]
    assert metric["status"] == "measured"
    assert np.isfinite(metric["psi"])
    assert metric["reference_non_missing_count"] == 2
    assert metric["reference_missing_rate"] == 1 / 3
    assert metric["missing_delta"] == 1 / 3


def test_distribution_comparison_acceptance_identical_populations_preserve_measured_zero(
    isolated_storage,
):
    reference_frame = pd.DataFrame({
        "record_key": [f"ref-{index:03d}" for index in range(100)],
        "measurement": np.arange(1, 101, dtype=float),
        "segment": ["A"] * 50 + ["B"] * 50,
        "constant_signal": [7.0] * 100,
        "nullable_signal": [np.nan if index % 10 == 0 else float(index) for index in range(100)],
    })
    # Separate source and row order; the feature distributions, not identities,
    # are the acceptance oracle.
    identical_frame = reference_frame.iloc[::-1].copy()
    identical_frame["record_key"] = [f"independent-{index:03d}" for index in range(100)]
    reference = _dataset(
        isolated_storage, reference_frame,
        dataset_id="acceptance-reference", file_name="acceptance-reference.csv",
    )
    identical = _dataset(
        isolated_storage, identical_frame,
        dataset_id="acceptance-identical", file_name="acceptance-identical.csv",
    )

    evidence = distribution_comparison_evidence(reference, identical)
    assert evidence["reference_population_size"] == 100
    assert evidence["comparison_population_size"] == 100
    assert evidence["features"]["measurement"]["psi"] == 0.0
    assert evidence["features"]["segment"]["distribution_delta"] == 0.0
    assert evidence["features"]["constant_signal"]["psi"] == 0.0
    assert evidence["features"]["nullable_signal"]["psi"] == 0.0
    assert evidence["features"]["nullable_signal"]["missing_delta"] == 0.0


def test_distribution_comparison_acceptance_known_numeric_shift_independent_psi_oracle(
    isolated_storage,
):
    reference_frame = pd.DataFrame({"measurement": np.arange(1, 101, dtype=float)})
    comparison_frame = pd.DataFrame({"measurement": np.arange(101, 201, dtype=float)})
    reference = _dataset(
        isolated_storage, reference_frame,
        dataset_id="numeric-reference", file_name="numeric-reference.csv",
    )
    comparison = _dataset(
        isolated_storage, comparison_frame,
        dataset_id="numeric-comparison", file_name="numeric-comparison.csv",
    )

    # Independent calculation from the documented five pooled-quantile bins
    # and normalized 1e-6 smoothing; this oracle does not call the production
    # distribution-statistics helper.
    pooled = np.concatenate((np.arange(1, 101, dtype=float), np.arange(101, 201, dtype=float)))
    edges = np.quantile(pooled, np.linspace(0.0, 1.0, 6))
    edges[0] = np.nextafter(edges[0], -np.inf)
    edges[-1] = np.nextafter(edges[-1], np.inf)
    reference_counts = np.histogram(np.arange(1, 101, dtype=float), bins=edges)[0]
    comparison_counts = np.histogram(np.arange(101, 201, dtype=float), bins=edges)[0]
    p = reference_counts / reference_counts.sum()
    q = comparison_counts / comparison_counts.sum()
    p = (p + 1e-6) / (1 + 1e-6 * len(p))
    q = (q + 1e-6) / (1 + 1e-6 * len(q))
    expected_psi = float(np.sum((q - p) * np.log(q / p)))
    assert np.isclose(expected_psi, 20.638652528476545, rtol=0, atol=1e-12)

    forward = distribution_metrics(reference, comparison)["measurement"]
    reverse = distribution_metrics(comparison, reference)["measurement"]
    assert forward["status"] == reverse["status"] == "measured"
    assert np.isclose(forward["psi"], expected_psi, rtol=0, atol=1e-12)
    assert np.isclose(reverse["psi"], expected_psi, rtol=0, atol=1e-12)
    # This endpoint exposes PSI, not mean differences; mean-shift claims are
    # therefore intentionally not part of its response contract.


def test_distribution_comparison_acceptance_categorical_tv_and_unequal_sizes(
    isolated_storage,
):
    reference_frame = pd.DataFrame({
        "segment": ["A"] * 50 + ["B"] * 50,
        "measurement": np.arange(1, 101, dtype=float),
    })
    shifted_categories = pd.DataFrame({
        "segment": ["A"] * 80 + ["B"] * 20,
        "measurement": np.arange(1, 101, dtype=float),
    })
    repeated_population = pd.concat([reference_frame, reference_frame], ignore_index=True)

    reference = _dataset(
        isolated_storage, reference_frame,
        dataset_id="categorical-reference", file_name="categorical-reference.csv",
    )
    shifted = _dataset(
        isolated_storage, shifted_categories,
        dataset_id="categorical-shift", file_name="categorical-shift.csv",
    )
    repeated = _dataset(
        isolated_storage, repeated_population,
        dataset_id="unequal-size-equivalent", file_name="unequal-size-equivalent.csv",
    )

    shifted_metric = distribution_metrics(reference, shifted)["segment"]
    assert np.isclose(shifted_metric["distribution_delta"], 0.3, rtol=0, atol=1e-15)
    assert np.isclose(
        distribution_metrics(shifted, reference)["segment"]["distribution_delta"],
        0.3,
        rtol=0,
        atol=1e-15,
    )

    new_category = _dataset(
        isolated_storage,
        pd.DataFrame({
            "segment": ["A"] * 50 + ["C"] * 50,
            "measurement": np.arange(1, 101, dtype=float),
        }),
        dataset_id="categorical-new-level",
        file_name="categorical-new-level.csv",
    )
    # A and B have 0.5/0.5; A and a previously unseen C have 0.5/0.5.
    # Over the aligned union A/B/C this yields TV = (0 + 0.5 + 0.5) / 2.
    new_level_metric = distribution_metrics(reference, new_category)["segment"]
    assert np.isclose(new_level_metric["distribution_delta"], 0.5, rtol=0, atol=1e-15)

    equivalent = distribution_comparison_evidence(reference, repeated)
    assert equivalent["reference_population_size"] == 100
    assert equivalent["comparison_population_size"] == 200
    assert equivalent["features"]["segment"]["distribution_delta"] == 0.0
    assert equivalent["features"]["measurement"]["psi"] == 0.0


def test_distribution_comparison_acceptance_schema_and_degenerate_features(
    isolated_storage,
):
    reference_frame = pd.DataFrame({
        "compatible_numeric": [1.0, 2.0, 3.0, 4.0],
        "type_conflict": [1.0, 2.0, 3.0, 4.0],
        "reference_only": ["left"] * 4,
        "all_null": [np.nan] * 4,
        "constant": [5.0] * 4,
    })
    comparison_frame = pd.DataFrame({
        "comparison_only": ["right"] * 4,
        "constant": [5.0] * 4,
        "all_null": [np.nan] * 4,
        "type_conflict": ["one", "two", "one", "two"],
        "compatible_numeric": [1.0, 2.0, 3.0, 4.0],
    })
    reference = _dataset(
        isolated_storage, reference_frame,
        dataset_id="schema-reference", file_name="schema-reference.csv",
    )
    comparison = _dataset(
        isolated_storage, comparison_frame,
        dataset_id="schema-comparison", file_name="schema-comparison.csv",
    )
    features = distribution_comparison_evidence(reference, comparison)["features"]

    assert features["compatible_numeric"]["status"] == "measured"
    assert features["compatible_numeric"]["psi"] == 0.0
    assert features["reference_only"]["status"] == "not_comparable"
    assert features["comparison_only"]["status"] == "not_comparable"
    assert features["type_conflict"]["status"] == "incompatible_types"
    assert features["type_conflict"]["psi"] is None
    assert features["all_null"]["status"] == "insufficient_data"
    assert features["all_null"]["psi"] is None
    assert features["constant"]["status"] == "measured"
    assert features["constant"]["psi"] == 0.0


def test_distribution_comparison_reads_xlsx_and_preserves_equivalent_metrics(
    isolated_storage,
):
    frame = pd.DataFrame({
        "measurement": [1.0, 2.0, 3.0, 4.0],
        "segment": ["α", "α", "β", "β"],
    })
    csv_dataset = _dataset(
        isolated_storage, frame, dataset_id="csv-equivalent",
        file_name="equivalent.csv",
    )
    xlsx_dataset = _dataset(
        isolated_storage, frame, dataset_id="xlsx-equivalent",
        file_name="equivalent.xlsx",
    )

    compared = distribution_comparison_evidence(csv_dataset, xlsx_dataset)

    assert compared["reference_population_size"] == 4
    assert compared["comparison_population_size"] == 4
    assert compared["features"]["measurement"]["psi"] == 0.0
    assert compared["features"]["segment"]["distribution_delta"] == 0.0
