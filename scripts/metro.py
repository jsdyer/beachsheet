"""Fetch Metro Vancouver's published 30-day means for configured VCH beach series."""
from datetime import datetime, timezone
from html import escape
import json
import math
import re
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

ROOT = Path(__file__).resolve().parents[1]
SERVER = 'https://gis.metrovancouver.org/arcgis/rest/services/'
HISTORY = SERVER + 'Historical_Data/FeatureServer/0'
SITES = SERVER + 'Beach_Site_Area/FeatureServer/0'
PROGRAM = 'https://metrovancouver.org/services/liquid-waste/beaches-and-recreational-water-quality-monitoring'
ADVISORIES = 'https://www.vch.ca/en/service/public-beach-water-quality'
LICENCE = 'https://open-data-portal-metrovancouver.hub.arcgis.com/pages/Open%20Government%20Licence'
UNITS = 'MPN/100 mL'


def query(layer, **params):
    url = layer + '/query?' + urlencode(dict(f='json', returnGeometry='false', **params))
    with urlopen(url, timeout=90) as res:
        data = json.load(res)
    if 'error' in data:
        raise ValueError(f'ArcGIS query failed on {layer}: {data["error"]}')
    return data


def series(source):
    tag = source['tag']
    if not re.fullmatch(r'LIMS\.GMEAN30\.[A-Z0-9-]+\.ECOLI', tag):
        raise ValueError('Invalid 30-day E. coli data tag')
    labels = query(SITES, where=f"DataTag='{tag}'", outFields='BeachName,HealthAuthority')['features']
    if len(labels) != 1 or labels[0]['attributes'] != {'BeachName':source['name'], 'HealthAuthority':'Vancouver Coastal Health'}:
        raise ValueError(f'Upstream name or health authority changed for {tag}')
    ids = sorted(query(HISTORY, where=f"pi_tag='{tag}'", returnIdsOnly='true')['objectIds'])
    by_date = {}
    for i in range(0, len(ids), 250):
        batch = ids[i:i+250]
        rows = query(HISTORY, where=f"pi_tag='{tag}'",resultOffset=i,resultRecordCount=len(batch),
                     orderByFields='OBJECTID ASC',outFields='OBJECTID,pi_tag,PI_TIMESTAMP,PI_VALUE,PI_STATUS')['features']
        if {r['attributes']['OBJECTID'] for r in rows} != set(batch):
            raise ValueError(f'Incomplete historical series {tag}')
        for row in rows:
            r = row['attributes']
            if r['pi_tag'] != tag:
                raise ValueError('Unexpected data tag')
            value = r['PI_VALUE']
            if value is None or r['PI_STATUS'] not in (None,'','Good',0):
                continue
            if not math.isfinite(value) or value < 0:
                raise ValueError('Invalid reported geometric mean')
            day = datetime.fromtimestamp(r['PI_TIMESTAMP']/1000, timezone.utc).date().isoformat()
            if day in by_date and by_date[day] != value:
                raise ValueError(f'Conflicting published means on {day}')
            by_date[day] = value
    if not by_date:
        raise ValueError(f'Empty historical series {tag}')
    return dict(source, rows=sorted(by_date.items()))


def collect_metro(dest, checked):
    items = [series(s) for s in json.loads((ROOT/'metro-sites.json').read_text())]
    previous = ROOT/'web/data/metro-vancouver.json'
    if previous.is_file():
        history = {s['tag']:s['rows'] for s in json.loads(previous.read_text())['sites']}
        for site in items:
            old = history.get(site['tag'], [])
            rows = site['rows']
            if old and (rows[0][0] > old[0][0] or rows[-1][0] < old[-1][0] or len(rows) < .9 * len(old)):
                raise ValueError(f'Unexpected loss of history for {site["tag"]}')
    (dest/'metro-vancouver.json').write_text(json.dumps(dict(checked=checked, sites=items),separators=(',',':'))+'\n')


def listings(data, prefix):
    return '<ul>'+''.join(f'<li><a href="{prefix}{escape(s["slug"])}/">{escape(s["name"])} 30-day E. coli history</a></li>' for s in data['sites'])+'</ul>'


def result(site, checked):
    name = escape(site['name'])
    rows = site['rows']
    title = name+' 30-day E. coli water quality history'
    description = f'Metro Vancouver reported {len(rows):,} dated geometric means for {name} from {rows[0][0]} to {rows[-1][0]}.'
    # Historical VCH geometric-mean reference, separate from individual stations.
    ref = 200
    value = rows[-1][1]
    end = max(250, value*1.1)
    position = 'above' if value > ref else 'at' if value == ref else 'below'
    body = (f'<h1>{title}</h1><p class="lead">{description}</p><aside><a href="{ADVISORIES}">Check Vancouver Coastal Health for current beach notices</a>.</aside>'
            f'<section><h2>Latest published mean</h2><p><strong>{rows[-1][1]:,.1f} {UNITS}</strong> on {rows[-1][0]}. Metro Vancouver combines samples over the preceding 30 days. Each date below is a calculation date. Consecutive dates may use some of the same samples.</p>'
            f'<figure class="panel" style="--line-at:{100*ref/end}%"><figcaption>{name} · {rows[-1][0]}</figcaption>'
            f'<p>30-day E. coli mean · {UNITS}</p><div class="reading"><span class="station">From zero</span>'
            f'<span class="track" aria-hidden="true"><span class="bar{" high" if value>ref else ""}" style="width:{100*value/end}%"></span></span>'
            f'<strong class="value">{value:,.1f}</strong></div><p class="verdict">This mean was {position} the reference line of {ref}.</p>'
            f'<p>The line uses the <a href="https://www.vch.ca/en/media/7206">Vancouver Coastal Health geometric mean reference (PDF)</a> '
            'for historical context. Check local notices for current conditions.</p></figure>'
            '<p><a href="../reading-beach-samples/">How does this differ from a single sample?</a></p>'
            f'<p>MPN means most probable number. Compare dates within this beach series. Toronto and Halifax publish individual measurements with their own units.</p></section>'
            f'<section><h2>Results by year</h2><p>Open a year to see every published value. An absent date has no reported result in this series.</p>')
    for year in sorted({d[:4] for d,v in rows},reverse=True):
        current = [(d,v) for d,v in reversed(rows) if d.startswith(year)]
        body += f'<details{" open" if year == rows[-1][0][:4] else ""}><summary>{year} · {len(current)} calculated means</summary><table><thead><tr><th>Date calculated</th><th>E. coli ({UNITS})</th></tr></thead><tbody>'
        body += ''.join(f'<tr><td>{d}</td><td>{v:,.1f}</td></tr>' for d,v in current)+'</tbody></table></details>'
    body += (f'</section><section><h2>Source and coverage</h2><p>Metro Vancouver, <a href="{PROGRAM}">beach monitoring program</a>. '
             f'<a href="{HISTORY}">Historical data</a>, series <code>{escape(site["tag"])}</code>. Source checked {escape(checked[:10])}. '
             f'<a href="{LICENCE}">Metro Vancouver Open Data Licence</a>.</p><p><a href="../">Other beach histories</a> · '
             '<a href="/ask/#beach-samples">How do I read a beach water result?</a></p></section>')
    return title, description, body


if __name__ == '__main__':
    collect_metro(ROOT/'web/data',datetime.now(timezone.utc).date().isoformat())
