"""Publish issue and outcome notifications without refreshing old entries on every poll."""
import json
import math
import sys
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree as ET

SITE = 'https://kulraj69.github.io/vivarium/'
URL = 'https://raw.githubusercontent.com/Kulraj69/vivarium/forecast-data/atlas.atom'
NAMES = dict(economy='US initial claims', geopolitics='Geopolitical risk index',
             energy='Weekly Brent price', supply='Supply chain pressure')


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).isoformat().replace('+00:00', 'Z')


def definition(key, row):
    lo, hi = row['limits']
    if key == 'energy':
        return f'10% or more in either direction from ${row["latest"]:.2f} per barrel'
    if key == 'economy':
        return f'at least {math.ceil(hi):,.0f} claims'
    return f'at or above {hi:.4g} on the index'


def build(ledger):
    feed = ET.Element('feed', xmlns='http://www.w3.org/2005/Atom')
    ET.SubElement(feed, 'id').text = URL
    ET.SubElement(feed, 'title').text = 'Rehoboam · Forecasts and outcomes'
    ET.SubElement(ET.SubElement(feed, 'author'), 'name').text = 'Rehoboam'
    ET.SubElement(feed, 'link', href=URL, rel='self')
    ET.SubElement(feed, 'link', href=SITE)
    items = [(row[event], key, event, row) for key, f in ledger['feeds'].items()
             for row in f['rows'] for event in ('issued', 'resolved') if event in row]
    items.sort(reverse=True, key=lambda item: item[:3])
    ET.SubElement(feed, 'updated').text = stamp(items[0][0] if items else 0)
    for t, key, event, row in items[:80]:
        entry = ET.SubElement(feed, 'entry')
        link = f'{SITE}#monitor/{key}/{row["target"]}'
        ET.SubElement(entry, 'id').text = link + '/' + event
        ET.SubElement(entry, 'link', href=link)
        ET.SubElement(entry, 'updated').text = stamp(t)
        outcome = event == 'resolved'
        result = ('Threshold met' if row.get('y') else 'Threshold missed') if outcome else 'New forecast'
        ET.SubElement(entry, 'title').text = f'{result} · {NAMES[key]} · {row["p"]:.1%} · {row["target"]}'
        summary = (f'{row["start"]} to {row["target"]}. {NAMES[key]}, {definition(key, row)}. '
                   f'Experimental forecast issued {stamp(row["issued"])} at {row["p"]:.1%}.')
        if outcome:
            summary += f' Observed {row["actual"]:,.4f}. Brier loss {row["loss"]:.3f}.'
        ET.SubElement(entry, 'summary').text = summary
    return ET.tostring(feed, encoding='utf-8', xml_declaration=True)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    (folder / 'atlas.atom').write_bytes(build(json.loads((folder / 'stress-ledger.json').read_text())))
