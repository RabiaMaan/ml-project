"""Render the script logs in results/logs/*.txt to PNG images (results/output/<script>.png) for the report.

Keeps the first `--head` and last `--tail` non-warning lines of each log so an image stays readable.
"""
import sys, re
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

HEAD, TAIL, WIDTH = 28, 22, 150
src, dst = Path("results/logs"), Path("results/output"); dst.mkdir(exist_ok=True)
skip = re.compile(r"Warning|warnings\.warn|^\s*$|^\s*\^+\s*$")
for log in sorted(src.glob("*.txt")):
    lines = [l.rstrip()[:WIDTH] for l in log.read_text(encoding="utf-8", errors="replace").splitlines() if not skip.search(l)]
    if len(lines) > HEAD + TAIL + 1:
        lines = lines[:HEAD] + [f"... {len(lines) - HEAD - TAIL} lines omitted ..."] + lines[-TAIL:]
    fig_h = 0.19 * len(lines) + 0.8
    fig, ax = plt.subplots(figsize=(12, fig_h), dpi=150)
    ax.axis("off"); ax.set_facecolor("#fcfcfb"); fig.patch.set_facecolor("#fcfcfb")
    ax.text(0, 1, f"$ python src/{log.stem}.py", family="monospace", fontsize=8.5, fontweight="bold", va="top", color="#1F3864", transform=ax.transAxes)
    ax.text(0, 1 - 0.8 / fig_h, "\n".join(lines), family="monospace", fontsize=7, va="top", color="#0b0b0b", transform=ax.transAxes, linespacing=1.25)
    plt.savefig(dst / f"{log.stem}.png", bbox_inches="tight", pad_inches=0.15); plt.close()
    print("wrote", dst / f"{log.stem}.png", len(lines), "lines")
