import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import HTTPError

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
import montevideo as mv

ENV = dict(zip(mv.KEYS, ('test-client-id', 'test-client-secret')))
AUTH = {'access_token': 'test-bearer'}
DAY = '2026-12-23T16:38:00Z'
TOMORROW = '2026-12-24T16:38:00Z'
BEACH = {'id': 'dda_casillas_playas.1', 'name': 'Station óne'}
STATION = dict(id='MVD:lifeguardstation:1', name='Station one', beach='malvin', safetyFlag='green',
               healthFlag='true', healthFlagCauseDesc='Cianobacterias',
               healthFlagExpiration='2026-12-23T20:00:00-03:00',
               safetyFlagExpiration='2026-12-23T18:00:00Z',
               location=dict(type='Point', coordinates=[-56.14, -34.92]))


def feed(beaches=None, stations=None):
    def get(request):
        if request.full_url == mv.TOKEN:
            return AUTH
        if request.full_url == mv.BEACHES:
            return [BEACH] if beaches is None else beaches
        if request.full_url == mv.BEACHES + '/lifeguardstations':
            return [STATION] if stations is None else stations
        raise AssertionError('Unexpected endpoint')
    return get


class MontevideoTests(unittest.TestCase):
    def test_fixed_endpoints_and_distinct_flags(self):
        requests = []

        def get(request):
            requests.append(request)
            return feed()(request)

        data = mv.collect(ENV, get, DAY, {})
        self.assertEqual([r.get_method() for r in requests], ['POST', 'GET', 'GET'])
        self.assertNotIn('?', requests[0].full_url)
        self.assertNotIn('Authorization', requests[0].headers)
        for r in requests[1:]:
            self.assertEqual(r.headers['Authorization'], 'Bearer test-bearer')
        station, = data['stations']
        self.assertEqual(station['beach_id'], 'malvin')
        self.assertEqual(station['directory_id'], BEACH['id'])
        self.assertEqual(station['safety'], 'green')
        self.assertTrue(station['health'])
        self.assertEqual(station['health_until'], '2026-12-23T23:00:00Z')
        self.assertEqual(station['safety_until'], '2026-12-23T18:00:00Z')
        self.assertEqual(station['cause'], 'Cianobacterias')
        self.assertEqual(station['point'], [-56.14, -34.92])
        self.assertIsNone(mv.expiry('2026-12-23T14:00:00'))

    def test_unknowns_and_ambiguous_matches(self):
        stations = [dict(STATION, healthFlag='false', safetyFlag='noData', location={}),
                    dict(STATION, id='MVD:lifeguardstation:2', healthFlag=None, safetyFlag='other', beach='New')]
        beaches = [dict(BEACH, name='Wrong tower'), dict(BEACH, id='b2', name='Malvin')]
        data = mv.collect(ENV, feed(beaches, stations), DAY, {})
        self.assertEqual(data, mv.collect(ENV, feed(beaches[::-1], stations[::-1]), DAY, {}))
        one, two = data['stations']
        for s in (one, two):
            self.assertIsNone(s['directory_id'])
            self.assertIsNone(s['safety'])
            self.assertEqual(s['cause'], '')
        self.assertIsNone(one['point'])
        self.assertIs(one['health'], False)
        self.assertIsNone(two['health'])
        self.assertEqual(data['beach_codes'], ['New', 'malvin'])

    def test_group_by_codes_even_with_extra_station_or_reused_tower_number(self):
        station2 = dict(STATION, id='MVD:lifeguardstation:2', name='Other')
        station3 = dict(STATION, id='MVD:lifeguardstation:3', beach='elsewhere')
        data = mv.collect(ENV, feed([BEACH, dict(BEACH, id='dda_casillas_playas.2')],
                                   [STATION, station2, station3]), DAY, {})
        info = mv.receipt(data, DAY)
        self.assertEqual((info['count'], info['beaches'], info['unmatched']), (3, 2, 0))
        self.assertEqual(info['directory_matches'], 1)

    def test_real_snapshot_invariants(self):
        status = json.loads((mv.DEST / 'status.json').read_text())
        data = json.loads((mv.DEST / 'data.json').read_text())
        self.assertEqual(mv.receipt(data, status['attempted_at'], status['error']), status)
        self.assertEqual(sorted(set(s['beach'] for s in data['stations'] if s['beach'])), data['beach_codes'])
        self.assertEqual(len(set(s['id'] for s in data['stations'])), status['count'])
        for item in data['stations']:
            self.assertEqual(item['beach_id'], item['beach'] or None)
            self.assertIn(item['safety'], (None, 'yellow', 'green', 'red', 'black'))
            self.assertIn(item['health'], (True, False, None))
        self.assertEqual(mv.group(data['directory'], [s.copy() for s in data['stations']],
                                  data['checked_at']), data)

    def test_reject_duplicates_missing_and_leaked_fields(self):
        for data in [[], [STATION, STATION], [{'id': 'x', 'name': 'x'}],
                     [dict(STATION, name=AUTH['access_token'])]]:
            with self.assertRaises(mv.CollectionError):
                mv.collect(ENV, feed(stations=data), DAY, {})
        with self.assertRaises(mv.CollectionError):
            mv.collect(ENV, feed(), DAY, {'directory': [1, 2]})

    def test_sanitized_failure_retains_last_good_data_and_emits_both_receipts(self):
        with tempfile.TemporaryDirectory() as tmp, contextlib.redirect_stdout(io.StringIO()) as log:
            path = Path(tmp)
            self.assertEqual(mv.refresh(path, {}, feed(), DAY), 1)
            self.assertFalse((path / 'data.json').exists())
            self.assertEqual(mv.refresh(path, ENV, feed(), DAY), 0)
            original = (path / 'data.json').read_bytes()
            for code, state in ((401, 'rejected'), (403, 'rejected'), (429, 'quota'), (503, 'upstream')):
                error = HTTPError(mv.TOKEN, code, 'test-client-secret', None, None)
                with patch.object(mv, 'build_opener') as opener:
                    opener.return_value.open.side_effect = error
                    self.assertEqual(mv.refresh(path, ENV, mv.fetch, TOMORROW), 1)
                self.assertEqual(original, (path / 'data.json').read_bytes())
                status = json.loads((path / 'status.json').read_text())
                self.assertEqual(mv.health(status), [
                    dict(key=key, checkedAt=TOMORROW, lastSuccessAt=DAY, status=state) for key in mv.KEYS
                ])
                for value in (*ENV.values(), AUTH['access_token'], mv.TOKEN):
                    self.assertNotIn(value, original.decode() + log.getvalue() + json.dumps(status))
            self.assertEqual(mv.refresh(path, ENV, feed(), TOMORROW), 0)
            status = json.loads((path / 'status.json').read_text())
            self.assertTrue(all(r['status'] == 'ok' and r['lastSuccessAt'] == TOMORROW
                                for r in mv.health(status)))
