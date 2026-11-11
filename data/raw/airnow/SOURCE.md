# AirNow embassy/consulate hourly PM2.5

Original source: US EPA AirNow Department of State archive (dosairnowdata.org), files named
<City>_PM2.5_<year>_YTD.csv. That host did not resolve on 2026-10-15, so 24 of the 28 files were
taken from the GitHub mirror https://github.com/dolekhanhdang/Air-Quality-Data-from-U.S.-Embassies
(Data/<City>/<year>/), which its README says was supplied by EPA Public Support after the State
Department stopped publishing in March 2025. The four files already downloaded by the group on
2026-09-24 from the original archive (Lahore 2023, Islamabad 2023-2025) are byte-identical to the
mirror apart from line endings, except Islamabad 2025, where the group's copy covers the full year
and the mirror stops on 2025-04-01; the group's copy is the one kept here.

Known gaps seen in the raw files: Karachi 2021 ends 2021-11-11, 2022 starts 2022-01-14, 2024 ends
2024-02-09, 2025 starts 2025-01-06. Lahore 2025 ends 2025-02-18.
