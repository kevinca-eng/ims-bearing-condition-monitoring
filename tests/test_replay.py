"""Frozen-feature regression checks and deliberately broken input examples."""
import csv
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from bearing_pdm.alarm import threshold_alarm
from bearing_pdm.io import load_snapshot, snapshot_clock
from bearing_pdm.maintenance import Scenario, simulate
from bearing_pdm.replay import read_run, replay_run

RESULTS = Path(__file__).resolve().parents[1] / "results"


@pytest.mark.parametrize("number,alarms,leads", [
    (2, 11, [74.5]),
    (3, 14, [41.7]),
    (1, 36, [53.0, 303.5]),  # second value is a crossing, not a confirmed diagnosis
])
def test_archived_runs(number, alarms, leads):
    rows, cases = replay_run(RESULTS / f"test{number}", number)
    assert len(rows) == (48 if number == 1 else 24)
    assert sum(r["confirmation_index"] is not None for r in rows) == alarms
    assert not any(r["changed_after_gap_reset"] for r in rows)
    for case, lead in zip(cases, leads, strict=True):
        assert len(case["settings"]) == 15
        i = case["settings"]["5/3"][1]
        assert case["hours"][-1] - case["hours"][i] == pytest.approx(lead, abs=.05)
        if number == 3:
            assert case["channels"][2]["index"] == case["channels"][3]["index"] == i


def test_wall_and_running_clocks_are_distinct():
    times = pd.to_datetime(["2004-01-01 01:00", "2004-01-01 01:20", "2004-01-01 02:20"])
    wall, run, gaps = snapshot_clock(times)
    assert wall[-1] == pytest.approx(4/3)
    assert run[-1] == pytest.approx(.5)
    assert gaps.tolist() == [False, False, True]
    with pytest.raises(ValueError):
        snapshot_clock([times[0], times[0]])


def test_persistence_can_restart_at_a_gap():
    values = np.array([1., 1., 3., 3., 3., 3., 3.])
    assert threshold_alarm(values, 2).index == 4
    gap = [False] * 4 + [True, False, False]
    assert threshold_alarm(values, 2, reset_before=gap).index == 6


@pytest.mark.parametrize("params", [dict(n_baseline=0), dict(n_baseline=4), dict(n_baseline=2, k=-1),
                                    dict(n_baseline=2, persistence=0), dict(n_baseline=2, reset_before=[1])])
def test_bad_rule_fails_clearly(params):
    with pytest.raises(ValueError):
        threshold_alarm(np.ones(3), **params)


def test_missing_sensor_data_is_rejected(tmp_path):
    with pytest.raises(ValueError):
        threshold_alarm([1., 2., np.nan], 2)
    src = tmp_path / "short"
    src.write_text("0.1\t1.2\n0.1\t1.3\n")
    with pytest.raises(ValueError, match="expected"):
        load_snapshot(src, 4)
    src.write_text("1.2\tNaN\n")
    with pytest.raises(ValueError, match="non-finite"):
        load_snapshot(src)


def test_replay_rejects_misaligned_channels(tmp_path):
    source = RESULTS / "test2"
    (tmp_path / "summary.json").write_bytes((source / "summary.json").read_bytes())
    df = pd.read_csv(source / "features.csv")
    df.loc[1, "timestamp"] = df.loc[5, "timestamp"]
    df.to_csv(tmp_path / "features.csv", index=False)
    with pytest.raises(ValueError, match="mismatched clock"):
        read_run(tmp_path, 2)


def test_sampling_an_observed_lead_and_uneven_cycle_count():
    s = Scenario(response_time_h=24)
    r = simulate("condition_based", s, n_cycles=107, empirical_leads_h=(20., 21.))
    assert r["share_of_failures_prevented"] == 0
    assert r["cost_per_year_se"] > 0
    with pytest.raises(ValueError):
        simulate("condition_based", s, n_cycles=10, empirical_leads_h=())
    with pytest.raises(ValueError):
        replace(s, detection_probability=1.1)


def test_cost_ranking_can_reverse_at_54_hours():
    def read(filename):
        with (RESULTS / "maintenance" / filename).open(newline="") as stream:
            return list(csv.DictReader(stream))

    fixed = float(next(r for r in read("policy_comparison.csv")
                       if r["policy"] == "fixed_interval")["cost_per_year"])
    def at_54(file):
        return float(next(r for r in read(file) if float(r["response_time_h"]) == 54)["cost_per_year"])

    assert at_54("sweep_response_time.csv") < fixed < at_54("sweep_empirical.csv")
