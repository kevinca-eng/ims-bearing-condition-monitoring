"""Reproduce the original frozen alarms from the exported features.

A trigger is an observation. Neither the defect type nor a replacement
decision follows from a crossing alone. Labels are joined after detection.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

from .alarm import threshold_alarm
from .ims import IMS_TESTS
from .io import snapshot_clock

INDICATORS = ("env_BPFO", "env_BPFI", "env_2xBSF", "rms", "kurtosis", "crest_factor")
SIGMAS = (3, 4, 5, 6, 8)
STREAKS = (1, 3, 6)


def read_run(folder: Path, number: int):
    summary = json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    data = pd.read_csv(folder / "features.csv", parse_dates=["timestamp"])
    test, meta = IMS_TESTS[number], summary["dataset"]
    settings = summary["settings"]
    if summary["test"] != number or (settings["alarm_k_sigma"], settings["alarm_persistence_snapshots"],
                                     settings["baseline_hours"]) != (5, 3, 24):
        raise ValueError(f"{folder}: expected the original 24 h, 5 sigma, 3 snapshot rule")
    channels = range(1, 4 * test.channels_per_bearing + 1)
    if set(data.channel.unique()) != set(channels):
        raise ValueError(f"{folder}: missing or unexpected channel")
    if not np.isfinite(data[list(INDICATORS)].to_numpy()).all():
        raise ValueError(f"{folder}: missing or non-finite features")
    times = pd.DatetimeIndex(data.loc[data.channel == 1, "timestamp"])
    wall, run, gaps = snapshot_clock(times)
    n = int((wall <= settings["baseline_hours"]).sum())
    if (len(times) != meta["snapshots_used"] or n != meta["baseline_snapshots"] or
            times[0] != pd.Timestamp(meta["start"]) or times[-1] != pd.Timestamp(meta["end_of_test"]) or
            abs(run[-1] - meta["running_hours"]) > .051 or abs(wall[-1] - meta["wall_clock_hours"]) > .051):
        raise ValueError(f"{folder}: acquisition span or baseline disagrees with summary")
    for ch in channels:
        g = data[data.channel == ch]
        if (not times.equals(pd.DatetimeIndex(g.timestamp)) or
                not g.bearing.eq(test.bearing_of(ch)).all() or
                not np.allclose(g.running_hours, run, rtol=6e-6, atol=1e-6) or
                not np.allclose(g.wall_hours, wall, rtol=6e-6, atol=1e-6)):
            raise ValueError(f"{folder}: mismatched clock or bearing mapping on channel {ch}")
    return summary, data, wall, run, gaps, n


def replay_run(folder: Path, number: int):
    """Return all-channel audit rows plus display data for documented cases."""
    summary, data, wall, run, gaps, n = read_run(folder, number)
    test = IMS_TESTS[number]
    rows = []
    for ch, group in data.groupby("channel", sort=True):
        bearing = test.bearing_of(ch)
        original = summary["alarms_by_channel"][f"ch{ch}_bearing{bearing}"]
        for indicator in INDICATORS:
            v = group[indicator].to_numpy()
            match = threshold_alarm(v, n)
            strict = threshold_alarm(v, n, reset_before=gaps)
            i = match.index
            expected = original[indicator]
            for ref, clock, tol in [(expected["hour"], run, .005001),
                                    (expected["warning_hours"], run[-1] - run, .050001)]:
                # Archived features have six significant figures. Compare to
                # the precision of the published hour and warning columns.
                if (ref is None) != (i is None) or (i is not None and abs(clock[i] - ref) > tol):
                    raise ValueError(f"Replay mismatch: test {number}, channel {ch}, {indicator}")
            rows.append(dict(test=number, channel=ch, bearing=bearing, indicator=indicator,
                             baseline_records=n, threshold=match.threshold, confirmation_index=i,
                             confirmation_time=None if i is None else str(group.timestamp.iloc[i]),
                             running_h=None if i is None else run[i],
                             lead_running_h=None if i is None else run[-1]-run[i],
                             lead_wall_h=None if i is None else wall[-1]-wall[i],
                             restart_index=strict.index, changed_after_gap_reset=i != strict.index))

    cases = []
    for tag, f in summary["failures"].items():
        key = "env_" + f["expected_line"]
        ch = f["channel"]
        v = data.loc[data.channel == ch, key].to_numpy()
        if (v <= 0).any():
            raise ValueError(f"{folder}: log plot requires positive amplitudes on channel {ch}")
        variants = {}
        for k in SIGMAS:
            for p in STREAKS:
                hit = threshold_alarm(v, n, k, p)
                variants[f"{k}/{p}"] = [round(hit.threshold, 10), hit.index]
        for published in f["sensitivity_warning_hours"]:
            idx = variants[f"{published['k_sigma']}/{published['persistence']}"][1]
            lead = published[key]
            if ((idx is None) != (lead is None) or
                    (idx is not None and abs(run[-1] - run[idx] - lead) > .050001)):
                raise ValueError(f"Preset check failed: test {number}, {tag}, {published}")
        frequency = f["expected_line"]
        diagnosis = f["diagnosis_24h_after_alarm"]
        cases.append({
            "test": number, "bearing": test.bearing_of(ch), "ch": ch, "line": frequency,
            "defect": f["documented"].replace(" defect", ""),
            "theory": summary["theory_hz_at_nominal_speed"][frequency],
            "spectrum": diagnosis[frequency] if diagnosis else None,
            "settings": variants, "baseline": n, "gaps": int(gaps.sum()),
            "hours": run.round(6).tolist(), "wall": wall.round(6).tolist(), "values": v.tolist(),
            "channels": [
                {"ch": row["channel"], "bearing": row["bearing"], "index": row["confirmation_index"]}
                for row in rows if row["indicator"] == key
            ],
        })
    return rows, cases
