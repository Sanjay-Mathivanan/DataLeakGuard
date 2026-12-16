"""Shared normalization and safe ordering for configured split labels."""

from __future__ import annotations

from typing import Iterable

import pandas as pd


TEMPORAL_PARTITION_RANK = {
    "train": 0,
    "training": 0,
    "validation": 1,
    "val": 1,
    "test": 2,
    "testing": 2,
}


def normalize_partition_label(value: object) -> str:
    """Normalize spelling/case without inventing semantics for custom labels."""
    if value is None:
        return ""
    try:
        if bool(pd.isna(value)):
            return ""
    except (TypeError, ValueError):
        pass
    return str(value).strip().casefold()


def order_temporal_partitions(
    labels: Iterable[object],
) -> list[str] | None:
    """Return a conventional train-to-test order, or None if it is ambiguous.

    Arbitrary labels are retained by non-temporal detectors, but chronology is
    never inferred from alphabetical order. A future-prediction chronology
    needs identifiable training and testing partitions.
    """
    normalized = sorted(
        {
            label
            for value in labels
            if (label := normalize_partition_label(value))
        }
    )
    if not normalized:
        return None

    ranks: dict[int, str] = {}
    for label in normalized:
        rank = TEMPORAL_PARTITION_RANK.get(label)
        if rank is None or rank in ranks:
            return None
        ranks[rank] = label

    if 0 not in ranks or 2 not in ranks:
        return None
    return [ranks[rank] for rank in sorted(ranks)]


def unrecognized_temporal_partitions(labels: Iterable[object]) -> list[str]:
    """Return configured labels whose chronological role is not known."""
    return sorted(
        {
            label
            for value in labels
            if (label := normalize_partition_label(value))
            and label not in TEMPORAL_PARTITION_RANK
        }
    )
