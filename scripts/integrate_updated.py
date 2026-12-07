import json
import pandas as pd
from common import INTERIM, PROCESSED, REPORTS


def audit_missing_dupes(name, df):
    # Reports missing values and exact duplicate rows before merging
    # Note: cancellationcode/carrierdelay/... are mostly N/A
    # (only filled for cancelled/delayed flights) - precip_mm mostly N/A = no rain.
    print(f"--- {name} ---  rows={len(df)}")
    print(df.isna().sum().to_string())
    print("exact duplicate rows:", df.duplicated().sum())


def main():
    flights = pd.read_parquet(INTERIM / 'flights_clean.parquet')
    weather = pd.read_parquet(INTERIM / 'weather_clean.parquet')
    fares = pd.read_parquet(INTERIM / 'fares_clean.parquet')

    # Reports missing values and exact duplicate rows before merging
    for name, df in [("flights", flights), ("weather", weather), ("fares", fares)]:
        audit_missing_dupes(name, df)

    flights, weather, fares = [d.drop_duplicates() for d in (flights, weather, fares)]

    before = len(flights)

    # Checking that these tables have one row per key
    # Weather = one row per airport+date+hour; Fares = one row per airline+quarter
    # If either had 2+ rows per key, the join would copy flight rows
    # Weather was checked to be unique per airport_code × weather_date × weather_hour.
    assert not weather.duplicated(['airport_code', 'weather_date', 'weather_hour']).any(), \
        'Weather is not unique per airport-hour'
    assert not fares.duplicated(['airline_code', 'quarter']).any(), \
        'Fares are not unique per airline-quarter'

    # Checks if any weather airport never appears as a flight origin
    extra = set(weather['airport_code']) - set(flights['origin'])
    print("Weather airports not present in flights:", extra)  # should be empty

    # This ranks airlines by average fare separately in each quarter,
    # then mark the most expensive third as "higher_priced"
    # rank(pct=True) gives a 0-1 score per quarter; > 2/3 keeps the top third.
    # This is a relative label (top third), not a dollar amount
    #
    # higher_priced definition used: top tercile (fare_pct_rank > 2/3) of airlines
    # by avg_fare_usd, computed within each quarter. Everyone must use this same definition.
    #
    # Fares are quarterly; delays and weather are monthly/hourly.
    # Every flight of carrier X in a given quarter receives the same average fare.
    # Do not interpret the fare column as a per-route or per-flight price.
    fares['fare_pct_rank'] = fares.groupby('quarter')['avg_fare_usd'].rank(pct=True)
    fares['higher_priced'] = fares['fare_pct_rank'] > 2 / 3

    # Join weather onto each flight, matching:
    #   origin       = airport_code
    #   flight_date  = weather_date
    #   crs_dep_hour = weather_hour
    # "left" join = keep ALL flights. Flights with no weather match get blanks.
    # "indicator" adds a column saying whether each row matched ("both") or not ("left_only").
    merged = flights.merge(weather, how='left',
                           left_on=['origin', 'flight_date', 'crs_dep_hour'],
                           right_on=['airport_code', 'weather_date', 'weather_hour'],
                           indicator='weather_merge', validate='many_to_one')
    print("before:", before, "after:", len(merged))
    print(merged['weather_merge'].value_counts())
    # Check: the number of rows must be the same before and after.
    # If it grew, some flight got matched to more than one weather row
    assert len(merged) == before, 'Weather merge duplicated flight rows'
    merged = merged.drop(columns=['airport_code', 'weather_date', 'weather_hour'])

    # Attach each airline's quarterly fare to every one of its flights
    # A flight is matched using airline + quarter (for ex: "2025Q1")
    fare_cols = ['airline_code', 'year', 'quarter', 'carrier_name', 'avg_fare_usd',
                 'passengers', 'fare_pct_rank', 'higher_priced']
    before2 = len(merged)
    # "left" join again = keep all flights
    # this means many flights can share one fare row, but no flight is copied
    final = merged.merge(fares[fare_cols], how='left', on=['airline_code', 'year', 'quarter'],
                         indicator='fares_merge', validate='many_to_one')
    print("before:", before2, "after:", len(final))
    print(final['fares_merge'].value_counts())
    # Check each row count stayed the same
    assert len(final) == before, 'Fares merge duplicated flight rows'

    # Check that every airline has a fare row for every flight
    print("Flight airlines without fare match:",
          set(flights['airline_code'].dropna()) - set(fares['airline_code'].dropna()))

    # assuring flight IDs are unique and the same as before merging
    assert final['flight_id'].is_unique
    assert set(final['flight_id']) == set(flights['flight_id'])

    # verifying same number of values
    for col in ['origin', 'dest', 'airline_code', 'flight_date', 'crs_dep_hour', 'quarter']:
        assert flights[col].value_counts().to_dict() == final[col].value_counts().to_dict(), \
            f'{col} distribution changed'

    # When left joining there should be values that both match or left only (no match)
    assert set(final['weather_merge'].unique()) <= {'both', 'left_only'}
    assert set(final['fares_merge'].unique()) <= {'both', 'left_only'}

    # No column from the flights table is missing
    assert not set(flights.columns) - set(final.columns), 'Lost flight columns'

    # Given that weather was unmatched for some flights
    # Checking which flights didn't get weather and where they cluster
    unmatched = final[final['weather_merge'] == 'left_only']

    print("by origin airport (top 10):")
    print(unmatched['origin'].value_counts().head(10))

    print("\nby scheduled departure hour:")
    print(unmatched['crs_dep_hour'].value_counts().sort_index())

    # Compare to the hour range that actually exists in the weather file
    weather_hours = sorted(weather['weather_hour'].dropna().unique())
    print("\nweather hours available:", weather_hours[:5], "...", weather_hours[-5:])

    # Miss rate per airport = (unmatched flights) / (total flights from that airport)
    flights_by_origin = final.groupby('origin').size()
    miss_by_origin = final[final['weather_merge'] == 'left_only'].groupby('origin').size()

    rate = (miss_by_origin / flights_by_origin).dropna().sort_values(ascending=False)
    print("Worst 15 airports by weather-miss RATE:")
    print((rate.head(15) * 100).round(1).astype(str) + "%")

    # Same idea per departure hour
    flights_by_hour = final.groupby('crs_dep_hour').size()
    miss_by_hour = final[final['weather_merge'] == 'left_only'].groupby('crs_dep_hour').size()
    hr_rate = (miss_by_hour / flights_by_hour).dropna().sort_values(ascending=False)
    print("\nMiss rate by hour (%):")
    print((hr_rate * 100).round(1))

    # The two airports that were fully missing in the notebook analysis.
    # If False, the airport is simply absent from the weather file (not a code mismatch),
    # and as a group as a whole we can decide how to deal with missing values in weather data
    # and whether to drop them in our analysis.
    for code in ['MQT', 'XWA']:
        print(f"{code} in weather?", code in set(weather['airport_code']))

    # --- flags ---
    final['has_weather'] = final['weather_merge'] == 'both'
    final['has_fare'] = final['fares_merge'] == 'both'
    final = final.drop(columns=['weather_merge', 'fares_merge'])
    for col in ['thunderstorm', 'snow', 'adverse_weather', 'higher_priced']:
        final[col] = final[col].astype('boolean')

    # Checking how many rows were at each step, numbers should match
    summary = {
        'flights': before,
        'rows_after_merge': len(final),
        'weather_match_%': round(100 * final['has_weather'].mean(), 2),
        'fare_match_%': round(100 * final['has_fare'].mean(), 2),
        'weather_matched': int(final['has_weather'].sum()),
        'weather_unmatched': int((~final['has_weather']).sum()),
        'fares_matched': int(final['has_fare'].sum()),
        'fares_unmatched': int((~final['has_fare']).sum()),
    }

    PROCESSED.mkdir(parents=True, exist_ok=True)
    final.to_parquet(PROCESSED / 'flights_integrated.parquet', index=False)
    final.to_csv(PROCESSED / 'flights_integrated.csv', index=False)
    (REPORTS / 'quality' / 'integration_summary.json').write_text(json.dumps(summary, indent=2))
    print(json.dumps(summary, indent=2))

    print(final.loc[~final['has_weather'], 'origin'].value_counts().head(10))


if __name__ == '__main__':
    main()