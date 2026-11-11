# Open-Meteo historical weather archive (interim weather layer)

Hourly ERA5-based reanalysis for the four station coordinates, fetched from
https://archive-api.open-meteo.com/v1/archive on 2026-11-11, one JSON per station, local time (Asia/Karachi).
Variables: 2 m temperature, relative humidity, dew point, surface pressure, precipitation, 10 m and 100 m
wind speed and direction, boundary layer height. Open-Meteo serves ERA5 (0.25 deg) blended with
ERA5-Land (0.1 deg) for surface variables; boundary layer height comes from ERA5 single levels.

Used because the direct Copernicus CDS download (03_era5.py) needs a personal token and hours of queue
time. It does not serve 925 or 850 hPa winds, so the 100 m wind defines the upwind sector in this
interim version (config transport_wind_level: "100"). Replace with 03_era5.py output and set the level
to "925" for the final dataset.

Known gap: boundary_layer_height is null in the Open-Meteo archive from 2024-01-01 to 2024-07-01 for every
model option (era5, best_match), at all four stations. 03b_met_openmeteo.py keeps only days with 24 valid
hours, so those 183 days per station are absent from met_daily.parquet and therefore from station_day.
For the smog seasons this removes January 2024 (season 2023). The historical forecast API was checked and
has no boundary layer height either. The direct Copernicus download (03_era5.py) has no such gap.

Superseded 2026-11-11 by the CDS ERA5 time-series layer (data/raw/era5_ts). Daily values from the two sources
correlate at 0.99 for boundary layer height and temperature at every station (0.91 for BLH at Karachi) and
the mean BLH ratio is 0.96 to 1.02, so results from the interim run are directly comparable. Kept for that
comparison only.
