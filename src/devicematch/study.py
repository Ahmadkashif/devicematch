"""Tunes on reports from August and September 2026, tests on devices first reported in October or November."""

import math
import random
from multiprocessing import Pool
from pathlib import Path

from .build import MAKERS_UNTIL
from .match import SIGNALS, Index, confidence, rank
from .reports import line, read
from .text import number

TUNE_UNTIL = "2026-09"


def split(path, listed, size):
    """One report for each device. A device counts for the period in which it is first seen."""
    first, reports, absent = {}, {}, set()
    for x in read(path):
        if x["di"] in absent:
            continue
        if x["di"] not in first:
            if not listed(x["di"]):
                absent.add(x["di"])
                continue
            first[x["di"]] = x["month"]
        if x["month"] < first[x["di"]]:
            first[x["di"]] = x["month"]
        reports.setdefault((x["di"], x["month"]), x)
    tune = [d for d, m in first.items() if MAKERS_UNTIL < m <= TUNE_UNTIL]
    test = [d for d, m in first.items() if m > TUNE_UNTIL]
    pick = lambda dis, seed: [reports[d, first[d]] for d in random.Random(seed).sample(sorted(dis), min(size, len(dis)))]
    return pick(tune, 1), pick(test, 2), {"devices_to_tune": len(tune), "devices_to_test": len(test), "identifiers_not_in_the_list": len(absent), "identifiers_in_the_list": len(first)}


def fit(cases, rounds=150):
    """Finds the weights that give the right device the largest share (conditional logit, plain gradient steps)."""
    rng, sets = random.Random(3), []
    for cands, di in cases:
        right = [c["signals"] for c in cands if c["di"] == di]
        if right:
            wrong = [c["signals"] for c in cands if c["di"] != di]
            sets.append((right[0], rng.sample(wrong, min(60, len(wrong)))))
    w, step = [1.0] * len(SIGNALS), [0.0] * len(SIGNALS)
    for r in range(rounds):
        g = [-0.001 * v for v in w]
        for right, wrong in sets:
            score = [sum(a * b for a, b in zip(w, s)) for s in (right, *wrong)]
            hi = max(score)
            e = [math.exp(v - hi) for v in score]
            t = sum(e)
            for j in range(len(w)):
                g[j] += (right[j] - sum(p * s[j] for p, s in zip(e, (right, *wrong))) / t) / len(sets)
        step = [0.9 * a + b for a, b in zip(step, g)]
        w = [a + 1.0 * b for a, b in zip(w, step)]
    return [round(v, 3) for v in w]


def calibrate(answers, bins=8):
    """Shares of the best candidate, cut into equal groups, with how often each group was right."""
    answers = sorted(answers)
    steps, size = [], len(answers) / bins
    for b in range(bins):
        part = answers[round(b * size):round((b + 1) * size)]
        steps.append([part[-1][0], (sum(ok for _, ok in part) + 1) / (len(part) + 2)])  # never quite 0 or 100%
    for i in range(1, bins):  # a larger share never gets a lower confidence
        steps[i][1] = max(steps[i][1], steps[i - 1][1])
    steps[-1][0] = 1.0
    return [[round(a, 4), round(b, 3)] for a, b in steps]


def same_product(c, truth):
    return number(c["catalog"] or c["model"]) == number(truth["catalog"] or truth["model"]) and c["brand"] == truth["brand"]


def _start(path):
    global _index
    _index = Index(path)


def _look(text):
    return _index.look(text)


def looks(path, texts):
    with Pool(4, _start, (path,)) as pool:
        return pool.map(_look, texts, chunksize=20)


def lookup(index, x):
    """Baseline: find the catalogue number, or else the model number, in the list. Take the first device that has it."""
    for text in (x["catalog"], x["model"]):
        if len(number(text)) >= 3:
            ids = [d for d, in index.db.execute("SELECT di FROM num JOIN device USING(id) WHERE n=? ORDER BY di LIMIT 1000", (number(text),))]
            if ids:
                return ids
    return []


def share(flags):
    flags = list(flags)
    return round(100 * sum(flags) / len(flags), 1) if flags else None


def measure(cases, model, truth):
    """`cases`: (candidates, right identifier). `truth`: the listed device behind each identifier."""
    rows, near = [], 0
    for cands, di in cases:
        r = rank(cands, model["weights"])
        ok = bool(r) and r[0]["di"] == di
        same = ok or bool(r) and same_product(r[0], truth[di])
        rows.append((confidence(r[0]["chance"], model["steps"]) if r else 0.0, ok, same, any(c["di"] == di for c in r[:5])))
        near += any(c["di"] == di for c in cands)
    groups = []
    for lo, hi in ((0.9, 1.01), (0.7, 0.9), (0.4, 0.7), (0, 0.4)):
        part = [x for x in rows if lo <= x[0] < hi]
        if part:
            groups.append({"confidence": f"{round(lo * 100)}% or more" if hi > 1 else f"{round(lo * 100)} to {round(hi * 100)}%", "lines": len(part), "said_pct": round(100 * sum(x[0] for x in part) / len(part), 1), "right_pct": share(x[1] for x in part)})
    return {"lines": len(rows), "right_pct": share(x[1] for x in rows), "right_product_pct": share(x[2] for x in rows), "in_first_five_pct": share(x[3] for x in rows), "in_candidates_pct": round(100 * near / len(cases), 1), "by_confidence": groups}


def run(data: Path, size=2000):
    path = data / "devices.db"
    index = Index(path)
    device = lambda di: index.db.execute("SELECT di, brand, model, catalog FROM device WHERE di=?", (di,)).fetchone()
    tune, test, counts = split(data / "device.zip", lambda d: device(d) is not None, size)
    truth = {x["di"]: dict(zip(("di", "brand", "model", "catalog"), device(x["di"]))) for x in test}
    models, result = {}, {"counts": counts, "devices_in_the_list": index.total}
    for name, with_numbers in (("with a number", True), ("words only", False)):
        found = looks(path, [line(x, with_numbers) for x in tune + test])
        cases = [(c, x["di"]) for c, x in zip(found, tune + test)]
        first, second, last = cases[:len(tune) // 2], cases[len(tune) // 2:len(tune)], cases[len(tune):]
        weights = fit(first)
        ranked = [(rank(c, weights), di) for c, di in second]
        models[name] = {"weights": weights, "steps": calibrate([(r[0]["chance"], r[0]["di"] == di) for r, di in ranked if r])}
        result[name] = {"devicematch": measure(last, models[name], truth)}
        plain = {"weights": [0, 0, 1, 1, 0, 0, 0], "steps": [[1.0, 0.0]]}
        m = measure(last, plain, truth)
        result[name]["shared words only"] = {k: m[k] for k in ("lines", "right_pct", "right_product_pct", "in_first_five_pct")}
    base = [(lookup(index, x), x["di"]) for x in test]
    result["with a number"]["catalogue number lookup"] = {"lines": len(base), "right_pct": share(bool(b) and b[0] == di for b, di in base), "in_first_five_pct": share(di in b[:5] for b, di in base),
                                                          "one_hit_pct": share(len(b) == 1 for b, _ in base), "nothing_found_pct": share(not b for b, _ in base),
                                                          "right_product_pct": share(bool(b) and same_product(dict(zip(("di", "brand", "model", "catalog"), device(b[0]))), truth[di]) for b, di in base)}
    return models, result
