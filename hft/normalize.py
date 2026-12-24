"""Convert a LOBSTER sample ZIP or produce a deterministic teaching fixture."""
import argparse
import csv
from decimal import Decimal
from io import TextIOWrapper
from itertools import zip_longest
import random
from zipfile import ZipFile


def fixture(n):
    rng = random.Random(2026)
    bid = 1_000_000
    for i in range(1,n+1):
        bid += rng.choice([-100,0,0,0,100])
        yield i, i*50_000, bid, rng.randint(1,20)*100, bid+rng.choice([100,100,200]), rng.randint(1,20)*100


def lobster(path):
    with ZipFile(path) as z:
        def pick(marker):
            files = [f for f in z.infolist() if marker in f.filename.lower()
                     and f.filename.lower().endswith('.csv') and '__MACOSX' not in f.filename]
            if len(files)!=1 or files[0].file_size>500_000_000:
                raise ValueError('Need one bounded pair of CSV files')
            return files[0]
        a,b = pick('_message_'),pick('_orderbook_')
        if a.filename.lower().replace('_message_', '_orderbook_')!=b.filename.lower():
            raise ValueError('Different sessions or depths')
        with TextIOWrapper(z.open(a),encoding='utf-8-sig') as messages, TextIOWrapper(z.open(b),encoding='utf-8-sig') as books:
            for i,(msg,book) in enumerate(zip_longest(csv.reader(messages),csv.reader(books)),1):
                if not msg or not book or len(msg)<6 or len(book)<4 or len(book)%4:
                    raise ValueError(f'Unpaired message/book at {i}')
                if int(msg[1]) not in range(1,7):
                    raise ValueError(f'Halt or unsupported event at {i}. Split the session first.')
                ns=Decimal(msg[0])*1_000_000_000
                if ns!=int(ns) or not 0<=ns<86_400_000_000_000:
                    raise ValueError('Invalid time of day')
                ask,qa,bid,qb=map(int,book[:4])
                yield i,int(ns),bid,qb,ask,qa


if __name__=='__main__':
    parser=argparse.ArgumentParser()
    arg=parser.add_mutually_exclusive_group(required=True)
    arg.add_argument('--fixture',type=int)
    arg.add_argument('--lobster')
    args=parser.parse_args()
    data=lobster(args.lobster) if args.lobster else fixture(args.fixture)
    for row in data:
        print(*row,sep=',')
