import sys 

from common import REPORTS, ROOT, read_checksums, sha256

def main():
    lines = ['# Raw data integrity check (SHA-256)', '', 
             '| file | status | ', '|---|---|']
    problems = 0
    for name, expected in read_checksums().items():
        path = ROOT / name
        if not path.exists():
            status = 'MISSING'
        elif sha256(path) == expected:
            status = 'OK'
        else: 
            status = 'CHANGED'
        problems += status != 'OK'
        lines.append(f'| `{name}` | {status} |')
        print(f'{status:8} {name}')

    REPORTS.mkdir(parents=True, exist_ok=True)
    (REPORTS / 'raw_checksum_verification.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    if problems:
        sys.exit(f'{problems} raw files failed the integrity check')

if __name__ == '__main__':
    main()