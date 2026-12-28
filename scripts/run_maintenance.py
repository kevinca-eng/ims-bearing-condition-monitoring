#!/usr/bin/env python3
"""What is the vibration alarm worth? Compare three maintenance policies.

    python scripts/run_maintenance.py

Uses the warning times measured by run_analysis.py (results/test*/summary.json)
and an ASSUMED life and cost model (see bearing_pdm/maintenance.py, Scenario).
Writes results/maintenance/.
"""
from __future__ import annotations

import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bearing_pdm import plots  # noqa: E402
from bearing_pdm.maintenance import Scenario, analytic_cost_rate, best_interval, compare, sweep  # noqa: E402

# Failures counted as "detected with a usable alarm" (docs/analysis.md section 5). The roller
# defect in test 1 is the one that is not.
REVIEWED_CASES = [(2, "bearing1"), (3, "bearing3"), (1, "bearing3")]
DOCUMENTED_FAILURES = 4


def measured_lead_times() -> list[float]:
    out = []
    for test, tag in REVIEWED_CASES:
        s = json.loads((ROOT / "results" / f"test{test}" / "summary.json").read_text())
        f = s["failures"][tag]
        lead = f["alarms"]["env_" + f["expected_line"]]["warning_hours"]
        if lead is None:
            raise ValueError(f"Missing alarm for test {test} {tag}. Revisit the reviewed cases.")
        out.append(lead)
    return out


def crossing(x, y, level):
    """First x where y rises above level (linear interpolation), or None."""
    x, y = np.asarray(x), np.asarray(y)
    above = np.flatnonzero(y > level)
    if len(above) == 0 or above[0] == 0:
        return None
    i = above[0]
    return float(x[i - 1] + (level - y[i - 1]) * (x[i] - x[i - 1]) / (y[i] - y[i - 1]))


def main() -> None:
    out = ROOT / "results" / "maintenance"
    out.mkdir(parents=True, exist_ok=True)
    leads = measured_lead_times()
    base = Scenario(lead_time_min_h=min(leads), lead_time_max_h=max(leads),
                    detection_probability=len(REVIEWED_CASES) / DOCUMENTED_FAILURES)

    rows = compare(base)
    table = pd.DataFrame(rows)
    table.to_csv(out / "policy_comparison.csv", index=False, float_format="%.6g")
    refs = {"run_to_failure": rows[0]["cost_per_year"], "fixed_interval": rows[1]["cost_per_year"]}

    resp = np.arange(0, 91, 2.0)
    by_resp = sweep(base, "response_time_h", resp)
    resampled = sweep(base, "response_time_h", resp, empirical_leads_h=tuple(leads))
    pd.DataFrame(resampled).to_csv(out / "sweep_empirical.csv", index=False, float_format="%.10g")
    det = np.linspace(0, 1, 21)
    by_det = sweep(base, "detection_probability", det)
    c_resp = [r["cost_per_year"] for r in by_resp]
    c_det = [r["cost_per_year"] for r in by_det]
    pd.DataFrame(by_resp).to_csv(out / "sweep_response_time.csv", index=False, float_format="%.6g")
    pd.DataFrame(by_det).to_csv(out / "sweep_detection.csv", index=False, float_format="%.6g")

    be_resp_fixed = crossing(resp, c_resp, refs["fixed_interval"])
    be_resp_rtf = crossing(resp, c_resp, refs["run_to_failure"])
    be_det_fixed = crossing(-det[::-1], c_det[::-1], refs["fixed_interval"])
    be_det_rtf = crossing(-det[::-1], c_det[::-1], refs["run_to_failure"])

    # Does the ranking survive other cost and life assumptions?
    robustness = []
    for label, change in [
        ("base case", {}),
        ("downtime cost x0.25", {"downtime_cost_per_h": base.downtime_cost_per_h / 4}),
        ("downtime cost x4", {"downtime_cost_per_h": base.downtime_cost_per_h * 4}),
        ("unplanned stop 6 h instead of 16 h", {"unplanned_stop_h": 6.0}),
        ("L10 life 2 000 h", {"l10_hours": 2000.0}),
        ("L10 life 30 000 h", {"l10_hours": 30000.0}),
        ("Weibull shape 1.1 (more scatter)", {"weibull_shape": 1.1}),
        ("Weibull shape 3 (wear-out)", {"weibull_shape": 3.0}),
        ("2 false alarms per year", {"false_alarms_per_year": 2.0}),
        ("monitoring cost x5", {"monitoring_cost_per_year": base.monitoring_cost_per_year * 5}),
        ("detection 50 %", {"detection_probability": 0.5}),
        ("response time 48 h", {"response_time_h": 48.0}),
    ]:
        r = compare(replace(base, **change))
        costs = {x["policy"]: x["cost_per_year"] for x in r}
        robustness.append({"scenario": label, **{k: round(v) for k, v in costs.items()},
                           "cheapest": min(costs, key=costs.get)})
    pd.DataFrame(robustness).to_csv(out / "robustness.csv", index=False)

    summary = {
        "scenario": asdict(base),
        "simulation": {"cycles": 400_000, "seed": 0, "time_unit": "running hours"},
        "derived": {"weibull_scale_h": round(base.weibull_scale), "mean_life_h": round(base.mean_life),
                    "planned_replacement_total": base.planned_total, "unplanned_failure_total": base.unplanned_total,
                    "best_fixed_interval_h": round(best_interval(base))},
        "measured_lead_times_h": leads,
        "policies": rows,
        "check_closed_form": {"run_to_failure": round(analytic_cost_rate(base)),
                              "fixed_interval": round(analytic_cost_rate(base, best_interval(base)))},
        "break_even": {"response_time_h_vs_fixed_interval": be_resp_fixed,
                       "response_time_h_vs_run_to_failure": be_resp_rtf,
                       "detection_probability_vs_fixed_interval": None if be_det_fixed is None else -be_det_fixed,
                       "detection_probability_vs_run_to_failure": None if be_det_rtf is None else -be_det_rtf},
        "robustness": robustness,
    }
    (out / "summary.json").write_text(json.dumps(summary, indent=2))

    plots.policy_costs(rows, out / "1_policy_costs.png", base.response_time_h)
    plots.warning_assumptions(resp, c_resp, [r["cost_per_year"] for r in resampled],
                              refs["fixed_interval"], out / "4_warning_assumptions.png")
    plots.cost_vs_response_time(
        resp, c_resp, refs, (base.lead_time_min_h, base.lead_time_max_h),
        (f"Fixed interval becomes cheaper at about {be_resp_fixed:.0f} h in this scenario"
         if be_resp_fixed is not None else "Modelled annual costs across response times"),
        out / "2_cost_vs_response_time.png")
    plots.cost_vs_detection(
        det, c_det, refs, base.detection_probability,
        (f"Break-even detection probability vs fixed interval: {-be_det_fixed:.0%}"
         if be_det_fixed is not None else "Annual costs by assumed detection probability"),
        out / "3_cost_vs_detection.png")

    pd.set_option("display.width", 200)
    print(table.round(4).to_string(index=False))
    print(json.dumps(summary["derived"]), json.dumps(summary["break_even"]), json.dumps(summary["check_closed_form"]))
    print(pd.DataFrame(robustness).to_string(index=False))


if __name__ == "__main__":
    main()
