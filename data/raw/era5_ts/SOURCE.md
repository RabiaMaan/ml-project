# ERA5 point time-series from the Copernicus Climate Data Store (final weather layer)

Downloaded 2026-11-11 with src/03c_era5_timeseries.py through the CDS API, one request per station and dataset:
- reanalysis-era5-single-levels-timeseries (hourly): boundary layer height, 2 m temperature and dewpoint,
  10 m and 100 m u/v wind, surface pressure, total precipitation. Files <station>_sl.nc.
- reanalysis-era5-pressure-levels-timeseries (6-hourly, 00/06/12/18 UTC): u and v wind on all 13 levels;
  925 and 850 hPa are used. Files <station>_pl.nc.
Period 2019-05-01 to 2025-02-28, nearest 0.25 degree grid point to each station coordinate.
These datasets replace the gridded monthly download (03_era5.py), which queued about seven hours per month.
One gridded month, data/raw/era5/sl_2019-05.nc, is kept as a cross-check.
Licence: CC-BY (Copernicus Climate Change Service). requests.json and probes.json are leftovers of
rejected submissions (the CDS allows one queued request per user per dataset) and are not used.
Validation: Lahore daily mean BLH for May 2019 from the time-series file equals the nearest grid point of the
gridded monthly file exactly (correlation 1.000, mean absolute difference 0.00 m, grid point 31.50 N 74.25 E).
