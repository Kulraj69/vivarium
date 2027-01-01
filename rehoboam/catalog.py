"""One registry for every public source Rehoboam reads.

Each feed names its provider, parser, cadence and freshness budget. The pulse
engine collects the feeds it owns; the stress, Earth signals and oil engines keep
collecting theirs and are listed here so one catalog and one health view cover
everything. `python -m rehoboam.catalog > docs/SOURCES.md` regenerates the source list.
"""
from dataclasses import dataclass, field
from urllib.parse import quote

from . import energy_sources, live, sources

FRED = "https://fred.stlouisfed.org/graph/fredgraph.csv?id={}"
PORTWATCH = ("https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services/"
             "Daily_Chokepoints_Data/FeatureServer/0/query?where={}&outFields=*"
             "&orderByFields=date%20DESC&resultRecordCount=120&f=json")
GDELT_QUERY = "(airstrike OR missile OR shelling OR invasion)"


@dataclass(frozen=True)
class Feed:
    key: str
    name: str
    domain: str
    provider: str
    url: str
    kind: str
    unit: str
    cadence: str
    max_age_h: int
    info: str
    engine: str = "pulse"
    params: dict = field(default_factory=dict, compare=False, hash=False)
    log_scale: bool = False
    note: str = ""


def fred(key, code, name, domain, unit, cadence, max_age_h, note=""):
    return Feed(key, name, domain, "FRED", FRED.format(code), "fred", unit, cadence, max_age_h,
                f"https://fred.stlouisfed.org/series/{code}", params=dict(code=code), note=note)


def chokepoint(key, place):
    where = quote(f"portname='{place}'")
    return Feed(key, f"{place} transits", "Shipping", "IMF PortWatch", PORTWATCH.format(where),
                "portwatch", "ships/day", "daily", 240, "https://portwatch.imf.org/",
                params=dict(field="n_total"), note="AIS-based; published a few days behind")


KALSHI = "https://api.elections.kalshi.com/trade-api/v2"


def kalshi(key, series, name, domain, unit, note):
    return Feed(key, name, domain, "Kalshi", f"{KALSHI}/markets?series_ticker={series}&status=open&limit=1000",
                "kalshi_ladder", unit, "each run", 12, f"https://kalshi.com/markets/{series.lower()}",
                params=dict(patient=True), note=note + "; snapshot at each run")


def eonet(key, category, name):
    return Feed(key, name, "Hazards", "NASA EONET",
                "https://eonet.gsfc.nasa.gov/api/v3/events?status=open&days=30", "eonet_open",
                "open events", "each run", 12, "https://eonet.gsfc.nasa.gov/docs/v3",
                params=dict(category=category), note="Snapshot at each run")


PULSE = [
    fred("vix", "VIXCLS", "VIX volatility index", "Markets", "index", "daily", 120),
    fred("curve", "T10Y2Y", "10-year minus 2-year Treasury", "Economy", "%", "daily", 120,
         "Negative values are an inverted curve"),
    fred("high_yield", "BAMLH0A0HYM2", "US high-yield spread", "Credit", "%", "daily", 120,
         "ICE licence: display only; FRED keeps 3 years"),
    fred("fin_stress", "STLFSI4", "St. Louis Fed Financial Stress", "Finance", "index", "weekly", 336,
         "Zero is normal; above zero is above-average stress"),
    fred("conditions", "NFCI", "Chicago Fed financial conditions", "Finance", "index", "weekly", 336,
         "Positive values are tighter than average"),
    fred("wti_daily", "DCOILWTICO", "WTI crude, daily", "Energy", "USD/bbl", "daily", 336),
    fred("henry_hub", "DHHNGSP", "Henry Hub natural gas", "Energy", "USD/MMBtu", "daily", 336),
    Feed("solar_wind", "Solar wind speed", "Space weather", "NOAA SWPC",
         "https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json", "swpc_rtsw",
         "km/s", "hourly", 6, "https://www.swpc.noaa.gov/products/real-time-solar-wind",
         params=dict(column="proton_speed"), note="Hourly mean of the active spacecraft"),
    Feed("xray", "Solar X-ray flux", "Space weather", "NOAA SWPC",
         "https://services.swpc.noaa.gov/json/goes/primary/xrays-3-day.json", "swpc_xray",
         "W/m²", "hourly", 6, "https://www.swpc.noaa.gov/products/goes-x-ray-flux",
         params=dict(band="0.1-0.8nm"), log_scale=True, note="Hourly peak, 0.1-0.8 nm"),
    Feed("quakes_significant", "Significant earthquakes", "Hazards", "USGS",
         "https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/significant_month.geojson",
         "usgs_daily", "events/day", "daily", 48,
         "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php", params=dict(days=30)),
    eonet("wildfires", "wildfires", "Open wildfire events"),
    eonet("storms", "severeStorms", "Open severe storms"),
    eonet("volcanoes", "volcanoes", "Open volcano events"),
    Feed("gdacs", "GDACS orange and red alerts", "Hazards", "GDACS",
         "https://www.gdacs.org/gdacsapi/api/events/geteventlist/SEARCH?eventlist=EQ;TC;FL;VO;DR;WF"
         "&alertlevel=orange;red&fromdate={from30}&todate={today}", "gdacs_alerts",
         "alerts", "each run", 12, "https://www.gdacs.org/", params=dict(levels=["Orange", "Red"]),
         note="Events at orange or red in the last 30 days; snapshot at each run"),
    Feed("conflict_news", "Conflict news volume", "Geopolitics", "GDELT",
         "https://api.gdeltproject.org/api/v2/doc/doc?query=" + quote(GDELT_QUERY)
         + "&mode=timelinevol&timespan=3m&format=json", "gdelt_volume",
         "% of coverage", "daily", 48, "https://blog.gdeltproject.org/gdelt-doc-2-0-api-debuts/",
         params=dict(patient=True), note="Share of monitored news mentioning " + GDELT_QUERY),
    chokepoint("hormuz", "Strait of Hormuz"),
    chokepoint("suez", "Suez Canal"),
    chokepoint("panama", "Panama Canal"),
    chokepoint("bab_el_mandeb", "Bab el-Mandeb Strait"),
    chokepoint("good_hope", "Cape of Good Hope"),
    chokepoint("malacca", "Malacca Strait"),
    chokepoint("taiwan_strait", "Taiwan Strait"),
    chokepoint("bosporus", "Bosporus Strait"),
    fred("yield_10y", "DGS10", "10-year Treasury yield", "Markets", "%", "daily", 120),
    fred("breakeven_5y", "T5YIE", "5-year breakeven inflation", "Economy", "%", "daily", 120,
         "Inflation priced into Treasury bonds"),
    fred("yuan", "DEXCHUS", "Chinese yuan per US dollar", "Markets", "CNY/USD", "daily", 192),
    fred("bitcoin", "CBBTCUSD", "Bitcoin (Coinbase)", "Markets", "USD", "daily", 72),
    fred("sofr", "SOFR", "Secured overnight funding rate", "Finance", "%", "daily", 120,
         "Spikes signal stress in overnight funding"),
    kalshi("fed_implied", "KXFED", "Market-implied Fed upper bound", "Economy", "%",
           "Median implied by Kalshi's strike ladder for the next meeting"),
    kalshi("unemployment_implied", "KXU3", "Market-implied unemployment rate", "Economy", "%",
           "Median implied by Kalshi's strike ladder for the next release"),
    kalshi("gdp_implied", "KXGDP", "Market-implied GDP growth", "Economy", "%",
           "Median implied by Kalshi's strike ladder for the next release"),
    kalshi("wti_implied", "KXWTI", "Market-implied WTI settlement", "Energy", "USD/bbl",
           "Median implied by Kalshi's strike ladder for the next settlement"),
    Feed("recession_2027", "Recession in 2027, market probability", "Economy", "Kalshi",
         KALSHI + "/markets/KXRECSSNBER-27", "kalshi_market", "probability", "each run", 12,
         "https://kalshi.com/markets/kxrecssnber", params=dict(ticker="KXRECSSNBER-27", patient=True),
         note="Midpoint of bid and ask; snapshot at each run"),
    Feed("outbreaks", "WHO outbreak notices, 30 days", "Health", "WHO",
         "https://www.who.int/api/news/diseaseoutbreaknews?$top=60&$orderby=PublicationDate%20desc",
         "who_don", "notices", "each run", 12, "https://www.who.int/emergencies/disease-outbreak-news",
         params=dict(days=30), note="Disease Outbreak News items published in the last 30 days"),
    Feed("tropical_storms", "Active tropical cyclones (NHC)", "Hazards", "NOAA NHC",
         "https://www.nhc.noaa.gov/CurrentStorms.json", "json_count", "storms", "each run", 12,
         "https://www.nhc.noaa.gov/", params=dict(key="activeStorms"),
         note="Atlantic and eastern and central Pacific basins"),
    Feed("volcano_alerts", "US volcanoes at elevated alert", "Hazards", "USGS",
         "https://volcanoes.usgs.gov/hans-public/api/volcano/getElevatedVolcanoes", "json_count",
         "volcanoes", "each run", 12, "https://volcanoes.usgs.gov/hans-public/",
         note="Advisory or higher, from the USGS Hazard Notification System"),
]

STRESS_INFO = dict(
    economy=("US initial jobless claims", "Economy", "FRED", "weekly", "https://fred.stlouisfed.org/series/ICSA"),
    geopolitics=("Geopolitical risk index (daily)", "Geopolitics", "Caldara and Iacoviello", "daily",
                 "https://www.matteoiacoviello.com/gpr.htm"),
    energy=("Brent crude, weekly", "Energy", "EIA", "weekly", "https://www.eia.gov/dnav/pet/hist/RBRTEw.htm"),
    supply=("Global supply chain pressure", "Supply chains", "New York Fed", "monthly",
            "https://www.newyorkfed.org/research/policy/gscpi"),
)
LIVE_INFO = dict(
    noaa=("Planetary Kp index", "Space weather", "NOAA SWPC", "3-hourly",
          "https://www.swpc.noaa.gov/products/planetary-k-index"),
    usgs=("Earthquakes M4.5+", "Hazards", "USGS", "minutes",
          "https://earthquake.usgs.gov/earthquakes/feed/v1.0/geojson.php"),
)


def registry():
    """Every feed, the pulse feeds first, then the ones other engines collect."""
    feeds = list(PULSE)
    for key, (name, domain, provider, cadence, info) in STRESS_INFO.items():
        feeds.append(Feed(key, name, domain, provider, sources.URLS[key], "stress", "", cadence, 0,
                          info, engine="stress"))
    for key, (name, domain, provider, cadence, info) in LIVE_INFO.items():
        feeds.append(Feed(key, name, domain, provider, live.URLS[key], "live", "", cadence, 0,
                          info, engine="live"))
    for key, spec in energy_sources.CATALOG.items():
        feeds.append(Feed(key, spec.name, "Energy", spec.provider, spec.url, "energy", spec.unit,
                          "daily" if spec.provider == "FRED" else "weekly", 0, spec.url,
                          engine="energy"))
    return feeds


def markdown():
    rows = ["# Source registry", "",
            "Generated by `python -m rehoboam.catalog > docs/SOURCES.md` from "
            "[rehoboam/catalog.py](../rehoboam/catalog.py). Do not edit by hand.", "",
            "Every source is public and needs no API key. Kalshi prices are read-only public market data. The engine column says which job "
            "collects it: `pulse` feeds are archived with revisions and summarised in "
            "pulse.json on the forecast-data branch.", "",
            "| Key | Source | Domain | Provider | Cadence | Unit | Engine | Notes |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |"]
    for f in registry():
        rows.append(f"| `{f.key}` | [{f.name}]({f.info}) | {f.domain} | {f.provider} | {f.cadence} | "
                    f"{f.unit or '—'} | {f.engine} | {f.note or ''} |")
    return "\n".join(rows) + "\n"


if __name__ == "__main__":
    print(markdown(), end="")
