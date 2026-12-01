import json
import sys
import tempfile
import unittest
from pathlib import Path
from xml.etree import ElementTree as ET
sys.path.insert(0,str(Path(__file__).resolve().parents[1] / "scripts"))
from build import ROOT, build
from refresh import collect, UNNAMED


class ArchiveTests(unittest.TestCase):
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
        self.assertEqual(len(set(urls)),len(json.loads((ROOT/"profiles.json").read_text()))+len(json.loads((ROOT/"metro-sites.json").read_text()))+2)
        for url in urls:
            page=(ROOT/"dist"/url.split("/beachsheet/")[1]/"index.html").read_text()
            self.assertIn('href="'+url+'"',page)
            self.assertEqual(page.count('rel="canonical"'),1)
            self.assertNotIn("[[",page)
        self.assertIn("CFU/100 mL",(ROOT/"dist/index.html").read_text())
