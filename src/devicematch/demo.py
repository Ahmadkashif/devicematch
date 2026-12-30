"""Offline demo: eight real report lines. The signals were saved, the ranking and the confidence are worked out here."""

import json
from pathlib import Path

from .match import confidence, rank

ROOT = Path(__file__).resolve().parents[2]
SURE = 0.9


def lines():
    models = json.loads((ROOT / "study/models.json").read_text())
    out = []
    for x in json.loads((ROOT / "examples/lines.json").read_text()):
        asks = []
        for a in x["asks"]:
            model = models[a["kind"]]
            best = [c for c in rank(a["weighed"], model["weights"])[:5] if "brand" in c]
            sure = confidence(best[0]["chance"], model["steps"])
            asks.append({"line": a["line"], "sure": int(sure * 100), "verdict": "match" if sure >= SURE else "check", "right": best[0]["di"] == x["right"],
                         "best": [{k: c[k] for k in ("di", "brand", "model", "catalog", "about")} for c in best]})
        out.append({"name": x["name"], "right": x["right"], "listed": x["listed"], "asks": asks})
    return out


def write(out: Path) -> None:
    rows, study = lines(), json.loads((ROOT / "study/results.json").read_text())
    page = (Path(__file__).parent / "page.html").read_text()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(page.replace("/*DATA*/null", json.dumps({"lines": rows, "study": study}, ensure_ascii=False).replace("</", "<\\/")))
    for r in rows:
        for a, kind in zip(r["asks"], ("with its number", "words only")):
            top = a["best"][0]
            print(f"{r['name']:<20}{kind:<17}{a['verdict']:<7}{a['sure']:>3}%  {top['di']:<16}{(top['catalog'] or top['model'])[:18]:<20}{'right' if a['right'] else 'wrong'}")
    s = study["with a number"]
    sure = s["devicematch"]["by_confidence"][0]
    print(f"\nSaved study: {s['devicematch']['lines']} later reports, one for each device, against {study['devices_in_the_list']:,} listed devices")
    print(f"  devicematch, exact identifier first: {s['devicematch']['right_pct']}%")
    print(f"  catalogue number lookup:             {s['catalogue number lookup']['right_pct']}%")
    print(f"  when it says 'match' ({sure['lines']} lines):   {sure['right_pct']}% right")
    print(f"  without the number:                  {study['words only']['devicematch']['right_pct']}%\nwrote", out)
