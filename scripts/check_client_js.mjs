// Checks clients/js/rehoboam-data.mjs against a fake fetch, and that it lists the same endpoints as the Python client.
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import * as rd from "../clients/js/rehoboam-data.mjs";

const files = {
  "mood/latest.json": JSON.stringify({ overall: { dominant: "joy" } }),
  "mood/history.jsonl": '{"t":"a","polarity":1}\n{"t":"b","polarity":2}\n',
  "archive/hormuz.jsonl": '{"t":"2026-12-01","v":5,"rev":1}\n{"t":"2026-12-02","v":4,"rev":1}\n{"t":"2026-12-01","v":6,"rev":2}\n',
  "atlas.atom": "<feed/>",
};
const fake = async address => {
  const key = Object.keys(files).find(k => address.endsWith(k));
  return key ? { ok: true, status: 200, text: async () => files[key] } : { ok: false, status: 404, text: async () => "" };
};
assert.equal((await rd.mood(fake)).overall.dominant, "joy");
assert.deepEqual((await rd.get("mood_history", fake)).map(r => r.polarity), [1, 2]);
assert.equal(await rd.get("feed", fake), "<feed/>");
assert.deepEqual(await rd.series("hormuz", fake), [{ t: "2026-12-01", v: 6, rev: 2 }, { t: "2026-12-02", v: 4, rev: 1 }]);
await assert.rejects(rd.pulse(fake), /HTTP 404/);
assert.throws(() => rd.url("archive", "../x"), /series key/);
assert.throws(() => rd.url("nope"), /unknown endpoint/);
const py = readFileSync(new URL("../clients/python/rehoboam_data/__init__.py", import.meta.url), "utf8");
const pyNames = [...py.matchAll(/^    "([a-z_]+)": \("(forecast-data|prediction-data)", "([^"]+)"/gm)].map(m => [m[1], m[2], m[3]]);
assert.deepEqual(pyNames, Object.entries(rd.ENDPOINTS).map(([k, [b, p]]) => [k, b, p]), "JS and Python endpoint lists match");
console.log("JS client checks passed");
