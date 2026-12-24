import json
from pathlib import Path
import unittest
from scripts import crowds as data


class StudyTest(unittest.TestCase):
    def setUp(self):
        archive = json.loads((Path(__file__).resolve().parents[1] / 'web' / 'crowds-2026-12-24.json').read_text())
        self.rows = archive['rows']
        self.expected = archive['expected']
        self.assertEqual(archive['sha256'], data.CONFIG['sha256'])

    def test_safeguards(self):
        data.validate(self.rows[::-1], self.expected)
        with self.assertRaises(ValueError):
            data.validate(self.rows[1:], self.expected)
        with self.assertRaises(ValueError):
            data.validate([self.rows[1], *self.rows[1:]], self.expected)
        with self.assertRaises(ValueError):
            data.build(b'changed')

    def test_results(self):
        ranks = sorted((r['count'],r['beach']) for r in self.rows if r['year']==2023)
        self.assertEqual(ranks[-3:], [(12035,'Martinique'),(12883,'Queensland'),(22786,'Rainbow Haven')])
        self.assertEqual(24, len({r['year'] for r in self.rows}))
        self.assertFalse(any(r['year']==2000 and r['beach']=='Martinique' for r in self.rows))
