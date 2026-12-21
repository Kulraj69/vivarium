"""Online resource warning and prospective response trials for synthetic worlds."""
from dataclasses import asdict, replace
from math import sqrt
from statistics import median
from .rehoboam import Civilization, rand

ESSENTIALS = ("food", "water")
POLICIES = ("shock", "cash", "supply", "reserve")
LABELS = dict(shock="No aid", cash="Cash aid", supply="Deliveries", reserve="Retain essentials")
WINDOW = 3


def observe(world):
    """Step once. Measure actual replenishment against capacity before consumption."""
    before = world.sources.copy()
    room = {k: [(max(1, d["capacity"][k] // 12), d["capacity"][k] - d["stock"][k])
                for d in world.districts.values()] for k in ESSENTIALS}
    row = world.step()
    return {"epoch": world.tick, "stocks": {k: row["goods"][k] for k in ESSENTIALS},
            "shortfall": row["shortfall"], "room": room,
            "added": {k: world.sources[k] - before[k] for k in ESSENTIALS}}


def signal(observations):
    """Use only measured counts. Prefer milder loss when several rates fit equally well."""
    recent = observations[-(WINDOW + 1):]
    if len(recent) < WINDOW + 1:
        return None
    drops = {}
    for k in ESSENTIALS:
        values = [x["stocks"][k] for x in recent]
        if all(b < a for a, b in zip(values, values[1:])) and 100 * values[-1] <= 94 * values[0]:
            drops[k] = round(100 * (values[0] - values[-1]) / values[0], 2)
    if not drops and not recent[-1]["shortfall"]:
        return None

    def error(loss):
        return sum(abs(x["added"][k] - sum(min(space, rate * (100 - loss) // 100)
                                          for rate, space in x["room"][k]))
                   for x in recent[1:] for k in ESSENTIALS)
    return {"epoch": recent[-1]["epoch"], "declines_pct": drops,
            "loss_pct": min(range(101), key=error), "current_shortfall": recent[-1]["shortfall"]}


def onset(rows):
    """First of two consecutive epochs with at least 10% of starting residents in need."""
    previous = None
    for row in rows:
        start = row["population"] - row["births"] + row["deaths"]
        if start and row["shortfall"] * 10 >= start:
            if previous is not None:
                return previous
            previous = row["tick"]
        else:
            previous = None
    return None


def interval(wins, count):
    """Wilson score interval for a sampled binary outcome under this model."""
    z = 1.959963984540054
    p = wins / count
    den = 1 + z*z/count
    center = (p + z*z/(2*count)) / den
    radius = z * sqrt((p*(1-p) + z*z/(4*count))/count) / den
    return {"wins": wins, "n": count, "pct": round(p*100, 1),
            "wilson95_pct": [round(max(0, center-radius)*100, 1),
                             round(min(1, center+radius)*100, 1)]}


def trial(root, draw, phase, allowance, policies):
    """One common stress and ordering seed for every policy, independent of scheduled events."""
    rng = rand(root.cfg.seed, "watch-v1", root.tick, phase, draw)
    loss = min(100, max(0, root.cfg.shock_pct + rng.randint(-5, 5)))
    order = rng.randrange(2**32)
    arms = {}
    for policy in policies:
        w = root.fork(shock_pct=loss, support_daily=allowance if policy == "cash" else 0)
        w.projection = {"order_seed": order, "policy": policy, "per_person": allowance}
        offset = len(w.events)
        rows = w.run()[root.tick:]
        exposed = sum(r["population"] - r["births"] + r["deaths"] for r in rows)
        misses = sum(r["shortfall"] for r in rows)
        arms[policy] = {
            "onset": onset(rows), "shortfalls": misses, "exposure": exposed,
            "rate": misses / exposed if exposed else 0,
            "health_deaths": sum(e["kind"] == "death" and e["reason"] == "health"
                                 for e in w.events[offset:]),
            "peak": max(r["shortfall"] for r in rows),
            "series": [r["shortfall"] for r in rows],
            "exports": sum(e["credits"] for e in w.events[offset:]
                           if e["kind"] == "payment" and e["reason"] == "export"),
            "spent": root.public - w.public, "end": rows[-1]["population"],
            "event_hash": w.event_hash,
        }
    return {"loss_pct": loss, "order_seed": order, "arms": arms}


def rank(samples):
    """Rank by typical paired reduction in shortfalls, subject to outcome checks."""
    board = []
    for key in samples[0]["arms"]:
        arms = [x["arms"][key] for x in samples]
        base = [x["arms"]["shock"] for x in samples]
        avoided = [b["shortfalls"] - a["shortfalls"] for a, b in zip(arms, base)]
        deaths = [a["health_deaths"] - b["health_deaths"] for a, b in zip(arms, base)]
        wins = sum(v > 0 and d <= 0 and a["rate"] < b["rate"]
                   for v, d, a, b in zip(avoided, deaths, arms, base))
        safe = sum(deaths) <= 0 and sum(a["rate"] for a in arms) <= sum(b["rate"] for b in base)
        board.append({"policy": key, "label": LABELS[key], "eligible": safe,
                      "avoided": median(avoided), "range": [min(avoided), max(avoided)],
                      "extra_health_deaths": sum(deaths), "peak": median(a["peak"] for a in arms),
                      "exports_lost": median(b["exports"]-a["exports"] for a,b in zip(arms,base)),
                      "spent": median(a["spent"] for a in arms),
                      "wins": interval(wins, len(samples))})
    return sorted(board, key=lambda r: (not r["eligible"], -r["avoided"], r["spent"],
                                        POLICIES.index(r["policy"])))


def decide(search, validation):
    best = search[0]
    candidate = best["policy"]
    verdict = {"candidate": candidate, "action": "shock", "confidence": "low"}
    if candidate == "shock" or best["avoided"] <= 0:
        return dict(verdict, reason="No eligible response improved the median outcome during selection.")
    row = next(r for r in validation if r["policy"] == candidate)
    score = row["wins"]
    lo = score["wilson95_pct"][0]
    if not row["eligible"]:
        return dict(verdict, reason="The candidate failed the mortality or shortfall-rate check.")
    if validation[0]["policy"] != candidate or row["avoided"] <= 0:
        return dict(verdict, reason="The leading response did not retain its lead on fresh draws.")
    if score["n"] < 6 or score["pct"] < 60 or lo < 35:
        return dict(verdict, reason="Too little independent evidence of improvement. Keep monitoring.")
    level = "high" if lo >= 65 and score["n"] >= 10 else "moderate"
    return dict(verdict, action=candidate, confidence=level,
                reason="Led both rounds and passed the mortality, shortfall-rate and evidence checks.")


def assess(world, evidence, horizon, draws, checks, allowance, keep_exports=False):
    policies = tuple(p for p in POLICIES if not (keep_exports and p == "reserve"))
    # Rebuild the future schedule from observed replenishment alone. Never roll forward
    # the source world's configured drought, timing, duration or relief.
    root = Civilization.restore(world.snapshot())
    now = root.tick
    end = now + horizon
    root.cfg = replace(root.cfg, ticks=end, checkpoint=now, shock="drought",
                       shock_start=now+1, shock_end=end+1, shock_pct=evidence["loss_pct"],
                       support_daily=0)
    samples = [trial(root, i, "search", allowance, ("shock",)) for i in range(draws)]
    dates = [s["arms"]["shock"]["onset"] for s in samples if s["arms"]["shock"]["onset"]]
    report = {"signal": evidence, "horizon": horizon, "checkpoint": root.snapshot()["sha256"],
              "risk": interval(len(dates), draws), "onset": median(dates) if dates else None,
              "alert": len(dates)*2 >= draws, "search": samples}
    if not report["alert"]:
        return report
    for i, s in enumerate(samples):
        s["arms"].update(trial(root, i, "search", allowance, policies[1:])["arms"])
    board = rank(samples)
    fresh = [trial(root, i, "check", allowance, policies) for i in range(checks)]
    held = rank(fresh)
    report.update(selection=board, validation=held, checks=fresh, decision=decide(board, held))
    return report


def watch(cfg, draws=5, checks=10, horizon=28, keep_exports=False):
    """Monitor one unattended episode. Stop on a confirmed alert, then audit separately."""
    if type(keep_exports) is not bool:
        raise ValueError("keep_exports must be a boolean")
    if cfg.model_mode != "offline":
        raise ValueError("Watch requires an offline world")
    for key, value, lo, hi in (("draws", draws, 3, 30), ("checks", checks, 1, 60),
                               ("horizon", horizon, 2, 60)):
        if type(value) is not int or not lo <= value <= hi:
            raise ValueError(f"{key} must be between {lo} and {hi}")
    world = Civilization(replace(cfg, support_daily=0))
    obs, scans = [], []
    last = -8
    while world.tick < cfg.ticks:
        obs.append(observe(world))
        if world.tick - last < 8:
            continue
        evidence = signal(obs)
        if evidence is None:
            continue
        last = world.tick
        if last+horizon > 365:
            raise ValueError("Forecast extends beyond epoch 365. Shorten the episode or horizon.")
        scan = assess(world, evidence, horizon, draws, checks, cfg.support_daily, keep_exports)
        scans.append(scan)
        if scan["alert"] or len(scans) == 3:
            break
    stop = world.tick
    alert = bool(scans and scans[-1]["alert"])
    # The only ex-post step. Hold no aid fixed and never feed outcomes back to the selector.
    world.run()
    actual = onset(world.history)
    first = next((row["tick"] for row in world.history if row["shortfall"]), None)
    return {**({"keep_exports": True} if keep_exports else {}),
            "schema": "rehoboam.watch.v1", "synthetic": True, "config": asdict(cfg),
            "draws": draws, "checks": checks, "horizon": horizon, "scans": scans,
            "status": "alert" if alert else "limit" if stop < cfg.ticks else "clear",
            "through": stop, "history": [{"epoch": o["epoch"], "stocks": o["stocks"],
                                         "shortfall": o["shortfall"]} for o in obs],
            "audit": {"first_shortfall": first, "onset": actual,
            "lead": actual-stop if alert and actual is not None else None}}
