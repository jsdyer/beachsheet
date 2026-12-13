import unittest,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from rain import combine

class TestRain(unittest.TestCase):
    def test_preserves_missing_and_omits_bounds(self):
        rows=[['2025-06-02','A','E. coli','CFU/100 mL',n,None] for n in ['0','42','ND',None,'>500']]
        result=combine(rows,{'2025-06-02':98,'2025-06-01':0,'2025-05-30':1.5})
        self.assertEqual(result['E. coli'][0],['2025-06-02',21,2,3,0,None,1.5])
    def test_capture(self):
        data=json.loads((ROOT/'web/data/rain.json').read_text())
        for b in data['beaches'].values():
            self.assertIn(b['city'],data['stations'])
            for series in b['series'].values():
                days=[r[0] for r in series]
                self.assertEqual(days,sorted(set(days)))
                self.assertTrue(any(r[1] is not None and r[4] is not None for r in series))
