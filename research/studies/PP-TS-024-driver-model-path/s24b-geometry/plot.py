import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch


def plot(folder, report):
    transition, arc = report["selected"]
    entry = report["entry_s_m"]
    end = entry + 2 * transition + arc
    best = next(r for r in report["open_rows"] if (r["transition_m"], r["arc_m"]) == (transition, arc))
    fig, axes = plt.subplots(3, 2, figsize=(11.2, 8.8))
    colors = ["#245788", "#c65123"]
    names = (report["base"], report["driver"])
    example = best.get("example")
    if example:
        paths = example["paths"]
        for i, name in enumerate(names):
            axes[0, 0].plot(paths[name]["t"], paths[name]["ay"], color=colors[i], ls=("-","--")[i], lw=2)
        delta_y = np.array(paths[names[1]]["y"]) - np.array(paths[names[0]]["y"])
        axes[0, 1].plot(paths[names[0]]["t"], delta_y * 100, color="#713e79", lw=2)
    axes[0, 0].set_ylabel("Gia tốc ngang dự báo (m/s²)")
    axes[0, 1].set_ylabel("Lệch ngang driver − quintic (cm)")
    for ax in axes[0]:
        ax.set_xlabel("Thời gian nhìn trước (s)")
    for col, seed in enumerate((1, 2)):
        row = next(r for r in report["closed_rows"] if r["transition_m"] == transition and
                   r["arc_m"] == arc and r["seed"] == seed)
        with np.load(folder / f"closed-seed-{seed}.npz") as trace:
            axes[1, col].set_title(f"Seed {seed}   ·   {row['applied']}/{row['t7_cycles']} chu kỳ T7 sửa quỹ đạo",
                                   loc="left", fontsize=11)
            for axis in axes[1:, col]:
                axis.axvspan(entry, end, color="#e4ebef", zorder=0)
                stations = [event["open_s"] for event in row["at_open_activations"]]
                axis.plot(stations, [0.975] * len(stations), "|", color="#178064", ms=7,
                          transform=axis.get_xaxis_transform())
                axis.set_xlim(entry - 35, end + 40)
            for i, name in enumerate(names):
                s = trace[name + "_s"]
                style = "-" if i == 0 else "--"
                axes[1, col].plot(s, trace[name + "_d"] * 100, style, color=colors[i], lw=2)
                axes[2, col].plot(s, trace[name + "_ay"], style, color=colors[i], lw=2)
            axes[2, col].set_xlabel("Vị trí dọc đường (m)")
    for i in (1, 2):
        axes[i, 1].sharey(axes[i, 0])
    axes[1, 0].set_ylabel("Xe lệch khỏi tâm làn (cm)")
    axes[2, 0].set_ylabel("Gia tốc ngang xe đã lọc (m/s²)")
    for axis in axes.flat:
        axis.grid(axis="y", color="#dddddd", lw=0.6)
        axis.spines[["top", "right"]].set_visible(False)
    legend = [Line2D([], [], color=colors[0], label="Quintic"),
              Line2D([], [], color=colors[1], ls="--", label="Quintic + driver model"),
              Patch(facecolor="#e4ebef", label="Đoạn cua"),
              Line2D([], [], ls="", marker="|", color="#178064", label="Vị trí T7 sửa ở vòng hở (seed 1)")]
    fig.suptitle("Từ quỹ đạo dự báo đến chuyển động của xe", x=0.09, ha="left", fontsize=18, fontweight="bold")
    fig.text(0.09, 0.935, f"VP-0  ·  72 km/h  ·  R = 180 m  ·  Chuyển tiếp {transition} m mỗi bên  ·  Cung {arc} m")
    fig.text(0.09, 0.89, "Vòng hở   /   Chu kỳ có mức giảm lớn nhất (seed 1)", fontweight="bold")
    fig.text(0.09, 0.597, "Vòng kín   /   Quỹ đạo thực của xe và gia tốc khi qua cua", fontweight="bold")
    fig.legend(handles=legend, loc="lower center", ncol=4, frameon=False)
    fig.subplots_adjust(left=0.09, top=0.85, bottom=0.09, hspace=0.78, wspace=0.26, right=0.97)
    fig.savefig(folder / "closed-loop.png", dpi=150, facecolor="white")
    plt.close(fig)


if __name__ == "__main__":
    folder = Path(__file__).resolve().parent
    plot(folder, json.loads((folder / "results.json").read_text()))
