// Read Rehoboam's open data from any browser or Node 18+. No key, no dependencies.
//
//   import * as rd from "https://cdn.jsdelivr.net/gh/Kulraj69/vivarium@main/clients/js/rehoboam-data.mjs";
//   const mood = await rd.mood();
//   console.log(mood.overall.dominant, await rd.series("hormuz"));
//
// Endpoints and formats: https://github.com/Kulraj69/vivarium/blob/main/docs/API.md

const RAW = "https://raw.githubusercontent.com/Kulraj69/vivarium/";

export const ENDPOINTS = {
  mood: ["prediction-data", "mood/latest.json"],
  mood_history: ["prediction-data", "mood/history.jsonl"],
  trends: ["prediction-data", "attention/latest.json"],
  markets: ["prediction-data", "markets/latest.json"],
  forecasts: ["prediction-data", "intelligence/latest.json"],
  research: ["prediction-data", "research/latest.json"],
  pulse: ["forecast-data", "pulse.json"],
  stress: ["forecast-data", "stress.json"],
  stress_ledger: ["forecast-data", "stress-ledger.json"],
  earth: ["forecast-data", "live.json"],
  earth_ledger: ["forecast-data", "ledger.json"],
  energy: ["forecast-data", "energy.json"],
  energy_ledger: ["forecast-data", "energy-ledger.json"],
  feed: ["forecast-data", "atlas.atom"],
};

export function url(name, series) {
  if (name === "archive") {
    if (!/^[A-Za-z0-9_]+$/.test(series || "")) throw new Error("archive needs a series key such as 'hormuz'");
    return `${RAW}forecast-data/archive/${series}.jsonl`;
  }
  const e = ENDPOINTS[name];
  if (!e) throw new Error(`unknown endpoint ${name}; choose from ${Object.keys(ENDPOINTS).join(", ")}`);
  return RAW + e[0] + "/" + e[1];
}

const lines = text => text.split("\n").filter(l => l.trim()).map(l => JSON.parse(l));

async function text(address, fetcher) {
  const r = await fetcher(address, { cache: "no-store" });
  if (!r.ok) throw new Error(`HTTP ${r.status} for ${address}`);
  return r.text();
}

export async function get(name, fetcher = fetch) {
  const body = await text(url(name), fetcher);
  const path = ENDPOINTS[name][1];
  if (path.endsWith(".jsonl")) return lines(body);
  if (path.endsWith(".json")) return JSON.parse(body);
  return body;
}

export const mood = f => get("mood", f);
export const pulse = f => get("pulse", f);
export const trends = f => get("trends", f);

// One archived series, keeping the latest revision for each period: [{t, v, rev}]
export async function series(key, fetcher = fetch) {
  const latest = new Map();
  for (const row of lines(await text(url("archive", key), fetcher))) {
    const seen = latest.get(row.t);
    if (!seen || (row.rev || 0) >= (seen.rev || 0)) latest.set(row.t, row);
  }
  return [...latest.keys()].sort().map(t => ({ t, v: latest.get(t).v, rev: latest.get(t).rev || 1 }));
}
