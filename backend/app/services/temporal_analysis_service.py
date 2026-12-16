"""Shared, schema-independent temporal partition evaluation."""

from __future__ import annotations

from typing import Any

import pandas as pd

from app.services.partition_utils import (
    normalize_partition_label,
    order_temporal_partitions,
    unrecognized_temporal_partitions,
)
from app.services.profiling_service import parse_datetime_series


def evaluate_temporal_partitions(
    frame: pd.DataFrame,
    time_column: str,
    split_column: str,
) -> dict[str, Any]:
    """Parse timestamps like the profiler and evaluate ordered partition ranges.

    Timestamps are normalized to UTC and then represented as naive UTC values
    for stable compatibility with historical finding evidence. Each violation
    includes source dataframe positions and timestamp values for affected rows.
    """
    if time_column not in frame.columns or split_column not in frame.columns:
        raise ValueError("Configured timestamp and split columns must exist")

    parsed = parse_datetime_series(frame[time_column]).dt.tz_convert(None)
    partitions = frame[split_column].map(normalize_partition_label)
    valid = parsed.notna() & partitions.ne("")
    source_position_by_index = {
        index: position for position, index in enumerate(frame.index)
    }

    split_ranges: dict[str, dict[str, Any]] = {}
    for label in sorted(set(partitions[valid].tolist())):
        values = parsed[valid & partitions.eq(label)]
        if values.empty:
            continue
        split_ranges[label] = {
            "min_time": values.min().isoformat(),
            "max_time": values.max().isoformat(),
            "valid_rows": int(len(values)),
        }

    ordered = order_temporal_partitions(split_ranges)
    violations: list[dict[str, Any]] = []
    if ordered is not None:
        for earlier_index, earlier in enumerate(ordered):
            earlier_max = parsed[valid & partitions.eq(earlier)].max()
            for later in ordered[earlier_index + 1 :]:
                later_min = parsed[valid & partitions.eq(later)].min()
                if later_min > earlier_max:
                    continue

                earlier_affected = frame.index[
                    valid
                    & partitions.eq(earlier)
                    & parsed.ge(later_min)
                ].tolist()
                later_affected = frame.index[
                    valid
                    & partitions.eq(later)
                    & parsed.le(earlier_max)
                ].tolist()
                affected_positions = sorted(
                    {
                        source_position_by_index[index]
                        for index in set(earlier_affected) | set(later_affected)
                    }
                )
                affected_records = [
                    {
                        "row_index": position,
                        "partition": str(partitions.iloc[position]),
                        "timestamp": parsed.iloc[position].isoformat(),
                    }
                    for position in affected_positions
                ]
                violations.append(
                    {
                        "earlier_split": earlier,
                        "later_split": later,
                        "earlier_max_timestamp": earlier_max.isoformat(),
                        "later_min_timestamp": later_min.isoformat(),
                        "boundary_overlap": bool(later_min == earlier_max),
                        "affected_records": affected_records,
                    }
                )

    labels = sorted(set(partitions.tolist()) - {""})
    return {
        "parsed_times": parsed,
        "partition_labels": partitions,
        "splits": split_ranges,
        "ordered_partitions": ordered,
        "unrecognized_partition_values": unrecognized_temporal_partitions(labels),
        "invalid_timestamp_rows": int(parsed.isna().sum()),
        "missing_split_rows": int(partitions.eq("").sum()),
        "violations": violations,
    }
