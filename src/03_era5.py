"""ERA5 hourly download -> daily weather per station (PKT days)."""
from pathlib import Path
import calendar
import cdsapi, numpy as np, pandas as pd, xarray as xr, yaml

cfg = yaml.safe_load(open("config.yaml")); b = cfg["bbox"]
raw, out = Path("data/raw/era5"), Path("data/interim")
raw.mkdir(parents=True, exist_ok=True); out.mkdir(parents=True, exist_ok=True)
SL = ["boundary_layer_height", "10m_u_component_of_wind", "10m_v_component_of_wind",
      "2m_temperature", "2m_dewpoint_temperature", "total_precipitation", "surface_pressure"]


def month_request(p):
    ndays = calendar.monthrange(p.year, p.month)[1]
    return {"product_type": ["reanalysis"], "year": [str(p.year)], "month": [f"{p.month:02d}"],
            "day": [f"{d:02d}" for d in range(1, ndays + 1)],
            "time": [f"{h:02d}:00" for h in range(24)],
            "area": [b["north"], b["west"], b["south"], b["east"]],
            "data_format": "netcdf", "download_format": "unarchived"}


def download():
    """All single-level months first, then all pressure-level months. Skips files already on disk,
    downloads to a .part name and renames on completion so an interrupted file is never mistaken for done."""
    c = cdsapi.Client(quiet=True)
    months = pd.period_range(cfg["period"]["start"], cfg["period"]["end"], freq="M")
    jobs = [("sl", "reanalysis-era5-single-levels", {"variable": SL})] + \
           [("pl", "reanalysis-era5-pressure-levels",
             {"variable": ["u_component_of_wind", "v_component_of_wind"], "pressure_level": ["850", "925"]})]
    for prefix, dataset, extra in jobs:
        for p in months:
            target = raw / f"{prefix}_{p}.nc"
            if target.exists():
                continue
            tmp = raw / f"{prefix}_{p}.nc.part"
            print(f"requesting {target.name}", flush=True)
            c.retrieve(dataset, {**month_request(p), **extra}, str(tmp))
            tmp.rename(target)
            print(f"saved {target.name} {target.stat().st_size // 1_000_000} MB", flush=True)


def open_all(prefix):
    ds = xr.open_mfdataset(sorted(raw.glob(f"{prefix}_*.nc")), combine="by_coords")
    ds = ds.rename({k: v for k, v in {"valid_time": "time", "level": "pressure_level"}.items() if k in ds.dims})
    ds = ds.drop_vars([v for v in ("number", "expver") if v in ds.variables])
    ds["time"] = ds.time + np.timedelta64(cfg["timezone_offset_hours"], "h")   # UTC -> PKT FIRST
    return ds


def daily():
    sl, pl = open_all("sl"), open_all("pl")
    rows = []
    for st, c in cfg["stations"].items():
        s = sl.sel(latitude=c["lat"], longitude=c["lon"], method="nearest").load()
        p = pl.sel(latitude=c["lat"], longitude=c["lon"], method="nearest").load()
        h = pd.DataFrame({"blh": s.blh.values, "u10": s.u10.values, "v10": s.v10.values,
                          "t2m": s.t2m.values - 273.15, "d2m": s.d2m.values - 273.15,
                          "tp": s.tp.values * 1000,
                          "u925": p.u.sel(pressure_level=925).values, "v925": p.v.sel(pressure_level=925).values,
                          "u850": p.u.sel(pressure_level=850).values, "v850": p.v.sel(pressure_level=850).values},
                         index=pd.DatetimeIndex(s.time.values))
        h["rh"] = 100 * np.exp(17.625 * h.d2m / (243.04 + h.d2m)) / np.exp(17.625 * h.t2m / (243.04 + h.t2m))
        g = h.resample("1D")
        d = pd.DataFrame({"blh_mean": g.blh.mean(), "blh_min": g.blh.min(), "t2m": g.t2m.mean(),
                          "rh": g.rh.mean(), "rain_mm": g.tp.sum(), "met_hours": g.blh.count()})
        for lv in ("10", "925", "850"):
            u, v = g[f"u{lv}"].mean(), g[f"v{lv}"].mean()          # vector mean, never mean of angles
            d[f"ws{lv}"] = np.hypot(h[f"u{lv}"], h[f"v{lv}"]).resample("1D").mean()
            d[f"wdir_from{lv}"] = (np.degrees(np.arctan2(-u, -v)) + 360) % 360
        d = d[d.met_hours == 24].reset_index(names="date")
        d["station"] = st
        rows.append(d)
    pd.concat(rows).to_parquet(out / "met_daily.parquet", index=False)


if __name__ == "__main__":
    download()
    daily()
