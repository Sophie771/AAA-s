import pandas as pd
from common import INTERIM, RAW, REPORTS, load_config


RENAME = {    'Year': 'year', 'RpCarrier': 'airline_code',
    'Average Market Fare (Current $)': 'avg_fare_usd',
    'Market Passengers': 'passengers',
    'Market Revenue (Current $)': 'market_revenue_usd',
    'Market Passenger Miles Flown (sm)': 'passenger_miles',
    'Average Market Yield (Current $/sm)': 'avg_yield_usd_per_mile',
    'Average Market Miles Flown (sm)': 'avg_market_miles',
    'CARRIER_NAME': 'carrier_name', 'Year_Quarter': 'year_quarter',}

NUMBERS = ['avg_fare_usd', 'passengers', 'market_revenue_usd', 'passenger_miles',
           'avg_yield_usd_per_mile', 'avg_market_miles']


def main():
    config = load_config()
    notes = []

    def note(text):
        print(text)
        notes.append(text)

    fares = pd.read_csv(RAW / 'fares' / 'aff_average_fare_by_carrier.csv', dtype = str)

    note(f'Rows before cleaning (all years): {len(fares):,}')

    fares = fares.rename(columns=RENAME)

    for column in NUMBERS:
        text = fares[column].str.replace(',', '').str.replace('$', '').str.strip()
        fares[column] = pd.to_numeric(text, errors='coerce')
    note('Converted number columns from text, removing commas and $ signs')

    when = pd.to_datetime(fares['year_quarter'], format='mixed')
    fares['year'] = when.dt.year
    fares['quarter'] = when.dt.quarter

    fares['airline_code'] = fares['airline_code'].str.strip().str.upper()

    year = config['study']['year']
    quarters = sorted({(m-1)//3 + 1 for m in config['study']['months']})
    before = len(fares)
    fares = fares[(fares['year'] == year)& fares['quarter'].isin(quarters)].copy()
    note(f'Rows dropped outside {year} quarters {quarters}: {before - len(fares)}')

    before = len(fares)
    fares= fares.drop_duplicates(['airline_code', 'year', 'quarter'])
    note(f'Duplicate airline-quarter rows dropped: {before - len(fares)}')


    fares['avg_fare_check'] = (fares['market_revenue_usd'] / fares['passengers']).round(2)
    off = (fares['avg_fare_check'] - fares['avg_fare_usd']).abs() > 1
    note(f'Airline-quarters where avergage fare differs from revenue/passengers by more than $1: {off.sum()}')

    note(f'Rows after cleaning: {len(fares)}')
    fares = fares.drop(columns=['year_quarter']).sort_values(['quarter', 'airline_code'])

    fares.to_parquet(INTERIM / 'fares_clean.parquet', index = False)
    (REPORTS / 'quality' / 'cleaning_fares.md').write_text(
        '# Cleaning log: BTS average fares by airline\n\n' + '\n\n'.join(notes) + '\n'
    )

    print(fares[['quarter', 'airline_code', 'avg_fare_usd', 'passengers']].to_string(index=False))

if __name__ == '__main__':
    main()