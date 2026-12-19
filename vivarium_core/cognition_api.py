"""Local-only cognition routes, registered on the existing FastAPI application."""
from pathlib import Path
from fastapi import APIRouter, HTTPException, Request
from fastapi.responses import HTMLResponse
from .engine import Config
from .cognition import CognitionConfig
from .cognition_io import create_world

router=APIRouter()
@router.get("/cognition",response_class=HTMLResponse,include_in_schema=False)
def cognition_home():
    return Path(__file__).with_name("cognition_dashboard.html").read_text()

def register(app,slot):
    @router.post("/api/cognition/run")
    def run(request:Request,body:dict):
        host=request.headers.get("host","")
        origin=request.headers.get("origin")
        if host not in ("127.0.0.1:8790","localhost:8790") or (origin is not None and origin!="http://"+host):
            raise HTTPException(403,"Local loopback requests only")
        try:
            if set(body)-{"config","cognition","allow_local_model"}: raise ValueError("unexpected fields")
            c=Config(**body["config"]); cog=CognitionConfig(**body.get("cognition",{}))
            if cog.mode=="ollama" and body.get("allow_local_model") is not True:
                raise ValueError("explicit local model opt-in required")
            if c.population>80 or c.days>30 or cog.total_calls>24 or cog.calls_per_day>4 or cog.timeout>20:
                raise ValueError("interactive limit: 80 agents, 30 days, 24 calls, 4/day, timeout 20s; use CLI for more")
        except (KeyError,TypeError,ValueError) as exc:
            raise HTTPException(422,str(exc))
        if not slot.acquire(blocking=False):raise HTTPException(429,"another experiment is running")
        try:
            w=create_world(c,cog);w.run();return w.report()
        finally:slot.release()
    app.include_router(router)
