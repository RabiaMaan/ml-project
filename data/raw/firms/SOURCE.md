# NASA FIRMS yearly country active-fire CSVs

Downloaded 2026-10-15 from https://firms.modaps.eosdis.nasa.gov/data/country/<sensor>/<year>/<sensor>_<year>_<Country>.csv
with sensor = viirs-snpp (here) and modis (in modis/), for Pakistan and India, 2019 to 2025. No key needed.
Every file's size was checked against the server Content-Length after download, because the connection
reset several times and left four VIIRS files silently truncated on the first pass.
VIIRS S-NPP is the core exposure dataset; MODIS is kept only for the sensitivity run.
