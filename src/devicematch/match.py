"""Finds devices for a line and scores them with a few plain signals."""

import math
import re
import sqlite3
from collections import defaultdict
from pathlib import Path

from .reports import prefix
from .text import number, numbers, words

SIGNALS = ("number", "second number", "words of the line", "words of the brand", "sizes", "maker", "still sold")
DEEP = 200  # candidates that get every signal
SHARED = 300  # a number on more devices than this says little


class Index:
    def __init__(self, path: Path):
        if not Path(path).exists():
            raise ValueError(f"{path} is missing. Run: uv run python scripts/fetch.py, then uv run python scripts/build.py")
        self.db = sqlite3.connect(f"file:{path}?mode=ro", uri=True)
        self.total = self.db.execute("SELECT max(id) FROM device").fetchone()[0]
        self.rare, self.makers = {}, {}

    def idf(self, w):
        if w not in self.rare:
            row = self.db.execute("SELECT doc FROM df WHERE term=?", (w.lower(),)).fetchone()
            self.rare[w] = math.log(self.total / (1 + row[0])) if row else 0.0
        return self.rare[w]

    def maker(self, di):
        p = prefix(di)
        if p not in self.makers:
            self.makers[p] = dict(self.db.execute("SELECT w, share FROM maker WHERE prefix=?", (p,)))
        return self.makers[p]

    def candidates(self, line):
        """Returns {id: [numbers that hit]} from the number index and the word index."""
        hits = defaultdict(list)
        for n, whole in numbers(line).items():
            ids = [i for i, in self.db.execute("SELECT id FROM num WHERE n=? LIMIT ?", (n, SHARED + 1))]
            if len(ids) <= SHARED:
                for i in ids:
                    hits[i].append((n, len(set(ids)), whole))
        known = sorted((w for w in set(words(line)) if self.idf(w) > 2), key=lambda w: (-self.idf(w), w))[:5]
        for k in (4, 3, 2):
            if len(known) >= k:
                for skip in range(-1, k if k < len(known) else 0):
                    pick = known[:k] if skip < 0 else [w for j, w in enumerate(known[:k + 1]) if j != skip]
                    for i, in self.db.execute("SELECT rowid FROM word WHERE word MATCH ? LIMIT 200", (" AND ".join(f'"{w}"' for w in pick),)):
                        hits.setdefault(i, [])
        early = list(dict.fromkeys(w for w in words(line) if self.idf(w) > 2))[:3]  # the brand usually comes first
        some = [[w] for w in known if self.idf(w) > math.log(self.total / 500)] + [early[:2], early[:3], early[:1], early[1:3]]
        for pick in some:
            if pick:
                for i, in self.db.execute("SELECT rowid FROM word WHERE word MATCH ? LIMIT 500", (" AND ".join(f'"{w}"' for w in pick),)):
                    hits.setdefault(i, [])
        return hits

    def look(self, line):
        """Every candidate with its signals."""
        hits, mine, sizes = self.candidates(line), set(words(line)), set(numbers(line))
        ids, rows = list(hits), []
        for k in range(0, len(ids), 500):
            part = ids[k:k + 500]
            rows += self.db.execute(f"SELECT id, di, brand, model, catalog, about, count, sold FROM device WHERE id IN ({','.join('?' * len(part))})", part)
        weigh = lambda ws: math.fsum(map(self.idf, ws))
        whole = weigh(mine) or 1.0
        if len(rows) > DEEP:  # a quick first look keeps the slow part short
            quick = lambda r: (5 * bool(hits[r[0]]) + weigh(mine.intersection(words(r[2] + " " + r[5]))) / whole + weigh(mine.intersection(words(r[2]))) / whole, -r[0])
            rows = sorted(rows, key=quick, reverse=True)[:DEEP]
        out = []
        for i, di, brand, model, catalog, about, count, sold in rows:
            theirs, b, m = set(words(f"{brand} {about}")), set(words(brand)), self.maker(di)
            found = sorted({n: (shared, w) for n, shared, w in hits[i]}.items(), key=lambda t: t[1][0])
            strength = lambda t: (1 + t[1][1]) / 2 * min(1, len(t[0]) / 6) / (1 + math.log(t[1][0]))
            own = {number(model), number(catalog)}
            text_sizes = set(numbers(f"{brand} {about}")) - own
            s = [strength(found[0]) if found else 0.0, strength(found[1]) if len(found) > 1 else 0.0, weigh(mine & theirs) / whole, weigh(mine & b) / (weigh(b) or 1.0),
                 len(sizes & text_sizes) / (1 + len(text_sizes)), math.fsum(m.get(w, 0) * self.idf(w) for w in mine) / whole if m else 0.0, float(sold)]
            out.append({"di": di, "brand": brand, "model": model, "catalog": catalog, "about": about, "count": count, "signals": s})
        return out


def rank(cands, weights):
    """Best first. `chance` is each candidate's share when all are weighed against each other."""
    if not cands:
        return []
    for c in cands:
        c["score"] = sum(w * s for w, s in zip(weights, c["signals"]))
    cands.sort(key=lambda c: (-c["score"], c["di"]))
    base = cands[0]["score"]
    total = sum(math.exp(c["score"] - base) for c in cands)
    for c in cands:
        c["chance"] = math.exp(c["score"] - base) / total
    return cands


def confidence(chance, steps):
    """Turns the share of the best candidate into how often such answers were right on earlier reports."""
    return next(right for upto, right in steps if chance <= upto)
