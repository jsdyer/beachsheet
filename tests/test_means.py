from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from tempfile import TemporaryDirectory
from unittest.mock import patch
from urllib.error import HTTPError, URLError
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import acquire, metro, ottawa
from guides import metro_notice


class Means(unittest.TestCase):
    def test_gateway_backoff_and_publisher_limits(self):
        for code, headers in [(403, {}), (404, {}), (429, {}), (503, {'Retry-After': '300'})]:
            error = HTTPError(metro.SITES, code, '', headers, None)
            with self.subTest(code=code), patch.object(acquire, 'urlopen', side_effect=error) as get, \
                    patch.object(acquire.time, 'sleep') as sleep, self.assertRaises(HTTPError):
                acquire.fetch(metro.SITES)
            self.assertEqual(get.call_count, 1)
            sleep.assert_not_called()
        failures = [TimeoutError(), HTTPError(metro.SITES, 503, '', {}, None), TimeoutError()]
        with patch.object(acquire, 'urlopen', side_effect=failures) as get, \
                patch.object(acquire.time, 'sleep') as sleep, self.assertRaises(TimeoutError):
            acquire.fetch(metro.SITES)
        self.assertEqual(get.call_count, 3)
        self.assertEqual([item.args[0] for item in sleep.call_args_list], [10, 30])

    def test_metro_transport_failure_keeps_exact_bytes_and_check_time(self):
        payload = (ROOT/'web/data/metro-vancouver.json').read_bytes()
        old = json.loads(payload)
        attempted = '2090-12-21T02:00:00Z'
        for error in [TimeoutError(), URLError(TimeoutError()),
                      *[HTTPError(metro.SITES,code,'',{},None) for code in (429,503,522,524)]]:
            with self.subTest(error=error), TemporaryDirectory() as folder, patch.object(metro,'retrieve',side_effect=error):
                dest = Path(folder)
                metro.write(dest/'status.json', {'checked_at':attempted})
                with patch('builtins.print') as warning:
                    metro.stage_metro(dest,attempted)
                self.assertIn('::warning::Metro Vancouver',warning.call_args.args[0])
                status = json.loads((dest/'status.json').read_text())
                self.assertTrue(status['metro_retained'])
                self.assertEqual(status['checked_at'],attempted)
                self.assertEqual(status['metro_checked_at'],old['checked'])
                self.assertEqual(payload,(dest/'metro-vancouver.json').read_bytes())
                self.assertIn(old['checked'][:10], metro_notice(dict(old,retained=True)))
                self.assertEqual(metro_notice(old),'')
                with self.assertRaises(ValueError):
                    metro.verified_archive(payload+b' ',status,json.loads((ROOT/'metro-sites.json').read_text()))
                with self.assertRaises(ValueError):
                    metro.verified_archive(payload,dict(status,metro_retained=False),json.loads((ROOT/'metro-sites.json').read_text()))

    def test_metro_recovery_and_rejected_inputs(self):
        now='2090-12-21T02:00:00Z'
        with TemporaryDirectory() as folder:
            dest=Path(folder)
            metro.write(dest/'status.json', {'checked_at':now})
            for error in [ValueError('Missing records'), HTTPError('https://example.org',404,'',{},None)]:
                with patch.object(metro,'retrieve',side_effect=error), self.assertRaises(type(error)):
                    metro.stage_metro(dest,now)
            archive=json.loads((ROOT/'web/data/metro-vancouver.json').read_text())
            with patch.object(metro,'retrieve',return_value=([],[])), patch.object(metro,'decode',return_value=archive['sites']):
                metro.stage_metro(dest,now)
            status = json.loads((dest/'status.json').read_text())
            self.assertIs(status['metro_retained'],False)
            self.assertNotIn('metro_error',status)
            self.assertEqual(status['metro_checked_at'],now)
            config=json.loads((ROOT/'metro-sites.json').read_text())
            for sites in [archive['sites'][1:], [dict(archive['sites'][0], rows=[]), *archive['sites'][1:]],
                          [dict(archive['sites'][0], rows=[['2020-01-01',-1]]), *archive['sites'][1:]]]:
                with self.assertRaises(ValueError):
                    metro.verified_archive(json.dumps(dict(archive,sites=sites)).encode(),{'checked_at':archive['checked']},config)

    def test_new_tag_and_identity_validation(self):
        tag='LIMS.GMEAN30.NEW-01.ECOLI'
        sites=[dict(tag=tag,name='Future',city='Delta',authority='Fraser Health')]
        labels=[dict(DataTag=tag,BeachName='Future',Municipality='Delta',HealthAuthority='Fraser Health')]
        rows=[dict(pi_tag=tag,PI_VALUE=0,PI_TIMESTAMP=0,PI_STATUS=None)]
        self.assertEqual(metro.decode(sites,labels,rows)[0]['rows'],[('1970-01-01',0)])
        with self.assertRaises(ValueError):
            metro.decode(sites,labels,rows+[dict(rows[0],PI_VALUE=2)])
        with self.assertRaises(ValueError):
            metro.decode(sites,[dict(labels[0],HealthAuthority='Other')],rows)

    def test_new_workbook_beach_and_blank(self):
        raw=BytesIO()
        ns=ottawa.NS[1:-1]
        with ZipFile(raw,'w') as book:
            book.writestr('xl/workbook.xml',f'<workbook xmlns="{ns}" xmlns:r="{ottawa.REL[1:-1]}"><sheets><sheet name="2024-2028" r:id="r2"/></sheets></workbook>')
            book.writestr('xl/_rels/workbook.xml.rels','<Relationships><Relationship Id="r2" Target="worksheets/sheet2.xml"/></Relationships>')
            book.writestr('xl/sharedStrings.xml',f'<sst xmlns="{ns}"><si><t>New Cove </t></si></sst>')
            book.writestr('xl/worksheets/sheet2.xml',f'''<worksheet xmlns="{ns}"><sheetData>
                <row><c r="A1"><v>Date</v></c><c r="B1"><v>Beach</v></c><c r="C1"><v>GM E. coli</v></c></row>
                <row><c r="A2"><v>46000</v></c><c r="B2" t="s"><v>0</v></c><c r="C2"><v>10</v></c></row>
                <row><c r="A3"><v>46001</v></c><c r="B3" t="s"><v>0</v></c></row>
                </sheetData></worksheet>''')
        site=ottawa.decode(raw.getvalue())['sites'][0]
        self.assertEqual(site['slug'],'ottawa-new-cove-water-quality')
        self.assertEqual(site['rows'],[('2025-12-09',10),('2025-12-10',None)])

    def test_published_example_and_archive_guard(self):
        data=json.loads((ROOT/'web/data/ottawa.json').read_text())
        by_name={s['name']:dict(s['rows']) for s in data['sites']}
        self.assertEqual(by_name['Petrie River']['2026-08-11'],165)
        self.assertEqual(by_name['Petrie East Bay']['2026-08-11'],1000)
        with self.assertRaises(ValueError):
            metro.retain('ottawa.json',data['sites'][1:])
