"""Bounded, disposable service benchmark for distribution comparison.

Run from ``backend`` with ``python scripts/benchmark_distribution_comparisons.py``.
The script creates all fixtures beneath a temporary directory and never opens
the application database or the configured project storage directory.
"""

from __future__ import annotations

import hashlib
import json
import statistics
import tempfile
import time
import tracemalloc
from pathlib import Path
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.db.models import Dataset
from app.services.partition_distribution_service import compare_dataset_partitions
from app.services.profiling_service import profile_dataframe
from app.services.workflow_service import distribution_comparison_evidence
from app.utils import file_storage


ROWS = (100, 1_000, 10_000)
FEATURES = 8
REPETITIONS = 3


def fixture_frame(rows: int, offset: int = 0) -> pd.DataFrame:
    values = np.arange(rows, dtype=float) + offset
    frame = {
        f"numeric_{index}": values * (index + 1)
        for index in range(FEATURES - 2)
    }
    frame.update({
        "category": np.where(values.astype(int) % 3 == 0, "α", "β"),
        "split": np.where(values.astype(int) % 2 == 0, "train", "test"),
    })
    return pd.DataFrame(frame)


def persist_fixture(frame: pd.DataFrame, name: str) -> Dataset:
    path = file_storage.ORIGINAL_DIR / f"{name}.csv"
    frame.to_csv(path, index=False)
    profile = profile_dataframe(frame, path, dataset_name=name)
    profile["analysis_columns"] = {
        "split_column": "split",
        "target_column": None,
    }
    profile["split_strategy"] = {"strategy": "existing"}
    return Dataset(
        id=name,
        name=name,
        type="tabular",
        format="CSV",
        storage_filename=path.name,
        file_sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
        profile=profile,
        sample_count=len(frame),
        feature_count=len(frame.columns),
    )


def measure(function):
    tracemalloc.start()
    started = time.perf_counter()
    result = function()
    duration = time.perf_counter() - started
    _, peak_python_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    payload_bytes = len(json.dumps(result, ensure_ascii=False, allow_nan=False).encode("utf-8"))
    return duration, peak_python_bytes, payload_bytes


def main() -> None:
    results = []
    with tempfile.TemporaryDirectory(prefix="dlcv-distribution-benchmark-") as folder:
        root = Path(folder)
        original = root / "original"
        original.mkdir()
        file_storage.ORIGINAL_DIR = original

        for rows in ROWS:
            reference = persist_fixture(fixture_frame(rows), f"reference-{rows}")
            comparison = persist_fixture(
                fixture_frame(rows, offset=rows // 4), f"comparison-{rows}"
            )
            cases = {
                "distribution_shift_service": lambda: distribution_comparison_evidence(
                    reference, comparison
                ),
                "partition_comparison_service": lambda: compare_dataset_partitions(
                    reference,
                    reference_partition="train",
                    comparison_partition="test",
                ),
            }
            for name, operation in cases.items():
                cold = measure(operation)
                repeated = [measure(operation) for _ in range(REPETITIONS)]
                durations = [item[0] for item in repeated]
                results.append({
                    "module": name,
                    "format": "CSV",
                    "rows_per_dataset": rows,
                    "features_including_split": FEATURES,
                    "cold_seconds": cold[0],
                    "warm_median_seconds": statistics.median(durations),
                    "warm_range_seconds": [min(durations), max(durations)],
                    "peak_python_allocation_bytes_observed": max(item[1] for item in repeated),
                    "response_json_bytes": repeated[-1][2],
                    "repetitions": REPETITIONS,
                })

    print(json.dumps({
        "environment": {
            "python": __import__("platform").python_version(),
            "pandas": pd.__version__,
            "numpy": np.__version__,
            "rows": list(ROWS),
            "features_including_split": FEATURES,
            "database": "not used",
            "storage": "temporary directory",
            "memory_metric": "tracemalloc Python allocations; excludes native allocator RSS",
        },
        "results": results,
    }, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
