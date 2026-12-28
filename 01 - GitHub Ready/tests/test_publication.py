"""Checks for the files a reader gets when downloading this repository."""
import csv
from io import StringIO
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pytest

ROOT = Path(__file__).resolve().parents[1]


def report_data():
    html = (ROOT / "index.html").read_text(encoding="utf-8")
    match = re.search(r'<script id="data" type="application/json">(.*?)</script>', html, re.S)
    assert match, "Rebuild the offline report with scripts/build_report.py"
    assert not re.search(r"%%[A-Z]+%%", html), "Unexpanded template marker"
    return json.loads(match[1])


def test_offline_report_includes_the_published_audit():
    data = report_data()
    audit = (ROOT / "results/alarm_audit.csv").read_text(encoding="utf-8")
    assert data["csv"] == audit
    rows = list(csv.DictReader(StringIO(audit)))
    assert data["count"] == len(rows) == 96
    assert len({(r["test"], r["channel"], r["indicator"]) for r in rows}) == 96
    assert sum(len(c["settings"]) for c in data["cases"]) == 60
    assert data["changed"] == 0


def test_readme_warning_matches_the_report_and_its_endpoint():
    example = next(c for c in report_data()["cases"] if c["test"] == 2 and c["ch"] == 1)
    assert example["line"] == "BPFO"
    index = example["settings"]["5/3"][1]
    assert example["hours"][index] == pytest.approx(89.0)
    assert example["hours"][-1] == pytest.approx(163.5)
    assert example["hours"][-1] - example["hours"][index] == pytest.approx(74.5)


def test_offline_report_matches_policy_exports():
    data = report_data()
    folder = ROOT / "results/maintenance"
    assert data["model"] == json.loads((folder / "summary.json").read_text(encoding="utf-8"))
    for name, points in zip(("response_time", "empirical"), data["costs"], strict=True):
        with (folder / f"sweep_{name}.csv").open(encoding="utf-8", newline="") as stream:
            rows = list(csv.DictReader(stream))
        assert [float(row["response_time_h"]) for row in rows] == list(range(0, 91, 2))
        costs = [float(row["cost_per_year"]) for row in rows]
        assert points == pytest.approx(costs, abs=.00501)


def test_markdown_links_resolve_inside_the_repository():
    for path in [ROOT / "README.md", ROOT / "data/README.md", *(ROOT / "docs").glob("*.md")]:
        for link in re.findall(r"\]\(([^)]+)\)", path.read_text(encoding="utf-8")):
            url = urlsplit(link)
            if url.scheme or not url.path:
                continue
            target = (path.parent / unquote(url.path)).resolve()
            assert target.is_relative_to(ROOT) and target.exists(), f"{path.name}: {link}"


def test_standalone_report_retains_code_and_font_licenses():
    from html import unescape

    html = unescape((ROOT / "index.html").read_text(encoding="utf-8"))
    for source in (ROOT / "LICENSE", ROOT / "report/OFL.txt"):
        notice = source.read_text(encoding="utf-8").strip()
        assert notice and notice in html, f"Missing license notice from {source.name}"
