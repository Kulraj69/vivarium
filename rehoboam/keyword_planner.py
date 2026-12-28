"""Read-only Google Ads historical metrics for one selected country's public search terms.

Run locally with short-lived OAuth credentials. Output is a private, importable
CSV. This module never pushes a file, modifies a campaign or submits a bid.
"""
import argparse
import csv
from decimal import Decimal
import json
import os
from pathlib import Path
import re
from urllib.request import Request, urlopen
from urllib.error import HTTPError

from .attention import REGIONS, key

PUBLIC = "https://raw.githubusercontent.com/Kulraj69/vivarium/prediction-data/attention/latest.json"
HEADERS = ["Keyword", "Region", "Currency", "Avg. monthly searches", "Competition",
           "Top of page bid (low range)", "Top of page bid (high range)"]


def payload(data, region):
    feed = next((f for f in data["feeds"] if f["source"] == "google" and
                 f["geo"] == region and f["status"] == "ok"), None)
    terms = [r["title"] for r in feed["rows"] if 0 < len(r["title"]) <= 80 and len(r["title"].split()) <= 10] if feed else []
    if not terms:
        raise ValueError("No eligible Google Trends terms in the selected region")
    return {"keywords": terms[:40], "geoTargetConstants": ["geoTargetConstants/" + str(REGIONS[region][2])],
            "keywordPlanNetwork": "GOOGLE_SEARCH", "includeAdultKeywords": False}


def request(body, env):
    def customer(k):
        value = env.get(k, "").replace("-", "")
        if not re.fullmatch("[0-9]{10}", value):
            raise ValueError("Set a valid " + k)
        return value
    cid = customer("GOOGLE_ADS_CUSTOMER_ID")
    if not env.get("GOOGLE_ADS_ACCESS_TOKEN"):
        raise ValueError("Set GOOGLE_ADS_ACCESS_TOKEN")
    headers = {"Authorization": "Bearer " + env["GOOGLE_ADS_ACCESS_TOKEN"], "Content-Type": "application/json"}
    if env.get("GOOGLE_ADS_DEVELOPER_TOKEN"):
        headers["developer-token"] = env["GOOGLE_ADS_DEVELOPER_TOKEN"]
    if env.get("GOOGLE_ADS_LOGIN_CUSTOMER_ID"):
        headers["login-customer-id"] = customer("GOOGLE_ADS_LOGIN_CUSTOMER_ID")
    return Request("https://googleads.googleapis.com/v26/customers/" + cid + ":generateKeywordHistoricalMetrics",
                   data=json.dumps(body).encode(), headers=headers, method="POST")


def normalize(data, body, region, currency):
    def bid(n):
        return "" if n is None else format(Decimal(int(n)) / 1000000, "f")
    wanted = {key(s): s for s in body["keywords"]}
    seen = set()
    for result in data.get("results", []):
        m = result.get("keywordMetrics") or {}
        for term in [result.get("text", ""), *(result.get("closeVariants") or [])]:
            k = key(term)
            if k in wanted and k not in seen and m.get("avgMonthlySearches") is not None:
                seen.add(k)
                yield [wanted[k], region, currency, int(m["avgMonthlySearches"]), m.get("competition", ""),
                       bid(m.get("lowTopOfPageBidMicros")), bid(m.get("highTopOfPageBidMicros"))]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("region", choices=REGIONS)
    p.add_argument("--currency", required=True, help="ISO currency of your Ads account, e.g. INR")
    p.add_argument("--output", type=Path, help="New CSV path. Defaults to the ignored runs/ directory")
    a = p.parse_args()
    if not re.fullmatch("[A-Z]{3}", a.currency):
        p.error("Use an uppercase three-letter account currency")
    out = a.output or Path("runs") / ("planner-" + a.region + ".csv")
    if out.exists():
        p.error("Choose a new output filename")
    try:
        with urlopen(PUBLIC, timeout=20) as r:
            body = payload(json.load(r), a.region)
        with urlopen(request(body, os.environ), timeout=30) as r:
            rows = list(normalize(json.load(r), body, a.region, a.currency))
    except HTTPError as e:
        p.error("Provider HTTP " + str(e.code) + ". Check access, API version and quota.")
    except (OSError, ValueError, KeyError) as e:
        p.error("Could not obtain keyword metrics. Check inputs and credentials. " + type(e).__name__)
    if not rows:
        p.error("Google Ads returned no matching estimates")
    out.parent.mkdir(exist_ok=True, parents=True)
    with open(out, "x", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f)
        w.writerow(HEADERS)
        for row in rows:
            # Preserve the original term for display but prevent formula evaluation in spreadsheets.
            if row[0].lstrip().startswith(("=", "-", "+", "@")):
                row[0] = "'" + row[0]
            w.writerow(row)
    print(f"Created {out} with {len(rows)} rows. Keep this file private.")


if __name__ == "__main__":
    main()
