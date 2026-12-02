from pathlib import Path
import yaml
import hashlib

ROOT = Path(__file__).resolve().parents[1]
def load_config(): 
    with open(ROOT / 'config.yaml') as f:
        return yaml.safe_load(f)

if __name__ == '__main__':
    print(ROOT)
    print(load_config()['study'])

def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1024*1024), b''):
            h.update(chunk)
    return h.hexdigest()

if __name__ == '__main__': 
    print(ROOT)
    print(load_config()['study'])
    print(sha256(ROOT / 'README.md'))
 