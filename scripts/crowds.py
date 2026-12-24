"""Rebuild the pinned study from the original download after reviewing the release."""
from pathlib import Path
import csv
import hashlib
import io
import json
import sys
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
CONFIG = json.loads(Path(__file__).with_suffix('.json').read_text(encoding='utf8'))


def parse(data):
    for i, r in enumerate(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))), 2):
        n = int(r['Count'].replace(',', ''))
        if n < 0 or not r['Beach'].strip():
            raise ValueError('Invalid beach count')
        yield dict(row=i, beach=r['Beach'], year=int(r['Year']), count=n)

def validate(rows, expected):
    keys = {(r['year'], r['beach']) for r in rows}
    if len(rows) != expected or len(keys) != expected:
        raise ValueError('Incomplete or duplicate records')

def build(data, config=CONFIG):
    if hashlib.sha256(data).hexdigest() != config['sha256']:
        raise ValueError('Source changed. Review before pinning a new release.')
    rows = list(parse(data))
    validate(rows, config['expected'])
    return dict(**config, rows=rows)


if __name__ == '__main__':
    if len(sys.argv) > 1:
        raw = Path(sys.argv[1]).read_bytes()
    else:
        request = urllib.request.Request(CONFIG['file'], headers={'User-Agent': 'CoolCode.ca data review'})
        with urllib.request.urlopen(request, timeout=120) as response:
            raw = response.read()
    archive = build(raw)
    target = ROOT / 'web' / ('crowds-' + archive['captured'] + '.json')
    out = json.dumps(archive, separators=(',', ':'), ensure_ascii=False, allow_nan=False) + '\n'
    if target.exists() and json.loads(target.read_text(encoding='utf-8'))['sha256'] != archive['sha256']:
        raise ValueError('Keep prior captures. Choose a new date.')
    target.write_text(out, encoding='utf-8')
