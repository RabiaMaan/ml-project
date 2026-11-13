"""Result figures for the report, drawn from the files in results/ (nothing is recomputed).

fig_fire_share_ci.png        fire-attributable share per city and season with 95% block-bootstrap intervals
fig_placebo_coefficients.png ridge fire coefficients, upwind vs downwind, by ring and lag, with bootstrap intervals
fig_obs_vs_pred.png          observed vs predicted PM2.5 on held-out winters, one panel per city
fig_wind_vs_fires_lahore.png where the November transport wind comes from vs where the fires are, Lahore
fig_model_metrics.png        held-out and training R² by model and feature set, baselines included
"""
from pathlib import Path
import numpy as np, pandas as pd, yaml
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
import time


def save(path):
    """savefig with retries: a viewer holding the previous PNG open can make Windows refuse the write briefly."""
    for attempt in range(5):
        try:
            plt.savefig(path); plt.close(); return
        except OSError:
            if attempt == 4:
                raise
            time.sleep(1.5)

cfg = yaml.safe_load(open("config.yaml")); LVL = cfg.get("transport_wind_level", "925")
R = Path("results")
COL = {"Lahore": "#2a78d6", "Islamabad": "#eb6834", "Peshawar": "#1baf7a", "Karachi": "#eda100"}
BLUE, ORANGE, LIGHT, INK, MUTED = "#2a78d6", "#eb6834", "#bcd3f2", "#0b0b0b", "#52514e"
plt.rcParams.update({"figure.dpi": 150, "axes.spines.top": False, "axes.spines.right": False,
                     "axes.grid": True, "grid.alpha": 0.25, "font.size": 9, "legend.frameon": False})
STATIONS = ["Lahore", "Islamabad", "Peshawar", "Karachi"]

# 1. Fire share with intervals ------------------------------------------------------------------
A = pd.read_csv(R / "fire_share_three_estimators.csv")
series = [("E1 zero-fire counterfactual", "lgbm", BLUE, "o", "E1, LightGBM"), ("E2 met normalisation", "lgbm", BLUE, "s", "E2, LightGBM"),
          ("E1 zero-fire counterfactual", "ridge", ORANGE, "o", "E1, ridge")]
fig, axes = plt.subplots(2, 2, figsize=(10, 6.2), sharex=True, sharey=True)
for ax, st in zip(axes.ravel(), STATIONS):
    ax.axhline(0, color=MUTED, lw=1)
    for i, (est, model, c, m, lab) in enumerate(series):
        g = A[(A.station == st) & (A.estimator == est) & (A.model == model)].sort_values("season")
        x = g.season + (i - 1) * 0.18
        ax.errorbar(x, g.fire_share_pct, yerr=[g.fire_share_pct - g.ci_lo, g.ci_hi - g.fire_share_pct], fmt=m, ms=5,
                    color=c, mfc=c if est.startswith("E1") else "white", mec=c, mew=1.5, capsize=2, lw=1.2, label=lab)
    ax.set_title(st, loc="left", fontsize=10, color=COL[st], fontweight="bold")
    ax.set_xticks(sorted(A.season.unique())); ax.set_xticklabels([f"{s}-{str(s+1)[2:]}" for s in sorted(A.season.unique())], fontsize=8)
for ax in axes[:, 0]:
    ax.set_ylabel("fire share of smog-season PM2.5 (%)")
axes[0, 0].legend(ncol=2, fontsize=8, loc="upper left")
fig.suptitle("Fire-attributable share per winter, 95% weekly block-bootstrap intervals", fontsize=11)
plt.tight_layout(); save(R / "fig_fire_share_ci.png")

# 2. Placebo coefficients with intervals ----------------------------------------------------------
Cf = pd.read_csv(R / "ridge_fire_coefficients_ci.csv")
fig, axes = plt.subplots(1, 3, figsize=(10, 3.6), sharey=True, sharex=True)
for ax, r in zip(axes, (50, 150, 300)):
    ax.axvline(0, color=MUTED, lw=1)
    for sec, c, off, lab in (("up", BLUE, 0.15, "upwind"), ("down", ORANGE, -0.15, "downwind (placebo)")):
        g = Cf[(Cf.sector == sec) & (Cf.ring_km == r)].sort_values("lag")
        ax.errorbar(g.coef, g.lag + off, xerr=[g.coef - g.ci_lo, g.ci_hi - g.coef], fmt="o", ms=5, color=c, capsize=2, lw=1.2, label=lab)
    lo = 0 if r == 50 else {150: 50, 300: 150}[r]
    ax.set_title(f"{lo}-{r} km ring", loc="left", fontsize=10); ax.set_yticks(range(4)); ax.set_xlabel("ridge coefficient (log PM2.5 per SD)")
axes[0].set_ylabel("lag (days)"); axes[0].invert_yaxis()
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=2, fontsize=8, bbox_to_anchor=(0.5, -0.02))
fig.suptitle("Upwind vs downwind fire effects with 95% block-bootstrap intervals", fontsize=11)
plt.tight_layout(rect=(0, 0.05, 1, 1)); save(R / "fig_placebo_coefficients.png")

# 3. Observed vs predicted on held-out winters ---------------------------------------------------
P = pd.read_parquet(R / "loso_predictions.parquet")
G = P[(P.features == "weather+fires") & (P.model == "lgbm")].dropna(subset=["pred"]).copy()
G["obs"], G["pred_ugm3"] = np.exp(G.y), np.exp(G.pred) * G.smear
fig, axes = plt.subplots(2, 2, figsize=(8.5, 8), sharex=True, sharey=True)
lim = (8, 800)
for ax, st in zip(axes.ravel(), STATIONS):
    g = G[G.station == st]
    r2 = 1 - np.sum((g.y - g.pred) ** 2) / np.sum((g.y - g.y.mean()) ** 2)
    rmse = np.sqrt(np.mean((g.obs - g.pred_ugm3) ** 2))
    ax.plot(lim, lim, color=MUTED, lw=1, ls="--")
    ax.scatter(g.obs, g.pred_ugm3, s=8, color=COL[st], alpha=0.6, lw=0)
    ax.set(xscale="log", yscale="log", xlim=lim, ylim=lim)
    ax.set_title(f"{st}: n = {len(g)}, R² (log) = {r2:.2f}, RMSE = {rmse:.0f} µg/m³", loc="left", fontsize=9)
for ax in axes[1]:
    ax.set_xlabel("observed daily PM2.5 (µg/m³)")
for ax in axes[:, 0]:
    ax.set_ylabel("predicted (µg/m³)")
fig.suptitle("LightGBM, weather + fires: predictions on winters never seen in training (dashed = 1:1)", fontsize=11)
plt.tight_layout(); save(R / "fig_obs_vs_pred.png")

# 4. Where the wind comes from vs where the fires are, Lahore -----------------------------------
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
wind_pct = 100 * np.histogram(L[f"wdir_from{LVL}"].dropna(), bins=edges)[0] / L[f"wdir_from{LVL}"].notna().sum()
fire_pct = 100 * np.histogram(brg[near], bins=edges)[0] / near.sum()
fig = plt.figure(figsize=(9, 4.4))
for i, (vals, c, title) in enumerate(((wind_pct, BLUE, f"Direction the {LVL} hPa wind comes from\nLahore, Oct-Jan (% of days)"),
                                      (fire_pct, ORANGE, "Direction of cropland fires within 300 km\nof Lahore, Oct-Nov (% of detections)"))):
    ax = fig.add_subplot(1, 2, i + 1, projection="polar")
    ax.set_theta_zero_location("N"); ax.set_theta_direction(-1)
    ax.bar(centres, vals, width=np.radians(22.5), color=c, alpha=0.85, lw=0)
    ax.set_xticks(np.radians([0, 90, 180, 270])); ax.set_xticklabels(["N", "E", "S", "W"]); ax.set_title(title, fontsize=9, pad=12)
    ax.tick_params(axis="y", labelsize=7); ax.grid(alpha=0.3)
plt.tight_layout(); save(R / "fig_wind_vs_fires_lahore.png")
upwind_days = 100 * np.mean(np.abs((L[f"wdir_from{LVL}"] - 135 + 180) % 360 - 180) <= 45)
print(f"Lahore Oct-Jan days with the wind from the south-east quadrant (fires): {upwind_days:.0f}%")

# 5. Model metrics, held-out vs training ---------------------------------------------------------
S = pd.read_csv(R / "loso_scores_pooled.csv")
S["label"] = S.model.str.replace("lgbm", "LightGBM").str.replace("rf", "random forest").str.replace("ridge", "ridge") + " (" + S.features.str.replace("weather+fires+downwind", "+ downwind") + ")"
S = S.iloc[::-1]
fig, ax = plt.subplots(figsize=(8, 4.6))
y = np.arange(len(S))
ax.barh(y + 0.2, S.r2_log_mean, height=0.4, color=BLUE, lw=0, label="held-out winters")
ax.barh(y - 0.2, S.r2_log_train_mean.fillna(0), height=0.4, color=LIGHT, lw=0, label="training winters")
ax.set_yticks(y); ax.set_yticklabels(S.label, fontsize=8); ax.set_xlabel("R² on log PM2.5"); ax.set_xlim(0, 1)
for yi, v in zip(y, S.r2_log_mean):
    ax.text(v + 0.01, yi + 0.2, f"{v:.2f}", va="center", fontsize=7, color=INK)
ax.legend(loc="lower right"); ax.set_title("Skill by model and feature set (baselines have no training score)", fontsize=10, loc="left")
plt.tight_layout(); save(R / "fig_model_metrics.png")
print("wrote", sorted(p.name for p in R.glob("fig_*.png")))
