import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build, finder, station_preview
from guides import REPORTS, coverage
from refresh import collect, UNNAMED


class ArchiveTests(unittest.TestCase):
    def test_search_indexes_new_stations_and_uses_last_reported_site_date(self):
        index = {'cities': {city: {'advisory': 'https://example.org/' + city}
                            for city in ['Toronto', 'Halifax']}, 'beaches': {
            'x': dict(name='Park', city='Toronto', last_reported='2025-06-02'),
            'new': dict(name='Lake & Shore', city='Halifax', last_reported=None)
        }}
        coast = {'sites': [dict(name='Bay', city='City of Surrey', slug='bay-history', authority='Fraser Health',
                                rows=[['2026-07-01', 2], ['2026-07-09', None]])]}
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            (dest / 'x').mkdir()
            (dest / 'x/2025.json').write_text(json.dumps([
                ['2025-06-01','A','E. coli','CFU/100 mL','888',None],
                ['2025-06-02','A','E. coli','CFU/100 mL','9',None],
                ['2025-06-02','B','E. coli','CFU/100 mL','10',None],
            ]))
            html = finder(index, [dict(key='x', path='park')], coast, {'sites': []}, dest, '../')
        self.assertIn('E. coli · 9–10 CFU/100 mL · 2 samples', html)
        self.assertNotIn('888', html)
        self.assertIn('2.0 MPN/100 mL (30-day geometric mean)', html)
        self.assertIn('data-notices="https://example.org/Toronto"', html)
        self.assertEqual(html.count('<li>'), 3)
        self.assertIn('../results/park/', html)
        self.assertIn('../?beach=new#stations', html)
        self.assertIn('Lake &amp; Shore', html)
        self.assertIn('No reported value', html)
        self.assertIn('../results/bay-history/', html)
        self.assertIn('Surrey · Metro Vancouver', html)
        self.assertIn('2026-07-01', html)
        self.assertNotIn('2026-07-09', html)

    def test_preview_never_turns_non_detects_bounds_or_blanks_into_counts(self):
        rows = [['2025-06-01', label, 'Enterococci', 'CFU/100 mL', result, 5]
                for label, result in [('A', 'ND'), ('B', '>500'), ('C', None), ('D', '20')]]
        self.assertEqual(station_preview(rows),
                         'Enterococci · ND (limit 5), >500, No result recorded, 20 CFU/100 mL · 4 samples')
        rows[0][2] = 'E. coli'
        self.assertEqual(station_preview(rows), 'See readings by indicator and unit')
        rows[0][2:4] = ['Enterococci', 'MPN/100 mL']
        self.assertEqual(station_preview(rows), 'See readings by indicator and unit')

    def test_new_beach_preserves_bounds_and_unknown_location(self):
        row = dict(SAMPLING_DATE="2024-07-01", BEACH_NAME=None, BEACH_SAMPLE_NAME="NEW A", PARAMETER="Enterococci", UNITS="CFU/100mL", REPORT_VALUE=">500", REPORTABLE_DETECTION_LIMIT=1)
        with tempfile.TemporaryDirectory() as tmp:
            dest = Path(tmp)
            index = collect({"Halifax":[row, dict(row, BEACH_NAME="Future Beach", REPORT_VALUE=None)]},dest,"2026-11-30")
            self.assertEqual(index["cities"]["Halifax"]["named_beaches"],1)
            self.assertIn(UNNAMED,[b["name"] for b in index["beaches"].values()])
            self.assertIsNone(index["beaches"]["halifax-future-beach"]["last_reported"])
            self.assertEqual(json.loads(next(dest.glob("*without*/2024.json")).read_text())[0][4],">500")

    def test_sitemap_html_canonicals_and_source_coverage(self):
        build()
        urls=[u.text for u in ET.parse(ROOT/"dist/sitemap.xml").iter() if u.tag.endswith("}loc")]
        self.assertEqual(len(set(urls)),len(json.loads((ROOT/"profiles.json").read_text()))+len(json.loads((ROOT/"metro-sites.json").read_text()))+len(json.loads((ROOT/"web/data/ottawa.json").read_text())["sites"])+7)
        self.assertIn('https://coolcode.ca/beachsheet/montevideo/', urls)
        for url in urls:
            page=(ROOT/"dist"/url.split("/beachsheet/")[1]/"index.html").read_text()
            self.assertIn('href="'+url+'"',page)
            self.assertEqual(page.count('rel="canonical"'),1)
            icon = page.split('rel="icon" type="image/svg+xml" href="')[1].split('"')[0]
            self.assertEqual(((ROOT/'dist'/url.split('/beachsheet/')[1])/icon).resolve(), ROOT/'dist/parasol.svg')
            self.assertIn(f'<img src="{icon}"', page)
            self.assertEqual(page.count('/assets/tool-finder.js')+page.count('/assets/tool-metrics.js'),1)
            self.assertNotRegex(page,r"\[\[[a-z]+\]\]")
        self.assertIn("CFU/100 mL",(ROOT/"dist/index.html").read_text())

        home=(ROOT/'dist/index.html').read_text()
        for key,day,label in REPORTS['examples']:
            self.assertIn(label,home)
            rows=json.loads((ROOT/'web/data'/key/(day[:4]+'.json')).read_text())
            self.assertTrue(any(r[0]==day and r[4] is not None for r in rows))
        reports=(ROOT/'dist/results/beach-reports-by-province/index.html').read_text()
        self.assertIn('&lt;10',reports)
        for site in REPORTS['new_brunswick']:
            self.assertIn('Samples/'+str(site['id']),reports)
            for row in site['days']:
                self.assertEqual(len(row),6)

    def test_dates_use_actual_values_and_new_beaches(self):
        index=dict(cities={'New':{'named_beaches':2,'advisory':'https://example.org/','last':'2026-09-30'}},
                   beaches={'a':dict(city='New',last_reported='2026-08-20'),'b':dict(city='New',last_reported=None)})
        page=coverage(index,{'sites':[{'rows':[['2026-09-05',2]]}]},'../')
        self.assertIn('Latest result · 2026-08-20',page)
        self.assertIn('../../?beach=a#stations',page)
        self.assertNotIn('2026-09-30',page)
