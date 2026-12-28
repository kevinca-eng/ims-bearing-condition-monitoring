"""A deliberately simple threshold alarm.

Baseline  : the first hours of the run, assumed healthy.
Threshold : baseline mean + k * baseline standard deviation.
Alarm     : raised when the indicator has been above the threshold for
            `persistence` consecutive snapshots. The alarm time is the time of
            the confirming snapshot, i.e. when an operator would actually have
            been told, not the first exceedance.
"""
from __future__ import annotations

from dataclasses import dataclass

from numbers import Integral

import numpy as np


@dataclass(frozen=True)
class AlarmResult:
    threshold: float
    index: int | None  # index of the confirming snapshot, None if never raised


def threshold_alarm(
    values: np.ndarray, n_baseline: int, k: float = 5.0, persistence: int = 3,
    *, reset_before: np.ndarray | None = None,
) -> AlarmResult:
    values = np.asarray(values, dtype=float)
    if values.ndim != 1 or not np.isfinite(values).all():
        raise ValueError("Indicator must be a finite one-dimensional series")
    if not isinstance(n_baseline, Integral) or not 2 <= n_baseline <= len(values):
        raise ValueError("Baseline requires at least two records and cannot exceed the series")
    if not isinstance(persistence, Integral) or persistence < 1:
        raise ValueError("Persistence must be a positive integer")
    if not np.isfinite(k) or k < 0:
        raise ValueError("k must be finite and nonnegative")
    if reset_before is not None:
        reset_before = np.asarray(reset_before, dtype=bool)
        if reset_before.shape != values.shape:
            raise ValueError("Need one reset flag per snapshot")
    base = values[:n_baseline]
    threshold = float(base.mean() + k * base.std())
    run = 0
    for i in range(n_baseline, len(values)):
        # The default counts consecutive files exactly as in the original rule.
        if reset_before is not None and reset_before[i]:
            run = 0
        run = run + 1 if values[i] > threshold else 0
        if run >= persistence:
            return AlarmResult(threshold, i)
    return AlarmResult(threshold, None)
