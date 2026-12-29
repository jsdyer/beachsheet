"""Render beach means alongside, and separately from, individual station readings."""
from collections import defaultdict
from html import escape as e
from urllib.parse import urlencode
import metro
import ottawa
from guides import REPORTS, metro_notice

COMPARE = 'compare-beaches/'
NOTICES = {**metro.NOTICES,'Ottawa Public Health':ottawa.NOTICES}
SOURCES = {'metro':metro.HISTORY,'ottawa':ottawa.SOURCE}
REGIONS = {'metro':'Metro Vancouver', 'ottawa':'Ottawa'}
NOTES = {
    'metro':'Each date combines samples from the preceding 30 days. Nearby dates can reuse many of the same samples. MPN means most probable number. Some sites, including False Creek, are monitored for recreational use and may have no designated swimming area.',
    'ottawa':'Each result combines samples taken at that beach on that day. Ottawa usually takes five. The city switched from daily to weekly sampling in 2025 and can take extra samples. Its published reporting scale tops out at 1,000. A missing value means no number was available.'
}


def key(site):
    return site['slug'].removesuffix('-water-quality')


def numbers(site):
    return [(d,v) for d,v in site['rows'] if v is not None]


def measure(is_bc):
    return ('MPN/100 mL', '30-day') if is_bc else ('per 100 mL', 'sampling-day')


def pairs(prefix=''):
    links = []
    for region,a,b,day,label in REPORTS['pairs']:
        query = urlencode(dict(region=region,a=a,b=b,year=day[:4],date=day))
        links.append(f'<a href="{prefix}{COMPARE}?{e(query)}">{e(label)}</a>')
    return '<div class="examples">'+''.join(links)+'</div>'


def listings(archives,prefix):
    parts = []
    for region,data in archives.items():
        groups = defaultdict(list)
        for s in data['sites']:
            groups[s['city']].append(s)
        note = 'sampling-day means' if region=='ottawa' else 'rolling 30-day means'
        parts.append(f'<section id="{region}"><h2>{REGIONS[region]} · {note}</h2><p>{NOTES[region]}</p>')
        if region == 'metro':
            parts.append(metro_notice(data))
        for city,sites in sorted(groups.items()):
            if region=='metro':
                parts.append(f'<h3>{e(city)}</h3>')
            parts.append('<ul class="cards">')
            for s in sites:
                vals = numbers(s)
                parts.append(f'<li><a href="{prefix}{e(s["slug"])}/">{e(s["name"])}</a>'
                             f'<span>{len(vals):,} means · {vals[0][0]} to {vals[-1][0]}</span></li>')
            parts.append('</ul>')
        parts.append('</section>')
    return '<div id="coast">'+''.join(parts)+'</div>'


def result(site,region,data):
    name,authority = e(site['name']),site['authority']
    vals = numbers(site)
    day,value = vals[-1]
    is_bc = region=='metro'
    unit, method = measure(is_bc)
    title = f'{name} {method} E. coli water quality history'
    desc = f'{site["city"]} · {len(vals):,} reported geometric means from {vals[0][0]} to {day}.'
    ref_url = 'https://www.vch.ca/en/media/7206' if authority=='Vancouver Coastal Health' else NOTICES[authority]
    high = 'above' if value>200 else 'at' if value==200 else 'below'
    end = max(250, value*1.1)
    query = urlencode(dict(region=region,a=key(site),year=day[:4],date=day))
    body = (f'<article class="beach-record"><p class="breadcrumb"><a href="../#{region}">All {REGIONS[region]} histories</a> / {e(site["city"])}</p><h1>{name}</h1>'
            f'<section class="current"><figure class="panel" style="--line-at:{20000/end}%">'
            f'<figcaption>{name} · {day}</figcaption><h2>Latest in archive · {day}</h2>'
            f'<p class="sample-preview">E. coli · <strong class="value">{value:,.1f}</strong> {unit}</p>'
            f'<div class="reading"><span class="station">From zero</span>'
            f'<span class="track" aria-hidden="true"><span class="bar{" high" if value>200 else ""}" style="width:{100*value/end}%"></span></span></div>'
            f'<p class="verdict">This mean was {high} the reference line of 200.</p></figure>'
            f'<aside class="sample-context" data-city="{REGIONS[region]}" data-day="{day}">'
            f'<div><strong>Result date · {day}</strong><span>{method.capitalize()} geometric mean</span>'
            f'<small>Source checked {e(data["checked"][:10])} · Current conditions unknown</small></div>'
            f'<a href="{NOTICES[authority]}">Check {authority} for current beach notices</a></aside>'
            f'{metro_notice(data) if is_bc else ""}'
            '<p>A result alone cannot tell you whether swimming is allowed or safe. Follow posted signs.</p>'
            f'<a class="action" href="../{COMPARE}?{e(query)}">Compare with another site →</a>'
            '<details><summary>How to read this result</summary>'
            f'<p>The <a href="{ref_url}">{authority} geometric mean reference</a> gives context across years.</p>'
            f'<p>{e(desc)}</p><p>{NOTES[region]}</p></details>'
            '<p><a href="../reading-beach-samples/">How does this differ from a single sample?</a></p></section>'
            '<section><h2>Results by year</h2><p>Open a year to see the reported dates. A dash means no numeric result. Values are rounded to one decimal.</p>')
    for year in sorted({d[:4] for d,v in site['rows']},reverse=True):
        rows = [(d,v) for d,v in reversed(site['rows']) if d.startswith(year)]
        body += f'<details{" open" if year == day[:4] else ""}><summary>{year} · {sum(v is not None for d,v in rows)} means</summary><div class="tablewrap"><table><thead><tr><th>{"Calculated" if is_bc else "Sampled"}</th><th>E. coli ({unit})</th></tr></thead><tbody>'
        for d,v in rows:
            val = '—' if v is None else f'{v:,.1f}'
            body += f'<tr id="d{d}"><td>{d}</td><td>{val}</td></tr>'
        body += '</tbody></table></div></details>'
    if is_bc:
        source = (f'<a href="{metro.PROGRAM}">Metro Vancouver monitoring program</a> · '
                  f'<a href="{metro.HISTORY}">Historical data</a>. Filter pi_tag to <code>{e(site["tag"])}</code> and read PI_TIMESTAMP and PI_VALUE. '
                  f'<a href="{metro.LICENCE}">Metro Vancouver Open Data Licence</a>.')
    else:
        source = (f'<a href="{ottawa.SOURCE}">City of Ottawa · Beach Water Sampling</a> · <a href="{ottawa.FILE}">Excel workbook</a>. '
                  f'Use the {e(data["sheet"])} sheet and match Date, Beach and GM E. coli. The workbook also includes historical status labels. '
                  f'<a href="{ottawa.LICENCE}">Open Data Licence – City of Ottawa</a>.')
    body += (f'</section><section><h2>Source and coverage</h2><p>{source} Source checked {e(data["checked"][:10])}.</p>'
             '<p><a href="../">Other beach histories</a> · <a href="/ask/#beach-samples">How do I read a beach water result?</a></p></section>'
             '</article><script type="module" src="../../open-row.mjs"></script>')
    return title,desc,body


def dataset(region,data):
    source = SOURCES[region]
    dates = [d for site in data['sites'] for d,v in numbers(site)]
    return {'@type':'Dataset','@id':source,'url':source,
            'name':REGIONS[region]+' recreational water E. coli means',
            'description':NOTES[region],
            'license':metro.LICENCE if region=='metro' else ottawa.LICENCE,
            'creator':{'@type':'Organization','name':'Metro Vancouver' if region=='metro' else 'City of Ottawa'},
            'temporalCoverage':min(dates)+'/'+max(dates)}


def comparison(archives):
    for region,a,b,day,_ in REPORTS['pairs']:
        by_key = {key(s):dict(numbers(s)) for s in archives[region]['sites']}
        if day not in by_key[a] or day not in by_key[b]:
            raise ValueError(f'Check comparison example {a} and {b} on {day}')
    body = f'''<a href="../">All beach histories</a><h1>Compare two beach histories</h1>
<aside>Historical readings only. Check current notices and posted signs. Some monitored areas have no swimming beach.</aside>
{metro_notice(archives['metro'])}
<section class="explorer" id="means" hidden>
<div class="pair-filters"><label>Collection<select id="region"><option value="metro">Metro Vancouver</option><option value="ottawa">Ottawa</option></select></label>
<label>First site<select id="a"></select></label><label>Second site<select id="b"></select></label><label>Year<select id="year"></select></label></div>
<div id="plot"><h2 id="heading"></h2><div id="comparison-context"></div><div id="legend"></div><div id="graph"></div>
<div class="actions"><label>Date<select id="day"></select></label><button id="gap">Largest difference</button><a id="share">Link to this comparison</a></div>
<p id="difference" role="status"></p></div>
<p id="method"></p><p id="checked"></p><details><summary>Read all dates in a table</summary><div class="tablewrap"><table id="values"></table></div></details>
</section><p id="loading" role="status" hidden>Loading the comparison…</p><noscript>Open either collection below to read each dated series without JavaScript.</noscript>
<p>Pick a date on the chart or look for the largest difference on a day when both reported a result.</p>
{pairs('../')}
<h2>Why keep the collections separate?</h2>
<p>Ottawa combines samples from a single day. Metro Vancouver combines measurements across 30 days. Both use a geometric mean, which limits the influence of an unusually high count. The different time windows make a direct comparison misleading.</p>
<p>Lines join nearby observations to help trace the pattern. Dots mark actual reports. A dash in the table means a value is unavailable. The largest difference uses only dates with two values and compares the original figures before rounding. If dates tie, it shows the latest.</p>
<p><a href="../#metro">Metro Vancouver histories</a> · <a href="../#ottawa">Ottawa histories</a> · <a href="../../">Toronto and Halifax station samples</a></p>
<p>Your browser loads the selected collection from CoolCode. Links include the selected sites, year and date. External source and notice links open the provider’s website.</p>
<script type="module" src="../../compare.mjs"></script>'''
    return 'Compare E. coli at two beaches in Ottawa or Metro Vancouver','Choose a year, follow two beach averages and find the biggest difference on a shared date.',body
