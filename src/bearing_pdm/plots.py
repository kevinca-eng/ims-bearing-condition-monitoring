"""Figures for the README. One finding per figure, stated in the title."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

INK, INK2, MUTED = "#0b0b0b", "#52514e", "#898781"
GRID, AXIS, SURFACE = "#e1e0d9", "#c3c2b7", "#fcfcfb"
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]  # bearing 1..4, fixed order
CRITICAL = "#d03b3b"

plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "font.size": 10, "text.color": INK, "axes.labelcolor": INK2,
    "axes.edgecolor": AXIS, "axes.linewidth": 0.8,
    "xtick.color": MUTED, "ytick.color": MUTED, "xtick.labelcolor": INK2, "ytick.labelcolor": INK2,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.6,
    "axes.spines.top": False, "axes.spines.right": False,
    "axes.titlesize": 11, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "legend.frameon": False, "figure.dpi": 110, "savefig.dpi": 160, "savefig.bbox": "tight",
})


def _mark_event(ax, x, label, color=CRITICAL, y=0.95, ha="left"):
    ax.axvline(x, color=color, lw=1.2, ls=(0, (4, 3)))
    ax.text(x, y, f" {label} " if ha == "left" else f"{label}  ", transform=ax.get_xaxis_transform(),
            color=INK, fontsize=8.5, va="top", ha=ha)


def health_indicators(hours, feats, alarms, end_hour, n_baseline, path, line="BPFO", bearing=1):
    """Four indicators for the failing bearing, each with its own threshold and alarm."""
    panels = [
        ("rms", "RMS (g)"),
        ("kurtosis", "Kurtosis (-)"),
        ("crest_factor", "Crest factor (-)"),
        ("env_" + line, f"Envelope amplitude at {line} (g)"),
    ]
    fig, axes = plt.subplots(4, 1, figsize=(9, 9.6), sharex=True)
    for ax, (key, ylabel) in zip(axes, panels):
        v, a = feats[key], alarms[key]
        ax.plot(hours, v, color=SERIES[0], lw=1.1)
        ax.axhline(a["threshold"], color=INK2, lw=0.9, ls=(0, (2, 2)))
        ax.text(hours[0], a["threshold"], "alarm threshold", fontsize=8, color=INK2, va="bottom")
        ax.axvspan(hours[0], hours[n_baseline - 1], color=GRID, alpha=0.45, lw=0)
        if a["hour"] is not None:
            late = a["hour"] > hours[0] + 0.6 * (end_hour - hours[0])
            _mark_event(ax, a["hour"], f"alarm at {a['hour']:.1f} h  ({end_hour - a['hour']:.1f} h warning)",
                        ha="right" if late else "left")
            ax.set_title(f"{ylabel.split(' (')[0]}: alarm {end_hour - a['hour']:.0f} h before end of test")
        else:
            ax.set_title(f"{ylabel.split(' (')[0]}: no confirmed alarm")
        ax.set_ylabel(ylabel)
        ax.set_ylim(0, np.percentile(v, 99.7) * 1.25)
    axes[0].text(hours[n_baseline // 2], 0.04, "baseline", transform=axes[0].get_xaxis_transform(),
                 fontsize=8, color=INK2, ha="center")
    axes[-1].set_xlabel("Running time (h)")
    fig.suptitle(f"Bearing {bearing} health indicators over the full run to failure", x=0.06, ha="left",
                 fontsize=12.5, fontweight="bold", y=0.995)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def resonance_band(freqs, healthy, faulty, band, path,
                   title="Raw spectrum comparison (shaded: demodulation band)", window_label="After alarm"):
    """Raw spectra, healthy vs damaged: where did the energy appear?"""
    fig, ax = plt.subplots(figsize=(9, 3.8))
    ax.axvspan(*band, color=GRID, alpha=0.6, lw=0)
    ax.semilogy(freqs, healthy, color=MUTED, lw=1.0, label="Healthy (baseline, first 24 h)")
    ax.semilogy(freqs, faulty, color=SERIES[0], lw=1.0, label=window_label)
    ax.text(np.mean(band), 0.96, "demodulation band", transform=ax.get_xaxis_transform(),
            ha="center", va="top", fontsize=8.5, color=INK2)
    ax.set_xlim(0, freqs[-1])
    ax.set_xlabel("Frequency (Hz)")
    ax.set_ylabel("Mean amplitude (g)")
    ax.set_title(title)
    ax.legend(loc="lower left")
    fig.savefig(path)
    plt.close(fig)


def envelope_comparison(freqs, healthy, faulty, lines, damaged_title, path, fmax=800):
    """Envelope spectrum before and after damage, with kinematic defect frequencies."""
    m = freqs <= fmax
    fig, axes = plt.subplots(2, 1, figsize=(9, 6), sharex=True, sharey=True)
    for ax, spec, color, title in [
        (axes[0], healthy, MUTED, "Baseline (first 24 h)"),
        (axes[1], faulty, SERIES[0],
         damaged_title),
    ]:
        ax.plot(freqs[m], spec[m], color=color, lw=1.2)
        ax.set_title(title)
        ax.set_ylabel("Envelope amplitude (g)")
    top = faulty[m].max() * 1.18
    axes[0].set_ylim(0, top)
    for ax in axes:
        for name, f, strong in lines:
            if f > fmax:
                continue
            ax.axvline(f, color=CRITICAL if strong else MUTED, lw=0.9, ls=(0, (4, 3)), zorder=0)
    for name, f, strong in lines:
        if f <= fmax:
            axes[0].text(f, top * 0.97, name, rotation=90, fontsize=8, color=INK if strong else INK2,
                         ha="right", va="top")
    axes[1].set_xlabel("Frequency (Hz), assuming 1-second records")
    axes[1].set_xlim(0, fmax)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def envelope_waterfall(hours, freqs, spectra, f_bpfo, alarm_hour, path, fmax=800, line="BPFO",
                       title="The outer-race line switches on within one hour and stays until failure"):
    """Envelope spectrum of bearing 1 for every snapshot (time vs frequency)."""
    m = freqs <= fmax
    z = spectra[:, m]
    fig, ax = plt.subplots(figsize=(9, 4.6))
    vmax = np.percentile(z, 99.9)
    im = ax.pcolormesh(hours, freqs[m], z.T, cmap="Blues", vmin=0, vmax=vmax, shading="nearest",
                       rasterized=True)
    ax.grid(False)
    for h in (1, 2, 3):
        if h * f_bpfo <= fmax:
            ax.text(hours[-1] * 1.005, h * f_bpfo, f"{h}x {line}", fontsize=8.5, va="center", color=INK2)
    if alarm_hour is not None:
        ax.axvline(alarm_hour, color=CRITICAL, lw=1.2, ls=(0, (4, 3)))
        ax.text(alarm_hour, fmax * 0.98, "alarm  ", color=INK, fontsize=8.5, ha="right", va="top")
    ax.set_xlabel("Running time (h)")
    ax.set_ylabel("Envelope frequency (Hz)")
    ax.set_title(title)
    cb = fig.colorbar(im, ax=ax, pad=0.09)
    cb.set_label("Envelope amplitude (g)")
    cb.outline.set_visible(False)
    fig.savefig(path)
    plt.close(fig)


def all_bearings(hours, series, alarm_hours, path, title, ref=0):
    """The BPFO indicator on all four housings: which bearing is it?"""
    fig, axes = plt.subplots(4, 1, figsize=(9, 7.2), sharex=True, sharey=True)
    for i, ax in enumerate(axes):
        ax.plot(hours, series[i], color=SERIES[i], lw=1.1)
        label = f"Bearing {i + 1}"
        if alarm_hours[i] is not None:
            _mark_event(ax, alarm_hours[i], f"alarm {alarm_hours[i]:.1f} h", ha="right")
            label += f": alarm at {alarm_hours[i]:.1f} h"
        else:
            label += ": no alarm"
        ax.set_title(label, fontweight="normal")
        ax.set_ylabel("g")
    axes[0].set_ylim(0, np.percentile(series[ref], 99.7) * 1.2)
    axes[-1].set_xlabel("Running time (h)")
    fig.suptitle(title, x=0.06, ha="left", fontsize=12, fontweight="bold", y=0.995)
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


# ---- Maintenance policy figures ---------------------------------------------------
POLICY_COLOR = {"run_to_failure": SERIES[0], "fixed_interval": SERIES[1], "condition_based": SERIES[2]}
POLICY_LABEL = {"run_to_failure": "Run to failure", "fixed_interval": "Fixed interval",
                "condition_based": "Condition-based (this alarm)"}


def policy_costs(rows, path, response_h=24):
    """Yearly cost per bearing position for the three policies."""
    fig, ax = plt.subplots(figsize=(9, 2.9))
    names = [POLICY_LABEL[r["policy"]] for r in rows][::-1]
    vals = [r["cost_per_year"] for r in rows][::-1]
    cols = [POLICY_COLOR[r["policy"]] for r in rows][::-1]
    ax.barh(names, vals, color=cols, height=0.55)
    for y, v, r in zip(range(len(vals)), vals, rows[::-1]):
        ax.text(v, y, f"  {v:,.0f} per year, {r['unplanned_stops_per_year']:.2f} unplanned stops", va="center",
                fontsize=9, color=INK)
    ax.set_xlim(0, max(vals) * 1.55)
    ax.set_xlabel("Cost per bearing position per year (currency units, assumed cost model)")
    ax.grid(axis="y", visible=False)
    saving = 1 - rows[2]["cost_per_year"] / rows[0]["cost_per_year"]
    ax.set_title(f"Modelled savings vs run to failure at {response_h:g} h response time: {saving:.0%}")
    fig.savefig(path)
    plt.close(fig)


def _sweep_plot(x, y, refs, xlabel, title, path, band=None, band_label=None, mark=None, mark_label=None):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    if band:
        ax.axvspan(*band, color=GRID, alpha=0.6, lw=0)
        ax.text(np.mean(band), 0.04, band_label, transform=ax.get_xaxis_transform(), ha="center",
                fontsize=8.5, color=INK2)
    ax.plot(x, y, color=POLICY_COLOR["condition_based"], lw=2)
    for name, v in refs.items():
        ax.axhline(v, color=POLICY_COLOR[name], lw=1.6, ls=(0, (5, 3)))
        right = band is None
        ax.text(x[-1] if right else x[0], v, f" {POLICY_LABEL[name]} ", va="bottom",
                ha="right" if right else "left", fontsize=9, color=INK)
    i = int(len(x) * 0.42)
    ax.annotate("Condition-based", (x[i], y[i]), xytext=(-4, -5), textcoords="offset points",
                va="top", ha="right", fontsize=9, color=INK)
    if mark is not None:
        ax.axvline(mark, color=MUTED, lw=0.9, ls=(0, (2, 2)))
        ax.text(mark, 0.97, f" {mark_label}", transform=ax.get_xaxis_transform(), va="top", fontsize=8.5, color=INK2)
    ax.set_ylim(0, max(max(y), *refs.values()) * 1.15)
    ax.set_xlim(x[0], x[-1])
    ax.set_xlabel(xlabel)
    ax.set_ylabel("Cost per position per year")
    ax.set_title(title)
    fig.savefig(path)
    plt.close(fig)


def warning_assumptions(hours, uniform, empirical, fixed, path):
    """Show grid samples without implying linear transitions in the discrete model."""
    fig, ax = plt.subplots(figsize=(9, 4.7))
    ax.plot(hours, uniform, color="#1263ae", lw=2.2, label="Uniform between endpoints")
    ax.scatter(hours, empirical, color="#008269", s=20, zorder=3, label="Three observed warnings")
    ax.axhline(fixed, ls="--", color=INK2, lw=1.3, label="Fixed interval")
    different = (np.array(empirical) < fixed) != (np.array(uniform) < fixed)
    if different.any():
        ax.axvspan(hours[different][0]-1, hours[different][-1]+1,
                   color="#f4e3cc", alpha=.7, zorder=0, label="Ranking changes")
    ax.set_xlim(hours[0], hours[-1])
    ax.set_xlabel("Hours from alarm to start of planned replacement")
    ax.set_ylabel("Annual cost per position (assumed units)")
    ax.set_title("Maintenance cost depends on how warning times are modelled", loc="left")
    ax.legend(loc="upper left", fontsize=9)
    ax.yaxis.set_major_formatter("{x:,.0f}")
    fig.tight_layout()
    fig.savefig(path)
    plt.close(fig)


def cost_vs_response_time(x, y, refs, band, title, path):
    _sweep_plot(x, y, refs, "Response time: hours from alarm until a planned replacement can start", title, path,
                band=band, band_label="warning times measured\non the IMS data")


def cost_vs_detection(x, y, refs, mark, title, path):
    _sweep_plot(x, y, refs, "Share of failures the alarm catches in time", title, path,
                mark=mark, mark_label=f"assumed {mark:.0%}")
