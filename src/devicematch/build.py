"""Builds the search index: one row per device, a number index, a word index, and which maker owns which code prefix."""

import io
import sqlite3
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from .reports import prefix
from .text import number, words

MAKERS_UNTIL = "2026-07"  # later reports are for tuning and testing
KEEP = ("PrimaryDI", "brandName", "versionModelNumber", "catalogNumber", "deviceDescription", "deviceCount", "deviceCommDistributionStatus")


def listed(path):
    """The device list, without company names: part of that data has its own terms."""
    with zipfile.ZipFile(path) as z, io.TextIOWrapper(z.open("device.txt"), "utf-8", errors="replace", newline="\n") as f:
        head = next(f).rstrip("\r\n").split("|")
        at = [head.index(k) for k in KEEP]
        for line in f:
            r = line.rstrip("\r\n").split("|")
            if len(r) == len(head):
                yield [r[i] for i in at]


def build(path: Path, devices, reports, say=print):
    path.unlink(missing_ok=True)
    db = sqlite3.connect(path)
    db.executescript("PRAGMA journal_mode=OFF; PRAGMA synchronous=OFF; PRAGMA cache_size=-200000; PRAGMA temp_store=FILE;"
                     "CREATE TABLE device(id INTEGER PRIMARY KEY, di TEXT, brand TEXT, model TEXT, catalog TEXT, about TEXT, count TEXT, sold INT);"
                     "CREATE TABLE num(n TEXT, id INT);"
                     "CREATE VIRTUAL TABLE word USING fts5(w, content='', detail=none);")
    dev, num, word, i = [], [], [], 0

    def flush():
        db.executemany("INSERT INTO device VALUES(?,?,?,?,?,?,?,?)", dev)
        db.executemany("INSERT INTO num VALUES(?,?)", num)
        db.executemany("INSERT INTO word(rowid, w) VALUES(?,?)", word)
        dev.clear(), num.clear(), word.clear()

    for i, (di, brand, model, catalog, about, count, status) in enumerate(devices, 1):
        dev.append((i, di, brand, model, catalog, about[:200], count, int(status.startswith("In "))))
        num += [(n, i) for n in {number(model), number(catalog)} if 3 <= len(n) <= 30]
        word.append((i, " ".join(sorted(set(words(f"{brand} {about[:200]}"))))))
        if len(dev) == 50000:
            flush()
            if i % 1000000 == 0:
                say(i, "devices so far")
    flush()
    db.executescript("CREATE INDEX num_n ON num(n); CREATE INDEX device_di ON device(di);"
                     "CREATE VIRTUAL TABLE vocab USING fts5vocab('word', 'row'); CREATE TABLE df AS SELECT term, doc FROM vocab; CREATE INDEX df_t ON df(term);")
    known = makers(db, reports)
    db.commit()
    db.close()
    say(i, "devices,", known, "code prefixes with a known maker")


def makers(db, reports):
    """Which maker words go with which code prefix, from earlier reports."""
    seen, by_prefix = {}, defaultdict(dict)
    for r in reports:
        if r["month"] > MAKERS_UNTIL:
            continue
        if r["di"] not in seen:
            seen[r["di"]] = db.execute("SELECT 1 FROM device WHERE di=?", (r["di"],)).fetchone() is not None
        if seen[r["di"]]:
            by_prefix[prefix(r["di"])].setdefault(r["di"], r["maker"])
    db.execute("CREATE TABLE maker(prefix TEXT, w TEXT, share REAL)")
    for p, dis in by_prefix.items():
        count = Counter(w for m in dis.values() for w in set(words(m)))
        db.executemany("INSERT INTO maker VALUES(?,?,?)", [(p, w, c / len(dis)) for w, c in count.items()])
    db.execute("CREATE INDEX maker_p ON maker(prefix)")
    return len(by_prefix)
