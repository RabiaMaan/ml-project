"""Sector-, ring- and lag-resolved fire counts and FRP per station-day."""
import numpy as np, pandas as pd, yaml

cfg = yaml.safe_load(open("config.yaml")); F = cfg["fires"]
fires = pd.read_parquet("data/interim/fires_crop.parquet")
met = pd.read_parquet("data/interim/met_daily.parquet")
by_date = {d: g for d, g in fires.groupby("date")}
edges = [0] + F["rings_km"]
WDIR = f"wdir_from{cfg.get('transport_wind_level', '925')}"   # wind level that defines upwind/downwind
print("sector wind column:", WDIR)


def dist_bearing(lat0, lon0, lat, lon):
    p0, p, dl = np.radians(lat0), np.radians(lat), np.radians(lon - lon0)
    a = np.sin((p - p0) / 2) ** 2 + np.cos(p0) * np.cos(p) * np.sin(dl / 2) ** 2
    dist = 2 * 6371.0 * np.arcsin(np.sqrt(a))
    brg = np.degrees(np.arctan2(np.sin(dl) * np.cos(p),
                                np.cos(p0) * np.sin(p) - np.sin(p0) * np.cos(p) * np.cos(dl)))
    return dist, (brg + 360) % 360


rows = []
for st, c in cfg["stations"].items():
    m = met[met.station == st].set_index("date")
    for day in m.index:
        row = {"station": st, "date": day}
        for k in F["lags_days"]:
            dk = day - pd.Timedelta(days=k)
            g = by_date.get(dk)
            have_wind = dk in m.index
            if g is not None:
                dist, brg = dist_bearing(c["lat"], c["lon"], g.latitude.values, g.longitude.values)
                frp = g.frp.values
            for hw in F["sector_halfwidth_deg"]:
                if have_wind and g is not None:
                    diff = np.abs((brg - m.at[dk, WDIR] + 180) % 360 - 180)
                    sectors = {"up": diff <= hw, "down": diff >= 180 - hw, "all": np.ones_like(diff, bool)}
                for i, r in enumerate(F["rings_km"]):
                    for sec in ("up", "down", "all"):
                        key = f"fire_{sec}_r{r}_l{k}_w{hw}"
                        if not have_wind:
                            row[key + "_n"] = row[key + "_frp"] = np.nan
                        elif g is None:
                            row[key + "_n"] = row[key + "_frp"] = 0.0
                        else:
                            sel = sectors[sec] & (dist > edges[i]) & (dist <= r)
                            row[key + "_n"] = float(sel.sum())
                            row[key + "_frp"] = float(frp[sel].sum())
        rows.append(row)

fx = pd.DataFrame(rows)
fx.to_parquet("data/interim/fire_features.parquet", index=False)
ncol = [c for c in fx.columns if c.endswith("_n")]
log = {"station_days": len(fx), "feature_columns": len(fx.columns) - 2, "sector_wind": WDIR,
       "days_missing_wind_on_a_lag_day": int(fx[ncol].isna().any(axis=1).sum()),
       "days_complete": int(fx[ncol].notna().all(axis=1).sum()),
       "days_with_zero_fires_all_rings_lag0": int((fx[[c for c in ncol if "_all_" in c and "_l0_" in c]].sum(axis=1) == 0).sum())}
for st in cfg["stations"]:
    log[f"days_{st}"] = int((fx.station == st).sum())
pd.Series(log).to_csv("data/interim/log_features.csv")
print(fx.shape); print(pd.Series(log).to_string())
