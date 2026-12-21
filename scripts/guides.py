"""Build dated examples separately from the refreshed municipal samples."""
from html import escape
import json
from pathlib import Path
from urllib.parse import urlencode

REPORTS = json.loads((Path(__file__).resolve().parents[1]/'reports.json').read_text())
LIMITS = escape(json.dumps(REPORTS['limits']))
HEALTH = 'https://www.canada.ca/en/health-canada/services/publications/healthy-living/recreational-water-quality-guidelines-indicators-fecal-contamination.html'
READ = 'reading-beach-samples/'
PLACES = 'beach-reports-by-province/'


def examples(prefix=''):
    links = []
    for key, day, title in REPORTS['examples']:
        query = urlencode(dict(beach=key,year=day[:4],date=day))
        links.append(f'<a href="{prefix}?{escape(query)}#scale">{escape(title)}</a>')
    return '<div class="examples">'+''.join(links)+'</div>'


def saved(rows, name, day, city, index):
    return (f'<div id="scale" data-limits="{LIMITS}" data-saved="{escape(json.dumps(rows))}" '
            f'data-city="{escape(city)}" data-notice="{escape(index["cities"][city]["advisory"])}" data-checked="{escape(index["checked_at"])}" data-beach="{escape(name)}" data-day="{escape(day)}"></div>'
            '<script type="module" src="../../scale.mjs"></script>')


def metro_notice(archive):
    if not archive.get('retained'):
        return ''
    return (f'<p class="note"><strong>Metro Vancouver update unavailable.</strong> '
            f'Showing the archive last checked {escape(archive["checked"][:10])}.</p>')


def coverage(index, coastal, prefix, ottawa=None):
    import metro, ottawa as oph
    cards = []
    home = '' if prefix=='results/' else '../../'
    base = '' if prefix=='results/' else '../'

    def card(city, latest, summary, url, action, notices):
        return (f'<li><strong><a href="{escape(url)}">{escape(city)} <span aria-hidden="true">→</span></a></strong>'
                f'<span class="last-date">Latest result · {escape(latest)}</span>{summary}'
                f'<span class="collection-action">{action}</span><span class="notices">{notices}</span></li>')

    for city,info in index['cities'].items():
        # Open a real station in the selected city, even when visiting from the province guide.
        samples = [(b['last_reported'],key) for key,b in index['beaches'].items()
                   if b['city']==city and b['last_reported']]
        latest = max((day for day,_ in samples),default='No result')
        preferred = {'Toronto':'toronto-marie-curtis-park-east-beach','Halifax':'halifax-chocolate-lake-beach'}.get(city)
        key = preferred if any(k==preferred for _,k in samples) else max(samples,default=(None,None))[1]
        url = home+'?'+urlencode({'beach':key})+'#stations' if key else prefix
        cards.append(card(city,latest,f'{info["named_beaches"]} named beaches · station samples',
                          url,'Choose a station' if key else 'Browse histories',
                          f'<a href="{escape(info["advisory"])}">{escape(city)} notices ↗</a>'))
    latest = max(s['rows'][-1][0] for s in coastal['sites'])
    cards.append(card('Metro Vancouver',latest,f'{len(coastal["sites"])} sites · 30-day means',
                      base+'#metro','Browse sites',
                      f'Notices from <a href="{metro.ADVISORIES}">VCH</a> and <a href="{metro.FRASER}">Fraser Health</a>'))
    if ottawa:
        latest = max(d for s in ottawa['sites'] for d,v in s['rows'] if v is not None)
        cards.append(card('Ottawa',latest,f'{len(ottawa["sites"])} sites · sampling-day means',
                          base+'#ottawa','Browse sites',f'<a href="{oph.NOTICES}">Ottawa notices ↗</a>'))
    return '<ul class="cards coverage">'+''.join(cards)+'</ul>'+metro_notice(coastal)


def reading_guide(index, data):
    key,day,_ = REPORTS['examples'][0]
    beach = index['beaches'][key]
    hrm = index['cities']['Halifax']
    rows = [r for r in json.loads((data/key/(day[:4]+'.json')).read_text()) if r[0]==day]
    if sorted((r[1],r[4]) for r in rows if r[1] in ('CAMPBELL A','CAMPBELL B')) != [('CAMPBELL A','54'),('CAMPBELL B','42')]:
        raise ValueError('Check the Campbell Point worked example against the new edition')
    return ('What does an E. coli beach reading mean?',
            'Read a Halifax beach test of 54 CFU/100 mL, compare five stations and learn why a swimming notice also depends on other evidence.',
            f"""<article class="guide"><a href="../../">Beach Sheet</a><h1>What does an E. coli reading of 54 mean?</h1>
<p class="lead">At Campbell Point Beach on July 25, 2024, station A measured 54 and station B measured 42.
Both were below the single-sample reference of 235 that Halifax used that summer. The smaller number means fewer colony-forming units in the same volume of water.</p>
{saved(rows,beach['name'],day,beach['city'],index)}
<p><a href="{escape(hrm['source'])}">Halifax sampling records</a> · <a href="{escape(hrm['advisory'])}#water-testing">Local guidance and beach notices</a></p>
<h2>What is being counted?</h2>
<p>CFU/100 mL means colony-forming units per 100 millilitres, two fifths of a 250 mL cup.
The lab counts colonies that grow under test conditions. E. coli and enterococci are clues to possible fecal contamination. Higher levels generally raise concern. A count cannot give the percentage chance of getting sick.</p>
<h2>Why are there two different limits?</h2>
<p>For fresh water E. coli, Halifax compares each sample with 235 and the geometric mean of five samples with 126.
For enterococci at marine and brackish beaches, the corresponding numbers are 70 and 35. All four are in CFU/100 mL.
A geometric mean combines the readings by multiplying them and taking the fifth root for five positive samples. It gives a single spike less weight than the ordinary average.</p>
<p>Our station charts use <a href="{HEALTH}">Health Canada’s single-sample beach action values</a> as fixed references across years.
Halifax adopted the updated guidance in 2024. Toronto makes its own posting decisions. A mark above the line flags a reading worth checking. A mark below it cannot clear a beach for swimming.
Rain, pollution events and algae can change conditions. Follow current local notices and posted signs.</p>
<h2>Try another sample</h2>{examples('../../')}
<p>ND means the lab did not detect a result. A limit describes how small a result the method can report.
A value written &gt;500 is somewhere above 500. These and missing readings keep their original labels and have no exact bar.</p>
<h2>Why does Vancouver look different?</h2><p><a href="../kitsilano-beach-water-quality/">Kitsilano</a> reports a rolling 30-day geometric mean in MPN/100 mL.
MPN is a statistical estimate called the most probable number. Compare those means within that series.</p>
<p><a href="../{PLACES}">Find reports by province</a></p></article>""")


def provincial_guide(index, coastal, ottawa):
    nb = []
    for site in REPORTS['new_brunswick']:
        base = 'https://beaches.gnb.ca/en/SamplingLocation/'
        number = int(site['id'])
        name = escape(site['name'])
        rows = ''.join('<tr>'+''.join('<td>'+escape(v)+'</td>' for v in day)+'</tr>' for day in site['days'])
        nb.append(f"""<h3>{name}</h3><div class="tablewrap"><table>
<caption>{escape(site['indicator'])} · MPN/100 mL · five sampling positions</caption>
<thead><tr><th>Collected</th><th>1</th><th>2</th><th>3</th><th>4</th><th>5</th></tr></thead><tbody>{rows}</tbody></table></div>
<p><a href="{base}Details/{number}">{name} notices</a> · <a href="{base}Samples/{number}">Search provincial history by date</a></p>""")
    return ('Canadian beach water reports by province',
            'Check the newest archived beach results in Nova Scotia, Ontario and BC. Read New Brunswick and Manitoba examples and find Quebec and Saskatchewan reports.',
            f"""<article class="guide"><a href="../../">Beach Sheet</a><h1>How recent is the beach data?</h1>
<p class="lead">The dates below are the last reported values anywhere in each local collection. Individual beaches may stop earlier. For swimming today, follow the authority’s latest advice and signs on site.</p>
{coverage(index,coastal,'../',ottawa)}
<div class="examples"><a href="#nb">New Brunswick samples</a><a href="#mb">Manitoba conditions</a><a href="#more">Quebec and Saskatchewan</a></div>
<h2>Ontario, Nova Scotia and British Columbia</h2>
<p>The weekly archive check looks for new station records in Toronto and Halifax plus sampling-day means in Ottawa and rolling means in Metro Vancouver. A source check can succeed even when the latest measurement is several seasons old. Toronto sometimes includes later rows with no result.</p>
<p>Halifax’s <a href="{escape(index['cities']['Halifax']['source'])}">open station table</a> can lag behind its seasonal monitoring.
The <a href="{escape(index['cities']['Halifax']['advisory'])}#water-testing">municipal beach page</a> publishes seasonal status updates and readings when guidelines are exceeded. Those notices give a partial picture, so we keep them separate from the archive.</p>
<p><a href="../">Browse beach histories</a> · <a href="https://www.vch.ca/en/service/public-beach-water-quality">Vancouver Coastal Health notices</a></p>
<h2 id="nb">New Brunswick · three beaches in 2026</h2>
<p>These selected provincial reports are fixed examples. Open each history to explore more dates. Collection and advisory dates may differ.
MPN is the estimated most probable number per 100 millilitres. At Parlee, &lt;10 means the result was below 10. The precise number is unknown.</p>
{''.join(nb)}
<p><a href="https://beaches.gnb.ca/en/SamplingLocation/Index">All monitored New Brunswick provincial park beaches</a></p>
<h2 id="mb">Manitoba · how fast can a result change?</h2>
<p>At Patricia Beach on Lake Winnipeg, E. coli exceeded Manitoba’s objective on September 1, 2026. By September 3 it was below the objective again. At St. Malo Beach the province reported exceedances on both dates.</p>
<p>Manitoba Environment and Climate Change reported these examples in its September 4, 2026 bulletin. The <a href="https://www.gov.mb.ca/sd/pubs/water/lakes-beaches-rivers/beach_update.pdf">weekly bulletin (PDF)</a> changes with the season.
<a href="https://www.gov.mb.ca/sd/water/lakes-beaches-rivers/beache_info.html">Find provincial results and advisories</a>.</p>
<h2 id="more">More official beach finders</h2>
<ul><li><a href="https://plages-app.appli.environnement.gouv.qc.ca/">Quebec · Environnement-Plage</a> lets you look up participating beaches and their ratings in French.</li>
<li><a href="https://www.saskatchewan.ca/Residents/Environment-Public-Health-and-Safety/Environmental-Health/Healthy-Beach-Program">Saskatchewan · Healthy Beaches</a> publishes a provincial map and monitoring information.</li></ul>
<p>These provincial tools open on their own websites. Only the four local collections above are refreshed here. The examples were reviewed December 4, 2026.</p>
<p><a href="../{READ}">How to read bacteria counts</a></p></article>""")
