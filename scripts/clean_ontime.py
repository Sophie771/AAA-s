import numpy as np
import pandas as pd

from common import INTERIM, REPORTS, load_config, ontime_files, read_ontime

RENAME = {'FlightDate': 'flight_date', 'Reporting_Airline': 'airline_code',
    'Flight_Number_Reporting_Airline': 'flight_number', 'Origin': 'origin', 'Dest': 'dest',
    'CRSDepTime': 'crs_dep_time', 'DepTime': 'dep_time', 'DepDelay': 'dep_delay_min',
    'DepDel15': 'dep_del15', 'ArrDelay': 'arr_delay_min', 'ArrDel15': 'arr_del15',
    'Cancelled': 'cancelled', 'CancellationCode': 'cancellation_code', 'Diverted': 'diverted',
    'CarrierDelay': 'carrier_delay_min', 'WeatherDelay': 'weather_delay_min', 'NASDelay': 'nas_delay_min',
    'SecurityDelay': 'security_delay_min', 'LateAircraftDelay': 'late_aircraft_delay_min',
}

CAUSES = ['carrier_delay_min', 'weather_delay_min', 'nas_delay_min',
          'security_delay_min', 'late_aircraft_delay_min']

def main():
    config = load_config()
    log = []

    def note(step, rows):
        log.append({'step': step, 'rows affected': int(rows)})

    flights = pd.concat([read_ontime(p, list(RENAME)) for p in ontime_files(config)], ignore_index=True)

    rows_in = len(flights)
    flights = flights.rename(columns=RENAME)

    before = len(flights)
    flights = flights.drop_duplicates()
    note('Drop exact duplicate rows', before - len(flights))

    before = len(flights)
    flights = flights.drop_duplicates(['flight_date', 'airline_code', 'flight_number', 'origin', 'crs_dep_time'])
    note('Drop duplicate flights (same date, airline, flight no., origin, time)', before - len(flights))

    flights['flight_date'] = pd.to_datetime(flights['flight_date'])
    flights['cancelled'] = flights['cancelled'].astype(int)
    flights['diverted'] = flights['diverted'].astype(int)
    note('Parse dates; cancelled/diverted as 0/1', len(flights))

    flights['crs_dep_hour'] = (flights['crs_dep_time'] // 100) % 24
    note('Derive scheduled departue hour', len(flights))

    flown = flights['cancelled'] == 0
    recomputed = (flights['dep_delay_min'] >= 15).astype(float).where(flights['dep_delay_min'].notna())
    wrong = flown & flights['dep_delay_min'].notna() & (flights['dep_del15'] != recomputed)
    flights.loc[flown, 'dep_del15'] = recomputed[flown]
    note('Recompute dep_del15 where it disagreed with dep_delay_min', wrong.sum())

    bad = ~flown & flights['dep_delay_min'].notna()
    flights.loc[~flown, ['dep_time', 'dep_delay_min', 'dep_del15', 'arr_delay_min', 'arr_del15']] = np.nan
    note('Blank delay values on cancelled flights', bad.sum())

    flights['dep_delay_outlier'] = (flights['dep_delay_min'] > 1440) | (flights['dep_delay_min'] < -60)
    note('Flag implausible delays as outliers (kept, excluded from averages)', flights['dep_delay_outlier'].sum())

    on_time = flown & (flights['arr_del15'] == 0) & flights[CAUSES].isna().all(axis = 1)
    flights.loc[on_time, CAUSES] = 0
    note('set delay-cause minutes to 0 for on-time arrivals', on_time.sum())

    flights['year'] = flights['flight_date'].dt.year
    flights['month'] = flights['flight_date'].dt.month
    flights['quarter'] = flights['flight_date'].dt.quarter
    flights = flights.sort_values(['flight_date', 'origin', 'crs_dep_time']).reset_index(drop = True)
    flights.insert(0, 'flight_id', np.arange(1, len(flights) + 1))

    INTERIM.mkdir(parents=True, exist_ok = True)
    flights.to_parquet(INTERIM / 'flights_clean.parquet', index=False)

    (REPORTS / 'quality').mkdir(parents=True, exist_ok = True)
    (REPORTS / 'quality' / 'cleaning_ontime.md').write_text(
        '# Cleaning log: BTS on-time flights\n\n'
        f'Rows in: {rows_in:,}. Rows out: {len(flights):,}\n\n' 
        + pd.DataFrame(log).to_markdown(index=False) + '\n')

    print(f'Rows in: {rows_in:,}. Rows out: {len(flights):,}')
    print(pd.DataFrame(log).to_string(index=False))


if __name__ == '__main__':
    main()
       