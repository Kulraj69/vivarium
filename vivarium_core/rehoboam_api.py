"""Rehoboam observatory routes. No public server, models or data services."""
from pathlib import Path
from fastapi import HTTPException,Request
from fastapi.responses import HTMLResponse
from .rehoboam import RehoboamConfig,futures
from .rehoboam_io import import_life,forecast
def register(app,slot,legacy=True):
    if legacy:
        @app.get("/world",response_class=HTMLResponse,include_in_schema=False)
        def observatory():return Path(__file__).with_name("rehoboam_dashboard.html").read_text()

    from .projection_ui import home_page, watch_page
    app.add_api_route("/rehoboam", watch_page, response_class=HTMLResponse, include_in_schema=False)
    app.add_api_route("/futures", home_page, response_class=HTMLResponse, include_in_schema=False)

    @app.post("/api/rehoboam/watch")
    def monitor(request: Request, body: dict):
        from .watch import watch
        host, origin = request.headers.get("host"), request.headers.get("origin")
        if host not in ("127.0.0.1:8790", "localhost:8790") or (origin is not None and origin != "http://" + host):
            raise HTTPException(403, "Use the local observatory on port 8790")
        try:
            if set(body) - {"config", "draws", "checks", "horizon", "keep_exports"}:
                raise ValueError("Unexpected request fields")
            cfg = RehoboamConfig(**body["config"])
            opts = {k: body.get(k, n) for k, n in (("draws", 5), ("checks", 10), ("horizon", 28))}
            if (cfg.population > 80 or cfg.population_cap > 180 or cfg.ticks > 96 or
                    cfg.districts > 8 or cfg.firm_cap > 72 or cfg.community_cap > 36 or
                    any(type(opts[k]) is not int or opts[k] > n
                        for k,n in (("draws", 6), ("checks", 12), ("horizon", 32)))):
                raise ValueError("Interactive limit exceeded. Use the CLI for larger trials.")
        except (KeyError, ValueError, TypeError) as exc:
            raise HTTPException(422, str(exc))
        if not slot.acquire(blocking=False):
            raise HTTPException(429, "Another experiment is running")
        try:
            return watch(cfg, keep_exports=body.get("keep_exports", False), **opts)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        finally:
            slot.release()

    @app.post("/api/rehoboam/compare")
    def compare_futures(request: Request, body: dict):
        from .projections import compare
        host = request.headers.get("host", "")
        origin = request.headers.get("origin")
        if host not in ("127.0.0.1:8790", "localhost:8790") or (origin and origin != "http://" + host):
            raise HTTPException(403, "Use the local observatory on port 8790")
        try:
            if set(body) != {"config", "draws"}:
                raise ValueError("Expected config and draws")
            c = RehoboamConfig(**body["config"])
            draws = body["draws"]
            if (type(draws) is not int or not 1 <= draws <= 8 or c.population > 80
                    or c.population_cap > 180 or c.ticks > 96 or c.districts > 8
                    or c.firm_cap > 72 or c.community_cap > 36 or c.model_mode != "offline"):
                raise ValueError("Interactive limit exceeded. Use the CLI for larger offline runs.")
        except (ValueError, TypeError) as exc:
            raise HTTPException(422, str(exc))
        if not slot.acquire(blocking=False):
            raise HTTPException(429, "Another experiment is running")
        try:
            return compare(c, draws)
        except ValueError as exc:
            raise HTTPException(422, str(exc))
        finally:
            slot.release()

    if not legacy:
        return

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
