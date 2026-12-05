# Cleaning log: NOAA hourly weather

Source: NOAA Global Hourly (ISD), January and June 2025

Rows before cleaning: 753,427

Exact duplicate rows dropped: 0

Rows dropped because they were not routine reports: 223451

wind_speed_ms: 2804 missing-value codes (9999) replaced with a blank

visibility_m: 1290 missing-value codes (999999) replaced with a blank

temp_c: 1929 missing-value codes (9999) replaced with a blank

precip_mm: 140 missing-value codes (9999) replaced with a blank

wind_speed_ms: 140 values failed NOAA quality control and were blanked

visibility_m: 1321 values failed NOAA quality control and were blanked

temp_c: 2498 values failed NOAA quality control and were blanked

precip_mm: 679 values failed NOAA quality control and were blanked

Rows dropped because they were not in January or June: 0

Rows dropped so there is one row per airport for each hour: 32956

Rows after cleaning: 497,020

Blank values per column after cleaning:
airport_code           0
station_id             0
weather_date           0
weather_hour           0
local_time             0
wind_speed_ms       2785
visibility_m        2074
temp_c              3593
precip_mm          61766
thunderstorm           0
snow                   0
adverse_weather        0
