import json 
import pandas as pd
from common import INTERIM, PROCESSED, REPORTS


def main():
    flights = pd.read_parquet(INTERIM / 'flights_clean.parquet')
    weather = pd.read_parquet(INTERIM / 'weather_clean.parquet')
    fares = pd.read_parquet(INTERIM / 'fares_clean.parquet')
    before = len(flights)

    assert not weather.duplicated(['airport_code', 'weather_date', 'weather_hour']).any(), \
        'Weather is not unique per airport-hour'
    assert not fares.duplicated(['airline_code', 'quarter']).any(), \
        'Fares are not unique per airline-quarter'
    fares['fare_pct_rank'] = fares.groupby('quarter')['avg_fare_usd'].rank(pct=True)
    fares['higher_priced'] = fares['fare_pct_rank'] > 2 / 3


    merged = flights.merge(weather, how='left',
                           left_on=['origin', 'flight_date', 'crs_dep_hour'],
                           right_on=['airport_code', 'weather_date', 'weather_hour'],
                           indicator='weather_merge', validate='many_to_one')
    assert len(merged) == before, 'Weather merge duplicated flight rows'
    merged = merged.drop(columns=['airport_code', 'weather_date', 'weather_hour'])


    fare_cols = ['airline_code', 'year', 'quarter', 'carrier_name', 'avg_fare_usd',
                 'passengers', 'fare_pct_rank', 'higher_priced']
    final = merged.merge(fares[fare_cols], how='left', on=['airline_code', 'year', 'quarter'],
                         indicator='fares_merge', validate='many_to_one')
    assert len(final) == before, 'Fares merge duplicated flight rows'

    assert final['flight_id'].is_unique
    assert set(final['flight_id']) == set(flights['flight_id'])
    for col in ['origin', 'dest', 'airline_code', 'flight_date', 'crs_dep_hour', 'quarter']:
        assert flights[col].value_counts().to_dict() == final[col].value_counts().to_dict(), \
            f'{col} distribution changed'
    assert not set(flights.columns) - set(final.columns), 'Lost flight columns'

    final['has_weather'] = final['weather_merge'] == 'both'
    final['has_fare'] = final['fares_merge'] == 'both'
    final = final.drop(columns=['weather_merge', 'fares_merge'])
    for col in ['thunderstorm', 'snow', 'adverse_weather', 'higher_priced']:
        final[col] = final[col].astype('boolean')

    summary = {
        'flights': before, 
        'rows_after_merge': len(final),
        'weather_match_%': round(100*final['has_weather'].mean(), 2),
        'fare_match_%': round(100* final['has_fare'].mean(), 2),
    }

    PROCESSED.mkdir(parents=True, exist_ok=True)
    final.to_parquet(PROCESSED / 'flights_integrated.parquet', index=False)
    (REPORTS / 'quality' / 'integration_summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent = 2))

    print(final.loc[~final['has_weather'], 'origin'].value_counts().head(10))

if __name__ == '__main__':
    main()