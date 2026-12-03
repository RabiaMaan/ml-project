"""Confounding checks: can the fire effect be separated from the season it shares with winter weather?

Fires, shallow boundary layers and the calendar peak together, so the main model's fire share may be a season
share. Three variants of the main leave-one-season-out analysis each remove one route for that confounding:

  no_calendar      day_of_season dropped. If the calendar was absorbing a real fire signal, fires should now add
                   held-out skill; if fires only stood in for the season, the share should inflate without a
                   matching skill gain.
  fire_anomaly     every fire feature replaced by its deviation from the station's week-of-season mean, computed
                   on the training seasons only. Only unusually heavy or light burning for that week is left,
                   which the calendar cannot explain. The zero-fire counterfactual is (0 - weekly mean).
  station_specific one model per city instead of one pooled model, so Lahore's fire response cannot be lent to
                   Karachi (the control) or to the cities away from the burning belt.

The main run is repeated alongside as the reference. Hyperparameters are those chosen by the nested search in
06_models.py for each held-out season; nothing is re-tuned here. The downwind placebo contrast (150-300 km ring,
lags 0-1) is re-estimated for every variant with a weekly block bootstrap, pooled and for Lahore alone.
Writes results/confounding_checks.csv and results/confounding_placebo.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.metrics import r2_score
from common import load_smog_table, make, tuned_params, WEATHER, CAL, HW, NBOOT, STATIONS

out = Path("results"); rng = np.random.default_rng(2)
df, FIRE, PLACEBO = load_smog_table()
df["woy"] = df.day_of_season // 7
seasons = [s for s in sorted(df.season.unique()) if (df.season == s).sum() >= 30]
y = df.log_pm25.values
ST = [f"st_{s}" for s in STATIONS]
CAL_NO_DOS = [c for c in CAL if c != "day_of_season"]


def anomalies(frame, ref, cols):
    """cols minus the station x week-of-season mean of `ref`; returns (anomaly frame, the means that were removed)."""
    clim = ref.groupby(["station", "woy"])[cols].mean()
    fallback = ref.groupby("station")[cols].mean()
    idx = pd.MultiIndex.from_arrays([frame.station, frame.woy])
    c = clim.reindex(idx).values
    c = np.where(np.isnan(c), fallback.reindex(frame.station).values, c)
    return frame[cols].values - c, c


def design(variant, tr, te, with_fires, extra=()):
    """Training matrix, test matrix and test matrix with upwind fires at zero, for one fold."""
    base = WEATHER + (CAL_NO_DOS if variant == "no_calendar" else CAL)
    if variant == "station_specific":
        base = [c for c in base if c not in ST]
    A, B = df.loc[tr, base].values, df.loc[te, base].values
    if not with_fires:
        return A, B, None
    cols = FIRE + list(extra)
    if variant == "fire_anomaly":
        Ftr, _ = anomalies(df[tr], df[tr], cols)
        Fte, c = anomalies(df[te], df[tr], cols)
        F0 = Fte.copy(); F0[:, :len(FIRE)] = -c[:, :len(FIRE)]            # log1p(0) - weekly mean
    else:
        Ftr, Fte = df.loc[tr, cols].values, df.loc[te, cols].values
        F0 = Fte.copy(); F0[:, :len(FIRE)] = 0.0
    return np.hstack([A, Ftr]), np.hstack([B, Fte]), np.hstack([B, F0])


# 1. Skill and zero-fire share per variant -------------------------------------------------------
rows, keep = [], []
for variant in ("main", "no_calendar", "fire_anomaly", "station_specific"):
    subsets = [(st, (df.station == st).values) for st in STATIONS] if variant == "station_specific" else [("all", np.ones(len(df), bool))]
    for mname in ("ridge", "lgbm"):
        P = pd.DataFrame({"station": df.station, "season": df.season, "y": y, "w": np.nan, "f": np.nan, "f0": np.nan})
        for _, sub in subsets:
            for s in seasons:
                tr, te = sub & (df.season != s).values, sub & (df.season == s).values
                if te.sum() < 20:
                    continue
                Xtr, Xte, _ = design(variant, tr, te, False)
                P.loc[te, "w"] = make(mname, tuned_params(mname, s, features="weather")).fit(Xtr, y[tr]).predict(Xte)
                Xtr, Xte, X0 = design(variant, tr, te, True)
                m = make(mname, tuned_params(mname, s)).fit(Xtr, y[tr])
                P.loc[te, "f"], P.loc[te, "f0"] = m.predict(Xte), m.predict(X0)
        P = P.dropna(subset=["f"])
        keep.append(P.assign(variant=variant, model=mname))
        for st, g in [("all", P)] + list(P.groupby("station")):
            rmse = lambda c: float(np.sqrt(np.mean((g.y - g[c]) ** 2)))
            per_season = g.groupby("season").apply(lambda h: 100 * (1 - np.exp(h.f0).sum() / np.exp(h.f).sum()))
            rows.append({"variant": variant, "model": mname, "station": st, "n": len(g),
                         "r2_weather": r2_score(g.y, g.w), "r2_fires": r2_score(g.y, g.f),
                         "rmse_weather": rmse("w"), "rmse_fires": rmse("f"), "rmse_change": rmse("f") - rmse("w"),
                         "share_pct": 100 * (1 - np.exp(g.f0).sum() / np.exp(g.f).sum()),
                         "share_season_mean": per_season.mean(), "share_season_min": per_season.min(),
                         "share_season_max": per_season.max()})
        print(f"done {variant} {mname}", flush=True)
R = pd.DataFrame(rows).round(4); R.to_csv(out / "confounding_checks.csv", index=False)
pd.set_option("display.width", 220)
print("\n=== Held-out skill without / with fires and zero-fire share, by variant ===")
print(R[R.station.isin(["all", "Lahore", "Karachi"])].drop(columns=["share_season_min", "share_season_max"]).round(3).to_string(index=False))

# Dose-response of the Lahore share: burning months against the months after the harvest fires
K = pd.concat(keep).merge(df[["station", "season"]].assign(month=df.date.dt.month), left_index=True, right_index=True, suffixes=("", "_"))
K = K[K.station == "Lahore"].assign(period=lambda d: np.where(d.month.isin([10, 11]), "Oct-Nov", "Dec-Jan"))
dose = K.groupby(["variant", "model", "period"]).apply(lambda h: 100 * (1 - np.exp(h.f0).sum() / np.exp(h.f).sum())).unstack().round(1)
dose.to_csv(out / "confounding_dose_response.csv")
print("\n=== Lahore zero-fire share (%) by period ===\n", dose.to_string())

# 2. Downwind placebo contrast per variant (ridge, all data, weekly block bootstrap) ---------------
col = lambda sec, r, k: f"log_fire_{sec}_r{r}_l{k}_w{HW}_n"
alpha = tuned_params("ridge", seasons[0])
prow = []
for variant in ("main", "no_calendar", "fire_anomaly", "station_specific"):
    subsets = [("Lahore", (df.station == "Lahore").values)] if variant == "station_specific" else \
              [("all", np.ones(len(df), bool))]
    for name, sub in subsets:
        everything = sub.copy()
        Xall, _, _ = design(variant, everything, everything, True, extra=PLACEBO)
        base_n = Xall.shape[1] - len(FIRE) - len(PLACEBO)
        names = FIRE + PLACEBO
        yy = y[sub]; weeks = df.week.values[sub]; uw = np.unique(weeks)
        by_week = {w: np.flatnonzero(weeks == w) for w in uw}
        fit = lambda ix: make("ridge", alpha).fit(Xall[ix], yy[ix])[-1].coef_[base_n:]
        pt = pd.Series(fit(np.arange(len(yy))), index=names)
        boot = pd.DataFrame([fit(np.concatenate([by_week[w] for w in rng.choice(uw, size=len(uw), replace=True)]))
                             for _ in range(NBOOT)], columns=names)
        for r in (50, 150, 300):
            for k in (0, 1):
                u, d = col("up", r, k), col("down", r, k)
                lo, hi = np.percentile(boot[u] - boot[d], [2.5, 97.5]); dlo, dhi = np.percentile(boot[d], [2.5, 97.5])
                prow.append({"variant": variant, "subset": name, "ring_km": r, "lag": k, "upwind": pt[u], "downwind": pt[d],
                             "downwind_lo": dlo, "downwind_hi": dhi, "contrast": pt[u] - pt[d], "contrast_lo": lo, "contrast_hi": hi,
                             "verdict": "PASS" if (dlo <= 0 and lo > 0) else "FAIL"})
Pl = pd.DataFrame(prow).round(4); Pl.to_csv(out / "confounding_placebo.csv", index=False)
print("\n=== Placebo contrast (upwind - downwind), 150-300 km ring ===")
print(Pl[Pl.ring_km == 300].to_string(index=False))
print("\n=== Placebo verdicts, all rings ===")
print(Pl.pivot_table(index=["variant", "subset"], columns=["ring_km", "lag"], values="verdict", aggfunc="first").to_string())
