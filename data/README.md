# IMS bearing recordings

[Project overview](../README.md) · [Reproduction steps](../docs/reproduce.md) · [Engineering analysis](../docs/analysis.md)

The [NASA Open Data Portal](https://data.nasa.gov/dataset/ims-bearings) credits the Center for Intelligent Maintenance Systems (IMS) at the University of Cincinnati. NASA Ames distributes the recordings in its [Prognostics Data Repository](https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/) under **4. Bearings**.

## What is included

The repository contains derived features, summaries, figures and the alarm audit. The original accelerometer recordings are a separate download. You can inspect the offline report and run the tests using the files already in this repository.

| Test | Source snapshots in the project records | Retained | Excluded at end | Channels per snapshot |
|---|---:|---:|---:|---:|
| 1 | 2,156 | 2,156 | 0 | 8 |
| 2 | 984 | 982 | 2 | 4 |
| 3 | 6,324 | 6,323 | 1 | 4 |
| **Total** | **9,464** | **9,461** | **3** | |

The analysis keeps data through the last snapshot whose channel 1 RMS exceeds 20% of its baseline median. It treats trailing low-vibration readings as a likely rig stop. This is an inference from the signal. The endpoint for warning time is the last retained recording.

Test 3 has a known documentation discrepancy. The original project notes describe 4,448 files through 4 April 2004 in the IMS readme, while the feature export used the longer series through 18 April. Use the longer series to match these results. The [Test 3 summary](../results/test3/summary.json) records the first and last retained timestamps.

## Download and extract

1. Download the [bearings archive linked by NASA Ames](https://phm-datasets.s3.amazonaws.com/NASA/4.+Bearings.zip). Allow several gigabytes for extraction.
2. Extract the outer ZIP and the individual test archives inside it. Use an extractor with RAR support if required.
3. Put the timestamped files directly inside the directories shown below. In the original project notes, Test 3 was nested under `3rd_test/4th_test/txt/`. Alternatively, supply the actual folder with `--data-dir`.
4. Keep raw recordings outside Git. Only this guide is tracked under `data/`.

```text
data/
├── README.md
├── 1st_test/
│   └── 2003.10.22.12.06.24
├── 2nd_test/
│   └── 2004.02.12.10.32.39
└── 3rd_test/
    └── 2004.03.04.09.27.46
```

Each example shows the first recording only. Each file has 20,480 rows of tab-separated acceleration measurements in g, with no header. The filename records local acquisition time in `YYYY.MM.DD.HH.MM.SS` format. Test 1 has two accelerometers per bearing. Tests 2 and 3 have one each.

## How to read the exported data

Each row of `results/testN/features.csv` represents one sensor at one time. Multiple channels share a timestamp.

| Fields | Meaning |
|---|---|
| `timestamp`, `wall_hours`, `running_hours` | Acquisition time, elapsed hours and estimated operating hours. Gaps longer than 20 minutes count as 10 minutes of operation. |
| `channel`, `bearing` | One-based sensor and housing identifiers for the selected test |
| `rms`, `kurtosis`, `crest_factor` | RMS acceleration in g after mean removal, Pearson kurtosis and peak-to-RMS ratio |
| `env_BPFO`, `env_BPFI`, `env_2xBSF` | Maximum envelope amplitude in g within ±2% of the outer-race, inner-race and twice-roller-spin frequencies |

The [alarm audit](../results/alarm_audit.csv) uses zero-based snapshot indices. Empty confirmation and lead-time cells indicate no qualifying alarm.

## License scope

The [MIT License](../LICENSE) covers the project’s original code. It does not grant rights to the IMS dataset or derived data, including the feature tables and the values embedded in the report. Refer to the [NASA dataset record](https://data.nasa.gov/dataset/ims-bearings) for the source terms. NASA asks users to acknowledge both the repository and the data provider.

## Citation

Lee, J., Qiu, H., Yu, G., Lin, J., & Rexnord Technical Services (2007). *Bearing Data Set*. IMS, University of Cincinnati. [NASA Prognostics Data Repository](https://www.nasa.gov/ames/intelligent-systems/pcoe/datasets/), NASA Ames Research Center, Moffett Field, California.
