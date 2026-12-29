"""Fetch Metro Vancouver 30-day means and validate complete transfer for both mean archives."""
from concurrent.futures import ThreadPoolExecutor
from datetime import date, datetime, timezone
from hashlib import sha256
import json
import math
import re
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from acquire import TRANSIENT_HTTP, fetch
from refresh import write

ROOT = Path(__file__).resolve().parents[1]
SERVER = 'https://gis.metrovancouver.org/arcgis/rest/services/'
HISTORY = SERVER + 'Historical_Data/FeatureServer/0'
SITES = SERVER + 'Beach_Site_Area/FeatureServer/0'
PROGRAM = 'https://metrovancouver.org/services/liquid-waste/beaches-and-recreational-water-quality-monitoring'
ADVISORIES = 'https://www.vch.ca/en/service/public-beach-water-quality'
FRASER = 'https://www.fraserhealth.ca/health-topics-a-to-z/recreational-water/beach-conditions'
LICENCE = 'https://open-data-portal-metrovancouver.hub.arcgis.com/pages/Open%20Government%20Licence'
NOTICES = {'Vancouver Coastal Health':ADVISORIES, 'Fraser Health':FRASER}


def query(layer, *, read=None, **params):
    url = layer + '/query?' + urlencode(dict(f='json', returnGeometry='false', **params))
    data = json.loads((read or fetch)(url))
    if 'error' in data:
        raise ValueError(f'ArcGIS query failed on {layer}: {data["error"]}')
    return data


def retrieve(*, read=None):
    labels = query(SITES,read=read,where='1=1',outFields='BeachName,HealthAuthority,Municipality,DataTag')
    if labels.get('exceededTransferLimit'):
        raise ValueError('Incomplete Metro site list')
    inventory = query(HISTORY,read=read,where='1=1',returnIdsOnly='true')
    ids = inventory['objectIds']
    if (inventory.get('exceededTransferLimit') or not isinstance(ids, list) or not ids
            or any(type(i) is not int for i in ids) or len(ids) != len(set(ids))):
        raise ValueError('Incomplete Metro Vancouver identifier inventory')
    ids.sort()
    def page(i):
        rows = query(HISTORY,read=read,where='1=1',resultOffset=i,resultRecordCount=1000,
                     orderByFields='OBJECTID ASC',outFields='OBJECTID,pi_tag,PI_TIMESTAMP,PI_VALUE,PI_STATUS')['features']
        if [r['attributes']['OBJECTID'] for r in rows] != ids[i:i+1000]:
            raise ValueError('Incomplete Metro Vancouver date history')
        return [r['attributes'] for r in rows]
    with ThreadPoolExecutor(3) as pool:
        history = [r for batch in pool.map(page,range(0,len(ids),1000)) for r in batch]
    return [x['attributes'] for x in labels['features']], history


def decode(config, labels, history):
    groups = {}
    for s in config:
        tag = s['tag']
        if not re.fullmatch(r'LIMS\.GMEAN30\.[A-Z0-9-]+\.ECOLI', tag) or tag in groups:
            raise ValueError('Invalid or duplicate Metro Vancouver tag')
        names = [(x['BeachName'],x['Municipality'],x['HealthAuthority']) for x in labels if x['DataTag']==tag]
        if names != [(s['name'],s['city'],s['authority'])] or s['authority'] not in NOTICES:
            raise ValueError(f'Upstream identity changed for {tag}')
        groups[tag] = {}
    for r in history:
        tag, value = r['pi_tag'], r['PI_VALUE']
        if tag not in groups or value is None or r['PI_STATUS'] not in (None,'','Good',0):
            continue
        if not math.isfinite(value) or value < 0:
            raise ValueError('Invalid reported geometric mean')
        day = datetime.fromtimestamp(r['PI_TIMESTAMP']/1000, timezone.utc).date().isoformat()
        if day in groups[tag] and groups[tag][day] != value:
            raise ValueError(f'Conflicting published means on {day}')
        groups[tag][day] = value
    if not groups or not all(groups.values()):
        raise ValueError('Empty Metro Vancouver series')
    return [dict(s,rows=sorted(groups[s['tag']].items())) for s in config]


def retain(filename, sites):
    previous = ROOT/'web/data'/filename
    fresh = {s['slug']:{d for d,v in s['rows'] if v is not None} for s in sites}
    if len(fresh)!=len(sites):
        raise ValueError('Duplicate beach URL')
    if previous.is_file():
        for s in json.loads(previous.read_text())['sites']:
            old = {d for d,v in s['rows'] if v is not None}
            if old - fresh.get(s['slug'],set()):
                raise ValueError(f'Unexpected loss of history for {s["slug"]}')


def collect_metro(dest, checked):
    items = decode(json.loads((ROOT/'metro-sites.json').read_text()), *retrieve())
    retain('metro-vancouver.json',items)
    write(dest/'metro-vancouver.json',dict(checked=checked,sites=items))


def verified_archive(payload, status, config):
    """Verify the saved file before using it in a later publication."""
    archive = json.loads(payload)
    checked = archive['checked']
    if any(key.startswith('metro_') for key in status):
        if (type(status.get('metro_retained')) is not bool or not status.get('metro_sha256')
                or 'metro_checked_at' not in status or status['metro_retained'] != ('metro_error' in status)
                or (not status['metro_retained'] and checked < status['checked_at'])):
            raise ValueError('Inconsistent Metro Vancouver status')
    if (not re.fullmatch(r'\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ', checked)
            or datetime.fromisoformat(checked) > datetime.now(timezone.utc)
            or checked != status.get('metro_checked_at', status['checked_at'])):
        raise ValueError('Metro Vancouver check date disagrees with the saved status')
    if 'metro_sha256' in status and sha256(payload).hexdigest() != status['metro_sha256']:
        raise ValueError('Metro Vancouver archive differs from its saved checksum')
    sites = archive['sites']
    if not sites or [{k:v for k,v in site.items() if k != 'rows'} for site in sites] != config:
        raise ValueError('Metro Vancouver archive does not match configured sites')
    if len({s['tag'] for s in sites}) != len(sites) or len({s['slug'] for s in sites}) != len(sites):
        raise ValueError('Duplicate Metro Vancouver site')
    for site in sites:
        if not site['rows'] or site['authority'] not in NOTICES:
            raise ValueError('Invalid saved Metro Vancouver site')
        previous = ''
        for day, value in site['rows']:
            if (date.fromisoformat(day).isoformat() != day or not previous < day <= checked[:10]
                    or type(value) not in (float, int) or not math.isfinite(value) or value < 0):
                raise ValueError('Invalid saved Metro Vancouver reading')
            previous = day
    return archive


def stage_metro(dest, checked):
    """Only an exhausted transient download can use the verified prior capture."""
    path = dest / 'metro-vancouver.json'
    status = json.loads((dest/'status.json').read_text())
    failure = None
    try:
        collect_metro(dest, checked)
    except (TimeoutError, ConnectionError, URLError) as error:
        if isinstance(error, HTTPError):
            if error.code != 429 and error.code not in TRANSIENT_HTTP:
                raise
            failure = f'HTTP {error.code}'
        elif isinstance(error, URLError) and not isinstance(error.reason, (TimeoutError, ConnectionError)):
            raise
        else:
            failure = 'connection failure or timeout'
    if failure:
        prior = ROOT/'web/data'
        payload = (prior/path.name).read_bytes()
        old = json.loads((prior/'status.json').read_text())
        archive = verified_archive(payload, old, json.loads((ROOT/'metro-sites.json').read_text()))
        if archive['checked'] > checked:
            raise ValueError('Future Metro Vancouver source check')
        path.write_bytes(payload)
        print(f'::warning::Metro Vancouver {failure}. Keeping the archive checked {archive["checked"]}.')
        status['metro_error'] = failure
    else:
        payload = path.read_bytes()
        status.pop('metro_error', None)
    status.update(metro_retained=bool(failure), metro_checked_at=archive['checked'] if failure else checked,
                  metro_sha256=sha256(payload).hexdigest())
    write(dest/'status.json', status)


if __name__ == '__main__':
    stage_metro(ROOT/'web/data',datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ'))
