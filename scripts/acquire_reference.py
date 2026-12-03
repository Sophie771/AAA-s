from common import RAW, fetch_verified, load_config


def main(): 
    config = load_config()
    airports_url = config['sources']['airports']['url']
    fetch_verified(airports_url, RAW/ 'reference' / 'ourairports_airports.csv')

    stations_url = config['sources']['isd_history']['url']
    fetch_verified(stations_url, RAW / 'reference' / 'isd_history.csv')

if __name__ == '__main__': 
    main()
