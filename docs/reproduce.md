# Reproduce the analysis

[Project overview](../README.md) · [Engineering analysis](analysis.md) · [Raw data guide](../data/README.md)

Choose the shortest route for the question you want to answer.

| Goal | What you need | Start here |
|---|---|---|
| Inspect the four documented faults | A browser with JavaScript enabled | Open the saved [index.html](../index.html) file |
| Check the alarm times | Python and the included feature tables | Steps 1 and 2 |
| Recalculate maintenance costs | Python and the three included summaries | Steps 1 and 3 |
| Recreate spectra from accelerometer recordings | Python and the original IMS files | Steps 1 and 4 |

## 1. Set up Python

Download and extract the repository or clone it with Git. Open a terminal in the folder containing `pyproject.toml`, `requirements.txt` and `index.html`. Use Python 3.10 or later.

**Windows PowerShell**

```powershell
python --version
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, leave the execution policy unchanged. Call the virtual environment directly and use `.\.venv\Scripts\python.exe` in place of `python` for the rest of the guide.

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m pytest -q
```

**macOS or Linux**

```sh
python3 --version
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
```

The scripts import the package from `src/`. The project uses NumPy and SciPy for signal processing, pandas for tables, Matplotlib for figures and pytest for checks.

## 2. Verify the alarm results

```sh
python -m pytest -q
python scripts/build_report.py
python scripts/plot_warning.py
```

The report builder recalculates the first alarm for each channel and indicator from the saved feature tables. It checks the original timing to the precision recorded in the summaries. Expect 96 matching decisions, 60 sensitivity settings and zero first alarms changed by resetting incomplete streaks at long recording gaps.

- [index.html](../index.html) is self-contained. Double-click the local file to see the interactive results.
- [alarm_audit.csv](../results/alarm_audit.csv) lists every channel and indicator, including those without a confirmed alarm. The first row shows Test 2, channel 1, `env_BPFO`. Its confirmation index is 534 (zero-based), the 535th retained snapshot.
- [test2-warning.png](test2-warning.png) is the README chart. Its horizontal axis uses running hours.

The original spectra and band-pass analysis require the raw files. Replaying features only checks the steps downstream of signal processing.

## 3. Recalculate the maintenance scenarios

```sh
python scripts/run_maintenance.py
python scripts/build_report.py
python -m pytest -q
```

This refreshes [results/maintenance/](../results/maintenance/) and the copy of the cost tables embedded in the report. The simulation uses 400,000 cycles per scenario and seed 0. Check the rows at 54 h in [the uniform model](../results/maintenance/sweep_response_time.csv) and [the resampled model](../results/maintenance/sweep_empirical.csv). The annual estimates round to 7,419 and 9,333 units respectively.

The [Scenario class](../src/bearing_pdm/maintenance.py) defines the cost and lifetime assumptions. The three warnings selected in [run_maintenance.py](../scripts/run_maintenance.py) stay fixed when the report controls change. If you change the selected cases, review the tests, chart labels and report text before drawing conclusions.

## 4. Optional raw-signal analysis

Follow the [data guide](../data/README.md) before this step. To try Test 2 while keeping the published exports intact, use a separate output directory.

```sh
python scripts/run_analysis.py --test 2 --data-dir data/2nd_test --out scratch/test2 --workers 2
```

Inspect `scratch/test2/summary.json`, `features.csv` and `figures/`. The report builder reads only `results/`. It will continue using the published outputs while you work in `scratch/`.

**Full rebuild** — use a separate working copy. These commands overwrite tracked outputs in `results/`, `docs/` and `index.html`.

```sh
python scripts/run_analysis.py --test 2 --data-dir data/2nd_test
python scripts/run_analysis.py --test 1 --data-dir data/1st_test
python scripts/run_analysis.py --test 3 --data-dir data/3rd_test
python scripts/run_maintenance.py
python scripts/build_report.py
python scripts/plot_warning.py
python -m pytest -q
```

The archived feature tables have six significant digits. The current raw-data script writes up to 17 significant digits and includes extra metadata in the summary. Compare timestamps, thresholds, rounded warning times and diagnostic frequencies. CSV bytes, plot rendering and summary formatting can differ.

## Troubleshooting

| Symptom | Check |
|---|---|
| Browser shows source code | Download the HTML file from GitHub and open it locally. |
| `ModuleNotFoundError` | Install the requirements with the same Python executable that runs the script. |
| `No IMS snapshot files found` | Point `--data-dir` at the folder that directly contains timestamped files. Check the nested Test 3 folder. |
| `Replay mismatch` or inconsistent timestamps | Use a matching feature table and summary from the same run. Check file counts and the chosen Test 3 endpoint. |
| `Stale maintenance inputs` | Confirm the reviewed alarms, rerun `run_maintenance.py` and then rebuild the report. |
| Low memory during raw processing | Try `--workers 1` and run a single test at a time. |

To change the interactive report, edit [report/](../report/) and rebuild it. Direct changes to the generated HTML disappear on the next build.
