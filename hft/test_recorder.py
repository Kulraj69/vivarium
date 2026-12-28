import asyncio
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from recorder import record,verify

def journal(path):
    with path.open("w") as f:
        for i in range(12):
            msg=dict(channel="l2_data",sequence_num=i,events=[dict(product_id="BTC-USD",
                type="snapshot" if i==0 else "update",updates=[
                    dict(side="bid",price_level="100",new_quantity="1"),
                    dict(side="offer",price_level="101",new_quantity="1")])])
            f.write(json.dumps(dict(receive_ns=i*300_000_000,wall_utc_ns=1_000_000_000+i,wire=json.dumps(msg)))+"\n")
    return dict(raw_sha256=sha256(path.read_bytes()).hexdigest(),frames=12,book_updates=11)

async def fake(venue,seconds,directory,analyze,byte_limit):
    return journal(directory/(venue+".jsonl"))

async def broken(*args):
    raise ValueError("bad sequence")

class RecorderTests(unittest.TestCase):
    def test_verify_and_tamper(self):
        with TemporaryDirectory() as d:
            p=Path(d)/"wire"
            expected=journal(p)
            self.assertEqual(verify(p,"coinbase",expected)["book_updates"],11)
            with p.open("ab") as f: f.write(b'partial')
            with self.assertRaises(ValueError): verify(p,"coinbase",expected)

    def test_rotation_and_recovery(self):
        with TemporaryDirectory() as d:
            root=Path(d)/"coinbase"
            root.mkdir()
            (root/"crash.partial").mkdir()
            result=asyncio.run(record("coinbase",d,5,2,2,collector=fake))
            self.assertEqual([x["status"] for x in result],["sealed","sealed"])
            self.assertEqual(len(list(root.glob("*.sealed"))),2)
            self.assertTrue((root/"crash.interrupted").exists())
            self.assertFalse(list(root.glob("*.partial")))

    def test_failure_and_quota(self):
        with TemporaryDirectory() as d:
            result=asyncio.run(record("coinbase",d,5,1,1,collector=broken))
            self.assertEqual(result[0]["status"],"rejected")
            (Path(d)/"coinbase"/"large").write_bytes(b"x"*1024*1024)
            result=asyncio.run(record("coinbase",d,5,1,1,collector=fake))
            self.assertEqual(result[0]["status"],"quota_exhausted")

if __name__=="__main__": unittest.main()
