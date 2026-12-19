"""Paired conditional simulations from one immutable historical checkpoint."""
from dataclasses import asdict
from statistics import median
from .engine import digest
from .rehoboam import Civilization

ARMS = ("baseline", "shock", "cash", "supply")
METRICS = ("population", "shortfall", "mean_health", "employment", "trade_units")


def continuation(root, draw, policy):
    """Keep founder state and lifespan draws fixed. Vary only peer and labor order."""
    cfg = root.cfg
    if root.tick != cfg.checkpoint or policy not in ARMS or type(draw) is not int or draw < 0:
        raise ValueError("invalid continuation")
    branch = root.fork(shock="none" if policy == "baseline" else cfg.shock,
                       support_daily=cfg.support_daily if policy == "cash" else 0)
    # Draw zero is intentionally identical to the original forecast under that seed.
    order_seed = cfg.seed if draw == 0 else int(digest([cfg.seed, "order", draw])[:8], 16)
    branch.projection = {"order_seed": order_seed, "policy": policy, "per_person": cfg.support_daily}
    return branch


def trace(branch):
    cfg = branch.cfg
    start = cfg.checkpoint
    data = {k: [x[k] for x in branch.history] for k in METRICS}
    exposure = sum(x["population"] - x["births"] + x["deaths"] for x in branch.history[start:])
    misses = sum(data["shortfall"][start:])
    return {
        "series": data,
        "shortfalls": misses,
        "exposure": exposure,
        "rate": round(100 * misses / exposure, 3) if exposure else None,
        "end": branch.history[-1]["population"],
        "spent": cfg.support_budget - branch.public,
        "deliveries": sum(e["kind"] == "delivery" for e in branch.events),
        "event_hash": branch.event_hash,
    }


def compare(cfg, draws=5, world=None):
    if cfg.model_mode != "offline" or type(draws) is not int or not 1 <= draws <= 30:
        raise ValueError("Use 1 to 30 offline continuation draws")
    if cfg.shock_start > cfg.ticks or cfg.shock_start == cfg.shock_end:
        raise ValueError("Shock must overlap the forecast horizon")
    if world is None:
        root = Civilization(cfg)
    else:
        if world.cfg != cfg or world.tick > cfg.checkpoint or hasattr(world, "projection"):
            raise ValueError("Source must use this scenario and precede the fork")
        root = Civilization.restore(world.snapshot())
    root.run(cfg.checkpoint)
    checkpoint = root.snapshot()["sha256"]
    samples = []
    for i in range(draws):
        arms = {}
        for policy in ARMS:
            branch = continuation(root, i, policy)
            branch.run()
            arms[policy] = trace(branch)
        samples.append({"draw": i, "order_seed": branch.projection["order_seed"], "arms": arms})
    stats = {}
    for policy in ARMS:
        group = [x["arms"][policy] for x in samples]
        avoided = [x["arms"]["shock"]["shortfalls"] - x["arms"][policy]["shortfalls"]
                   for x in samples]
        for arm, delta in zip(group, avoided):
            arm["avoided"] = delta
        stats[policy] = {
            "bands": {key: [[min(values), median(values), max(values)]
                             for values in zip(*(arm["series"][key] for arm in group))]
                      for key in METRICS},
            "avoided": [min(avoided), median(avoided), max(avoided)],
            "improved": sum(v > 0 for v in avoided),
            "worse": sum(v < 0 for v in avoided),
            "ties": sum(v == 0 for v in avoided),
            **{key: median(a[key] for a in group) for key in ("end", "shortfalls", "spent", "deliveries")},
        }
    return {"schema":"rehoboam.comparison.v1", "synthetic":True, "config":asdict(cfg),
            "checkpoint_sha256":checkpoint, "draws":draws, "samples":samples, "summary":stats,
            "variation":"Future peer and labor order only. Bands are empirical min, median and max."}
