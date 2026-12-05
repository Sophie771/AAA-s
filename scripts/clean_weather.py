import numpy as np
import pandas as pd

from common import INTERIM, RAW, REPORTS, load_config

BAD_QC = ['2', '3', '6', '7']
LOW_VISIBILITY_M = 4828
STRONG_WIND_MS = 10.3
HEAVY_PRECIP_MM = 2.5


def main():
    config = load_config()
    notes = []

    def note(text):
        print(text)
        notes.append(text)

    raw = pd.read_csv(RAW / 'weather' / 'noaa_global_hourly_subset.csv.gz', dtype=str)
    note(f'Rows before cleaning: {len(raw):,}')

    raw.columns = raw.columns.str.lower()
    raw = raw.rename(columns={'station': 'station_id', 'date': 'date_utc'})

    before = len(raw)
    raw = raw.drop_duplicates()
    note(f'Exact duplicate rows dropped: {before - len(raw)}')

    before = len(raw)
    raw = raw[raw['report_type'].str.strip() == 'FM-15']  # only routine hourly reports are kept
    note(f'Rows dropped because they were not routine reports: {before - len(raw)}')

    raw['wind_speed_ms'] = pd.to_numeric(raw['wnd'].str.split(',').str[3], errors='coerce')
    raw['visibility_m'] = pd.to_numeric(raw['vis'].str.split(',').str[0], errors='coerce')
    raw['temp_c'] = pd.to_numeric(raw['tmp'].str.split(',').str[0], errors='coerce')
    raw['precip_hours'] = pd.to_numeric(raw['aa1'].str.split(',').str[0], errors='coerce')
    raw['precip_mm'] = pd.to_numeric(raw['aa1'].str.split(',').str[1], errors='coerce')

    missing_codes = {'wind_speed_ms': 9999, 'visibility_m': 999999, 'temp_c': 9999, 'precip_mm': 9999}

    for column, code in missing_codes.items():
        count = (raw[column] == code).sum()
        note(f'{column}: {count} missing-value codes ({code}) replaced with a blank')
        raw[column] = raw[column].replace(code, np.nan)

    raw['precip_mm'] = raw['precip_mm'].where(raw['precip_hours'] == 1)  # only keeps the rain if its 1 hour long

    qc_position = {'wind_speed_ms': ('wnd', 4), 'visibility_m': ('vis', 1), 'temp_c': ('tmp', 1), 'precip_mm': ('aa1', 3)}

    for column, (source, position) in qc_position.items():
        flag = raw[source].str.split(',').str[position]
        bad = flag.isin(BAD_QC) & raw[column].notna()
        note(f'{column}: {bad.sum()} values failed NOAA quality control and were blanked')
        raw.loc[bad, column] = np.nan

    raw['wind_speed_ms'] = raw['wind_speed_ms'] / 10
    raw['temp_c'] = raw['temp_c'] / 10
    raw['precip_mm'] = raw['precip_mm'] / 10

    mw = pd.to_numeric(raw['mw1'].str.split(',').str[0], errors = 'coerce')
    aw = pd.to_numeric(raw['aw1'].str.split(',').str[0], errors = 'coerce')
    raw['thunderstorm'] = mw.isin([17, 29]) | mw.between(91, 99) | aw.between(90, 99)
    raw['snow'] = mw.between(70,79) | mw.isin([85, 86]) | aw.between(70, 78) | aw.isin([85, 86, 87])

    stations = pd.read_csv(INTERIM / 'station_map.csv', dtype={'station_id': str})
    raw = raw.merge(stations[['station_id', 'airport_code', 'timezone']], on='station_id')

    raw['date_utc'] = pd.to_datetime(raw['date_utc'], utc=True)

    pieces = []
    for timezone, group in raw.groupby('timezone'):
        group = group.copy()
        group['local_time'] = group['date_utc'].dt.tz_convert(timezone).dt.tz_localize(None)
        pieces.append(group)
    raw = pd.concat(pieces)

    raw['weather_date'] = raw['local_time'].dt.normalize()
    raw['weather_hour'] = raw['local_time'].dt.hour

    before = len(raw)
    raw = raw[raw['local_time'].dt.month.isin(config['study']['months'])]  # only january and june should be kept
    note(f'Rows dropped because they were not in January or June: {before - len(raw)}')

    before = len(raw)
    raw = raw.sort_values('date_utc')
    weather = raw.drop_duplicates(subset=['airport_code', 'weather_date', 'weather_hour'], keep='first').copy()
    note(f'Rows dropped so there is one row per airport for each hour: {before - len(weather)}')

    weather['adverse_weather'] = (weather['thunderstorm'] | weather['snow']
                                  | (weather['visibility_m'] < LOW_VISIBILITY_M)
                                  | (weather['wind_speed_ms'] >= STRONG_WIND_MS)
                                  | (weather['precip_mm'] >= HEAVY_PRECIP_MM))

    weather = weather[['airport_code', 'station_id', 'weather_date', 'weather_hour', 'local_time',
                       'wind_speed_ms', 'visibility_m', 'temp_c', 'precip_mm',
                       'thunderstorm', 'snow', 'adverse_weather']]
    weather = weather.sort_values(['airport_code', 'weather_date', 'weather_hour'])
    note(f'Rows after cleaning: {len(weather):,}')
    note('Blank values per column after cleaning:\n' + weather.isna().sum().to_string())

    weather.to_parquet(INTERIM / 'weather_clean.parquet', index=False)
    (REPORTS / 'quality' / 'cleaning_weather.md').write_text(
        '# Cleaning log: NOAA hourly weather\n\n'
        'Source: NOAA Global Hourly (ISD), January and June 2025\n\n'
        + '\n\n'.join(notes) + '\n')


if __name__ == '__main__':
    main()