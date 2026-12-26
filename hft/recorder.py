"""Disk-backed read-only collector. Every rotation restarts from a full snapshot.

Local raw files stay local. Only aggregate manifests are suitable for publication.
Linux/macOS: one writer per venue directory; quota exhaustion stops recording.
"""
import argparse
import asyncio
from datetime import datetime,timezone
import fcntl
from hashlib import sha256
import json
import os
from pathlib import Path
import time
from uuid import uuid4
from feeds import Book, decode, collect, ENDPOINTS

MIB=1024*1024


def sync_dir(path):
    fd=os.open(path,os.O_RDONLY)
    try: os.fsync(fd)
    finally: os.close(fd)


def atomic_json(path,data):
    temporary=path.with_suffix(".tmp")
    with temporary.open("x") as f:
        json.dump(data,f,indent=2,allow_nan=False)
        f.write("\n")
        f.flush()
        os.fsync(f.fileno())
    os.replace(temporary,path)
    sync_dir(path.parent)


def verify(path,venue,expected=None):
    """Reconstruct the book from the complete wire journal; fail on tampering."""
    book=Book(venue)
    h=sha256()
    last=-1
    updates=frames=0
    first_book=last_book=None
    with Path(path).open("rb") as f:
        while line:=f.readline(34*MIB):
            if not line.endswith(b"\n"): raise ValueError("Truncated/oversized frame")
            h.update(line)
            row=json.loads(line)
            ns,wall=row["receive_ns"],row["wall_utc_ns"]
            if type(ns)!=int or ns<0 or ns<last or type(wall)!=int or wall<=0 or not isinstance(row["wire"],str):
                raise ValueError("Invalid receive clock or wire record")
            last=ns
            frames+=1
            event=book.apply(decode(row["wire"]),ns)
            if event:
                if first_book is None: first_book=ns
                last_book=ns
                updates+=event[2]=="update"
    if not book.ready or updates<10 or last_book-first_book<2_000_000_000:
        raise ValueError("Insufficient valid observations")
    result=dict(raw_sha256=h.hexdigest(),frames=frames,book_updates=updates,
                first_book_ns=first_book,last_book_ns=last_book)
    if expected and any(expected[k]!=result[k] for k in ("raw_sha256","frames","book_updates")):
        raise ValueError("Capture manifest mismatch")
    return result


def used_bytes(root):
    return sum(p.stat().st_size for p in root.rglob("*") if p.is_file() and not p.is_symlink())


async def record(venue,root,seconds=60,segments=1,quota_mib=1024,collector=collect):
    """Return aggregate attempt manifests; zero segments runs until interrupted.

    A crash leaves .partial, never a falsely sealed capture. A failed session
    is quarantined separately. Quota is checked before every attempt.
    """
    if not 5<=seconds<=3600 or segments<0 or quota_mib<1:
        raise ValueError("Invalid duration, rotation count or quota")
    root=Path(root)/venue
    root.mkdir(parents=True,exist_ok=True)
    reports=[]
    budget=quota_mib*MIB
    # Leave room for manifest files and filesystem metadata; report raw quota.
    reserve=64*1024
    failures=0
    with (root/".lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        # Recover interrupted staging dirs as unsealed quarantines. Never reuse.
        for stage in root.glob("*.partial"):
            os.replace(stage,stage.with_suffix(".interrupted"))
        sync_dir(root)
        i=0
        while segments==0 or i<segments:
            available=budget-used_bytes(root)-reserve
            if available<4096:
                if segments:
                    reports.append(dict(venue=venue,status="quota_exhausted"))
                    break
                print(json.dumps(dict(venue=venue,status="quota_exhausted")),flush=True)
                break
            i+=1
            session=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"-"+uuid4().hex[:12]
            stage=root/(session+".partial")
            stage.mkdir()
            sync_dir(root)
            try:
                summary=await collector(venue,seconds,stage,False,min(250_000_000,available))
                raw=stage/(venue+".jsonl")
                with raw.open("rb") as f: os.fsync(f.fileno())
                check=verify(raw,venue,summary)
                manifest=dict(status="sealed",venue=venue,session=session,bytes=raw.stat().st_size,
                              capture=summary,offline_verification=check)
                failures=0
                suffix=".sealed"
            except Exception as e:
                # Never publish the wire or a potentially data-bearing exception.
                manifest=dict(status="rejected",venue=venue,session=session,
                              error_type=type(e).__name__,bytes=sum(p.stat().st_size for p in stage.iterdir() if p.is_file()))
                failures+=1
                suffix=".rejected"
            atomic_json(stage/"manifest.json",manifest)
            os.replace(stage,root/(session+suffix))
            sync_dir(root)
            if segments: reports.append(manifest)
            else: print(json.dumps(manifest,allow_nan=False),flush=True)
            if failures and (segments==0 or i<segments):
                await asyncio.sleep(min(30,2**min(failures,5)))
    return reports


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("venue",choices=ENDPOINTS)
    p.add_argument("--root",required=True)
    p.add_argument("--seconds",type=int,default=60)
    p.add_argument("--segments",type=int,default=1)
    p.add_argument("--quota-mib",type=int,default=1024)
    p.add_argument("--out")
    a=p.parse_args()
    reports=asyncio.run(record(a.venue,a.root,a.seconds,a.segments,a.quota_mib))
    if a.segments:
        output=dict(venue=a.venue,attempts=reports)
        if a.out: Path(a.out).write_text(json.dumps(output,indent=2,allow_nan=False)+"\n")
        print(json.dumps(output,allow_nan=False))


if __name__=="__main__":
    main()
