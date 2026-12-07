import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from common import PROCESSED, RESULTS


def main():
    df = pd.read_parquet(PROCESSED / 'flights_integrated.parquet', columns = ['cancelled', 'dep_del15', 'precip_mm', 'has_weather'])

    total = len(df)
    matched = int(df['has_weather'].sum())
    match_pct = matched / total * 100

    # Keep only weather-matched rows
    wx = df[df['has_weather']].copy()
    wx['precip_bin'] = pd.cut(
        wx['precip_mm'],
        bins=[-np.inf, 0.001, 0.5, 2.0, 5.0, np.inf],
        labels=['None (≤0)', 'Light (0–0.5 mm)', 'Moderate (0.5–2 mm)',
                'Heavy (2–5 mm)', 'Very heavy (>5 mm)'],
    )
    #Summaries per precipitation bin
    flown = wx[wx['cancelled'] == 0]
    summary = pd.DataFrame({
        'n_flights': wx.groupby('precip_bin', observed=True).size(),
        'delay_rate': flown.groupby('precip_bin', observed=True)['dep_del15'].mean(),
        'cancel_rate': wx.groupby('precip_bin', observed=True)['cancelled'].mean(),
    }).reset_index()
    print(summary.to_string(index=False)) 
    
    # Plot
    fig, ax = plt.subplots(figsize=(10, 5))
    x = np.arange(len(summary))
    ax.bar(x - 0.2, summary['delay_rate'], width=0.4,
           label='Delay rate (≥15 min, flown flights)', color='steelblue')
    ax.bar(x + 0.2, summary['cancel_rate'], width=0.4,
           label='Cancellation rate (all flights)', color='darkorange')
    ax.set_xticks(x)
    ax.set_xticklabels(summary['precip_bin'], rotation=15, ha='right')
    ax.set_ylabel('Rate')
    ax.set_xlabel('Precipitation at origin airport during scheduled departure hour')
    ax.set_title(
        'Delay and cancellation rates by precipitation\n'
        f'(matched weather: {matched:,} of {total:,} flights = {match_pct:.1f}%)',
        fontsize=11,
    )
    ax.legend()
    plt.tight_layout()

    (RESULTS / 'figures').mkdir(parents=True, exist_ok=True)
    (RESULTS / 'tables').mkdir(parents=True, exist_ok=True)
    fig.savefig(RESULTS / 'figures' / 'delay_cancel_by_precipitation.png', dpi=200)
    summary.to_csv(RESULTS / 'tables' / 'rates_by_precipitation.csv', index=False)
    print('saved results/figures/delay_cancel_by_precipitation.png')


if __name__ == '__main__':
    main()
