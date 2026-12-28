"""Audit all exported alarm decisions and build a portable offline report."""
from __future__ import annotations

import json
from html import escape
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bearing_pdm.replay import replay_run  # noqa: E402


def build(root=ROOT):
    results = root / "results"
    template = root / "report"
    rows, cases = [], []
    for number in (2, 3, 1):
        audit, events = replay_run(results / f"test{number}", number)
        rows.extend(audit)
        cases.extend(events)
    m = results / "maintenance"
    if not (m / "sweep_empirical.csv").is_file():
        raise FileNotFoundError("Run python scripts/run_maintenance.py before building this report")
    model = json.loads((m / "summary.json").read_text(encoding="utf-8"))
    leads = []
    for case in cases:
        # The roller alarm did not yield a clear diagnosis in the original review.
        if case["line"] == "2xBSF":
            continue
        i = case["settings"]["5/3"][1]
        if i is None:
            raise ValueError("A reviewed detection is missing. Review the cost model first.")
        leads.append(round(case["hours"][-1] - case["hours"][i], 1))
    if leads != model["measured_lead_times_h"]:
        raise ValueError("Stale maintenance inputs. Rerun scripts/run_maintenance.py")
    costs = []
    for key in ["response_time", "empirical"]:
        table = pd.read_csv(m / f"sweep_{key}.csv")
        if table.response_time_h.tolist() != list(range(0, 91, 2)):
            raise ValueError(f"Unexpected response-time grid in {key}")
        costs.append(table.cost_per_year.round(2).tolist())
    audited = pd.DataFrame(rows)
    for col in ["confirmation_index", "restart_index"]:
        audited[col] = audited[col].astype("Int64")
    csv = audited.to_csv(index=False, float_format="%.10g", lineterminator="\n")
    data = {"cases": cases, "model": model, "costs": costs, "csv": csv,
            "count": len(rows), "changed": int(audited.changed_after_gap_reset.sum())}
    html = (template / "template.html").read_text(encoding="utf-8")
    html = html.replace("%%CODE_LICENSE%%", escape((root / "LICENSE").read_text(encoding="utf-8")))
    for marker, file in [("FONT", "font.css"), ("LICENSE", "OFL.txt"),
                         ("STYLE", "style.css"), ("SCRIPT", "app.js")]:
        html = html.replace("%%" + marker + "%%", (template / file).read_text(encoding="utf-8"))
    html = html.replace("%%DATA%%", json.dumps(data, allow_nan=False, separators=(",", ":")).replace("<", r"\u003c"))
    (results / "alarm_audit.csv").write_text(csv, encoding="utf-8")
    (root / "index.html").write_text(html, encoding="utf-8")
    print(f"Matched {len(rows)} channel/indicator results and {len(cases)*15} sensitivity settings. "
          f"{data['changed']} first alarms changed after the gap-reset check. Wrote index.html.")


if __name__ == "__main__":
    build()
