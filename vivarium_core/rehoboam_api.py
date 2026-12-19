"""Rehoboam observatory routes. No public server, models or data services."""
from pathlib import Path
from fastapi import HTTPException,Request
from fastapi.responses import HTMLResponse
from .rehoboam import RehoboamConfig,futures
from .rehoboam_io import import_life,forecast
def register(app,slot):
    @app.get("/rehoboam",response_class=HTMLResponse,include_in_schema=False)
    def observatory():return Path(__file__).with_name("rehoboam_dashboard.html").read_text()

    @app.post("/api/rehoboam/forecast")
    def projection(request:Request,body:dict):
        host=request.headers.get("host","");origin=request.headers.get("origin")
        if host not in ("127.0.0.1:8790","localhost:8790") or (origin is not None and origin!="http://"+host):
            raise HTTPException(403,"Loopback only")
        try:
            if set(body)-{"config","import_legacy"}:raise ValueError("unexpected fields")
            c=RehoboamConfig(**body["config"])
            if c.model_mode!="offline" or c.population>80 or c.population_cap>180 or c.ticks>96 or c.districts>8 or c.firm_cap>72:
                raise ValueError("interactive limit: 80 founders, 180 residents, 96 epochs; paired forecasts are offline")
        except (KeyError,TypeError,ValueError) as exc:raise HTTPException(422,str(exc))
        if not slot.acquire(blocking=False):raise HTTPException(429,"experiment already running")
        try:
            if body.get("import_legacy"):
                return forecast(import_life(Path(__file__).resolve().parent.parent/"data/world.json",c),True)
            return futures(c,True)
        except ValueError as exc:raise HTTPException(422,str(exc))
        finally:slot.release()
