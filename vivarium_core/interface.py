"""Shared public navigation, baked into the HTML so links work without JS."""
from pathlib import Path
import re
import hashlib

DEMO = Path(__file__).resolve().parents[1] / "demo"
SITE = "https://kulraj69.github.io/vivarium/"
PAGES = {"trends": "trends", "mood": "mood", "markets": "markets", "intelligence": "forecasts", "brief": "brief"}
LINKS = (
    ("atlas", "./#monitor", "Atlas"),
    ("trends", "trends.html", "Trends"),
    ("mood", "mood.html", "Mood"),
    ("markets", "markets.html", "Markets"),
    ("forecasts", "intelligence.html", "Forecasts"),
    ("brief", "brief.html", "Daily brief"),
    ("record", "brief.html#performance", "Track record"),
)


def header(page):
    home = "#monitor" if page == "atlas" else SITE if page == "handbook" else "./"
    active = "markets" if page == "handbook" else page
    links = []
    for key, path, title in LINKS:
        if page in ("atlas", "handbook"):
            path = home if key == "atlas" else SITE + path
        current = ' aria-current="page"' if key == active else ""
        links.append(f'<a href="{path}" data-page="{key}"{current}>{title}</a>')
    return (
        '<header class="desk"><div class="desk-inner">'
        f'<a class="identity" href="{home}"><span class="sun" aria-hidden="true"></span>Rehoboam</a>'
        '<nav aria-label="Main navigation">' + "".join(links) + '</nav>'
        '<a class="code" href="https://github.com/Kulraj69/vivarium">GitHub ↗</a>'
        '</div></header>'
    )


def apply_interface(html, page):
    if page in ("atlas", "handbook"):
        assets = ('<style>' + (DEMO / "desk.css").read_text(encoding="utf-8") +
                  '</style><script>' + (DEMO / "desk.js").read_text(encoding="utf-8") + '</script>')
        return html.replace("__DESK_HEAD__", assets).replace("__DESK_HEADER__", header(page))
    # Keep ordinary Pages assets cacheable and compatible with the Trends CSP.
    html, matched = re.subn(r'<header\b.*?</header>', header(page), html, count=1, flags=re.S)
    if not matched:
        raise ValueError(f"No header on {page}")
    def asset(match):
        name = match.group(2)
        revision = hashlib.sha256((DEMO / name).read_bytes()).hexdigest()[:12]
        return f'{match.group(1)}="{name}?v={revision}"'

    return re.sub(r'(href|src)="((?:desk|trends|mood)\.(?:css|js))(?:\?v=[0-9a-f]+)?"', asset, html)
