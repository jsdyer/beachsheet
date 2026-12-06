from io import BytesIO
import json
from pathlib import Path
import sys
import unittest
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
import metro, ottawa


class Means(unittest.TestCase):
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
