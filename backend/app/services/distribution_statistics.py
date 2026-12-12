"""Shared finite, schema-agnostic statistics for distribution comparisons."""

from __future__ import annotations

import math
from collections.abc import Mapping, Sequence
from typing import Any

import numpy as np


def _pooled_quantile_shares(
    reference_values: Sequence[float] | np.ndarray,
    comparison_values: Sequence[float] | np.ndarray,
    *,
    bins: int,
) -> tuple[np.ndarray, np.ndarray] | None:
    if bins < 1:
        return None
    reference = np.asarray(reference_values, dtype=float)
    comparison = np.asarray(comparison_values, dtype=float)
    reference = reference[np.isfinite(reference)]
    comparison = comparison[np.isfinite(comparison)]
    if len(reference) == 0 or len(comparison) == 0:
        return None
    pooled = np.concatenate((reference, comparison))
    with np.errstate(over="ignore", invalid="ignore"):
        edges = np.unique(np.quantile(pooled, np.linspace(0.0, 1.0, bins + 1)))
    if not np.all(np.isfinite(edges)):
        return None
    if len(edges) == 1:
        edges = np.array([
            np.nextafter(edges[0], -np.inf),
            np.nextafter(edges[0], np.inf),
        ])
    else:
        edges[0] = np.nextafter(edges[0], -np.inf)
        edges[-1] = np.nextafter(edges[-1], np.inf)
    if len(edges) < 2 or not np.all(np.diff(edges) > 0):
        return None
    reference_counts = np.histogram(reference, bins=edges)[0].astype(float)
    comparison_counts = np.histogram(comparison, bins=edges)[0].astype(float)
    if reference_counts.sum() <= 0 or comparison_counts.sum() <= 0:
        return None
    return (
        reference_counts / reference_counts.sum(),
        comparison_counts / comparison_counts.sum(),
    )


def population_stability_index(
    reference_values: Sequence[float] | np.ndarray,
    comparison_values: Sequence[float] | np.ndarray,
    *,
    bins: int,
    smoothing: float = 1e-6,
) -> float | None:
    """Calculate PSI with pooled-quantile bins and normalized proportion smoothing.

    The caller owns semantic type validation. Non-finite observations are
    excluded here; callers should report their counts separately.
    """
    if bins < 1 or not math.isfinite(smoothing) or smoothing <= 0:
        return None
    shares = _pooled_quantile_shares(
        reference_values,
        comparison_values,
        bins=bins,
    )
    if shares is None:
        return None
    reference_share, comparison_share = shares
    reference_share = (reference_share + smoothing) / (
        1 + smoothing * len(reference_share)
    )
    comparison_share = (comparison_share + smoothing) / (
        1 + smoothing * len(comparison_share)
    )
    with np.errstate(over="ignore", invalid="ignore", divide="ignore"):
        value = float(np.sum(
            (comparison_share - reference_share)
            * np.log(comparison_share / reference_share)
        ))
    if not math.isfinite(value):
        return None
    # Roundoff can create a tiny negative value for equal distributions.
    return max(0.0, value)


def histogram_overlap(
    reference_values: Sequence[float] | np.ndarray,
    comparison_values: Sequence[float] | np.ndarray,
    *,
    bins: int,
) -> float | None:
    """Calculate normalized overlap on the same pooled empirical-quantile bins."""
    shares = _pooled_quantile_shares(
        reference_values,
        comparison_values,
        bins=bins,
    )
    if shares is None:
        return None
    value = float(np.minimum(shares[0], shares[1]).sum())
    return value if math.isfinite(value) else None


def total_variation_distance(
    reference_counts: Mapping[Any, int | float],
    comparison_counts: Mapping[Any, int | float],
) -> float | None:
    """Calculate total variation over the union of category keys."""
    reference_total = sum(float(value) for value in reference_counts.values())
    comparison_total = sum(float(value) for value in comparison_counts.values())
    if (
        not math.isfinite(reference_total)
        or not math.isfinite(comparison_total)
        or reference_total <= 0
        or comparison_total <= 0
    ):
        return None
    categories = set(reference_counts) | set(comparison_counts)
    value = sum(
        abs(
            float(reference_counts.get(category, 0)) / reference_total
            - float(comparison_counts.get(category, 0)) / comparison_total
        )
        for category in categories
    ) / 2
    return value if math.isfinite(value) else None
