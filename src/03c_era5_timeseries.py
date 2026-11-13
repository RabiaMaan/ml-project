"""ERA5 point time-series from the CDS -> daily weather per station (PKT days).

Uses the CDS time-series datasets (reanalysis-era5-single-levels-timeseries, hourly, and
reanalysis-era5-pressure-levels-timeseries, 6-hourly) which extract one grid point per request
and clear the queue in minutes (the gridded monthly download queued for hours).
All requests are submitted at once, then polled and downloaded as they finish. Writes met_daily.parquet (BLH, T, RH, rain, 10 m speed, 925 and 850 hPa
vector-mean wind; 925 drives the sector, 850 is the sensitivity level) and log_met.csv.
"""
from pathlib import Path
import json, re, time, zipfile
import numpy as np, pandas as pd, xarray as xr, yaml
from ecmwf.datastores import Client

cfg = yaml.safe_load(open("config.yaml"))
raw, out = Path("data/raw/era5_ts"), Path("data/interim")
raw.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
DATE = f'{cfg["period"]["start"]}/{cfg["period"]["end"]}'
SL = ["boundary_layer_height", "2m_temperature", "2m_dewpoint_temperature", "10m_u_component_of_wind",
      "10m_v_component_of_wind", "100m_u_component_of_wind", "100m_v_component_of_wind",
      "surface_pressure", "total_precipitation"]          # as downloaded; daily() keeps only what the models use
JOBS = {"sl": ("reanalysis-era5-single-levels-timeseries", {"variable": SL}),
        "pl": ("reanalysis-era5-pressure-levels-timeseries",
               {"variable": ["u_component_of_wind", "v_component_of_wind"], "pressure_level": ["925", "850"]})}
state_file = raw / "requests.json"


def client():
    c = dict(re.findall(r"^(\w+):\s*(\S+)", (Path.home() / ".cdsapirc").read_text(), re.M))
    return Client(url=c["url"], key=c["key"])


def download():
    """One request at a time: the CDS allows a single queued request per user on these datasets
    and rejects anything submitted while another is waiting."""
    c = client()
    for st, loc in cfg["stations"].items():
        for kind, (ds, extra) in JOBS.items():
            key = f"{st}_{kind}"
            if (raw / f"{key}.nc").exists():
                continue
            req = {**extra, "location": {"longitude": loc["lon"], "latitude": loc["lat"]},
                   "date": [DATE], "data_format": "netcdf"}
            for attempt in range(1, 4):
                r = c.submit(ds, req)
                print(f"submitted {key} ({r.request_id[:8]}) attempt {attempt}", time.strftime("%H:%M"), flush=True)
                while r.status not in ("successful", "failed", "rejected"):
                    time.sleep(20); r.update()
                if r.status == "successful":
                    break
                print(f"  {key} {r.status}; retrying in 60 s", flush=True); time.sleep(60)
            else:
                raise SystemExit(f"{key} did not succeed after 3 attempts")
            tmp = r.download(str(raw / f"{key}.download"))
            if zipfile.is_zipfile(tmp):
                with zipfile.ZipFile(tmp) as z:
                    member = [m for m in z.namelist() if m.endswith(".nc")][0]
                    (raw / f"{key}.nc").write_bytes(z.read(member))
                Path(tmp).unlink()
            else:
                Path(tmp).rename(raw / f"{key}.nc")
            print("saved", key, (raw / f"{key}.nc").stat().st_size // 1000, "kB", time.strftime("%H:%M"), flush=True)


def to_pkt(ds):
    ds = ds.rename({"valid_time": "time"}) if "valid_time" in ds.dims else ds
    ds["time"] = ds.time + np.timedelta64(cfg["timezone_offset_hours"], "h")   # UTC -> PKT FIRST
    return ds


def wind(d, g, h, lv):
    u, v = g[f"u{lv}"].mean(), g[f"v{lv}"].mean()                       # vector mean, never mean of angles
    d[f"ws{lv}"] = np.hypot(h[f"u{lv}"], h[f"v{lv}"]).resample("1D").mean()
    d[f"wdir_from{lv}"] = (np.degrees(np.arctan2(-u, -v)) + 360) % 360


def daily():
    rows, log = [], {}
    for st in cfg["stations"]:
        s = to_pkt(xr.open_dataset(raw / f"{st}_sl.nc")).load()
        p = to_pkt(xr.open_dataset(raw / f"{st}_pl.nc")).load()
        log[f"grid_point_{st}"] = f"{float(s.latitude):.3f}N {float(s.longitude):.3f}E"
        h = pd.DataFrame({"blh": s.blh.values, "u10": s.u10.values, "v10": s.v10.values,
                          "t2m": s.t2m.values - 273.15, "d2m": s.d2m.values - 273.15,
                          "tp": s.tp.values * 1000},
                         index=pd.DatetimeIndex(s.time.values))
        h["rh"] = 100 * np.exp(17.625 * h.d2m / (243.04 + h.d2m)) / np.exp(17.625 * h.t2m / (243.04 + h.t2m))
        g = h.resample("1D")
        d = pd.DataFrame({"blh_mean": g.blh.mean(), "blh_min": g.blh.min(), "t2m": g.t2m.mean(),
                          "rh": g.rh.mean(), "rain_mm": g.tp.sum(), "met_hours": g.blh.count()})
        d["ws10"] = np.hypot(h.u10, h.v10).resample("1D").mean()          # speed only; direction comes from 925 hPa
        lev = "pressureLevel" if "pressureLevel" in p.dims else "pressure_level"
        q = pd.DataFrame({"u925": p.u.sel({lev: 925}).values, "v925": p.v.sel({lev: 925}).values,
                          "u850": p.u.sel({lev: 850}).values, "v850": p.v.sel({lev: 850}).values},
                         index=pd.DatetimeIndex(p.time.values))
        gq = q.resample("1D")
        d["pl_steps"] = gq.u925.count()
        for lv in ("925", "850"):
            wind(d, gq, q, lv)
        n_all = len(d)
        d = d[(d.met_hours == 24) & (d.pl_steps == 4)].reset_index(names="date")
        d["station"] = st
        log[f"days_{st}"] = len(d); log[f"dropped_{st}"] = n_all - len(d)
        rows.append(d)
    met = pd.concat(rows, ignore_index=True)
    met = met[met.date.between(cfg["period"]["start"], cfg["period"]["end"])]
    met.to_parquet(out / "met_daily.parquet", index=False)
    pd.Series({"source": "CDS ERA5 time-series (hourly single levels, 6-hourly pressure levels)", **log}).to_csv(out / "log_met.csv")
    print(met.groupby("station").date.agg(["min", "max", "count"]))
    print(met.drop(columns=["date", "station"]).describe().round(1).T[["mean", "min", "max"]])


if __name__ == "__main__":
    download()
    daily()
