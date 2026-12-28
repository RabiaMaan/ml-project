"""Figures for the IEEE paper, sized for a two-column A4 page (3.5 in column, 7.16 in full width).

Nothing is recomputed: every figure is drawn from files already in results/ and data/.
Run from the repository root:  python paper/make_figures.py   ->  paper/figs/*.pdf (LaTeX) and *.png (Word).
The *_col.png variants are one-column layouts of the two full-width figures, for the Word version.
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt

cfg = yaml.safe_load(open("config.yaml")); LVL = cfg.get("transport_wind_level", "925")
R, OUT = Path("results"), Path("paper/figs"); OUT.mkdir(parents=True, exist_ok=True)
BLUE, ORANGE, INK, MUTED = "#2a78d6", "#eb6834", "#0b0b0b", "#52514e"
STATIONS = ["Lahore", "Islamabad", "Peshawar", "Karachi"]
COL1, COL2 = 3.5, 7.16
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "STIXGeneral", "DejaVu Serif"],
                     "mathtext.fontset": "stix", "font.size": 7.5, "axes.titlesize": 8, "axes.labelsize": 7.5,
                     "xtick.labelsize": 7, "ytick.labelsize": 7, "legend.fontsize": 7, "legend.frameon": False,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "grid.alpha": 0.25,
                     "axes.linewidth": 0.6, "grid.linewidth": 0.5, "pdf.fonttype": 42, "savefig.pad_inches": 0.02})


def save(name):
    if name.endswith(".pdf"):
        plt.savefig(OUT / name.replace(".pdf", ".png"), bbox_inches="tight", dpi=400)
    plt.savefig(OUT / name, bbox_inches="tight", dpi=400); plt.close(); print("wrote", OUT / name)


# 1. Fire share per city and season with bootstrap intervals (full width) ------------------------------
A = pd.read_csv(R / "fire_share_three_estimators.csv")
series = [("E1 zero-fire counterfactual", "lgbm", BLUE, "o", "E1, LightGBM"),
          ("E2 met normalisation", "lgbm", BLUE, "s", "E2, LightGBM"),
          ("E1 zero-fire counterfactual", "ridge", ORANGE, "o", "E1, ridge")]
seasons = sorted(A.season.unique())
for shape, size, name in (((1, 4), (COL2, 2.0), "fig_shares.pdf"), ((2, 2), (COL1, 3.1), "fig_shares_col.png")):
  fig, axes2d = plt.subplots(*shape, figsize=size, sharey=True, sharex=True, squeeze=False); axes = axes2d.ravel()
  for ax, st in zip(axes, STATIONS):
    ax.axhline(0, color=MUTED, lw=0.6)
    for i, (est, model, c, m, lab) in enumerate(series):
        g = A[(A.station == st) & (A.estimator == est) & (A.model == model)].sort_values("season")
        ax.errorbar(g.season + (i - 1) * 0.22, g.fire_share_pct, yerr=[g.fire_share_pct - g.ci_lo, g.ci_hi - g.fire_share_pct],
                    fmt=m, ms=3, color=c, mfc=c if est.startswith("E1") else "white", mec=c, mew=0.9, capsize=1.3, lw=0.8, label=lab)
    ax.set_title(st + (" (control)" if st == "Karachi" else ""), loc="left")
    ax.set_xticks(seasons); ax.set_xticklabels([f"{str(s)[2:]}/{str(s + 1)[2:]}" for s in seasons])
  for ax in axes2d[-1]:
    ax.set_xlabel("smog season")
  for ax in axes2d[:, 0]:
    ax.set_ylabel("fire share of PM$_{2.5}$ (%)")
  axes[1].legend(loc="upper left", handletextpad=0.2)
  plt.tight_layout(w_pad=0.6, h_pad=0.6); save(name)

# 2. Ridge fire coefficients, upwind vs downwind placebo (one column) --------------------------------
Cf = pd.read_csv(R / "ridge_fire_coefficients_ci.csv")
fig, axes = plt.subplots(1, 3, figsize=(COL1, 2.0), sharey=True, sharex=True)
for ax, r in zip(axes, (50, 150, 300)):
    ax.axvline(0, color=MUTED, lw=0.6)
    for sec, c, off, lab in (("up", BLUE, 0.16, "upwind"), ("down", ORANGE, -0.16, "downwind (placebo)")):
        g = Cf[(Cf.sector == sec) & (Cf.ring_km == r)].sort_values("lag")
        ax.errorbar(g.coef, g.lag + off, xerr=[g.coef - g.ci_lo, g.ci_hi - g.coef], fmt="o", ms=2.6, color=c, capsize=1.3, lw=0.8, label=lab)
    lo = {50: 0, 150: 50, 300: 150}[r]
    ax.set_title(f"{lo}–{r} km", loc="left"); ax.set_yticks(range(4)); ax.set_xticks([-0.05, 0, 0.05])
    ax.set_xticklabels(["−0.05", "0", "0.05"])
axes[1].set_xlabel("ridge coefficient (log PM$_{2.5}$ per SD of log fire count)")
axes[0].set_ylabel("lag (days)"); axes[0].invert_yaxis()
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=2, bbox_to_anchor=(0.5, -0.06), handletextpad=0.2)
plt.tight_layout(w_pad=0.5, rect=(0, 0.04, 1, 1)); save("fig_placebo.pdf")

# 3. Lahore held-out daily series: a typical season and the failure season (full width) -------------
P = pd.read_parquet(R / "loso_predictions.parquet")
P = P[(P.station == "Lahore") & (P.model == "lgbm")].copy()
P["obs"], P["pred_ugm3"] = np.exp(P.y), np.exp(P.pred) * P.smear
for size, days, name in (((COL2, 3.0), (1, 15), "fig_timeseries.pdf"), ((COL1, 3.3), (1,), "fig_timeseries_col.png")):
  fig, axes = plt.subplots(2, 1, figsize=size, sharey=True)
  for ax, season in zip(axes, (2022, 2024)):
    idx = pd.date_range(f"{season}-10-01", f"{season + 1}-01-31")
    g = P[P.season == season]
    obs = g[g.features == "weather+fires"].set_index("date").obs.reindex(idx)
    ax.plot(idx, obs, color=INK, lw=0.9, label="observed")
    for feats, c, lab in (("weather", BLUE, "weather only"), ("weather+fires", ORANGE, "weather + fires")):
        ax.plot(idx, g[g.features == feats].set_index("date").pred_ugm3.reindex(idx), color=c, lw=0.8, label=lab)
    ax.set_title(f"Lahore, smog season {season}/{str(season + 1)[2:]} (held out)", loc="left")
    ax.set_ylabel("PM$_{2.5}$ (µg/m$^3$)"); ax.set_xlim(idx[0], idx[-1])
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonthday=days))
    ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
  axes[0].legend(ncol=3, loc="upper left", columnspacing=1.0, handlelength=1.4)
  plt.tight_layout(h_pad=0.6); save(name)

# 4. Where the transport wind comes from vs where the fires are, Lahore (one column) -----------------
df = pd.read_parquet("data/processed/station_day.parquet")
L = df[(df.station == "Lahore") & df.date.dt.month.isin([10, 11, 12, 1])]
fires = pd.read_parquet("data/interim/fires_crop.parquet")
fires = fires[fires.date.dt.month.isin([10, 11])]
lat0, lon0 = cfg["stations"]["Lahore"]["lat"], cfg["stations"]["Lahore"]["lon"]
p0, p, dl = np.radians(lat0), np.radians(fires.latitude.values), np.radians(fires.longitude.values - lon0)
dist = 2 * 6371 * np.arcsin(np.sqrt(np.sin((p - p0) / 2) ** 2 + np.cos(p0) * np.cos(p) * np.sin(dl / 2) ** 2))
brg = (np.degrees(np.arctan2(np.sin(dl) * np.cos(p), np.cos(p0) * np.sin(p) - np.sin(p0) * np.cos(p) * np.cos(dl))) + 360) % 360
near = dist <= 300
edges = np.arange(0, 361, 22.5); centres = np.radians(edges[:-1] + 11.25)
w = L[f"wdir_from{LVL}"].dropna()
wind_pct = 100 * np.histogram(w, bins=edges)[0] / len(w)
fire_pct = 100 * np.histogram(brg[near], bins=edges)[0] / near.sum()
fig = plt.figure(figsize=(COL1, 1.95))
for i, (vals, c, title) in enumerate(((wind_pct, BLUE, f"Origin of {LVL} hPa wind\n(% of Oct–Jan days)"),
                                      (fire_pct, ORANGE, "Bearing of fires within 300 km\n(% of Oct–Nov detections)"))):
    ax = fig.add_subplot(1, 2, i + 1, projection="polar")
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    ax.bar(centres, vals, width=np.radians(22.5), color=c, alpha=0.85, lw=0)
    ax.set_xticks(np.radians([0, 90, 180, 270])); ax.set_xticklabels(["N", "E", "S", "W"]); ax.set_title(title, fontsize=7.5, pad=6)
    ax.set_yticks([10, 20, 30]); ax.tick_params(axis="y", labelsize=6); ax.tick_params(axis="x", pad=-3); ax.grid(alpha=0.3)
    ax.spines["polar"].set_linewidth(0.5)
plt.tight_layout(w_pad=1.2); save("fig_wind.pdf")

# 5. Lahore daily 90% prediction intervals on one held-out winter (one column) -----------------------
PIF = Path("results/final/daily_prediction_intervals.parquet")
if PIF.exists():
    G = pd.read_parquet(PIF)
    G = G[(G.station == "Lahore") & (G.season == 2023)].set_index("date").reindex(pd.date_range("2023-10-01", "2024-01-31"))
    fig, ax = plt.subplots(figsize=(COL1, 1.9))
    ax.fill_between(G.index, G.pi90_lo, G.pi90_hi, color="#bcd3f2", lw=0, label="90% interval")
    ax.plot(G.index, G.pred_ugm3, color=BLUE, lw=0.8, label="predicted")
    ax.plot(G.index, G.pm25_mean, color=INK, lw=0.8, label="observed")
    ax.set_ylabel("PM$_{2.5}$ (\u00b5g/m$^3$)"); ax.set_xlim(G.index[0], G.index[-1])
    ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator()); ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%d %b"))
    ax.legend(ncol=3, loc="upper left", columnspacing=1.0, handlelength=1.4)
    plt.tight_layout(); save("fig_pi.pdf")
    inside = ((G.pm25_mean >= G.pi90_lo) & (G.pm25_mean <= G.pi90_hi))[G.pm25_mean.notna()]
    print(f"Lahore 2023/24: 90% interval covers {100 * inside.mean():.1f}% of {len(inside)} days")
