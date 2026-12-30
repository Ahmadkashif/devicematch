"""Writes examples/lines.json: a few test lines, with and without their number, and the devices that were weighed for each."""

import json
from pathlib import Path

from devicematch.match import Index, rank
from devicematch.reports import line, read

ROOT = Path(__file__).resolve().parents[1]
PICK = {"30382903672906": "Blood tube adapter", "00193489099754": "Wheelchair", "00883873911525": "Defibrillator", "00801741018183": "Foley catheter",
        "10080196034956": "Suction tip", "04953170307621": "Colonoscope", "05000223449858": "Wound dressing", "00844868021933": "Dental implant"}

index, found = Index(ROOT / "data/devices.db"), {}
models = json.loads((ROOT / "study/models.json").read_text())
for r in read(ROOT / "data/device.zip"):
    if r["di"] in PICK and r["month"] < found.get(r["di"], {"month": "9999"})["month"]:
        found[r["di"]] = r
out = []
for di, name in PICK.items():
    x = {"name": name, "month": found[di]["month"], "right": di, "asks": []}
    x["listed"] = dict(zip(("di", "brand", "model", "catalog", "about"), index.db.execute("SELECT di, brand, model, catalog, about FROM device WHERE di=?", (di,)).fetchone()))
    for kind, with_number in (("with a number", True), ("words only", False)):
        text = line(found[di], with_number)
        cands = rank(index.look(text), models[kind]["weights"])
        x["asks"].append({"kind": kind, "line": text, "weighed": [
            {"di": c["di"], "signals": [round(s, 5) for s in c["signals"]]} | ({k: c[k] for k in ("brand", "model", "catalog", "about", "count")} if i < 5 else {}) for i, c in enumerate(cands)]})
    out.append(x)
(ROOT / "examples/lines.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")) + "\n")
