"""Fetch Metro Vancouver 30-day means and validate complete transfer for both mean archives."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
import json
import math
import re
from pathlib import Path
from urllib.parse import urlencode
from acquire import fetch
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


def query(layer, **params):
    url = layer + '/query?' + urlencode(dict(f='json', returnGeometry='false', **params))
    data = json.loads(fetch(url))
    if 'error' in data:
        raise ValueError(f'ArcGIS query failed on {layer}: {data["error"]}')
    return data


def retrieve():
    labels = query(SITES,where='1=1',outFields='BeachName,HealthAuthority,Municipality,DataTag')
    if labels.get('exceededTransferLimit'):
        raise ValueError('Incomplete Metro site list')
    ids = sorted(query(HISTORY,where='1=1',returnIdsOnly='true')['objectIds'])
    def page(i):
        rows = query(HISTORY,where='1=1',resultOffset=i,resultRecordCount=1000,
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


if __name__ == '__main__':
    collect_metro(ROOT/'web/data',datetime.now(timezone.utc).date().isoformat())
