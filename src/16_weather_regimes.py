"""Weather regimes: on days with the same weather, is PM2.5 higher when more fires are upwind?

A model-free companion to the regression checks. Smog-season days of one city are grouped into weather regimes
with k-means on standardised weather (boundary-layer height, temperature, humidity, rain, wind speed and
direction); k is chosen by the silhouette score. Inside each regime the days are split at the regime's median
upwind fire count (all rings within 300 km, same day plus previous day), and the ratio of geometric-mean PM2.5
between the high-fire and low-fire halves is reported with a weekly block bootstrap interval.

Two versions: regimes from weather only, and regimes from weather plus day of season. The second removes the
objection that, within one weather regime, the high-fire days are simply the November days.
Writes results/final/weather_regimes.csv and results/final/weather_regimes_summary.csv.
"""
from pathlib import Path
import numpy as np, pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler
from common import load_smog_table, WEATHER, HW, NBOOT

out = Path("results/final"); out.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(16)
df, FIRE, PLACEBO = load_smog_table()
df["upwind"] = df[[f"fire_up_r{r}_l{k}_w{HW}_n" for r in (50, 150, 300) for k in (0, 1)]].sum(axis=1)
df["downwind"] = df[[f"fire_down_r{r}_l{k}_w{HW}_n" for r in (50, 150, 300) for k in (0, 1)]].sum(axis=1)


def ratio(g, col="high"):
    """Within-regime high/low ratio of geometric-mean PM2.5, averaged over regimes with weights = days."""
    num = den = 0.0
    for _, h in g.groupby("regime"):
        a, b = h.log_pm25[h[col]], h.log_pm25[~h[col]]
        if len(a) >= 5 and len(b) >= 5:
            num += len(h) * (a.mean() - b.mean()); den += len(h)
    return np.exp(num / den) if den else np.nan


def block_ci(g, stat):
    groups = [h for _, h in g.groupby("week")]
    vals = [stat(pd.concat([groups[i] for i in rng.integers(0, len(groups), len(groups))])) for _ in range(NBOOT)]
    return np.nanpercentile(vals, [2.5, 97.5])


detail, summary = [], []
for st in ("Lahore", "Karachi"):
    g = df[df.station == st].copy()
    g["regime"] = 0; g["high"] = g.upwind > g.upwind.median(); g["high_down"] = g.downwind > g.downwind.median()
    lo, hi = block_ci(g, ratio)
    summary.append({"station": st, "regimes_from": "none (raw)", "k": 1, "silhouette": np.nan, "days": len(g),
                    "pm25_ratio_high_vs_low_fire": ratio(g), "lo": lo, "hi": hi,
                    "downwind_ratio": ratio(g, "high_down")})
    for label, cols in (("weather", WEATHER), ("weather + day of season", WEATHER + ["day_of_season"])):
        Z = StandardScaler().fit_transform(g[cols])
        sil = {k: silhouette_score(Z, KMeans(k, n_init=20, random_state=0).fit_predict(Z)) for k in range(2, 9)}
        k = max(sil, key=sil.get)
        k = max(k, 4)                       # at least four regimes, so that a regime is narrower than "calm" / "windy"
        g["regime"] = KMeans(k, n_init=20, random_state=0).fit_predict(Z)
        med = g.groupby("regime").upwind.transform("median"); g["high"] = g.upwind > med
        g["high_down"] = g.downwind > g.groupby("regime").downwind.transform("median")
        lo, hi = block_ci(g, ratio); dlo, dhi = block_ci(g, lambda h: ratio(h, "high_down"))
        summary.append({"station": st, "regimes_from": label, "k": k, "silhouette": sil[k], "days": len(g),
                        "pm25_ratio_high_vs_low_fire": ratio(g), "lo": lo, "hi": hi,
                        "downwind_ratio": ratio(g, "high_down"), "downwind_lo": dlo, "downwind_hi": dhi})
        print(f"{st}, {label}: silhouette by k = { {a: round(b, 3) for a, b in sil.items()} } -> k = {k}")
        for r, h in g.groupby("regime"):
            a, b = h[h.high], h[~h.high]
            detail.append({"station": st, "regimes_from": label, "regime": r, "days": len(h),
                           "blh_mean_m": h.blh_mean.mean(), "ws10": h.ws10.mean(), "t2m": h.t2m.mean(), "rh": h.rh.mean(),
                           "day_of_season": h.day_of_season.mean(), "pm25": h.pm25_mean.mean(),
                           "upwind_median": h.upwind.median(), "n_high": len(a), "n_low": len(b),
                           "pm25_high_fire": np.exp(a.log_pm25.mean()) if len(a) else np.nan,
                           "pm25_low_fire": np.exp(b.log_pm25.mean()) if len(b) else np.nan,
                           "ratio": np.exp(a.log_pm25.mean() - b.log_pm25.mean()) if len(a) and len(b) else np.nan,
                           "dos_high": a.day_of_season.mean(), "dos_low": b.day_of_season.mean()})
D = pd.DataFrame(detail).round(2); S = pd.DataFrame(summary).round(3)
D.to_csv(out / "weather_regimes.csv", index=False); S.to_csv(out / "weather_regimes_summary.csv", index=False)
pd.set_option("display.width", 240)
print("\n=== Regimes for Lahore ===")
print(D[D.station == "Lahore"].drop(columns=["station"]).to_string(index=False))
print("\n=== PM2.5 ratio, high-fire against low-fire days, within regimes (95% weekly block bootstrap) ===")
print(S.to_string(index=False))
