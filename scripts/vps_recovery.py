"""Reconcile a full Metro Vancouver read with an unchanged or longer history."""
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
from urllib.request import HTTPRedirectHandler, Request, build_opener

import metro

ROOT = Path(__file__).resolve().parents[1]
TAIL = 32


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def read(url):
    if not url.startswith((metro.HISTORY + '/query?', metro.SITES + '/query?')):
        raise ValueError('Unexpected Metro Vancouver layer')
    request = Request(url, headers={'User-Agent':'Beach Sheet public sample archive (+https://coolcode.ca/beachsheet/)'})
    with build_opener(NoRedirect()).open(request, timeout=24) as response:
        if response.status != 200 or response.url != url or response.headers.get('Content-Range'):
            raise ValueError('Expected a complete Metro Vancouver response')
        body = response.read(8_000_001)
        size = response.headers.get('Content-Length')
        if not 0 < len(body) <= 8_000_000 or (size is not None and int(size) != len(body)):
            raise ValueError('Incomplete Metro Vancouver query')
        return body


def digest(sites):
    canonical = json.dumps(sites, sort_keys=True, separators=(',', ':'), allow_nan=False)
    return sha256(canonical.encode()).hexdigest()


def proof(sites):
    # The full archive is larger than a dispatch input. A short tail can
    # extend each series. The digest always covers every row and site field.
    return {'digest':digest(sites), 'series':{s['slug']:[len(s['rows']), s['rows'][-TAIL:]] for s in sites}}


def collect():
    config = json.loads((ROOT / 'metro-sites.json').read_text())
    return proof(metro.decode(config, *metro.retrieve(read=read)))


def reconcile(sites, evidence):
    if (not isinstance(evidence, dict) or set(evidence) != {'digest','series'}
            or not isinstance(evidence['series'], dict)
            or set(evidence['series']) != {s['slug'] for s in sites}):
        raise ValueError('Metro Vancouver site list changed')
    updated = []
    for site in sites:
        item = evidence['series'][site['slug']]
        if not isinstance(item, list) or len(item) != 2:
            raise ValueError('Invalid series evidence')
        count, tail = item
        prior = site['rows']
        if (type(count) is not int or not isinstance(tail, list) or len(tail) != min(TAIL, count)
                or not len(prior) <= count <= len(prior) + len(tail)):
            raise ValueError('Incomplete Metro Vancouver series')
        rows = prior[:count-len(tail)] + tail
        if rows[:len(prior)] != prior:
            raise ValueError('Review changed Metro Vancouver history')
        updated.append(dict(site, rows=rows))
    if digest(updated) != evidence['digest']:
        raise ValueError('Metro Vancouver history did not match the full published series')
    return updated


def apply(evidence, checked_at):
    at = datetime.strptime(checked_at, '%Y-%m-%dT%H:%M:%SZ').replace(tzinfo=timezone.utc)
    now = datetime.now(timezone.utc)
    if at.strftime('%Y-%m-%dT%H:%M:%SZ') != checked_at or not now - timedelta(minutes=90) <= at <= now:
        raise ValueError('Receipt expired or dated in the future')
    data = ROOT / 'web/data'
    status = json.loads((data/'status.json').read_text())
    config = json.loads((ROOT/'metro-sites.json').read_text())
    path = data/'metro-vancouver.json'
    old = metro.verified_archive(path.read_bytes(), status, config)
    if status.get('metro_retained') is not True or checked_at <= max(status['checked_at'], old['checked']):
        raise ValueError('No older retained Metro Vancouver archive to replace')
    sites = reconcile(old['sites'], evidence)
    raw = (json.dumps(dict(checked=checked_at, sites=sites), ensure_ascii=False,
                      separators=(',', ':'), allow_nan=False) + '\n').encode('utf-8')
    status.update(metro_checked_at=checked_at, metro_retained=False, metro_sha256=sha256(raw).hexdigest())
    del status['metro_error']
    metro.verified_archive(raw, status, config)
    path.write_bytes(raw)
    metro.write(data/'status.json', status)
