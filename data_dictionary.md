# Data dictionary

Describes `data/processed/flights_integrated.parquet`:
one row per scheduled flight, January and June 2025. 

| Column(s) | From | Meaning |
|---|---|---|
| `flight_id` | created | Unique number for each flight |
| `flight_date`, `year`, `month`, `quarter` | flights | Scheduled date and its parts |
| `airline_code`, `flight_number` | flights | Airline code and flight number | 
| `origin`, `dest` | flights | Departure and arrival airport codes |
| `crs_dep_time`, `crs_dep_hour` | flights | Scheduled depature time (HHMM) and hour (0-23) |
| `dep_time` | flights | Actual deparutre time (HHMM) |
| `dep_delay_min`, `arr_delay_min` | flights | Minutes late (negative = early); blank = cancelled | 
| `dep_del15`, `arr_del15` | flights | 1 if 15+ minutes late, else 0; blank if cancelled | 
| `dep_delay_outlier` | flights | True if delay is over 24 hours or motr than 1 hour early |
| `cancelled`, `diverted` | flights | 1 if cancelled / diverted | 
| `cancellation_code` | flights | A = airline, B = weather, C = air traffic system, D = security | 
| `*_delay_min` (carrier, weather, nas, security, late_aircraft) | flights | Minutes of delay BTS assigns to each cause; 0 if on time | 
| `station_id`, `local_time` | weather | Weather station and time of the report | 
| `wind_speed_ms`, `visibility_m`, `temp_c`, `precip_mm` | weather | Wind (m/s), visibility (m), temperature (degrees Celcius), rain in the past hour (mm) | 
| `thunderstorm`, `snow` | weather | True if reported |
| `adverse_weather` | weather | True if thunderstorm, snow. visibility <3 miles, wind >= 20 knots or rain >= 2.5 mm | 
| `carrier_name`, `avg_fare_usd`, `passengers` | fares | Airline name, average fare that quarter (USD), passengers in the fare sample |
| `fare_pct_rank`, `higher_priced` | fares | Fare rank within the quarter (0-1); True if top third |
| `has_weather`, `has_fare` | created | True if weather / a fare was found for the flight | 

Note: Weather is for the origin airport in the scheduled departure hour and fares are airline-wide quarterly averages. 