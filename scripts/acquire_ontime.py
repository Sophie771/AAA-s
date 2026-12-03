from common import RAW, fetch_verified, load_config

def main():
    config = load_config()
    year = config['study']['year']
    template = config['sources']['ontime']['url_template']

    for month in config['study']['months']:
        url = template.format(year = year, month = month)
        dest = RAW / 'ontime' / f'ontime_{year}_{month:02d}.zip'
        fetch_verified(url, dest)

if __name__ == '__main__':
    main()