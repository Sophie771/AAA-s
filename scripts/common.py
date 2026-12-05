from pathlib import Path
import yaml
import hashlib
import requests
import zipfile 
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT/ 'data' / 'raw'
INTERIM = ROOT / 'data' / 'interim'
PROCESSED = ROOT / 'data' / 'processed'
RESULTS = ROOT / 'results'
REPORTS = ROOT / 'reports'
CHECKSUMS = RAW / 'checksums.sha256'
def load_config(): 
    with open(ROOT / 'config.yaml') as f:
        return yaml.safe_load(f)

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

def download(url, dest): 
    dest.parent.mkdir(parents=True, exist_ok=True)
    response = requests.get(url, timeout=120, headers={'User-Agent': 'IS477 course project (acafemic use)'})
    response.raise_for_status()
    dest.write_bytes(response.content)
    print(f'downloaded {dest.name} ({len(response.content):,} bytes)')

def read_checksums():
    sums = {}
    if CHECKSUMS.exists():
        for line in CHECKSUMS.read_text().splitlines():
            fingerprint, name = line.split(maxsplit = 1)
            sums[name] = fingerprint
    return sums

def save_checksum(path, fingerprint): 
    sums = read_checksums()
    sums[path.relative_to(ROOT).as_posix()] = fingerprint
    lines = [f'{fp}  {name}' for name, fp in sorted(sums.items())]
    CHECKSUMS.write_text('\n'.join(lines) + '\n')

def fetch_verified(url, dest): 
    name = dest.relative_to(ROOT).as_posix()
    expected = read_checksums().get(name)

    if dest.exists() and expected == sha256(dest):
        print(f'verified {name} (already here, fingerprint matches)')
        return 

    if dest.exists() and expected is None: 
        save_checksum(dest, sha256(dest))
        print(f'recorded fingerprint for {name} (file already here)')
        return

    download(url, dest)
    actual = sha256(dest)
    if expected is None: 
        save_checksum(dest, actual)
        print(f'recorded fingerprint for {name}')
    elif actual != expected: 
        raise SystemExit(f'STOP: fingerprint mismatch for {name}. The source data change')
    else: 
        print(f'verified {name}')

def ontime_files(config):
    year = config['study']['year']
    return [RAW / 'ontime' / f'ontime_{year}_{m:02d}.zip' for m in config['study']['months']]

def read_ontime(path, columns):
    with zipfile.ZipFile(path) as z:
        csv_name = [n for n in z.namelist() if n.endswith('.csv')][0]
        with z.open(csv_name) as f:
            return pd.read_csv(f, usecols = columns, low_memory=False)


if __name__ == '__main__': 
    print(ROOT)
    print(load_config()['study'])
    print(sha256(ROOT / 'README.md'))

