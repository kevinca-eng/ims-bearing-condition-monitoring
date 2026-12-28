from dataclasses import replace

import pytest

from bearing_pdm.maintenance import Scenario, analytic_cost_rate, best_interval, simulate

S = Scenario()


def test_run_to_failure_matches_closed_form():
    sim = simulate("run_to_failure", S)
    assert sim["cost_per_year"] == pytest.approx(analytic_cost_rate(S), rel=0.01)


def test_fixed_interval_matches_closed_form():
    t = best_interval(S)
    sim = simulate("fixed_interval", S, interval_h=t)
    assert sim["cost_per_year"] == pytest.approx(analytic_cost_rate(S, t), rel=0.01)


def test_l10_definition():
    # 10 % of simulated lives must be shorter than L10
    import numpy as np
    life = S.weibull_scale * np.random.default_rng(0).weibull(S.weibull_shape, 200_000)
    assert (life < S.l10_hours).mean() == pytest.approx(0.10, abs=0.005)


def test_alarm_that_never_detects_is_run_to_failure_plus_overhead():
    blind = replace(S, detection_probability=0.0, monitoring_cost_per_year=0.0, false_alarms_per_year=0.0)
    assert simulate("condition_based", blind)["cost_per_year"] == pytest.approx(
        simulate("run_to_failure", S)["cost_per_year"], rel=1e-9)


def test_warning_shorter_than_response_time_is_worthless():
    slow = replace(S, response_time_h=S.lead_time_max_h + 1)
    assert simulate("condition_based", slow)["share_of_failures_prevented"] == 0.0
