"""Draw the README chart from the same feature replay as the HTML report."""
from pathlib import Path
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))
from bearing_pdm.replay import replay_run  # noqa: E402


def main():
    _, cases = replay_run(ROOT / "results" / "test2", 2)
    case = cases[0]
    threshold, i = case["settings"]["5/3"]
    if i is None:
        raise ValueError("No outer-race alarm in Test 2. Review the README before publishing.")
    time, values = case["hours"], case["values"]
    alarm, end = time[i], time[-1]
    baseline = time[case["baseline"] - 1]
    ink, muted, green = "#10283c", "#39546a", "#006755"
    fig = plt.figure(figsize=(11.2, 4.65), dpi=156, facecolor="#f9fbfc")
    fig.text(.055, .886, "Outer-race vibration signal", fontsize=19, weight="bold", color=ink)
    fig.text(.955, .891, "IMS   /   TEST 2   /   BEARING 1", ha="right",
             fontsize=10.5, weight="bold", color=muted)
    fig.text(.055, .813, "Envelope amplitude at the outer-race pass frequency (g, log scale)",
             fontsize=11.5, color=muted)

    ax = fig.add_axes([.104, .164, .848, .515], facecolor="white")
    ax.set_yscale("log")
    ax.set_ylim(.00085, .55)
    ax.set_xlim(0, end)
    ax.axvspan(0, baseline, color="#e4ecf3", lw=0)
    ax.axvspan(alarm, end, color="#e1f4ee", lw=0)
    ax.set_yticks([.001, .01, .1], labels=["0.001", "0.01", "0.1"])
    ax.set_xticks([0, 24, 48, 72, alarm, 116, 140, end],
                  labels=["0", "24", "48", "72", f"{alarm:g}", "116", "140", f"{end:g}"])
    ax.minorticks_off()
    ax.grid(axis="y", color="#ccd8df", lw=.65)
    ax.tick_params(labelsize=10.5, colors=muted, length=0, pad=8)
    ax.set_xlabel("Running time (hours)", labelpad=8, fontsize=11, color=muted)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.spines["bottom"].set(visible=True, color="#bccbd5")
    ax.plot(time, values, color="#185ca7", lw=1.15)
    ax.axhline(threshold, color="#a94517", lw=1.3, ls=(0, (5, 3)))
    ax.text(28, threshold * 1.24, "Alarm threshold", color="#983c11", fontsize=10.5)
    ax.axvline(alarm, color=green, lw=1.35, ls=(0, (3, 2)))
    ax.scatter(alarm, values[i], color=green, edgecolor="white", zorder=5, s=60)
    ax.text(baseline/2, .28, "Baseline", ha="center", color=muted, fontsize=10.5)
    ax.text(alarm - 2, .28, f"Alarm at {alarm:.1f} h", ha="right",
            weight="bold", color=green, fontsize=11.5)
    coords = ax.get_xaxis_transform()
    ax.annotate("", (end, 1.085), (alarm, 1.085), xycoords=coords, annotation_clip=False,
                arrowprops=dict(arrowstyle="|-|", lw=1.3, color=green, shrinkA=0, shrinkB=0))
    ax.text((alarm + end) / 2, 1.085, f"  {end-alarm:.1f} h to last usable reading  ",
            color=green, ha="center", va="center", fontsize=11.5, weight="bold",
            transform=coords, backgroundcolor=fig.get_facecolor())
    fig.savefig(ROOT / "docs" / "test2-warning.png")
    plt.close(fig)


if __name__ == "__main__":
    main()
