"""Reading IMS snapshot files.

Each file is one snapshot of 20 480 samples, tab-separated, one column per
accelerometer. The file name is the acquisition time: YYYY.MM.DD.HH.MM.SS
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

TIME_FORMAT = "%Y.%m.%d.%H.%M.%S"


SAMPLES = 20480


def snapshot_clock(times) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Derive both clocks from timestamps, before rounding to CSV precision.

    Gaps over 20 minutes are inferred rig pauses. Allow 10 minutes of operation.
    """
    times = pd.DatetimeIndex(times)
    if times.empty or times.hasnans or not times.is_monotonic_increasing or not times.is_unique:
        raise ValueError("Snapshot times must be valid, unique and strictly increasing")
    seconds = (times - times[0]).total_seconds().to_numpy(dtype=float)
    dt = np.diff(seconds)
    gap = dt > 1200
    return seconds / 3600, np.r_[0., np.cumsum(np.where(gap, 600, dt))] / 3600, np.r_[False, gap]


def list_snapshots(data_dir: str | Path) -> list[tuple[datetime, Path]]:
    """Return (timestamp, path) for every snapshot in the folder, in time order."""
    out = []
    for p in Path(data_dir).iterdir():
        if not p.is_file():
            continue
        try:
            out.append((datetime.strptime(p.name, TIME_FORMAT), p))
        except ValueError:
            continue  # not a snapshot file
    if not out:
        raise FileNotFoundError(f"No IMS snapshot files found in {data_dir}")
    return sorted(out)


def load_snapshot(path: str | Path, expected_channels: int | None = None) -> np.ndarray:
    """Load one snapshot as an array of shape (n_samples, n_channels), in g."""
    data = pd.read_csv(path, sep="\t", header=None).to_numpy(dtype=float)
    if expected_channels is not None and data.shape != (SAMPLES, expected_channels):
        raise ValueError(f"{path}: expected {(SAMPLES, expected_channels)}, got {data.shape}")
    if not np.isfinite(data).all():
        raise ValueError(f"{path}: missing or non-finite acceleration")
    return data
