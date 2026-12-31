#!/usr/bin/env python3
"""figure.py <results.csv> <figure.png>: time of add_x2c_matrix_to_scf_cells, largest memory of one MPI rank and run time on 1, 4 and 16 cores."""
import csv, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FixedLocator, FuncFormatter, MultipleLocator, NullLocator
plt.rcParams.update({"font.family": "sans-serif", "font.sans-serif": ["Liberation Sans", "Arial", "DejaVu Sans"], "font.size": 9})
rows = {r["run"]: r for r in csv.DictReader(open(sys.argv[1]))}
versions = (("current_master", "Current CP2K master", "#b0b0b0"), ("pull_request", "This pull request", "#1f6fb4"))
crystals = {"Cu_270_3steps": "Cu\n270", "Fe_309_3steps": "Fe\n309", "FeNbSb_707_3steps": "FeNbSb\n707"}
fig, axes = plt.subplots(1, 3, figsize=(7.4, 2.9), layout="constrained")
panels = (("add_x2c_matrix_to_scf_cells [s]", "Time of the routine (s)", 30, 10, 5), ("memory of the largest rank [GiB]", "Largest memory of one MPI rank (GiB)", 40, 10, 5))
for ax, (column, label, top, major, minor) in zip(axes, panels):
    for shift, (version, name, color) in zip((-0.2, 0.2), versions):
        values = [float(rows[f"crystals/{c}/{version}_n1_r16_t8"][column]) for c in crystals]
        bars = ax.bar([i + shift for i in range(len(crystals))], values, 0.38, color=color, edgecolor="black", linewidth=0.6, label=name)
        for bar, v in zip(bars, values):
            ax.text(bar.get_x() + bar.get_width()/2, v + top*0.015, f"{v:.0f}" if top == 40 else f"{v:.1f}", ha="center", va="bottom", fontsize=8 if top == 40 else 7, bbox=dict(facecolor="white", edgecolor="none", pad=0.5))
    ax.set_xticks(range(len(crystals)), crystals.values()); ax.set_xlabel("Crystal and number of basis functions")
    ax.set_ylabel(label); ax.set_ylim(0, top); ax.yaxis.set_major_locator(MultipleLocator(major)); ax.yaxis.set_minor_locator(MultipleLocator(minor))
ax, cores = axes[2], (1, 4, 16)
for version, name, color in versions:
    ax.plot(cores, [float(rows[f"crystals/LiCl/{version}_n1_r{n}_t1"]["run time [s]"]) for n in cores], color="black" if color == "#b0b0b0" else color,
            marker="s" if version == "current_master" else "o", markersize=8 if version == "current_master" else 5, markerfacecolor=color, markeredgecolor="black", label=name)
ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(0.7, 23); ax.set_ylim(10, 2000)
ax.xaxis.set_major_locator(FixedLocator(cores)); ax.xaxis.set_minor_locator(NullLocator()); ax.yaxis.set_major_locator(FixedLocator((10, 100, 1000, 10000)))
for axis in (ax.xaxis, ax.yaxis):
    axis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:.0f}"))
ax.set_xlabel("Number of cores"); ax.set_ylabel("Run time of LiCl (s)")
for ax, letter in zip(axes, "abc"):
    ax.text(0.03, 0.97, f"({letter})", transform=ax.transAxes, va="top", ha="left", bbox=dict(facecolor="white", edgecolor="none", pad=1))
    ax.legend(loc="upper right", frameon=True, fancybox=False, edgecolor="black", facecolor="white", framealpha=1, fontsize=8)
    ax.set_axisbelow(True); ax.grid(True, color="0.85", linewidth=0.5); ax.grid(True, which="minor", axis="y", color="0.93", linewidth=0.4)
fig.savefig(sys.argv[2], dpi=250)
