import io
import time
from concurrent.futures import ThreadPoolExecutor
import pandas as pd
import requests
from common import INTERIM, RAW, ROOT, load_config, read_checksums, save_checksum, sha256

KEEP = ['STATION', 'DATE', 'SOURCE', 'REPORT_TYPE', 'QUALITY_CONTROL', 'WND', 'CIG', 'VIS', 'TMP', 'DEW', 'SLP', 'AA1', 'MW1', 'AW1']

DEST = RAW / 'weather' / 'noaa_global_hourly_subset.csv.gz'


def utc_windows(timezone, year, months):
    windows = []
    for m in months:
        start = pd.Timestamp(year, m, 1).tz_localize(timezone)
        end = start + pd.offsets.MonthBegin(1)
        windows.append((start.tz_convert('UTC').tz_localize(None), end.tz_convert('UTC').tz_localize(None)))

    return windows 

def get_with_retries(url, attempts = 4): 
    for attempt in range(1, attempts + 1):
        try:
            return requests.get(url, timeout=180)
        except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
            if attempt == attempts: 
                raise
            print(f'   connection dropped for {url}, retrying ({attempt}/{attempts - 1})...')
            time.sleep(5 * attempt)

def fetch_station(row, template, year, months): 
    windows = utc_windows(row.timezone, year, months)
    years = sorted({t.year for window in windows for t in window})
    frames = []
    for y in years:
        url = template.format(year=y, station_id=row.station_id)
        response = get_with_retries(url)
        if response.status_code == 404:
            print(f'{row.airport_code}: no NOAA file for {y}')
            continue
        response.raise_for_status()
        df = pd.read_csv(io.BytesIO(response.content), dtype=str, usecols=lambda c: c in KEEP)
        times = pd.to_datetime(df['DATE'])
        keep = pd.Series(False, index=df.index)
        for start, end in windows: 
            keep = keep | ((times >= start) & (times < end))

        frames.append(df[keep].reindex(columns=KEEP))

    print(f'{row.airport_code} ({row.station_id}): {sum(len(f) for f in frames)} rows')
    return frames

def main():

    key = DEST.relative_to(ROOT).as_posix()
    expected = read_checksums().get(key)
    if DEST.exists() and expected == sha256(DEST):
        print(f'verified {key} (already here); skipping download')
        return
    config = load_config()
    year, months = config['study']['year'], config['study']['months']
    template = config['sources']['weather']['url_template']
    stations = pd.read_csv(INTERIM / 'station_map.csv', dtype={'station_id': str})
    stations = stations.dropna(subset = ['station_id']).drop_duplicates('station_id')

    with ThreadPoolExecutor(max_workers=4) as pool:
        results = pool.map(lambda row: fetch_station(row, template, year, months), stations.itertuples(index=False))

        frames = [f for station_frames in results for f in station_frames]

    weather = pd.concat(frames, ignore_index=True).sort_values(['STATION', 'DATE', 'REPORT_TYPE'])
    DEST.parent.mkdir(parents=True, exist_ok=True)
    weather.to_csv(DEST, index=False, compression={'method': 'gzip', 'mtime': 0})

    actual = sha256(DEST)

    if expected and actual !=expected: 
        raise SystemExit(f'STOP: fingerprint mismatch for {key}. NOAA data changed.')

    save_checksum(DEST, actual)
    print(f'saved {len(weather):,} rows from {len(stations)} stations to {key}')


if __name__ == '__main__':
    main()