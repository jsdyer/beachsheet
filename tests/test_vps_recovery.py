"""Independent Metro checks require complete, unaltered, correctly dated histories."""
import base64
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
import metro
import vps_recovery as vps


def wire(evidence):
    return json.loads(json.dumps(evidence))


class TestMetroProof(unittest.TestCase):
    def setUp(self):
        self.sites = json.loads((ROOT/'web/data/metro-vancouver.json').read_bytes())['sites']
        self.now = datetime.now(timezone.utc)
        self.stamp = self.now.strftime('%Y-%m-%dT%H:%M:%SZ')

    def test_bounded_complete_response_from_known_endpoint(self):
        with patch.object(vps,'build_opener') as get:
            response = get.return_value.open.return_value.__enter__.return_value
            response.url = metro.HISTORY + '/query?f=json'
            response.status = 200
            response.headers = {'Content-Length':'4'}
            response.read.return_value = b'abc'
            with self.assertRaises(ValueError):
                vps.read(response.url)
            response.read.return_value = b'abcd'
            self.assertEqual(vps.read(response.url),b'abcd')
            response.headers['Content-Range']='bytes 1-4/10'
            with self.assertRaises(ValueError):
                vps.read(response.url)
            with self.assertRaises(ValueError):
                vps.read('https://example.org/')

    def test_truncated_or_duplicate_inventory_does_not_produce_evidence(self):
        for inventory in [{'objectIds':[]},{'objectIds':[True]},{'objectIds':[8,8]},
                          {'objectIds':[1], 'exceededTransferLimit':True}]:
            with self.subTest(inventory=inventory), patch.object(vps,'read',side_effect=[
                    b'{"features":[]}',json.dumps(inventory).encode()]), self.assertRaises(ValueError):
                vps.collect()
        with patch.object(vps,'read',side_effect=[
                b'{"features":[]}',b'{"objectIds":[2,1]}',b'{"features":[{"attributes":{"OBJECTID":1}}]}'
        ]), self.assertRaises(ValueError):
            vps.collect()

    def test_short_receipt_still_covers_the_first_and_last_dates(self):
        good=wire(vps.proof(self.sites))
        self.assertLess(len(base64.b64encode(gzip.compress(json.dumps(good).encode()))),59000)
        self.assertEqual(vps.reconcile(self.sites,good),self.sites)
        site=max(self.sites,key=lambda s:len(s['rows']))
        self.assertGreater(len(site['rows']),vps.TAIL)
        for evidence in [dict(good,digest='a'*64),dict(good,other='tool'),dict(good,series={})]:
            with self.assertRaises(ValueError):
                vps.reconcile(self.sites,evidence)
        for position in (0,-1):
            edited = deepcopy(self.sites)
            edited[self.sites.index(site)]['rows'][position][1] += 1
            with self.assertRaises(ValueError):
                vps.reconcile(self.sites,vps.proof(edited))
        for count in [True,0,len(site['rows'])-1,len(site['rows'])+vps.TAIL+1]:
            evidence = deepcopy(good)
            evidence['series'][site['slug']][0] = count
            with self.assertRaises(ValueError):
                vps.reconcile(self.sites,evidence)

    def test_reconstructed_update_advances_only_the_retained_archive(self):
        with tempfile.TemporaryDirectory() as temp, patch.object(vps,'ROOT',Path(temp)):
            data = Path(temp)/'web/data'
            data.mkdir(parents=True)
            (Path(temp)/'metro-sites.json').write_bytes((ROOT/'metro-sites.json').read_bytes())
            old=deepcopy(self.sites)
            # Simulate a new row at one beach, leaving all earlier sites intact.
            old[0]['rows'].pop()
            previous=(self.now-timedelta(minutes=15)).strftime('%Y-%m-%dT%H:%M:%SZ')
            dest=data/'metro-vancouver.json'
            metro.write(dest,dict(sites=old, checked=previous))
            status = dict(checked_at=previous, count=1000, metro_checked_at=previous, metro_retained=True,
                          metro_error='timeout', metro_sha256=sha256(dest.read_bytes()).hexdigest())
            metro.write(data/'status.json',status)
            good=wire(vps.proof(self.sites))
            before=dest.read_bytes()
            for offset in [-100,-20,5]:
                with self.assertRaises(ValueError):
                    vps.apply(good,(self.now+timedelta(minutes=offset)).strftime('%Y-%m-%dT%H:%M:%SZ'))
            for row in [['2099-01-01',2],['2010-01-01',1],['2099-01-01',-1]]:
                bad=deepcopy(self.sites)
                bad[0]['rows'][-1]=row
                with self.assertRaises(ValueError):
                    vps.apply(vps.proof(bad),self.stamp)
            self.assertEqual(dest.read_bytes(),before)
            self.assertEqual(json.loads((data/'status.json').read_bytes()),status)
            vps.apply(good,self.stamp)
            result=json.loads((data/'status.json').read_bytes())
            self.assertEqual(result['checked_at'],previous)
            self.assertEqual(result['count'],1000)
            self.assertEqual(result['metro_checked_at'],self.stamp)
            self.assertIs(result['metro_retained'],False)
            self.assertNotIn('metro_error',result)
            self.assertEqual(json.loads(dest.read_bytes())['sites'],self.sites)
            self.assertEqual(sha256(dest.read_bytes()).hexdigest(),result['metro_sha256'])
            with self.assertRaises(ValueError):
                vps.apply(good,self.stamp)


class DispatchTests(unittest.TestCase):
    def test_dispatch_is_bound_to_repository_bot_branch_attempt_and_window(self):
        import base64
        import gzip
        import vps_receipt

        now = datetime.now(timezone.utc)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp)/'event.json'
            env = dict(GITHUB_REPOSITORY='jsdyer/beachsheet', GITHUB_EVENT_NAME='workflow_dispatch',
                       GITHUB_REF='refs/heads/main', GITHUB_RUN_ATTEMPT='1', GITHUB_ACTOR=vps_receipt.ACTOR,
                       GITHUB_TRIGGERING_ACTOR=vps_receipt.ACTOR, GITHUB_EVENT_PATH=str(path))
            for age in (0, 91, -1):
                stamp = (now - timedelta(minutes=age)).strftime('%Y-%m-%dT%H:%M:%SZ')
                record = dict(v=1,repo=env['GITHUB_REPOSITORY'],checked_at=stamp,evidence={'test':1})
                payload = base64.b64encode(gzip.compress(json.dumps(record).encode())).decode()
                path.write_text(json.dumps({'inputs':{'receipt':payload}}))
                if age == 0:
                    self.assertEqual(vps_receipt.receive(env,now), (record['evidence'],stamp))
                else:
                    with self.assertRaises(ValueError):vps_receipt.receive(env,now)
                for key,bad in [('GITHUB_REPOSITORY','jsdyer/other'), ('GITHUB_REF','refs/heads/feature'),
                                ('GITHUB_ACTOR','unknown'), ('GITHUB_TRIGGERING_ACTOR','unknown'),
                                ('GITHUB_RUN_ATTEMPT','2'), ('GITHUB_EVENT_NAME','push')]:
                    with self.assertRaises(ValueError):vps_receipt.receive({**env,key:bad},now)
