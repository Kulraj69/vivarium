"""Bounded local research API; no credentials or public deployment by default."""
from dataclasses import asdict
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from threading import BoundedSemaphore
from .engine import Config, run_branches

app=FastAPI(title="Rehoboam — Vivarium engine",version="0.3.0")
slot=BoundedSemaphore(1)

@app.get("/",response_class=HTMLResponse,include_in_schema=False)
def home():
    return Path(__file__).with_name("rehoboam_dashboard.html").read_text()

@app.get("/economy",response_class=HTMLResponse,include_in_schema=False)
def economy_home():
    return Path(__file__).with_name("dashboard.html").read_text()

@app.get("/api/config")
def default_config():
    return asdict(Config())

@app.post("/api/branches")
def branches(body:dict):
    try:
        c=Config(**body)
    except (TypeError,ValueError) as exc:
        raise HTTPException(422,str(exc))
    if c.population>10_000 or c.days>120 or c.population*c.days>600_000:
        raise HTTPException(422,"Local interactive limit exceeded; use CLI for larger jobs")
    if not slot.acquire(blocking=False):
        raise HTTPException(429,"A local experiment is already running")
    try:
        return run_branches(c)
    finally:
        slot.release()

# Same local service, shared run slot; the original API remains unchanged.
from .cognition_api import register
register(app,slot)

from .rehoboam_api import register as register_rehoboam
register_rehoboam(app,slot)
