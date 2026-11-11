"""Interim weather layer: ERA5 via the Open-Meteo historical archive -> daily weather per station (PKT days).

Writes the same met_daily.parquet schema as 03_era5.py, with 100 m wind in place of the
925/850 hPa winds, which Open-Meteo does not serve. Switch config transport_wind_level to "925"
once the direct Copernicus download (03_era5.py) has run.
"""
from pathlib import Path
import json, time
import numpy as np, pandas as pd, requests, yaml

cfg = yaml.safe_load(open("config.yaml"))
raw, out = Path("data/raw/openmeteo"), Path("data/interim")
raw.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)

VARS = ["temperature_2m", "relative_humidity_2m", "dew_point_2m", "surface_pressure", "precipitation",
        "wind_speed_10m", "wind_direction_10m", "wind_speed_100m", "wind_direction_100m", "boundary_layer_height"]
URL = "https://archive-api.open-meteo.com/v1/archive"


def fetch(st, c):
    f = raw / f"{st}.json"
    if f.exists():
        return json.loads(f.read_text())
    params = {"latitude": c["lat"], "longitude": c["lon"], "start_date": cfg["period"]["start"],
              "end_date": cfg["period"]["end"], "hourly": ",".join(VARS), "timezone": "Asia/Karachi",
              "wind_speed_unit": "ms"}
    for attempt in range(5):
        try:
            r = requests.get(URL, params=params, timeout=300)
            js = r.json() if r.status_code == 200 else None
            if js and "hourly" in js and len(js["hourly"]["time"]) > 1000:
                f.write_text(r.text)
                return js
            print(st, "attempt", attempt, "bad response", r.status_code, r.text[:200])
        except (requests.RequestException, ValueError) as e:
            print(st, "attempt", attempt, "error", e)
        time.sleep(10 * (attempt + 1))
    raise SystemExit(f"download failed for {st}")


def to_uv(ws, wdir_from):
    rad = np.radians(wdir_from)
    return -ws * np.sin(rad), -ws * np.cos(rad)


rows = []
for st, c in cfg["stations"].items():
    js = fetch(st, c)
    h = pd.DataFrame(js["hourly"]); h["time"] = pd.to_datetime(h.time); h = h.set_index("time")
    print(st, "grid point", js["latitude"], js["longitude"], "elev", js["elevation"], "rows", len(h))
    h = h.rename(columns={"temperature_2m": "t2m", "relative_humidity_2m": "rh", "dew_point_2m": "d2m",
                          "surface_pressure": "sp", "precipitation": "tp", "boundary_layer_height": "blh"})
    for lv in ("10", "100"):
        h[f"u{lv}"], h[f"v{lv}"] = to_uv(h[f"wind_speed_{lv}m"], h[f"wind_direction_{lv}m"])
    g = h.resample("1D")
    d = pd.DataFrame({"blh_mean": g.blh.mean(), "blh_min": g.blh.min(), "t2m": g.t2m.mean(),
                      "rh": g.rh.mean(), "rain_mm": g.tp.sum(), "met_hours": g.blh.count()})
    for lv in ("10", "100"):
        u, v = g[f"u{lv}"].mean(), g[f"v{lv}"].mean()            # vector mean, never mean of angles
        d[f"ws{lv}"] = h[f"wind_speed_{lv}m"].resample("1D").mean()
        d[f"wdir_from{lv}"] = (np.degrees(np.arctan2(-u, -v)) + 360) % 360
    dropped = d[d.met_hours < 24]
    if len(dropped):
        print(f"  {st}: {len(dropped)} days dropped for <24 valid hours, "
              f"{dropped.index.min().date()} to {dropped.index.max().date()} (null boundary_layer_height)")
    d = d[d.met_hours == 24].reset_index(names="date")
    d["station"] = st
    rows.append(d)

met = pd.concat(rows, ignore_index=True)
met.to_parquet(out / "met_daily.parquet", index=False)
ndays = len(pd.date_range(cfg["period"]["start"], cfg["period"]["end"]))
pd.Series({"source": "open-meteo ERA5 archive", "days_in_period_per_station": ndays, "station_days_kept": len(met),
           **{f"days_{s}": int(n) for s, n in met.groupby("station").size().items()},
           **{f"dropped_{s}": ndays - int(n) for s, n in met.groupby("station").size().items()}}).to_csv(out / "log_met.csv")
print(met.groupby("station").date.agg(["min", "max", "count"]))
print(met.describe().round(1).T)
