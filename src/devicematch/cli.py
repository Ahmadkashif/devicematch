import argparse
import json
import sys
from pathlib import Path

from . import demo, study
from .demo import SURE
from .match import Index, confidence, rank
from .text import numbers

ROOT = Path(__file__).resolve().parents[2]


def answer(line, look, models):
    """The best devices for a line, and what to do with them."""
    has_number = any(whole for whole in numbers(line).values())
    model = models["with a number" if has_number else "words only"]
    best = rank(look(line), model["weights"])[:5]
    sure = confidence(best[0]["chance"], model["steps"]) if best else 0.0
    verdict = "match" if sure >= SURE else "check" if best else "nothing found"
    return {"line": line, "verdict": verdict, "confidence": sure, "best": [{k: c[k] for k in ("di", "brand", "model", "catalog", "about", "count")} for c in best]}


def show(a):
    print(f"{a['line']}\n  {a['verdict']}, confidence {int(a['confidence'] * 100)}%")
    for c in a["best"][:1 if a["verdict"] == "match" else 3]:
        print(f"    {c['di']}  {c['brand']}  {c['catalog'] or c['model']}  {c['about'][:70]}  (holds {c['count'] or '?'})")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="devicematch", description="Matches a short device description to its official device identifier.")
    sub = p.add_subparsers(dest="command", required=True)
    m = sub.add_parser("match", help="match one line, or each line of standard input with -")
    m.add_argument("line")
    m.add_argument("--json", action="store_true")
    sub.add_parser("study", help="rerun the measurements, needs the downloads")
    d = sub.add_parser("demo", help="offline demo, writes a page")
    d.add_argument("--out", type=Path, default=Path("demo/index.html"))
    a = p.parse_args(argv)
    try:
        if a.command == "match":
            lines = [x.strip() for x in sys.stdin if x.strip()] if a.line == "-" else [a.line.strip()]
            if not any(lines):
                raise ValueError("the line is empty")
            index, models = Index(ROOT / "data/devices.db"), json.loads((ROOT / "study/models.json").read_text())
            answers = [answer(x, index.look, models) for x in lines]
            print(json.dumps(answers, indent=1)) if a.json else [show(x) for x in answers]
            return int(any(x["verdict"] != "match" for x in answers))
        if a.command == "study":
            models, result = study.run(ROOT / "data")
            (ROOT / "study/models.json").write_text(json.dumps(models, indent=1) + "\n")
            (ROOT / "study/results.json").write_text(json.dumps(result, indent=1) + "\n")
            print(json.dumps(result, indent=1))
        else:
            demo.write(a.out)
    except (ValueError, OSError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
