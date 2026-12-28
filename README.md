# Bearing condition monitoring with NASA IMS data

**Kevin Christopher Arunkumar** · Mechanical Engineering, Production Systems · Politecnico di Milano

How much time could a maintenance team have to act on a vibration alarm? In Test 2, the outer-race signal on bearing 1 triggered an alarm at **89.0 running hours**. The last usable recording came at 163.5 hours. That left **74.5 hours of observed warning**.

**[Open the interactive dashboard](https://kevinchristopher.eu/ims/)** · [Engineering analysis](docs/analysis.md) · [Alarm results](results/alarm_audit.csv) · [Run the project](docs/reproduce.md) · [Dataset](data/README.md)

![Test 2 bearing 1. The vibration signal crosses the threshold at about 89 hours and stays elevated until the last usable reading at 163.5 hours.](docs/test2-warning.png)

The 74.5 hours come from looking back at a completed test. At the time of the alarm, the system could flag an abnormal vibration pattern. It could not estimate remaining useful life (RUL).

## Explore the interactive report

Use the [live dashboard](https://kevinchristopher.eu/ims/) to compare the three tests and change the maintenance response time directly in your browser.

For offline use, download [index.html](index.html) with the **Download raw file** button and open the saved file in your browser. The charts, data and controls work offline in that single file.

- **Can the alarm locate the fault?** Select Test 3. Bearings 3 and 4 trigger at the same time, although the documented fault is on bearing 3. Vibration travels through their shared shaft.
- **Would there be enough time to intervene?** Choose **Compare at 54 h** and switch the warning time assumption. The cheaper maintenance policy changes.

## What the three tests showed

The analysis covers **9,461 usable vibration snapshots** from three experiments. Test 2 informed the alarm settings. Tests 1 and 3 use the same settings. The fault locations come from the IMS documentation.

| Test and bearing | Documented defect | Time from trigger to last usable snapshot | Evidence |
|---|---|---:|---|
| 2 · Bearing 1 | Outer race | **74.5 h** | [236 Hz peak and harmonics](results/test2/figures/bearing1_3_envelope_spectrum.png) |
| 3 · Bearing 3 | Outer race | **41.7 h** | [Two housings triggered together](results/test3/figures/bearing3_5_all_bearings.png) |
| 1 · Bearing 3 | Inner race | **53.0 h** | [Sidebands near the shaft frequency spacing](results/test1/figures/bearing3_3b_envelope_spectrum_final_24h.png) |
| 1 · Bearing 4 | Roller | 303.5 h | [Ambiguous signal](results/test1/figures/bearing4_1_health_indicators.png). Excluded from the cost model. |

### How the alarm works

1. Calculate expected impact frequencies from bearing geometry and shaft speed. Track RMS, kurtosis, crest factor and three defect-frequency amplitudes.
2. Isolate vibration between 2.5 and 5.5 kHz. Use the Hilbert transform and an FFT to find repeated impacts in the signal envelope.
3. For each channel and indicator, use the first 24 elapsed hours as a baseline. Confirm an alarm on the third consecutive reading above the baseline mean plus five standard deviations.
4. Review the spectrum and neighbouring channels before interpreting a crossing. The [full analysis](docs/analysis.md) covers threshold sensitivity, recording gaps and the sampling-rate assumption.

### Maintenance decision

The [simulation](results/maintenance/policy_comparison.csv) compares running to failure, fixed-interval replacement and condition-based replacement. At a 54-hour response time, only one of the three reviewed warnings leaves enough time to act.

| Assumed warning times | Condition-based annual cost | Fixed-interval annual cost | Lower cost |
|---|---:|---:|---|
| Uniform from 41.7 to 74.5 h | 7,419 | 8,518 | Condition-based |
| Resample the three observations | 9,333 | 8,518 | Fixed interval |

These are simulated currency units per bearing position. The result depends on assumed costs, bearing life and detection probability. [See how the ranking changes with response time.](results/maintenance/4_warning_assumptions.png)

## Reproduce the results

Use Python 3.10 or later in a virtual environment. From the repository root, run the following commands with the environment active.

```sh
python -m pip install -r requirements.txt
python -m pytest -q
python scripts/build_report.py
```

The included features and summaries are enough to replay **96 channel and indicator combinations** and check **60 sensitivity settings**. The replay verifies agreement with the saved analysis. Each combination is one alarm decision, and several channels observe the same physical experiment.

See the [Windows, macOS and Linux instructions](docs/reproduce.md) for environment setup, the cost simulation and the optional raw-signal analysis. Only the raw-signal analysis requires downloading the IMS recordings.

## Repository guide

| Path | Contents |
|---|---|
| [src/bearing_pdm/](src/bearing_pdm/) | Signal processing, geometry, alarm logic and maintenance simulation |
| [scripts/](scripts/) | Raw analysis, policy comparison, report and chart generation |
| [results/](results/) | Feature tables, summary files, figures and the alarm audit |
| [report/](report/) | Editable source for the standalone HTML report |
| [tests/](tests/) | Synthetic signals, archived runs, input checks and policy tests |

## Data and credits

The University of Cincinnati’s Center for Intelligent Maintenance Systems (IMS) provided the [IMS Bearings dataset](https://data.nasa.gov/dataset/ims-bearings), distributed through the [NASA Ames Prognostics Data Repository](https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/). See [data provenance and citation](data/README.md) for the file counts, exclusions and original authors.

## License

Copyright © 2026 Kevin Christopher Arunkumar.

The [MIT License](LICENSE) covers the original Python code, tests and dashboard code (HTML, CSS and JavaScript). Please keep the copyright and license notices when distributing copies or substantial portions of the software.

- **Data and results.** The MIT license excludes the IMS recordings, derived feature tables, analysis outputs and data embedded in the dashboard. See [data sources and attribution](data/README.md).
- **Documentation and figures.** The project author retains copyright in the original written analysis, guides and figures. These materials are outside the MIT grant.
- **Font.** Figtree is distributed under the [SIL Open Font License 1.1](report/OFL.txt).
