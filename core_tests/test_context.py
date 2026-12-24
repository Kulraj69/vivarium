import json
from pathlib import Path
import tempfile
import unittest

from rehoboam.context import snapshot, publish, TTL


class ContextTest(unittest.TestCase):
    def setUp(self):
        self.data=json.loads((Path(__file__).resolve().parents[1]/'rehoboam_examples/energy-ledger.json').read_text())
        self.now=self.data['checked']+1

    def test_heartbeat_and_missing_source(self):
        first=snapshot(self.data,self.now)
        self.assertEqual(first['status'],'ready')
        self.data['checked']+=10
        next_state=snapshot(self.data,self.now+20,first)
        self.assertEqual(next_state['event_id'],first['event_id'])
        self.assertEqual(next_state['first_seen'],self.now)
        self.data['sources']['cushing']['status']='unavailable'
        partial=snapshot(self.data,self.now+21,next_state)
        self.assertEqual(list(partial['arms']),['flows'])
        self.assertNotEqual(partial['event_id'],first['event_id'])

    def test_reject_late_and_mismatch(self):
        with self.assertRaises(ValueError):
            snapshot(self.data,self.now+TTL)
        self.data['arms']['flows']['rows'][0]['control']=.09
        with self.assertRaises(ValueError):
            snapshot(self.data,self.now)

    def test_failure_replaces_stale_snapshot(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/'risk.json'
            publish(path,lambda _:json.dumps(self.data),lambda:self.now)
            with self.assertRaises(ValueError):
                publish(path,lambda _:b'bad',lambda:self.now+5)
            state=json.loads(path.read_text())
            self.assertFalse(state['arms'])
            self.assertEqual(state['expires'],self.now+5)
