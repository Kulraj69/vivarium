import json
from pathlib import Path
import unittest
from xml.etree import ElementTree as ET

from rehoboam.feed import build


class FeedTest(unittest.TestCase):
    def test_stable_publication_and_distinct_resolution(self):
        snapshot = Path(__file__).resolve().parents[1] / 'rehoboam_examples/stress.json'
        data = json.loads(snapshot.read_text())
        original = build(data)
        data['checked'] += 9000
        self.assertEqual(original, build(data))
        row = data['feeds']['energy']['rows'][-1]
        row.update(y=1, resolved=data['checked'] + 10000000, actual=500, loss=(1-row['p'])**2)
        entries = ET.fromstring(build(data)).findall('{*}entry')
        self.assertIn('Threshold met', entries[0].findtext('{*}title'))
        self.assertIn('#monitor/energy/' + row['target'], entries[0].find('{*}link').get('href'))
        self.assertEqual(len(set(e.findtext('{*}id') for e in entries)), len(entries))
        self.assertEqual(len(entries), sum(len(f['rows']) for f in data['feeds'].values())+1)
