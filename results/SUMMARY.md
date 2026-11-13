# Pipeline and results summary
Transport wind level for sectors: 925 hPa

## 1. Data processing logs (rows kept at each step)
### log_pm25
|                      |   value |
|:---------------------|--------:|
| hourly_rows          |  190878 |
| in_period            |  183330 |
| after_qc_valid       |  180787 |
| out_of_range_removed |     196 |
| after_dedup          |  180591 |
| days_total           |    7736 |
| days_with_18h        |    7474 |
| days_kept            |    7474 |

### log_fires
|                          |   value |
|:-------------------------|--------:|
| raw_rows                 | 4594762 |
| in_bbox                  | 1549089 |
| vegetation_type0         | 1496333 |
| not_low_conf             | 1262372 |
| cropland                 |  933042 |
| after_persistent         |  932491 |
| persistent_cells_removed |      15 |

### log_met
|                      | value                                                                 |
|:---------------------|:----------------------------------------------------------------------|
| source               | CDS ERA5 time-series (hourly single levels, 6-hourly pressure levels) |
| grid_point_Lahore    | 31.500N 74.250E                                                       |
| days_Lahore          | 2130                                                                  |
| dropped_Lahore       | 2                                                                     |
| grid_point_Islamabad | 33.750N 73.000E                                                       |
| days_Islamabad       | 2130                                                                  |
| dropped_Islamabad    | 2                                                                     |
| grid_point_Peshawar  | 34.000N 71.500E                                                       |
| days_Peshawar        | 2130                                                                  |
| dropped_Peshawar     | 2                                                                     |
| grid_point_Karachi   | 24.750N 67.000E                                                       |
| days_Karachi         | 2130                                                                  |
| dropped_Karachi      | 2                                                                     |

### log_features
|                                     | value        |
|:------------------------------------|:-------------|
| station_days                        | 8520         |
| feature_columns                     | 144          |
| sector_wind                         | wdir_from925 |
| days_missing_wind_on_a_lag_day      | 12           |
| days_complete                       | 8508         |
| days_with_zero_fires_all_rings_lag0 | 1498         |
| days_Lahore                         | 2130         |
| days_Islamabad                      | 2130         |
| days_Peshawar                       | 2130         |
| days_Karachi                        | 2130         |

### log_merge
|                                         | value                         |
|:----------------------------------------|:------------------------------|
| pm25_station_days                       | 7474                          |
| met_station_days                        | 8520                          |
| fire_feature_station_days               | 8520                          |
| pm25_days_without_weather_dropped       | 1                             |
| merged_station_days                     | 7473                          |
| merged_days_missing_fire_features       | 3                             |
| smog_season_days                        | 2624                          |
| smog_season_days_complete_fire_features | 2624                          |
| columns                                 | 171                           |
| seasons                                 | 2019,2020,2021,2022,2023,2024 |

## 2. Exploratory analysis
Figures and tables are in results/eda/ (index: results/eda/EDA.md).
### Record gaps per station
| station   |   days_in_period |   days_present |   days_missing |   longest_gap_days | longest_gap_start   | longest_gap_end   |
|:----------|-----------------:|---------------:|---------------:|-------------------:|:--------------------|:------------------|
| Islamabad |             2131 |           1981 |            150 |                 44 | 2021-07-13          | 2021-08-25        |
| Karachi   |             2131 |           1607 |            524 |                333 | 2024-02-09          | 2025-01-06        |
| Lahore    |             2131 |           1922 |            209 |                 48 | 2021-10-21          | 2021-12-07        |
| Peshawar  |             2131 |           1963 |            168 |                 23 | 2019-05-01          | 2019-05-23        |

### Target skewness, raw vs log
| station   |   mean |   median |   std |   skew_raw |   skew_log |
|:----------|-------:|---------:|------:|-----------:|-----------:|
| Islamabad |  52.68 |    40.79 | 35.64 |       1.71 |       0.1  |
| Karachi   |  49.86 |    34.54 | 35.46 |       1.43 |       0.14 |
| Lahore    | 123.83 |    88.83 | 97.05 |       1.46 |      -0.08 |
| Peshawar  |  82.21 |    64.46 | 60.48 |       2.43 |      -0.11 |

### Row counts per city
| station   |   station_days_all_months |   smog_season_rows |   seasons_with_data |   days_over_150 | first_day   | last_day   |
|:----------|--------------------------:|-------------------:|--------------------:|----------------:|:------------|:-----------|
| Islamabad |                      1981 |                710 |                   6 |              44 | 2019-05-02  | 2025-02-28 |
| Karachi   |                      1607 |                555 |                   6 |              22 | 2019-05-22  | 2025-02-28 |
| Lahore    |                      1922 |                666 |                   6 |             445 | 2019-05-09  | 2025-02-17 |
| Peshawar  |                      1963 |                693 |                   6 |             195 | 2019-05-24  | 2025-02-28 |

### Smog-season rows per city and season
|   season |   Islamabad |   Karachi |   Lahore |   Peshawar |
|---------:|------------:|----------:|---------:|-----------:|
|     2019 |         123 |       123 |      123 |        123 |
|     2020 |         123 |       120 |      121 |        123 |
|     2021 |          97 |        56 |       73 |        123 |
|     2022 |         121 |       110 |      111 |        118 |
|     2023 |         123 |       121 |      116 |         98 |
|     2024 |         123 |        25 |      122 |        108 |

### Station-days in the merged table (all months / smog-season Oct-Jan)
|                     |   all_days |   smog_days |   pm25_mean |
|:--------------------|-----------:|------------:|------------:|
| ('Islamabad', 2019) |        363 |         123 |        49.4 |
| ('Islamabad', 2020) |        359 |         123 |        48.2 |
| ('Islamabad', 2021) |        273 |          97 |        51.2 |
| ('Islamabad', 2022) |        329 |         121 |        51.5 |
| ('Islamabad', 2023) |        366 |         123 |        58.2 |
| ('Islamabad', 2024) |        291 |         123 |        58.1 |
| ('Karachi', 2019)   |        341 |         123 |        48   |
| ('Karachi', 2020)   |        345 |         120 |        54.3 |
| ('Karachi', 2021)   |        295 |          56 |        42.9 |
| ('Karachi', 2022)   |        302 |         110 |        47.1 |
| ('Karachi', 2023)   |        272 |         121 |        51.9 |
| ('Karachi', 2024)   |         52 |          25 |        77.9 |
| ('Lahore', 2019)    |        356 |         123 |       113.7 |
| ('Lahore', 2020)    |        357 |         121 |       120.9 |
| ('Lahore', 2021)    |        270 |          73 |       124.6 |
| ('Lahore', 2022)    |        342 |         111 |       116.4 |
| ('Lahore', 2023)    |        342 |         116 |       122.8 |
| ('Lahore', 2024)    |        255 |         122 |       152.7 |
| ('Peshawar', 2019)  |        343 |         123 |        75.4 |
| ('Peshawar', 2020)  |        345 |         123 |        79.9 |
| ('Peshawar', 2021)  |        318 |         123 |        93.2 |
| ('Peshawar', 2022)  |        349 |         118 |        76.9 |
| ('Peshawar', 2023)  |        339 |          98 |        90   |
| ('Peshawar', 2024)  |        269 |         108 |        77.9 |

### Smog-season PM2.5 by station (µg/m³)
| station   |   count |   mean |   50% |   max |
|:----------|--------:|-------:|------:|------:|
| Islamabad |     710 |   81.6 |  74.4 | 252.1 |
| Karachi   |     555 |   78.6 |  77   | 233.2 |
| Lahore    |     666 |  212   | 204.5 | 621.1 |
| Peshawar  |     693 |  129.7 | 108.2 | 575   |

### Lahore smog-season fire exposure by season (counts in 150 km ring, lag 0, 45° sector)
|   season |   days |   pm25 |   upwind |   downwind |   all_sectors |
|---------:|-------:|-------:|---------:|-----------:|--------------:|
|     2019 |    123 |    197 |     3302 |      11252 |         24239 |
|     2020 |    121 |    205 |     3496 |      17974 |         38787 |
|     2021 |     73 |    220 |     1454 |       1306 |          5437 |
|     2022 |    111 |    192 |     5124 |      12824 |         27132 |
|     2023 |    116 |    227 |     2498 |      10430 |         18737 |
|     2024 |    122 |    235 |     2768 |       2658 |         10644 |

## 3. Model skill, leave-one-season-out
Pooled over held-out seasons; target log PM2.5; µg/m³ columns after back-transform with Duan's smearing factor. Baselines: station climatology by week of season, and persistence (previous day's value).
| features               | model       |   rmse_log |   mae_log |   r2_log_mean |   rmse_ugm3 |   mae_ugm3 |   rmse_log_train |   r2_log_train_mean |
|:-----------------------|:------------|-----------:|----------:|--------------:|------------:|-----------:|-----------------:|--------------------:|
| baseline               | climatology |      0.48  |     0.361 |         0.499 |      65.265 |     43.562 |          nan     |             nan     |
| baseline               | persistence |      0.376 |     0.265 |         0.689 |      49.931 |     31.74  |          nan     |             nan     |
| weather                | lgbm        |      0.388 |     0.283 |         0.668 |      54.338 |     34.98  |            0.266 |               0.847 |
| weather                | rf          |      0.383 |     0.277 |         0.674 |      54.07  |     34.152 |            0.205 |               0.909 |
| weather                | ridge       |      0.444 |     0.331 |         0.559 |      61.329 |     41.319 |            0.425 |               0.61  |
| weather+fires          | lgbm        |      0.389 |     0.283 |         0.665 |      54.327 |     34.829 |            0.259 |               0.854 |
| weather+fires          | rf          |      0.383 |     0.276 |         0.673 |      53.763 |     33.856 |            0.193 |               0.919 |
| weather+fires          | ridge       |      0.44  |     0.325 |         0.569 |      60.028 |     40.387 |            0.416 |               0.626 |
| weather+fires+downwind | lgbm        |      0.388 |     0.28  |         0.666 |      54.159 |     34.416 |            0.251 |               0.864 |
| weather+fires+downwind | rf          |      0.385 |     0.276 |         0.669 |      54.32  |     33.815 |            0.186 |               0.925 |
| weather+fires+downwind | ridge       |      0.439 |     0.323 |         0.572 |      59.923 |     40.23  |            0.409 |               0.638 |

### Training vs held-out error (bias/variance check)
| features               | model   |   rmse_log_train |   rmse_log_test |   r2_log_train_mean |   r2_log_test_mean |   rmse_gap |
|:-----------------------|:--------|-----------------:|----------------:|--------------------:|-------------------:|-----------:|
| weather                | lgbm    |            0.266 |           0.388 |               0.847 |              0.668 |      0.122 |
| weather                | rf      |            0.205 |           0.383 |               0.909 |              0.674 |      0.178 |
| weather                | ridge   |            0.425 |           0.444 |               0.61  |              0.559 |      0.019 |
| weather+fires          | lgbm    |            0.259 |           0.389 |               0.854 |              0.665 |      0.13  |
| weather+fires          | rf      |            0.193 |           0.383 |               0.919 |              0.673 |      0.19  |
| weather+fires          | ridge   |            0.416 |           0.44  |               0.626 |              0.569 |      0.024 |
| weather+fires+downwind | lgbm    |            0.251 |           0.388 |               0.864 |              0.666 |      0.137 |
| weather+fires+downwind | rf      |            0.186 |           0.385 |               0.925 |              0.669 |      0.199 |
| weather+fires+downwind | ridge   |            0.409 |           0.439 |               0.638 |              0.572 |      0.03  |

### Hyperparameters chosen by the inner season-blocked CV (per held-out season)
|                                     | 2019                                  | 2020                                  | 2021                                  | 2022                                  | 2023                                 | 2024                                  |
|:------------------------------------|:--------------------------------------|:--------------------------------------|:--------------------------------------|:--------------------------------------|:-------------------------------------|:--------------------------------------|
| ('weather', 'lgbm')                 | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      |
| ('weather', 'rf')                   | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7 | min_samples_leaf=3, max_features=0.33 |
| ('weather', 'ridge')                | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=43.2876                        | alpha=43.2876                         |
| ('weather+fires', 'lgbm')           | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      |
| ('weather+fires', 'rf')             | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7 | min_samples_leaf=3, max_features=0.33 |
| ('weather+fires', 'ridge')          | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=43.2876                        | alpha=43.2876                         |
| ('weather+fires+downwind', 'lgbm')  | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03      | num_leaves=7, learning_rate=0.03     | num_leaves=7, learning_rate=0.03      |
| ('weather+fires+downwind', 'rf')    | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.33 | min_samples_leaf=3, max_features=0.7  | min_samples_leaf=3, max_features=0.7 | min_samples_leaf=3, max_features=0.33 |
| ('weather+fires+downwind', 'ridge') | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=123.285                         | alpha=43.2876                        | alpha=43.2876                         |

### Learning curve, LightGBM weather+fires (mean over held-out seasons)
|   n_train_seasons |   n_train_days |   rmse_train |   rmse_test |
|------------------:|---------------:|-------------:|------------:|
|                 1 |        429.375 |        0.084 |       0.458 |
|                 2 |        879.958 |        0.114 |       0.421 |
|                 3 |       1311.58  |        0.145 |       0.405 |
|                 4 |       1747.12  |        0.168 |       0.396 |
|                 5 |       2186.67  |        0.189 |       0.39  |

### R² (log scale) per held-out season, LightGBM and baselines
|   season |   ('baseline', 'climatology') |   ('baseline', 'persistence') |   ('weather', 'lgbm') |   ('weather+fires', 'lgbm') |   ('weather+fires+downwind', 'lgbm') |
|---------:|------------------------------:|------------------------------:|----------------------:|----------------------------:|-------------------------------------:|
|     2019 |                         0.529 |                         0.634 |                 0.705 |                       0.704 |                                0.713 |
|     2020 |                         0.404 |                         0.565 |                 0.61  |                       0.618 |                                0.622 |
|     2021 |                         0.604 |                         0.724 |                 0.737 |                       0.743 |                                0.756 |
|     2022 |                         0.448 |                         0.681 |                 0.632 |                       0.615 |                                0.618 |
|     2023 |                         0.47  |                         0.792 |                 0.692 |                       0.696 |                                0.681 |
|     2024 |                         0.538 |                         0.737 |                 0.629 |                       0.618 |                                0.608 |

## 4. Fire-attributable share of smog-season PM2.5 (%), 95% weekly block bootstrap CI
|                     | ('E1 zero-fire counterfactual', 'lgbm')   | ('E1 zero-fire counterfactual', 'ridge')   | ('E2 met normalisation', 'lgbm')   | ('E2 met normalisation', 'ridge')   | ('E3 zero-upwind baseline', 'none')   |
|:--------------------|:------------------------------------------|:-------------------------------------------|:-----------------------------------|:------------------------------------|:--------------------------------------|
| ('Islamabad', 2019) | 0.6 [0.1, 1.3]                            | 1.0 [0.2, 2.3]                             | 0.5 [0.1, 1.0]                     | 1.2 [0.1, 2.6]                      | 0.0 [-0.0, 0.0]                       |
| ('Islamabad', 2020) | 0.8 [0.3, 1.3]                            | 1.0 [0.3, 1.7]                             | 0.9 [0.4, 1.4]                     | 1.0 [0.4, 1.9]                      | 1.0 [-2.5, 4.3]                       |
| ('Islamabad', 2021) | 1.6 [0.8, 2.6]                            | 2.9 [1.4, 4.6]                             | 1.7 [0.7, 2.8]                     | 3.3 [1.6, 5.2]                      | 1.3 [-4.4, 5.9]                       |
| ('Islamabad', 2022) | 1.2 [0.4, 2.4]                            | 2.1 [0.6, 4.1]                             | 1.1 [0.3, 2.2]                     | 2.7 [0.9, 5.1]                      | -1.7 [-4.1, 0.5]                      |
| ('Islamabad', 2023) | 1.2 [0.6, 2.0]                            | 1.6 [0.4, 3.2]                             | 1.4 [0.5, 2.3]                     | 2.0 [0.4, 4.0]                      | -0.1 [-6.1, 4.3]                      |
| ('Islamabad', 2024) | 1.3 [0.8, 2.1]                            | 1.7 [1.0, 2.7]                             | 1.4 [0.9, 2.0]                     | 1.8 [0.9, 3.0]                      | -2.5 [-5.1, -0.2]                     |
| ('Karachi', 2019)   | 7.3 [6.1, 8.3]                            | 11.5 [8.9, 14.0]                           | 9.7 [8.1, 11.2]                    | 11.4 [9.0, 14.0]                    | 6.6 [0.2, 14.2]                       |
| ('Karachi', 2020)   | 7.5 [6.1, 8.7]                            | 14.9 [12.1, 17.2]                          | 8.4 [7.1, 9.8]                     | 13.8 [11.1, 16.6]                   | 8.7 [-1.2, 16.1]                      |
| ('Karachi', 2021)   | 6.9 [4.9, 8.5]                            | 11.0 [8.4, 13.2]                           | 6.2 [3.8, 8.2]                     | 9.3 [6.4, 11.8]                     | 12.4 [4.1, 27.9]                      |
| ('Karachi', 2022)   | 11.2 [7.9, 13.5]                          | 13.7 [9.3, 17.0]                           | 10.9 [6.6, 13.9]                   | 12.6 [8.7, 16.5]                    | 6.0 [-0.6, 12.0]                      |
| ('Karachi', 2023)   | 9.6 [7.8, 11.1]                           | 14.8 [10.8, 18.0]                          | 10.0 [7.5, 11.8]                   | 13.1 [9.1, 17.0]                    | 12.1 [4.4, 16.8]                      |
| ('Karachi', 2024)   | 13.0 [10.6, 16.2]                         | 17.9 [13.7, 19.4]                          | 12.6 [8.9, 14.9]                   | 17.1 [11.6, 19.6]                   | 8.5 [-4.2, 14.5]                      |
| ('Lahore', 2019)    | 9.6 [6.5, 12.2]                           | 14.7 [11.0, 18.3]                          | 9.6 [7.4, 11.3]                    | 15.1 [11.3, 19.3]                   | 3.2 [-17.5, 18.8]                     |
| ('Lahore', 2020)    | 11.4 [8.2, 14.9]                          | 21.1 [16.0, 26.0]                          | 12.4 [9.5, 15.3]                   | 21.5 [16.2, 26.2]                   | 9.8 [-15.8, 25.8]                     |
| ('Lahore', 2021)    | 10.2 [6.2, 14.2]                          | 17.1 [12.2, 21.9]                          | 10.1 [6.8, 13.8]                   | 18.0 [11.7, 23.6]                   | nan                                   |
| ('Lahore', 2022)    | 18.6 [16.4, 20.6]                         | 29.5 [23.6, 35.9]                          | 19.8 [17.2, 21.9]                  | 30.5 [23.9, 37.5]                   | nan                                   |
| ('Lahore', 2023)    | 15.2 [11.6, 18.7]                         | 10.6 [7.6, 13.8]                           | 14.1 [10.7, 16.7]                  | 11.4 [8.7, 14.8]                    | nan                                   |
| ('Lahore', 2024)    | 16.2 [14.3, 18.1]                         | 15.4 [12.1, 19.3]                          | 17.1 [15.2, 18.9]                  | 16.2 [12.8, 20.1]                   | -37.6 [-55.2, -15.7]                  |
| ('Peshawar', 2019)  | 0.7 [0.1, 1.3]                            | 1.0 [0.1, 2.1]                             | 0.7 [0.1, 1.4]                     | 1.1 [0.1, 2.6]                      | 1.1 [-0.0, 2.5]                       |
| ('Peshawar', 2020)  | 0.3 [0.1, 0.6]                            | 0.8 [0.1, 1.8]                             | 0.4 [0.1, 1.0]                     | 1.0 [0.1, 2.0]                      | 0.0 [-0.0, 0.0]                       |
| ('Peshawar', 2021)  | 0.6 [0.0, 1.9]                            | 1.3 [0.1, 3.3]                             | 0.7 [0.0, 1.8]                     | 1.5 [0.1, 3.8]                      | 0.0 [-0.0, 0.0]                       |
| ('Peshawar', 2022)  | 0.8 [0.0, 1.9]                            | 1.5 [0.2, 3.3]                             | 0.7 [-0.0, 1.7]                    | 1.6 [0.2, 3.6]                      | 0.0 [-0.0, 0.0]                       |
| ('Peshawar', 2023)  | 1.0 [0.3, 1.9]                            | 1.6 [0.4, 3.1]                             | 1.1 [0.4, 2.0]                     | 1.6 [0.4, 2.9]                      | 1.1 [-0.0, 2.8]                       |
| ('Peshawar', 2024)  | 1.5 [0.9, 2.2]                            | 2.0 [1.0, 3.2]                             | 1.6 [0.8, 2.3]                     | 2.3 [1.0, 3.5]                      | -0.4 [-2.5, 1.5]                      |

### Season-averaged share by station (mean over seasons)
| station   |   ('E1 zero-fire counterfactual', 'lgbm') |   ('E1 zero-fire counterfactual', 'ridge') |   ('E2 met normalisation', 'lgbm') |   ('E2 met normalisation', 'ridge') |   ('E3 zero-upwind baseline', 'none') |
|:----------|------------------------------------------:|-------------------------------------------:|-----------------------------------:|------------------------------------:|--------------------------------------:|
| Islamabad |                                       1.1 |                                        1.7 |                                1.2 |                                 2   |                                  -0.3 |
| Karachi   |                                       9.2 |                                       14   |                                9.6 |                                12.9 |                                   9   |
| Lahore    |                                      13.5 |                                       18.1 |                               13.8 |                                18.8 |                                  -8.2 |
| Peshawar  |                                       0.8 |                                        1.4 |                                0.9 |                                 1.5 |                                   0.3 |

### Worst 20 days per season: E1 share (%)
|                     |   lgbm |   ridge |
|:--------------------|-------:|--------:|
| ('Islamabad', 2019) |    0.5 |     0.6 |
| ('Islamabad', 2020) |    0.5 |     0.5 |
| ('Islamabad', 2021) |    1.1 |     2.4 |
| ('Islamabad', 2022) |    0   |     0.1 |
| ('Islamabad', 2023) |    1.5 |     1.3 |
| ('Islamabad', 2024) |    1.5 |     2.2 |
| ('Karachi', 2019)   |    9.7 |    12.9 |
| ('Karachi', 2020)   |   10.3 |    17.7 |
| ('Karachi', 2021)   |    7.9 |    13.7 |
| ('Karachi', 2022)   |   13.6 |    16.5 |
| ('Karachi', 2023)   |   12   |    17.7 |
| ('Karachi', 2024)   |   13.8 |    18.4 |
| ('Lahore', 2019)    |   11.3 |    19.8 |
| ('Lahore', 2020)    |   11.4 |    25.2 |
| ('Lahore', 2021)    |   12.7 |    17.3 |
| ('Lahore', 2022)    |   18.6 |    23.6 |
| ('Lahore', 2023)    |   17.6 |    13.5 |
| ('Lahore', 2024)    |   17.7 |    15   |
| ('Peshawar', 2019)  |    0.9 |     1.7 |
| ('Peshawar', 2020)  |    0.2 |     0.9 |
| ('Peshawar', 2021)  |    0   |     0   |
| ('Peshawar', 2022)  |    0   |     0   |
| ('Peshawar', 2023)  |    0.9 |     1.3 |
| ('Peshawar', 2024)  |    2.2 |     1.6 |

## 5. Validity tests with pre-specified pass/fail criteria (10_validity_tests.py)
Ridge coefficients are per SD of log(1 + fires) on log PM2.5; intervals from a weekly block bootstrap (300 replicates). Placebo primary rule: downwind not significantly positive and upwind minus downwind above 0; two-sided rule also requires the downwind CI to include 0.
| test                |   ring_km | lag        | estimate_name                              |   estimate |    ci_lo |    ci_hi | contrast_name                           |   contrast |   contrast_ci_lo |   contrast_ci_hi | verdict   | verdict_two_sided   |
|:--------------------|----------:|:-----------|:-------------------------------------------|-----------:|---------:|---------:|:----------------------------------------|-----------:|-----------------:|-----------------:|:----------|:--------------------|
| P placebo           |        50 | 0          | downwind coef                              |     0.05   |   0.0159 |   0.0894 | upwind - downwind                       |    -0.0532 |          -0.1022 |          -0.005  | FAIL      | FAIL                |
| P placebo           |        50 | 1          | downwind coef                              |     0.0367 |   0.0036 |   0.0684 | upwind - downwind                       |    -0.0525 |          -0.0956 |          -0.0135 | FAIL      | FAIL                |
| L lag decay         |        50 | 0+1 vs 2+3 | upwind lag0+lag1 coef                      |    -0.0181 |  -0.067  |   0.0282 | (lag0+lag1) - (lag2+lag3)               |    -0.0056 |          -0.0879 |           0.0719 | FAIL      | nan                 |
| P placebo           |       150 | 0          | downwind coef                              |    -0.0441 |  -0.0764 |  -0.0116 | upwind - downwind                       |     0.0438 |           0.0046 |           0.0812 | PASS      | FAIL                |
| P placebo           |       150 | 1          | downwind coef                              |    -0.0266 |  -0.0572 |  -0.0034 | upwind - downwind                       |     0.0073 |          -0.0323 |           0.0448 | FAIL      | FAIL                |
| L lag decay         |       150 | 0+1 vs 2+3 | upwind lag0+lag1 coef                      |    -0.0195 |  -0.064  |   0.0255 | (lag0+lag1) - (lag2+lag3)               |    -0.0521 |          -0.1094 |           0.0026 | FAIL      | nan                 |
| P placebo           |       300 | 0          | downwind coef                              |    -0.0301 |  -0.0566 |  -0.007  | upwind - downwind                       |     0.061  |           0.0306 |           0.1034 | PASS      | FAIL                |
| P placebo           |       300 | 1          | downwind coef                              |    -0.001  |  -0.0239 |   0.0223 | upwind - downwind                       |     0.0411 |           0.0111 |           0.0737 | PASS      | PASS                |
| L lag decay         |       300 | 0+1 vs 2+3 | upwind lag0+lag1 coef                      |     0.0727 |   0.0307 |   0.1129 | (lag0+lag1) - (lag2+lag3)               |     0.0502 |           0.0045 |           0.1031 | PASS      | nan                 |
| C control city      |       nan | nan        | Karachi season-mean E1 share (%)           |     8.8341 |   4.9    |  16.2    | fraction of seasons whose CI includes 0 |     0      |         nan      |         nan      | FAIL      | nan                 |
| G distance gradient |       nan | nan        | Lahore season-mean E1 share (%)            |    13.6772 | nan      | nan      | max(Islamabad, Peshawar) share (%)      |     1.0987 |         nan      |         nan      | PASS      | nan                 |
| S skill             |       nan | nan        | largest RMSE(log) change from adding fires |     0.001  | nan      | nan      | nan                                     |   nan      |         nan      |         nan      | PASS      | nan                 |

### Weather-only residual vs fires by ring and lag (Pearson), Lahore
|   lag |   ('corr_resid_downwind', 50) |   ('corr_resid_downwind', 150) |   ('corr_resid_downwind', 300) |   ('corr_resid_upwind', 50) |   ('corr_resid_upwind', 150) |   ('corr_resid_upwind', 300) |
|------:|------------------------------:|-------------------------------:|-------------------------------:|----------------------------:|-----------------------------:|-----------------------------:|
|     0 |                         0.025 |                         -0.026 |                         -0.035 |                       0.011 |                        0.029 |                        0.079 |
|     1 |                         0.057 |                         -0.013 |                         -0.049 |                      -0.002 |                        0.038 |                        0.119 |
|     2 |                         0.078 |                          0.011 |                          0.004 |                       0.031 |                        0.049 |                        0.084 |
|     3 |                         0.07  |                          0.015 |                          0.009 |                       0.035 |                        0.068 |                        0.036 |

## 6. Interpretation
### Ridge standardised coefficients on fire counts: upwind vs downwind placebo, by ring and lag
|          |   down |     up |
|:---------|-------:|-------:|
| (50, 0)  |  0.05  | -0.003 |
| (50, 1)  |  0.037 | -0.016 |
| (50, 2)  |  0.022 |  0.003 |
| (50, 3)  |  0.018 | -0.015 |
| (150, 0) | -0.044 |  0     |
| (150, 1) | -0.027 | -0.019 |
| (150, 2) | -0.018 | -0.002 |
| (150, 3) | -0.024 |  0.036 |
| (300, 0) | -0.03  |  0.031 |
| (300, 1) | -0.001 |  0.04  |
| (300, 2) |  0.032 |  0.01  |
| (300, 3) |  0.034 |  0.012 |

### LightGBM mean |SHAP| top 15 (log PM2.5 units)
|                             |   mean_abs_shap |
|:----------------------------|----------------:|
| day_of_season               |           0.211 |
| st_Lahore                   |           0.206 |
| st_Islamabad                |           0.119 |
| ws10                        |           0.093 |
| blh_min                     |           0.088 |
| blh_mean                    |           0.074 |
| rh                          |           0.057 |
| t2m                         |           0.037 |
| st_Peshawar                 |           0.034 |
| ws925                       |           0.031 |
| log_fire_up_r300_l1_w45_frp |           0.024 |
| rain_mm                     |           0.024 |
| wdir_sin                    |           0.022 |
| log_fire_up_r300_l1_w45_n   |           0.018 |
| wdir_cos                    |           0.011 |

## 7. Diagnostics (09_diagnostics.py)
### Logistic regression: hazardous days (PM2.5 > 150 µg/m³), leave-one-season-out
| features      | subset       |    n |   positives |   auc |   average_precision |   log_loss |   brier |   recall@0.5 |   f1@0.5 |
|:--------------|:-------------|-----:|------------:|------:|--------------------:|-----------:|--------:|-------------:|---------:|
| weather       | all stations | 2624 |         706 | 0.902 |               0.804 |      0.346 |   0.105 |        0.66  |    0.709 |
| weather       | Lahore       |  666 |         445 | 0.836 |               0.909 |      0.469 |   0.153 |        0.879 |    0.842 |
| weather       | Islamabad    |  710 |          44 | 0.718 |               0.138 |      0.215 |   0.057 |        0     |    0     |
| weather       | Peshawar     |  693 |         195 | 0.786 |               0.578 |      0.477 |   0.161 |        0.385 |    0.47  |
| weather       | Karachi      |  555 |          22 | 0.694 |               0.097 |      0.204 |   0.038 |        0     |    0     |
| weather+fires | all stations | 2624 |         706 | 0.903 |               0.811 |      0.344 |   0.104 |        0.671 |    0.714 |
| weather+fires | Lahore       |  666 |         445 | 0.855 |               0.922 |      0.453 |   0.145 |        0.888 |    0.851 |
| weather+fires | Islamabad    |  710 |          44 | 0.746 |               0.139 |      0.211 |   0.057 |        0     |    0     |
| weather+fires | Peshawar     |  693 |         195 | 0.777 |               0.552 |      0.487 |   0.165 |        0.405 |    0.473 |
| weather+fires | Karachi      |  555 |          22 | 0.698 |               0.108 |      0.204 |   0.038 |        0     |    0     |

Fire terms in the hazardous-day model (log-odds per standard deviation):
| feature                     |   log_odds_per_sd |   odds_ratio_per_sd |
|:----------------------------|------------------:|--------------------:|
| log_fire_up_r50_l0_w45_n    |            -0.236 |               0.79  |
| log_fire_up_r150_l0_w45_n   |             0.171 |               1.186 |
| log_fire_up_r300_l0_w45_n   |             0.19  |               1.209 |
| log_fire_up_r50_l1_w45_n    |            -0.206 |               0.814 |
| log_fire_up_r150_l1_w45_n   |             0.073 |               1.075 |
| log_fire_up_r300_l1_w45_n   |             0.211 |               1.234 |
| log_fire_up_r50_l2_w45_n    |             0.326 |               1.386 |
| log_fire_up_r150_l2_w45_n   |            -0.104 |               0.902 |
| log_fire_up_r300_l2_w45_n   |            -0.239 |               0.787 |
| log_fire_up_r50_l3_w45_n    |            -0.224 |               0.799 |
| log_fire_up_r150_l3_w45_n   |             0.292 |               1.339 |
| log_fire_up_r300_l3_w45_n   |             0.253 |               1.288 |
| log_fire_up_r50_l0_w45_frp  |             0.206 |               1.229 |
| log_fire_up_r150_l0_w45_frp |            -0.121 |               0.886 |
| log_fire_up_r300_l0_w45_frp |             0.018 |               1.018 |
| log_fire_up_r50_l1_w45_frp  |             0.065 |               1.067 |
| log_fire_up_r150_l1_w45_frp |            -0.09  |               0.914 |
| log_fire_up_r300_l1_w45_frp |             0.058 |               1.059 |
| log_fire_up_r50_l2_w45_frp  |            -0.232 |               0.793 |
| log_fire_up_r150_l2_w45_frp |             0.186 |               1.204 |
| log_fire_up_r300_l2_w45_frp |             0.406 |               1.501 |
| log_fire_up_r50_l3_w45_frp  |             0.063 |               1.065 |
| log_fire_up_r150_l3_w45_frp |            -0.174 |               0.84  |
| log_fire_up_r300_l3_w45_frp |            -0.366 |               0.694 |
| log_fire_down_r50_l0_w45_n  |             0.126 |               1.134 |
| log_fire_down_r150_l0_w45_n |            -0.187 |               0.829 |
| log_fire_down_r300_l0_w45_n |            -0.061 |               0.94  |
| log_fire_down_r50_l1_w45_n  |             0.24  |               1.272 |
| log_fire_down_r150_l1_w45_n |            -0.039 |               0.962 |
| log_fire_down_r300_l1_w45_n |            -0.082 |               0.921 |
| log_fire_down_r50_l2_w45_n  |             0.194 |               1.214 |
| log_fire_down_r150_l2_w45_n |             0.005 |               1.005 |
| log_fire_down_r300_l2_w45_n |            -0.06  |               0.942 |
| log_fire_down_r50_l3_w45_n  |             0.224 |               1.251 |
| log_fire_down_r150_l3_w45_n |            -0.216 |               0.806 |
| log_fire_down_r300_l3_w45_n |             0.24  |               1.271 |

### Maximum-likelihood fits to daily PM2.5: AIC by distribution (lower is better)
| subset       |   gamma |   lognormal |   normal |
|:-------------|--------:|------------:|---------:|
| Islamabad    |    7118 |        7122 |     7268 |
| Karachi      |    5618 |        5729 |     5630 |
| Lahore       |    8010 |        8084 |     8070 |
| Peshawar     |    7658 |        7615 |     7932 |
| all stations |   29733 |       29692 |    30961 |

### Normality of ridge held-out residuals
| residuals         |    n |   mean |     std |   skewness |   excess_kurtosis |   shapiro_W |   shapiro_p |   jarque_bera_p |
|:------------------|-----:|-------:|--------:|-----------:|------------------:|------------:|------------:|----------------:|
| log scale         | 2624 | 0.0018 |  0.4404 |    -0.7999 |            6.4295 |      0.9481 |           0 |               0 |
| raw scale (µg/m³) | 2624 | 1.0426 | 60.0191 |     1.4923 |            6.5867 |      0.8938 |           0 |               0 |

### Mutual information with log PM2.5 and with the weather-only residual (bits), top 12
| feature                     |   mi_bits_with_log_pm25 |   mi_bits_with_weather_only_residual |   abs_pearson |   abs_spearman |
|:----------------------------|------------------------:|-------------------------------------:|--------------:|---------------:|
| blh_min                     |                  0.266  |                               0.0079 |        0.411  |         0.4255 |
| st_Lahore                   |                  0.2448 |                               0      |        0.5121 |         0.5259 |
| day_of_season               |                  0.2268 |                               0.0156 |        0.3519 |         0.3383 |
| t2m                         |                  0.2154 |                               0      |        0.3963 |         0.3802 |
| rh                          |                  0.2    |                               0.0082 |        0.1302 |         0.1384 |
| blh_mean                    |                  0.1722 |                               0.0199 |        0.43   |         0.4286 |
| ws10                        |                  0.1565 |                               0      |        0.3666 |         0.373  |
| log_fire_up_r150_l1_w45_n   |                  0.1457 |                               0.024  |        0.3511 |         0.3748 |
| log_fire_up_r150_l3_w45_n   |                  0.1411 |                               0      |        0.3577 |         0.3665 |
| log_fire_up_r150_l3_w45_frp |                  0.1228 |                               0      |        0.358  |         0.3635 |
| log_fire_up_r150_l0_w45_frp |                  0.1203 |                               0      |        0.341  |         0.354  |
| log_fire_up_r150_l2_w45_n   |                  0.1172 |                               0      |        0.3566 |         0.3729 |

### Ridge by batch gradient descent vs closed form
|   iteration |     loss |   max_abs_diff_vs_closed_form |
|------------:|---------:|------------------------------:|
|           1 | 0.33843  |                      0.189802 |
|           2 | 0.295167 |                      0.181045 |
|           5 | 0.236238 |                      0.155302 |
|          10 | 0.207429 |                      0.13237  |
|          20 | 0.192939 |                      0.106648 |
|          50 | 0.184712 |                      0.061446 |
|         100 | 0.18269  |                      0.026686 |
|         200 | 0.182195 |                      0.008556 |
|         500 | 0.182122 |                      0.002547 |
|        1000 | 0.182119 |                      0.000358 |
|        2000 | 0.182119 |                      1e-05    |
|        3000 | 0.182119 |                      0        |

Closed-form objective 0.182119; alpha 123.285; step size 0.0323.
### Ten worst-predicted days (LightGBM weather+fires, held out)
| station   | date       |    obs |   pred_ugm3 |   resid_ugm3 |   resid_log |   blh_min |   ws10 |    rh |   rain_mm |   fire_up_r300_l1_w45_n |   fire_up_r150_l0_w45_n |
|:----------|:-----------|-------:|------------:|-------------:|------------:|----------:|-------:|------:|----------:|------------------------:|------------------------:|
| Peshawar  | 2023-01-07 | 574.96 |      124.85 |       450.11 |        1.56 |     22.79 |   1.84 | 66.76 |      0    |                       0 |                       0 |
| Lahore    | 2024-11-14 | 621.12 |      193.56 |       427.56 |        1.2  |     14.97 |   1.29 | 88.34 |      0.15 |                     130 |                       0 |
| Lahore    | 2024-11-06 | 565.63 |      163.69 |       401.94 |        1.27 |     14.3  |   1.33 | 75.12 |      0    |                       0 |                       0 |
| Peshawar  | 2024-01-08 | 504.71 |      157.07 |       347.64 |        1.2  |     15.91 |   1.42 | 59.01 |      0.02 |                       0 |                       0 |
| Lahore    | 2024-11-08 | 516.75 |      184.88 |       331.87 |        1.06 |     42.49 |   1.54 | 79.06 |      0    |                     310 |                      96 |
| Lahore    | 2024-11-11 | 466.58 |      139.7  |       326.89 |        1.24 |     39.76 |   1.81 | 88.82 |      3.83 |                      28 |                       8 |
| Peshawar  | 2024-01-09 | 455.46 |      139.94 |       315.52 |        1.21 |     18.78 |   1.49 | 49.98 |      0    |                       0 |                       0 |
| Lahore    | 2024-11-12 | 447.17 |      163.83 |       283.34 |        1.04 |     33.38 |   1.58 | 87.06 |      0    |                      32 |                     133 |
| Lahore    | 2024-11-07 | 513.88 |      230.83 |       283.04 |        0.83 |     12.87 |   1.25 | 76.02 |      0    |                       0 |                     173 |
| Peshawar  | 2020-01-01 | 397.13 |      117.22 |       279.9  |        1.25 |     28.19 |   1.82 | 60.44 |      0.15 |                       0 |                       0 |

### Mean held-out residual by quintile of upwind fires (300 km ring, lag 1), Lahore
| quintile   |   n |   var_mean |   mean_resid_log |   rmse_log |   obs_mean |
|:-----------|----:|-----------:|-----------------:|-----------:|-----------:|
| Q1         | 134 |      0     |            0.008 |      0.454 |    175.228 |
| Q2         | 133 |      0.699 |            0.038 |      0.359 |    218.866 |
| Q3         | 133 |      3.82  |           -0.009 |      0.384 |    207.246 |
| Q4         | 133 |     11.459 |           -0.038 |      0.385 |    226.398 |
| Q5         | 133 |    102.338 |            0.058 |      0.519 |    232.606 |
