"""Render substantive beach histories and a meaningful default result from the local capture."""
import json
import shutil
import guides
import means
import metro
import montevideo
from html import escape
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET
from search_metadata import add_search_metadata

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://coolcode.ca/beachsheet/"
DEFAULT = "toronto-marie-curtis-park-east-beach"
COMMITMENTS = '<p data-coolcode-commitments class="commitments">No CoolCode account · No ads · <a href="/about/#our-commitments">How CoolCode works</a></p>'


def e(value):
    return escape(str(value), quote=True)


def read(path):
    return json.loads(path.read_text())


def date_rows(rows, day):
    return [r for r in rows if r[0] == day]


def reading(row):
    value, limit = row[4:]
    if value is None:
        return "No result recorded"
    if value == "ND":
        return f"ND (limit {limit})" if limit is not None else "ND"
    return value


def table(rows):
    trs = []
    for row in rows:
        cells = [row[0], row[1], row[2], reading(row), row[3]]
        trs.append("<tr>" + "".join(f"<td>{e(v)}</td>" for v in cells) + "</tr>")
    return ('<div class="tablewrap"><table><thead><tr><th scope="col">Date</th><th scope="col">Station</th>'
            '<th scope="col">Indicator</th><th scope="col">Result</th><th scope="col">Units</th></tr></thead>'
            '<tbody id="samples">' + "".join(trs) + '</tbody></table></div>')


def choices(options, current):
    return "".join(f'<option value="{e(key)}"{" selected" if key == current else ""}>{e(label)}</option>'
                   for key, label in options)


def directory(index, profiles, prefix):
    cards = []
    for p in profiles:
        b = index["beaches"][p["key"]]
        cards.append(f'<li><a href="{prefix}{e(p["path"])}/">{e(b["name"])}</a>'
                     f'<span>{e(b["city"])} · {b["first"][:4]}–{b["last"][:4]} · {b["count"]:,} samples</span></li>')
    return '<ul class="cards">' + "".join(cards) + "</ul>"


def authority(city, s):
    return f'<a href="{e(s["advisory"])}">{e(city)} beach notices ↗</a>'


def sources(index):
    parts = []
    for city,s in index["cities"].items():
        parts.append(f'<li><a href="{e(s["source"])}">{e(s["publisher"])} — {e(s["dataset"])}</a>. '
                     f'{s["count"]:,} sample records dated {s["first"]} through {s["last"]}. '
                     f'<a href="{e(s["license"])}">Source licence</a>.</li>')
    return ('<section><h2>Source and coverage</h2><ul>' + "".join(parts) + '</ul>'
            '<p>CFU means colony-forming units per 100 millilitres. ND is the lab’s non-detect code. '
            'A result such as &gt;500 is a lower bound. A blank is an unreported value. Multiple station records can share a day. '
            'Halifax entries missing the beach name are grouped separately and keep their station labels.</p>'
            f'<p>Source files checked {e(index["checked_at"][:10])}. Filters run in your browser using saved municipal records.</p></section>')


def station_preview(rows):
    """Summarize one day without turning station readings into a beach average."""
    if not rows:
        return ''
    if len({(r[2], r[3]) for r in rows}) != 1:
        return 'See readings by indicator and unit'
    indicator, unit = rows[0][2:4]
    values = [r[4] for r in rows]
    if all(isinstance(v, str) and v.isdecimal() for v in values):
        low, high = min(values, key=int), max(values, key=int)
        result = low if low == high else f'{low}–{high}'
    else:
        # Keep bounds, detection limits and missing results explicit.
        result = ', '.join(str(reading(r)) for r in rows)
    label = 'sample' if len(rows) == 1 else 'samples'
    return f'{indicator} · {result} {unit} · {len(rows)} {label}'


def finder(index, profiles, coastal, ottawa, data, root=""):
    """Publish local links for every searchable archive entry, including unprofiled stations."""
    entries = []
    profile = {p["key"]: p["path"] for p in profiles}
    for key, beach in index["beaches"].items():
        href = ("results/" + profile[key] + "/" if key in profile else
                "?" + urlencode({"beach": key}) + "#stations")
        day = beach["last_reported"]
        rows = date_rows(read(data / key / (day[:4]+".json")), day) if day else []
        city = beach["city"]
        entries.append((beach["name"], city, day or "No reported value", href,
                        station_preview(rows), city, index["cities"][city]["advisory"]))
    for archive in (ottawa, coastal):
        for site in archive["sites"]:
            city = site["city"].removeprefix("City of ")
            if archive is coastal and city != "Metro Vancouver":
                city += " · Metro Vancouver"
            day, value = means.numbers(site)[-1]
            unit, method = means.measure(archive is coastal)
            preview = f'E. coli · {value:,.1f} {unit} ({method} geometric mean)'
            authority = site["authority"]
            entries.append((site["name"], city, day, "results/" + site["slug"] + "/",
                            preview, authority, means.NOTICES[authority]))
    links = "".join(
        f'<li><a href="{e(root + url)}" data-authority="{e(label)}" data-notices="{e(notices)}">'
        f'<strong>{e(name)}</strong><small>{e(day)}</small><span>{e(city)}</span>'
        f'<div class="sample-preview">{e(preview)}</div></a></li>'
        for name, city, day, url, preview, label, notices in sorted(entries))
    return ('<form id="find" role="search" aria-label="Beach histories" hidden><label for="beach-search">Beach or city</label>'
            '<div class="lookup"><input type="search" id="beach-search" placeholder="Try White Rock" '
            'autocomplete="off" enterkeyhint="search" aria-controls="beach-matches"><button>Find</button></div>'
            '<div id="beach-matches" hidden><p role="status" id="beach-total"></p>'
            f'<ul>{links}</ul><button id="beach-more" type="button" hidden>Show all matches</button></div>'
            '<a id="beach-notices" hidden></a></form>'
            f'<script defer src="{e(root)}find.js?v=2"></script>')


def result_page(data, p, index):
    key = p["key"]
    b = index["beaches"][key]
    s = index["cities"][b["city"]]
    day = b["last_reported"] or b["last"]
    season = read(data / key / (day[:4]+".json"))
    sample = date_rows(season, day)
    years = []
    for year in b["years"]:
        rows = read(data / key / (year + ".json"))
        years.append(f'<li><a href="../../?{urlencode({"beach":key, "year":year,"date":"all"})}">{year}</a>'
                     f'<span>{len(set(r[0] for r in rows)):,} sampling days · {sum(r[4] is not None for r in rows):,}'
                     f' reported / {len(rows):,} records</span></li>')
    related = '<p><a href="../">Browse other beach histories</a></p>'
    if p.get("note"):
        related += f'<p><a href="{e(p["note"])}">Field note: Reading Toronto beach samples</a></p>'
    title = f'{b["name"]} water quality history in {b["city"]}'
    desc = (f'{b["count"]:,} municipal sample records for {b["name"]}, dated {b["first"]} through {b["last"]}, '
            f'across {b["sites"]} station labels. {b["reported"]:,} have a reported result.')
    body = (f'<article class="beach-record"><p class="breadcrumb"><a href="../">Beach histories</a> / {e(b["city"])}</p>'
            f'<h1>{e(b["name"])}</h1><p class="sample-preview">{e(station_preview(sample))}</p>'
            f'<noscript><p>Station readings · {day}</p><aside><strong>For swimming today</strong>{authority(b["city"], s)}</aside></noscript>'
            + guides.saved(sample,b['name'],day,b['city'],index)
            + f'<p><a class="action" href="../../?{urlencode({"beach":key,"year":day[:4],"date":day})}">'
            'Explore this beach by date →</a></p>'
            f'<section><details><summary>Station readings · {day}</summary>' + table(sample) +
            '</details>'
            f'<p><a href="../{guides.READ}">How to read the scale</a> · <a href="{guides.HEALTH}">Health Canada references</a>. Local decisions and earlier years may use other criteria.</p></section>'
            f'<p>{e(desc)}</p><p>Indicators include {e(", ".join(b["indicators"]))}. {b["count"]-b["reported"]:,} rows have no recorded result.</p>'
            '<section><h2>Sampling seasons</h2><ul class="seasons">' + "".join(years) + '</ul></section>'
            f'<section><h2>Reading the archive</h2><p>CFU/100 mL means colony-forming units in 100 millilitres of water. '
            f'The municipal water samples describe the day and station where water was collected. Check official notices for current conditions.</p>'
            f'<p>Data from <a href="{e(s["source"])}">{e(s["publisher"])} — {e(s["dataset"])}</a> · '
            f'<a href="{e(s["license"])}">Licence</a>. Source checked {index["checked_at"][:10]}.</p>{related}</section></article>')
    return title, desc, body


def home(index, profiles, data, coastal_links, coastal, ottawa):
    b = index["beaches"][DEFAULT]
    day = b["last_reported"]
    rows = read(data / DEFAULT / (day[:4] + ".json"))
    dates = sorted({r[0] for r in rows}, reverse=True)
    sample = date_rows(rows, day)
    controls = [
        ("city","Municipality",[(k,k) for k in index["cities"]],b["city"]),
        ("beach","Beach",[(k,s["name"]) for k,s in index["beaches"].items() if s["city"] == b["city"]],DEFAULT),
        ("year","Season",[(y,y) for y in b["years"]],day[:4]),
        ("date","Sample date",[("all","All dates")]+[(d,d) for d in dates],day),
        ("station","Station",[("all","All stations")]+[(s,s) for s in sorted({r[1] for r in rows})],"all")]
    fields = "".join(f'<label for="{k}">{label}<select id="{k}">{choices(options,val)}</select></label>' for k,label,options,val in controls)
    return ('<div class="intro home"><h1>Beach water tests</h1>'
            + finder(index, profiles, coastal, ottawa, data)
            + '<p class="lead">Historical tests only. For swimming today, check local notices and signs at the beach.</p>'
            + COMMITMENTS + '</div>'
            '<details id="station-view" open><summary hidden>Explore Toronto and Halifax samples</summary>'
            '<section class="explorer" id="stations">'
            '<h2 id="place">' + e(b["name"]) + '</h2>'
            '<details id="station-options"><summary>Change beach, date or station</summary><div class="filters">'
            + fields + '</div></details>'
            '<noscript><p>This page shows the Toronto example without JavaScript. Enable it for other selections or open a saved beach history below.</p></noscript>'
            f'<p id="summary" role="status">{len(sample)} sample records · {day}</p>'
            '<div class="actions"><button id="prev" hidden>Previous 40</button><button id="next" hidden>Next 40</button></div>'
            f'<div id="scale" data-limits="{guides.LIMITS}"></div>'
            '<a id="permalink" hidden href="?beach='+DEFAULT+'&amp;date='+day+'">Link to these samples</a>'
            '<div class="browse" id="browse" hidden><button id="earlier">← Earlier date</button><button id="later">Later date →</button><button id="peak"></button></div>'
            f'<div id="interpret"><p id="guide">The fixed national reference gives context for individual stations. Local criteria can differ.</p>'
            f'<p><a href="{guides.HEALTH}">Health Canada references</a> · <a id="station-source" href="{e(index["cities"][b["city"]]["source"])}">Station data</a> · '
            f'<a id="current" href="{e(index["cities"][b["city"]]["advisory"])}">Toronto notices</a></p></div>'
            '<h3>Original sample records</h3>'+table(sample)+'</section>'
            + '<h2>More station samples</h2><p>Toronto and Halifax publish individual measurements. '
            'Lower counts generally mean less evidence of fecal contamination.</p>' + guides.examples() +
            f'<p><a href="results/{guides.READ}">How to read a beach test</a> · <a href="#coast">Ottawa and Metro Vancouver averages</a></p></details>'
            '<p class="rain-tabs"><strong>All collections</strong> · <a href="results/compare-beaches/">Compare two sites</a> · <a href="rain/">After the rain</a> · <a href="montevideo/">Montevideo beach flags</a> · <a class="study-jump" href="#crowds">Beach crowds ↓</a></p>'
            '<h2>Choose a collection</h2><p>Each date is the latest measurement anywhere in that archive. Individual beaches may have older readings.</p>'+guides.coverage(index,coastal,'results/',ottawa)+
            '<h3>Compare two sites in Ottawa or Metro Vancouver</h3>'+means.pairs('results/')+
            '<p><a href="results/compare-beaches/">Choose any two sites in the same collection →</a> · <a href="#coast">All site histories</a></p>'+
            f'<p><a href="results/{guides.PLACES}">Find newer notices and reports in other provinces →</a></p>'
            +coastal_links+'<section><h2>Beach histories</h2>'+directory(index,profiles,"results/")+'</section>'+sources(index)
            +'<script type="module" src="app.mjs?v=2"></script>')


def build(root=ROOT):
    tool = read(root / "tool.json")
    profiles = read(root / "profiles.json")
    data = root / "web/data"
    index = read(data / "index.json")
    template = (root / "web/index.html").read_text()
    dest = root / "dist"
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(root / "web", dest)
    flags = dest / 'montevideo/status.json'
    receipt = montevideo.health(read(flags) if flags.exists() else {})
    (dest / 'api-health.json').write_text(json.dumps(receipt) + '\n')
    pages = {}

    def render(path,title,description,body):
        canon = BASE + path
        up = "../" * len([part for part in path.split("/") if part]) or "./"
        meta = "" if not path else (f'<link rel="canonical" href="{e(canon)}"><meta property="og:url" content="{e(canon)}">'
                                    f'<meta property="og:title" content="{e(title)}"><meta property="og:description" content="{e(description)}">')
        page = template.replace("[[title]]",e(title)).replace("[[description]]",e(description)).replace("[[root]]",up).replace("[[metadata]]",meta).replace("[[body]]",body)
        if not path:
            page = page.replace('</head>', '<link rel="stylesheet" href="./crowds.css"><script type="module" src="./crowds.mjs"></script></head>')
            datasets = [{"@type":"Dataset","@id":s["source"],"url":s["source"],"name":s["dataset"],
                         "description":f'Municipal beach water sampling data in {city}.',
                         "license":s["license"],"creator":{"@type":"Organization","name":s["publisher"]},
                         "temporalCoverage":s["first"]+"/"+s["last"]} for city,s in index["cities"].items()]
            datasets.extend(means.dataset(region,archive) for region,archive in archives.items())
            datasets.append({"@type":"Dataset", "name":"Nova Scotia Lifeguard Beach Counts",
                             "@id":BASE+"#crowds", "url":"https://data.novascotia.ca/d/ak4w-ymqm",
                             "description":"Historical lifeguard counts by beach and year.",
                             "temporalCoverage":"2000/2023", "license":"https://novascotia.ca/opendata/licence.asp",
                             "creator":{"@type":"Organization","name":"Province of Nova Scotia"}})
            page = add_search_metadata(page,tool,category="ReferenceApplication",datasets=datasets)
        target = dest / path / "index.html"
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_text(page)
        pages[path] = canon

    status = read(data / "status.json")
    coastal = metro.verified_archive((data / "metro-vancouver.json").read_bytes(), status, read(root / "metro-sites.json"))
    coastal['retained'] = status.get('metro_retained', False)
    ottawa = read(data / "ottawa.json")
    archives = dict(ottawa=ottawa,metro=coastal)
    slugs = [s['slug'] for collection in archives.values() for s in collection['sites']]
    if len(slugs)!=len(set(slugs)) or set(slugs) & {p['path'] for p in profiles}:
        raise ValueError('Repeated beach history path')
    render("", "Beach water quality history in Ottawa, Metro Vancouver, Toronto and Halifax", tool["description"],
           home(index,profiles,data,means.listings(archives,"results/"),coastal,ottawa) + (root / "scripts/crowds.html").read_text())
    render("rain/","Beach bacteria after rain in Halifax and Toronto",
           "Compare historical measurements after dry and wet weather by beach, indicator and season.",
           (root/"scripts/rain.html").read_text())
    render("montevideo/", "Montevideo beach flags by lifeguard station",
           "Explore a dated snapshot of sea and sanitary flags by beach in Montevideo, Uruguay. Follow the city’s live map for current information.",
           (root/"scripts/montevideo.html").read_text())
    render("results/"+guides.READ,*guides.reading_guide(index,data))
    render("results/"+guides.PLACES,*guides.provincial_guide(index,coastal,ottawa))
    render("results/","Ottawa, Metro Vancouver, Toronto and Halifax beach water histories","Browse historical station readings and compare municipal sampling seasons.",
           '<h1>Beach histories</h1>' + finder(index, profiles, coastal, ottawa, data, "../") +
           '<p>Historical tests only. Check local notices and posted signs before swimming.</p><p><a href="compare-beaches/">Compare two Ottawa or Metro Vancouver sites</a> · <a href="#ottawa">Ottawa</a> · <a href="#metro">Metro Vancouver</a></p><h2>Toronto and Halifax station records</h2>'
           f'<p><a href="{guides.READ}">What do 54 and 42 mean?</a> · <a href="{guides.PLACES}">Reports by province</a></p>'+directory(index,profiles,"./")+means.listings(archives,"./"))
    for p in profiles:
        render("results/"+p["path"]+"/", *result_page(data,p,index))
    render("results/"+means.COMPARE,*means.comparison(archives))
    for region,archive in archives.items():
        for site in archive['sites']:
            render("results/"+site["slug"]+"/", *means.result(site,region,archive))
    sitemap = ET.Element("urlset", xmlns="http://www.sitemaps.org/schemas/sitemap/0.9")
    for canonical in pages.values():
        ET.SubElement(ET.SubElement(sitemap,"url"),"loc").text = canonical
    ET.ElementTree(sitemap).write(dest / "sitemap.xml", encoding="utf-8", xml_declaration=True)
    (dest / ".nojekyll").touch()
    print(f"Built {len(pages)} pages for {index['count']:,} municipal sample records.")


if __name__ == "__main__":
    build()
