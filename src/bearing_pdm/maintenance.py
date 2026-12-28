"""From alarm to decision: what is the bearing alarm worth to a production line?

One bearing position on a bottleneck machine that runs continuously. Each
"cycle" is one bearing life. Three policies are compared:

  run_to_failure   replace when it fails (unplanned stop)
  fixed_interval   replace at a fixed age, or at failure if that comes first
  condition_based  replace when the vibration alarm fires, provided the warning
                   time is long enough to organise a planned stop

Long-run rates come from the renewal-reward theorem:
    rate = E[quantity per cycle] / E[cycle length]
which is estimated by simulating many cycles. The two classical policies have
closed-form answers (see `analytic_cost_rate`), used to verify the simulation.
"""
from __future__ import annotations

from dataclasses import dataclass, replace
from math import gamma, log
from numbers import Integral

import numpy as np

HOURS_PER_YEAR = 8760.0


@dataclass(frozen=True)
class Scenario:
    # --- bearing life (ASSUMED, not from the IMS data: the rig is an accelerated test) ---
    l10_hours: float = 8000.0        # life that 90 % of bearings exceed
    weibull_shape: float = 1.5       # scatter of bearing life (ISO 281 reliability factor uses 1.5)
    # --- stops (ASSUMED) ---
    planned_stop_h: float = 2.0      # parts and crew ready, done in a planned window
    unplanned_stop_h: float = 16.0   # fault finding, waiting for parts and crew, secondary damage
    # --- money (ASSUMED) ---
    downtime_cost_per_h: float = 2000.0   # lost contribution margin of the bottleneck
    planned_job_cost: float = 1500.0      # bearing + labour
    unplanned_job_cost: float = 6000.0    # bearing + labour + shaft/housing damage + overtime
    monitoring_cost_per_year: float = 1000.0   # sensor, acquisition, analysis, per position
    false_alarm_cost: float = 500.0       # inspection that finds nothing
    false_alarms_per_year: float = 0.5
    # --- illustrative transfer of three retrospectively accepted warnings ---
    lead_time_min_h: float = 41.7    # shortest warning observed (test 3)
    lead_time_max_h: float = 74.5    # longest warning observed (test 2)
    detection_probability: float = 0.75   # 3 of 4 documented failures gave a usable alarm
    # --- the plant's own reaction speed (ASSUMED; the main lever) ---
    response_time_h: float = 24.0    # alarm -> parts, crew and a production window are ready

    def __post_init__(self):
        for name, value in vars(self).items():
            if not np.isfinite(value) or value < 0:
                raise ValueError(f"{name} must be finite and nonnegative")
        if min(self.l10_hours, self.weibull_shape) <= 0:
            raise ValueError("Lifetime and Weibull shape must be positive")
        if self.lead_time_min_h > self.lead_time_max_h or self.detection_probability > 1:
            raise ValueError("Invalid lead time range or detection probability")

    @property
    def weibull_scale(self) -> float:
        return self.l10_hours / (-log(0.9)) ** (1 / self.weibull_shape)

    @property
    def mean_life(self) -> float:
        return self.weibull_scale * gamma(1 + 1 / self.weibull_shape)

    @property
    def planned_total(self) -> float:
        return self.planned_job_cost + self.planned_stop_h * self.downtime_cost_per_h

    @property
    def unplanned_total(self) -> float:
        return self.unplanned_job_cost + self.unplanned_stop_h * self.downtime_cost_per_h


def simulate(policy: str, s: Scenario, n_cycles: int = 400_000, seed: int = 0,
             interval_h: float | None = None, *,
             empirical_leads_h: tuple[float, ...] | None = None) -> dict[str, float | str]:
    """Simulate `n_cycles` bearing lives under one policy. Returns yearly rates."""
    if not isinstance(n_cycles, Integral) or n_cycles < 2:
        raise ValueError("n_cycles must be an integer of at least two")
    rng = np.random.default_rng(seed)
    life = s.weibull_scale * rng.weibull(s.weibull_shape, n_cycles)

    if policy == "run_to_failure":
        planned = np.zeros(n_cycles, dtype=bool)
        uptime = life
    elif policy == "fixed_interval":
        if interval_h is None or not np.isfinite(interval_h) or interval_h <= 0:
            raise ValueError("fixed_interval needs a positive interval_h")
        planned = life > interval_h
        uptime = np.minimum(life, interval_h)
    elif policy == "condition_based":
        detected = rng.random(n_cycles) < s.detection_probability
        if empirical_leads_h is None:
            lead = rng.uniform(s.lead_time_min_h, s.lead_time_max_h, n_cycles)
        else:
            samples = np.asarray(empirical_leads_h, dtype=float)
            if (samples.ndim != 1 or not samples.size or
                    not np.isfinite(samples).all() or np.any(samples < 0)):
                raise ValueError("Expected finite, nonnegative warning times")
            lead = rng.choice(samples, size=n_cycles)
        lead = np.minimum(lead, life)                      # cannot warn before the bearing is installed
        planned = detected & (lead >= s.response_time_h)   # warning long enough to act on
        # planned replacement happens `response_time` after the alarm; the rest of the warning is unused life
        uptime = np.where(planned, life - lead + s.response_time_h, life)
    else:
        raise ValueError(policy)

    downtime = np.where(planned, s.planned_stop_h, s.unplanned_stop_h)
    cost = np.where(planned, s.planned_total, s.unplanned_total)
    cycle = uptime + downtime

    def per_year(x: np.ndarray) -> tuple[float, float]:
        """Ratio of means and delta-method Monte Carlo standard error."""
        rate = x.sum() / cycle.sum()
        residuals = x - rate * cycle
        se = residuals.std(ddof=1) / (np.sqrt(n_cycles) * cycle.mean())
        return float(rate * HOURS_PER_YEAR), float(se * HOURS_PER_YEAR)

    cost_y, cost_se = per_year(cost)
    down_y, _ = per_year(downtime)
    extra = 0.0
    if policy == "condition_based":
        extra = s.monitoring_cost_per_year + s.false_alarms_per_year * s.false_alarm_cost
    return {
        "policy": policy,
        "cost_per_year": cost_y + extra,
        "cost_per_year_se": cost_se,
        "downtime_h_per_year": down_y,
        "availability": 1 - down_y / HOURS_PER_YEAR,
        "unplanned_stops_per_year": per_year((~planned).astype(float))[0],
        "planned_stops_per_year": per_year(planned.astype(float))[0],
        "share_of_failures_prevented": float(planned.mean()),
        "mean_life_used_h": float(uptime.mean()),
    }


def analytic_cost_rate(s: Scenario, interval_h: float | None = None, n: int = 20_000) -> float:
    """Closed-form yearly cost: run-to-failure (interval_h=None) or age replacement at interval_h."""
    if interval_h is None:
        return s.unplanned_total / (s.mean_life + s.unplanned_stop_h) * HOURS_PER_YEAR
    if not np.isfinite(interval_h) or interval_h <= 0 or n < 2:
        raise ValueError("Need a positive interval and at least two integration points")
    t = np.linspace(0, interval_h, n)
    reliability = np.exp(-((t / s.weibull_scale) ** s.weibull_shape))
    mean_uptime = float(np.sum((reliability[1:] + reliability[:-1]) / 2 * np.diff(t)))   # integral of R(t)
    r_end = float(reliability[-1])
    cost = s.planned_total * r_end + s.unplanned_total * (1 - r_end)
    length = mean_uptime + s.planned_stop_h * r_end + s.unplanned_stop_h * (1 - r_end)
    return cost / length * HOURS_PER_YEAR


def best_interval(s: Scenario) -> float:
    """Replacement age that minimises yearly cost for the fixed-interval policy."""
    grid = np.linspace(0.05, 3.0, 296) * s.weibull_scale
    return float(grid[int(np.argmin([analytic_cost_rate(s, t, 4000) for t in grid]))])


def compare(s: Scenario, **kw) -> list[dict[str, float | str]]:
    t = best_interval(s)
    rows = [simulate("run_to_failure", s, **kw),
            {**simulate("fixed_interval", s, interval_h=t, **kw), "interval_h": t},
            simulate("condition_based", s, **kw)]
    return rows


def sweep(s: Scenario, field: str, values, **kw) -> list[dict[str, float | str]]:
    """Condition-based yearly cost while one scenario field is varied."""
    return [{field: float(v), **simulate("condition_based", replace(s, **{field: float(v)}), **kw)} for v in values]
