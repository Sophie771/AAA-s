import pandas as pd
import numpy as np
from timezonefinder import TimezoneFinder
from common import INTERIM, RAW, load_config, ontime_files, read_ontime


US_AREAS = ['US', 'PR', 'VI', 'GU', 'MP', 'AS']
SIZE_RANK = {'large_airport': 0, 'medium_airport': 1, 'small_airport': 2}
RENAMED = {'DJT': 'PBI'}
MAX_KM = 10
def airports_in_flights(config):
    codes = set()
    for path in ontime_files(config):
        flights = read_ontime(path, ['Origin', 'Dest'])
        codes = codes | set(flights['Origin']) | set(flights['Dest'])
    return codes

def airport_details(codes): 
    oa = pd.read_csv(RAW / 'reference' / 'ourairports_airports.csv', dtype=str, keep_default_na=False)
    oa['iata_code'] = oa['iata_code'].replace(RENAMED)
    oa = oa[oa['iata_code'].isin(codes) & oa['iso_country'].isin(US_AREAS)].copy()
    oa['icao'] = oa['icao_code'].where(oa['icao_code'] != '', oa['gps_code'])
    oa['rank'] = oa['type'].map(SIZE_RANK).fillna(9) + (oa['scheduled_service'] != 'yes')*10
    oa = oa.sort_values(['iata_code', 'rank']).drop_duplicates('iata_code')
    return pd.DataFrame({
        'airport_code': oa['iata_code'],
        'airport_name': oa['name'],
        'icao': oa['icao'],
        'airport_lat': oa['latitude_deg'].astype(float),
        'airport_lon': oa['longitude_deg'].astype(float)
    })

def distance_km(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(np.radians, (lat1, lon1, lat2, lon2))
    a = np.sin((lat2 - lat1)/2)**2 + np.cos(lat1)*np.cos(lat2)*np.sin((lon2 - lon1)/2)**2
    return 6371 * 2 * np.arcsin(np.sqrt(a))

def active_stations(config):
    year, months = config['study']['year'], config['study']['months']
    start = int(f'{year}{min(months):02d}01')
    end = int((pd.Timestamp(year, max(months), 1) + pd.offsets.MonthEnd(0)).strftime('%Y%m%d'))

    isd = pd.read_csv(RAW / 'reference' / 'isd_history.csv', dtype=str)
    isd = isd.dropna(subset = ['LAT', 'LON', 'BEGIN', 'END'])
    isd = isd[(isd['BEGIN'].astype(int) <= start) & (isd['END'].astype(int) >= end)].copy()
    isd['station_id'] = isd['USAF'] + isd['WBAN']
    isd['LAT'] = isd['LAT'].astype(float)
    isd['LON'] = isd['LON'].astype(float)
    return isd

def best_station(airport, stations):
    candidates = stations[stations['ICAO'] == airport.icao].copy()
    method = 'icao_exact'
    if candidates.empty:
        candidates = stations.copy()
        method = 'nearest_within_10km'

    candidates['distance_km'] = distance_km(airport.airport_lat,airport.airport_lon, candidates['LAT'], candidates['LON'])
    candidates = candidates[candidates['distance_km'] <= MAX_KM]
    if candidates.empty:
        return {'match_method': 'none'}

    candidates['no_wban'] = candidates['WBAN'] == '99999'
    best = candidates.sort_values(['no_wban', 'END', 'distance_km'], ascending=[True, False, True]).iloc[0]

    return {'station_id': best['station_id'], 'station_name': best['STATION NAME'], 'distance_km': round(best['distance_km'], 2), 'match_method':method}
        
def main():
    config = load_config()
    airports = airport_details(airports_in_flights(config))
    stations = active_stations(config)
    matches = [best_station(a, stations) for a in airports.itertuples(index=False)]
    station_map = pd.concat([airports.reset_index(drop=True), pd.DataFrame(matches)], axis=1)

    tf = TimezoneFinder()
    station_map['timezone'] = [tf.timezone_at(lat=lat, lng=lon) 
                               for lat, lon in zip(station_map['airport_lat'], station_map['airport_lon'])]
    INTERIM.mkdir(parents=True, exist_ok=True)
    station_map.to_csv(INTERIM / 'station_map.csv', index=False)

    print(station_map['match_method'].value_counts())
    check = station_map[station_map['airport_code'].isin(['ATL', 'AVL', 'MQT', 'GUM', 'PBI'])]
    print(check[['airport_code', 'icao', 'station_name', 'distance_km', 'match_method', 'timezone']].to_string())
    print('No station:', station_map.loc[station_map['match_method'] == 'none', 'airport_code'].tolist())

if __name__ == '__main__':
    main()