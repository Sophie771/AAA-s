import pandas as pd

from common import PROCESSED, RESULTS


def rates(group):
    flown = group[group['cancelled'] == 0]
    usable = flown[~flown['dep_delay_outlier']]
    return pd.Series({
        'flights': len(group),
        'delay_rate': flown['dep_del15'].mean(),
        'cancel_rate': group['cancelled'].mean(),
        'avg_delay_min': usable['dep_delay_min'].mean(),
    })

def main():
    df = pd.read_parquet(PROCESSED / 'flights_integrated.parquet')

    tables = RESULTS / 'tables'

    tables.mkdir(parents = True, exist_ok = True)
    wx = df[df['has_weather']]

    rows = []

    for condition in ['adverse_weather', 'thunderstorm', 'snow']:
        for present, group in wx.groupby(condition):
            rows.append({'condition': condition, 'present': present, **rates(group)})

    rq1 = pd.DataFrame(rows)
    rq1.to_csv(tables / 'rq1_weather_conditions.csv', index=False)

    rq2 = df.groupby('higher_priced').apply(rates, include_groups = False).reset_index()
    rq2.to_csv(tables / 'rq2_higher_priced.csv', index=False)

    combo = wx.groupby(['higher_priced', 'adverse_weather']).apply(rates, include_groups=False).reset_index()
    combo.to_csv(tables / 'rq2_price_by_weather.csv', index=False)

    airlines = (df.groupby(['quarter', 'airline_code', 'avg_fare_usd', 'higher_priced']).apply(rates, include_groups = False).reset_index().sort_values(['quarter', 'avg_fare_usd'], ascending=[True, False]))

    airlines.to_csv(tables / 'airline_reliability.csv', index=False)

    pd.set_option('display.width', 120)
    for name, table in [('RQ1', rq1), ('RQ2', rq2), ('RQ2 by weather', combo)]:
            print(f'\n{name}\n' + table.round(3).to_string(index=False))

if __name__ == '__main__':
    main()