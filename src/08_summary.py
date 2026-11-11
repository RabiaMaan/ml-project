"""Collect the key numbers from data/interim logs and results/ into results/SUMMARY.md for the report."""
from pathlib import Path
import numpy as np, pandas as pd, yaml

cfg = yaml.safe_load(open("config.yaml"))
R, I = Path("results"), Path("data/interim")
md = ["# Pipeline and results summary", f"Transport wind level for sectors: {cfg.get('transport_wind_level')}", ""]

def table(df, **kw):
    return df.to_markdown(**kw) + "\n"

md += ["## Data processing logs (rows kept at each step)"]
for name in ("log_pm25", "log_fires", "log_met"):
    s = pd.read_csv(I / f"{name}.csv", index_col=0).iloc[:, 0]
    md += [f"### {name}", table(s.to_frame("value"))]

df = pd.read_parquet("data/processed/station_day.parquet")
md += ["## Station-days in the merged table (all months / smog-season Oct-Jan)"]
t = df.groupby(["station", "season"]).agg(all_days=("date", "size"), smog_days=("smog_season", "sum"),
                                          pm25_mean=("pm25_mean", "mean")).round(1)
md += [table(t)]
s = df[df.smog_season]
md += ["## Smog-season PM2.5 by station (µg/m³)",
       table(s.groupby("station").pm25_mean.describe()[["count", "mean", "50%", "max"]].round(1))]
md += ["## Lahore smog-season fire exposure by season (counts in 150 km ring, lag 0, 45° sector)",
       table(s[s.station == "Lahore"].groupby("season").agg(days=("date", "size"), pm25=("pm25_mean", "mean"),
             upwind=("fire_up_r150_l0_w45_n", "sum"), downwind=("fire_down_r150_l0_w45_n", "sum"),
             all_sectors=("fire_all_r150_l0_w45_n", "sum")).round(0))]

md += ["## Leave-one-season-out skill, pooled over held-out seasons (target log PM2.5; µg/m³ columns after back-transform)",
       table(pd.read_csv(R / "loso_scores_pooled.csv"), index=False)]
sc = pd.read_csv(R / "loso_scores_by_season.csv")
md += ["## R² (log scale) per held-out season, LightGBM",
       table(sc[sc.model == "lgbm"].pivot_table(index="season", columns="features", values="r2_log").round(3))]

A = pd.read_csv(R / "fire_share_three_estimators.csv")
A["cell"] = A.fire_share_pct.round(1).astype(str) + " [" + A.ci_lo.round(1).astype(str) + ", " + A.ci_hi.round(1).astype(str) + "]"
md += ["## Fire-attributable share of smog-season PM2.5 (%), 95% weekly block bootstrap CI",
       table(A.pivot_table(index=["station", "season"], columns=["estimator", "model"], values="cell", aggfunc="first"))]
md += ["### Season-averaged share by station (mean over seasons)",
       table(A.groupby(["station", "estimator", "model"]).fire_share_pct.mean().round(1).unstack(["estimator", "model"]))]
W = pd.read_csv(R / "fire_share_worst20.csv")
md += ["## Worst 20 days per season: E1 share (%)",
       table(W.pivot_table(index=["station", "season"], columns="model", values="fire_share_pct").round(1))]

coef = pd.read_csv(R / "ridge_coefficients_standardised.csv", index_col=0).iloc[:, 0]
fc = coef[[c for c in coef.index if "fire_" in c and c.endswith("_n")]]
rows = []
for c in fc.index:
    p = c.replace("log_fire_", "").split("_")
    rows.append({"sector": p[0], "ring_km": int(p[1][1:]), "lag": int(p[2][1:]), "coef": round(fc[c], 3)})
md += ["## Ridge standardised coefficients on fire counts: upwind vs downwind placebo, by ring and lag",
       table(pd.DataFrame(rows).pivot_table(index=["ring_km", "lag"], columns="sector", values="coef"))]
imp = pd.read_csv(R / "lgbm_shap_mean_abs.csv", index_col=0).iloc[:, 0]
md += ["## LightGBM mean |SHAP| top 15 (log PM2.5 units)", table(imp.head(15).round(3).to_frame("mean_abs_shap"))]

(R / "SUMMARY.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
