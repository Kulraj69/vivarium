"""Standalone Rehoboam surface. No legacy experiment routes."""
from threading import BoundedSemaphore
from fastapi import FastAPI
from fastapi.responses import HTMLResponse
from vivarium_core.projection_ui import watch_page
from vivarium_core.rehoboam_api import register

app = FastAPI(title="Rehoboam", version="0.5.0")
app.add_api_route("/", watch_page, response_class=HTMLResponse, include_in_schema=False)
register(app, BoundedSemaphore(1), legacy=False)
