#!/usr/bin/env python3
"""End-to-end analysis of one IMS run-to-failure test.

    python scripts/run_analysis.py --test 2 --data-dir data/2nd_test
    python scripts/run_analysis.py --test 1 --data-dir data/1st_test
    python scripts/run_analysis.py --test 3 --data-dir data/3rd_test

Writes results/test<N>/features.csv, summary.json and figures/. Every setting
below was fixed on test 2 and is applied unchanged to tests 1 and 3.
"""
from __future__ import annotations

import argparse
import json
import sys
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bearing_pdm import plots  # noqa: E402
from bearing_pdm.alarm import threshold_alarm  # noqa: E402
from bearing_pdm.features import (  # noqa: E402
    amplitude_spectrum, envelope_spectrum, line_amplitude, refine_peak, time_features,
)
from bearing_pdm.geometry import REXNORD_ZA2115  # noqa: E402
from bearing_pdm.ims import IMS_TESTS  # noqa: E402
from bearing_pdm.io import SAMPLES, list_snapshots, load_snapshot, snapshot_clock  # noqa: E402

# ---- Test-rig constants and analysis settings (all in one place) -------------------
FS = 20480.0            # Hz. Each file holds 20 480 samples described as a 1-second record.
                        # The readme also says "20 kHz"; see docs/analysis.md, "Sampling-rate caveat".
SHAFT_RPM = 2000.0      # nominal
DEMOD_BAND = (2500.0, 5500.0)   # Hz, resonance band excited by the defect
BASELINE_HOURS = 24.0   # first 24 h after the first snapshot, assumed healthy
ALARM_K = 5.0           # threshold = baseline mean + K * baseline std
ALARM_PERSISTENCE = 3   # consecutive snapshots
ENV_FMAX = 1000.0

SHAFT_HZ = SHAFT_RPM / 60
_T = REXNORD_ZA2115.defect_frequencies(SHAFT_HZ)
LINES = {"BPFO": _T["BPFO"], "BPFI": _T["BPFI"], "2xBSF": 2 * _T["BSF"]}      # alarm indicators
DIAG_LINES = {**LINES, "FTF": _T["FTF"]}                                       # for diagnosis
TIME_INDICATORS = ["rms", "kurtosis", "crest_factor"]


def _process(args):
    path, raw_channels, expected_channels = args
    data = load_snapshot(path, expected_channels)
    feats, envs, raws = [], [], {}
    for ch in range(data.shape[1]):
        x = data[:, ch]
        f_env, s_env = envelope_spectrum(x, FS, DEMOD_BAND)
        row = time_features(x)
        for name, f in LINES.items():
            row["env_" + name] = line_amplitude(f_env, s_env, f)[0]
        feats.append(row)
        envs.append(s_env[f_env <= ENV_FMAX].astype(np.float32))
        if ch in raw_channels:
            raws[ch] = amplitude_spectrum(x, FS)[1].astype(np.float32)
    return feats, envs, raws


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--test", type=int, required=True, choices=sorted(IMS_TESTS))
    ap.add_argument("--data-dir", required=True, help="folder with the snapshot files of that test")
    ap.add_argument("--out", default=None)
    ap.add_argument("--workers", type=int, default=2)
    args = ap.parse_args()
    test = IMS_TESTS[args.test]
    out = Path(args.out) if args.out else ROOT / "results" / f"test{args.test}"
    (out / "figures").mkdir(parents=True, exist_ok=True)

    # ---- 1. Features for every snapshot and every channel -------------------------
    snaps = list_snapshots(args.data_dir)
    fail_ch = {f.bearing: test.first_channel(f.bearing) - 1 for f in test.failures}   # 0-based
    ts = pd.Series([t for t, _ in snaps])
    wall_h, run_h, gaps = snapshot_clock(ts)
    n_base = int((wall_h <= BASELINE_HOURS).sum())
    if n_base < 2 or len(snaps) - n_base < ALARM_PERSISTENCE:
        raise ValueError("Need baseline data and at least three snapshots after the first 24 h")
    jobs = [(p, tuple(fail_ch.values()), 4 * test.channels_per_bearing) for _, p in snaps]
    with Pool(args.workers) as pool:
        res = pool.map(_process, jobs, chunksize=20)
    n_ch = len(res[0][0])
    env = np.array([r[1] for r in res])                               # (snapshot, channel, freq)
    raw = {ch: np.array([r[2][ch] for r in res]) for ch in fail_ch.values()}
    f_env = np.fft.rfftfreq(SAMPLES, 1 / FS)
    f_raw, f_env = f_env, f_env[f_env <= ENV_FMAX]

    df = pd.DataFrame([
        {"timestamp": ts[i], "wall_hours": wall_h[i], "running_hours": run_h[i], "channel": ch + 1,
         "bearing": test.bearing_of(ch + 1), **res[i][0][ch]}
        for i in range(len(snaps)) for ch in range(n_ch)])

    # ---- 2. End of test: drop snapshots recorded after the rig was stopped --------
    rms0 = df[df.channel == 1].rms.to_numpy()
    active = np.flatnonzero(rms0 > 0.2 * np.median(rms0[:n_base]))
    if not active.size or active[-1] < n_base + ALARM_PERSISTENCE - 1:
        raise ValueError("No complete monitoring period remains after excluding stopped snapshots")
    last = int(active[-1])
    n_used = last + 1
    df = df[df.timestamp <= ts[last]]
    df.to_csv(out / "features.csv", index=False, float_format="%.17g")
    env = env[:n_used]
    raw = {k: v[:n_used] for k, v in raw.items()}
    wall_h, run_h = wall_h[:n_used], run_h[:n_used]
    end_run, end_wall = float(run_h[-1]), float(wall_h[-1])

    # ---- 3. Alarms: same rule for every indicator, every channel -------------------
    def alarm(values, k=ALARM_K, p=ALARM_PERSISTENCE):
        r = threshold_alarm(values, n_base, k, p)
        if r.index is None:
            return {"threshold": r.threshold, "snapshot": None, "hour": None, "warning_hours": None,
                    "warning_hours_wall_clock": None}
        return {"threshold": r.threshold, "snapshot": r.index, "hour": round(float(run_h[r.index]), 2),
                "warning_hours": round(end_run - float(run_h[r.index]), 1),
                "warning_hours_wall_clock": round(end_wall - float(wall_h[r.index]), 1)}

    indicators = TIME_INDICATORS + ["env_" + n for n in LINES]
    series = {ch: {k: df[df.channel == ch + 1][k].to_numpy() for k in indicators} for ch in range(n_ch)}
    alarms = {ch: {k: alarm(v) for k, v in series[ch].items()} for ch in range(n_ch)}

    def diagnose(spec):
        floor = float(np.median(spec[(f_env > 100) & (f_env < 400)]))
        return {n: {"hz": round(refine_peak(f_env, spec, f * 0.98, f * 1.02), 1),
                    "x_noise_floor": round(line_amplitude(f_env, spec, f)[0] / floor, 1)}
                for n, f in DIAG_LINES.items()}

    summary = {
        "test": args.test,
        "dataset": {"snapshots_used": n_used, "snapshots_after_rig_stop_dropped": len(snaps) - n_used,
                    "acquisition_gaps": int(gaps[:n_used].sum()),
                    "start": str(ts[0]), "end_of_test": str(ts[last]),
                    "running_hours": round(end_run, 1), "wall_clock_hours": round(end_wall, 1),
                    "baseline_snapshots": n_base},
        "settings": {"fs_hz": FS, "shaft_rpm_nominal": SHAFT_RPM, "demod_band_hz": DEMOD_BAND,
                     "baseline_hours": BASELINE_HOURS, "alarm_k_sigma": ALARM_K,
                     "alarm_persistence_snapshots": ALARM_PERSISTENCE},
        "theory_hz_at_nominal_speed": {k: round(v, 1) for k, v in DIAG_LINES.items()},
        "alarms_by_channel": {
            f"ch{ch + 1}_bearing{test.bearing_of(ch + 1)}": {
                k: {"hour": a["hour"], "warning_hours": a["warning_hours"]} for k, a in alarms[ch].items()}
            for ch in range(n_ch)},
        "failures": {},
    }

    # ---- 4. Each documented failure: diagnosis and figures -------------------------
    for fail in test.failures:
        ch, key = fail_ch[fail.bearing], "env_" + fail.line
        a = alarms[ch]
        tag = f"bearing{fail.bearing}"
        triggered = a[key]["snapshot"] is not None
        a_idx = a[key]["snapshot"] if triggered else max(0, n_used - 144)
        window_label = (f"{min(144, n_used - a_idx)} records from alarm"
                        if triggered else "Final records (no alarm)")
        e, r = env[:, ch, :], raw[ch]
        healthy_env, after_env, final_env = e[:n_base].mean(0), e[a_idx:a_idx + 144].mean(0), e[-144:].mean(0)
        d_after, d_final = diagnose(after_env), diagnose(final_env)
        f_line = d_after[fail.line]["hz"]
        i_line = int(np.argmin(np.abs(f_env - f_line)))
        shaft = refine_peak(f_raw, r.mean(0), SHAFT_HZ * 0.95, SHAFT_HZ * 1.05)
        info = {
            "documented": fail.defect, "expected_line": fail.line, "channel": ch + 1,
            "alarms": {k: {kk: v[kk] for kk in ("threshold", "hour", "warning_hours", "warning_hours_wall_clock")}
                       for k, v in a.items()},
            "diagnosis_24h_after_alarm": d_after if triggered else None,
            "post_alarm_records": min(n_used - a_idx, 144) if triggered else 0,
            "diagnosis_final_24h": d_final,
            "expected_line_growth_vs_baseline_x": (
                round(float(after_env[i_line] / healthy_env[i_line]), 1)
                if triggered and healthy_env[i_line] > 0 else None),
            "harmonics_x_noise_floor_24h_after_alarm": {
                f"{h}x": round(line_amplitude(f_env, after_env, h * f_line, 0.01)[0]
                               / float(np.median(after_env[(f_env > 100) & (f_env < 400)])), 1)
                for h in (1, 2, 3) if h * f_line * 1.01 < ENV_FMAX} if triggered else None,
            "shaft_line_hz_measured": round(shaft, 2),
            "measured_order_line_over_shaft": round(f_line / shaft, 3),
            "sensitivity_warning_hours": [
                {"k_sigma": k, "persistence": p,
                 **{ind: alarm(series[ch][ind], k, p)["warning_hours"] for ind in TIME_INDICATORS + [key]}}
                for k in (3, 4, 5, 6, 8) for p in (1, 3, 6)],
        }
        if fail.line == "BPFI":   # an inner-race defect rotates through the load zone -> shaft-speed sidebands
            c = d_final["BPFI"]["hz"]
            lo, hi = (refine_peak(f_env, final_env, c + s * shaft * 1.03, c + s * shaft * 0.97) if s < 0 else
                      refine_peak(f_env, final_env, c + s * shaft * 0.97, c + s * shaft * 1.03) for s in (-1, 1))
            info["sidebands_final_24h_hz"] = {"lower": round(lo, 1), "carrier": c, "upper": round(hi, 1),
                                              "spacing": [round(c - lo, 1), round(hi - c, 1)]}
        summary["failures"][tag] = info

        fig = out / "figures"
        feats = {k: series[ch][k] for k in TIME_INDICATORS + [key]}
        plots.health_indicators(run_h, feats, a, end_run, n_base, fig / f"{tag}_1_health_indicators.png",
                                line=fail.line, bearing=fail.bearing)
        plots.resonance_band(f_raw, r[:n_base].mean(0), r[a_idx:a_idx + 144].mean(0), DEMOD_BAND,
                             fig / f"{tag}_2_resonance_band.png", window_label=window_label)
        f0 = DIAG_LINES[fail.line]
        lines = [(n, f, n == fail.line) for n, f in DIAG_LINES.items()]
        lines += [(f"{h}x {fail.line}", h * f0, True) for h in (2, 3)]
        for window, spec, d, name in [(window_label, after_env, d_after, "3_envelope_spectrum"),
                                      ("Final 144 records", final_env, d_final, "3b_envelope_spectrum_final_24h")]:
            title = (f"{window}: {fail.line} line at {d[fail.line]['hz']:.1f} Hz, "
                     f"{d[fail.line]['x_noise_floor']:.1f}x the noise floor")
            plots.envelope_comparison(f_env, healthy_env, spec, lines, title, fig / f"{tag}_{name}.png")
        plots.envelope_waterfall(run_h, f_env, e, f_line, a[key]["hour"], fig / f"{tag}_4_envelope_waterfall.png",
                                 line=fail.line, title=f"Envelope spectrum of bearing {fail.bearing} for every snapshot")
        firsts = [test.first_channel(b) - 1 for b in (1, 2, 3, 4)]
        plots.all_bearings(run_h, [series[c][key] for c in firsts], [alarms[c][key]["hour"] for c in firsts],
                           fig / f"{tag}_5_all_bearings.png",
                           title=f"Envelope amplitude at {fail.line} on all four housings (bearing {fail.bearing} failed)",
                           ref=fail.bearing - 1)

    (out / "summary.json").write_text(json.dumps(summary, indent=2))
    brief = {t: {k: i[k] for k in ("documented", "alarms", "diagnosis_24h_after_alarm", "diagnosis_final_24h",
                                   "shaft_line_hz_measured", "measured_order_line_over_shaft")}
             for t, i in summary["failures"].items()}
    print(json.dumps({"dataset": summary["dataset"], "failures": brief}, indent=1))
    print(pd.DataFrame({c: {k: v["warning_hours"] for k, v in a.items()}
                        for c, a in summary["alarms_by_channel"].items()}).T.to_string())


if __name__ == "__main__":
    main()
