from common import RAW, fetch_verified, load_config


def main(): 
    config = load_config()
    url = config['sources']['fares']['url']
    fetch_verified(url, RAW/ 'fares' / 'aff_average_fare_by_carrier.csv')

if __name__ == '__main__': 
    main()
