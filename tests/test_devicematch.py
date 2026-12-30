import json
import re
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

from devicematch import cli, demo, study
from devicematch.build import build, listed
from devicematch.match import Index, confidence, rank
from devicematch.reports import FIELDS, line, read
from devicematch.text import number, numbers, words

ROOT = Path(__file__).resolve().parents[1]
MODELS = json.loads((ROOT / "study/models.json").read_text())

# Made-up devices.
DEVICES = [
    ("00111111000011", "SoftWrap", "SW-0410", "SW-0410", "Elastic bandage, 4 in x 10 yd", "10", "In Commercial Distribution"),
    ("00111111000028", "SoftWrap", "SW-0610", "SW-0610", "Elastic bandage, 6 in x 10 yd", "10", "In Commercial Distribution"),
    ("00222222000010", "FlowPump", "8100", "8100", "Infusion pump module", "1", "In Commercial Distribution"),
    ("00333333000019", "BoneLine", "8100", "8100", "Titanium bone screw", "1", "In Commercial Distribution"),
    ("00444444000018", "TwinTube", "TT-55", "TT-55", "Feeding tube", "1", "In Commercial Distribution"),
    ("00444444000025", "TwinTube", "TT-55", "TT-55", "Feeding tube", "1", "In Commercial Distribution"),
] + [(f"009999990{i:05}", f"Filler{'abcdefghij'[i % 10]}", f"F{i:05}", "", "surgical instrument tray", "1", "Not in Commercial Distribution") for i in range(400)]
REPORTS = [{"di": "00222222000010", "maker": "Northlake Medical", "month": "2026-05"}, {"di": "00333333000019", "maker": "Ostrava Implants", "month": "2026-11"}]


@pytest.fixture(scope="module")
def index(tmp_path_factory):
    path = tmp_path_factory.mktemp("db") / "devices.db"
    build(path, DEVICES, REPORTS, say=lambda *a: None)
    return Index(path)


def best(index, text):
    return cli.answer(text, index.look, MODELS)["best"]


@pytest.mark.parametrize("written, wanted", [("SW-0410", "SW0410"), ("sw 0410", "SW0410"), ("SW.0410", "SW0410"), ("000123-4", "1234")])
def test_numbers_match_however_they_are_written(written, wanted):
    assert number(written) == wanted and wanted in numbers(f"bandage {written} each")


def test_a_number_with_an_extra_letter_in_front_is_still_found():
    assert "TSF365" in numbers("implant N-TSF365")


def test_words_drop_marks_and_form_words():
    assert words("KYPHON® Xpede™ Bone Cement, 1 EA by the box") == ["KYPHON", "XPEDE", "BONE", "CEMENT"]


@pytest.mark.parametrize("text", ["softwrap SW0410", "bandage sw 0410 elastic", "SW-0410", "ELASTIC BANDAGE softwrap #SW.0410 10/bx"])
def test_finds_the_device_from_a_messy_line(index, text):
    assert best(index, text)[0]["di"] == "00111111000011"


def test_hard_the_same_number_at_two_makers_is_settled_by_the_words(index):
    assert best(index, "pump module 8100")[0]["di"] == "00222222000010"
    assert best(index, "titanium screw 8100")[0]["di"] == "00333333000019"


def test_hard_two_listings_that_look_the_same_are_never_a_sure_match(index):
    a = cli.answer("TwinTube feeding tube TT-55", index.look, MODELS)
    assert a["verdict"] == "check" and {c["di"] for c in a["best"][:2]} == {"00444444000018", "00444444000025"}


def test_makers_are_learned_from_earlier_reports_only(index):
    assert "NORTHLAKE" in index.maker("00222222000010")
    assert index.maker("00333333000019") == {}


def test_a_line_without_a_number_never_gets_a_sure_match(index):
    assert max(s for _, s in MODELS["words only"]["steps"]) < demo.SURE
    assert cli.answer("softwrap elastic bandage", index.look, MODELS)["verdict"] == "check"


def test_nothing_found(index):
    a = cli.answer("zzyzx", index.look, MODELS)
    assert a["verdict"] == "nothing found" and a["confidence"] == 0 and a["best"] == []


def test_strange_input_is_only_text(index):
    for text in ('" OR 1=1 --', "'; DROP TABLE device; --", "NEAR( * ) AND", "\u202e\x00 8100", "9" * 5000):
        cli.answer(text, index.look, MODELS)
    assert best(index, "SW-0410")


def test_confidence_rises_with_the_share_and_comes_from_counts():
    steps = study.calibrate([(i / 1000, i % 10 < i // 100) for i in range(1000)])
    assert [s for _, s in steps] == sorted(s for _, s in steps) and 0 < steps[0][1] and steps[-1][1] < 1
    assert confidence(0.0, steps) == steps[0][1] and confidence(1.0, steps) == steps[-1][1]


def test_rank_shares_add_up_and_ties_are_stable():
    c = [{"di": d, "signals": [s]} for d, s in (("b", 1), ("a", 1), ("c", 0))]
    r = rank(c, [2.0])
    assert [x["di"] for x in r] == ["a", "b", "c"] and abs(sum(x["chance"] for x in r) - 1) < 1e-9


def _reports(path, rows):
    head = list(FIELDS.values())
    text = "|".join(head) + "\n" + "".join("|".join(r) + "\n" for r in rows)
    with zipfile.ZipFile(path, "w") as z:
        z.writestr("DEVICE.txt", text)


def test_a_device_seen_earlier_is_never_a_test_device(tmp_path):
    row = lambda di, day: ("Brand", "Thing", "Maker", "M1", "C1", di, day)
    _reports(tmp_path / "r.zip", [row("00000000000001", "2026/10/02"), row("00000000000001", "2026/06/02"), row("00000000000002", "2026/08/02"), row("00000000000002", "2026/11/02"),
                                  row("00000000000003", "2026/11/02"), row("00000000000003", "2026/11/05"), row("00000000000004", "2026/11/05"), ("broken", "row")])
    tune, test, counts = study.split(tmp_path / "r.zip", lambda d: d != "00000000000004", 10)
    assert [x["di"] for x in tune] == ["00000000000002"] and [x["di"] for x in test] == ["00000000000003"]
    assert counts["identifiers_not_in_the_list"] == 1


def test_the_line_never_holds_the_answer(tmp_path):
    _reports(tmp_path / "r.zip", [("Brand", "Thing", "Maker", "M1", "UNKNOWN", "00000000000001", "2026/10/02")])
    x = next(read(tmp_path / "r.zip"))
    assert line(x) == "Brand Thing M1 Maker" and line(x, False) == "Brand Thing Maker"
    for e in json.loads((ROOT / "examples/lines.json").read_text()):
        assert all(e["right"] not in a["line"] for a in e["asks"])


def test_company_names_in_the_list_are_not_read(tmp_path):
    head = ["PrimaryDI", "companyName", "brandName", "versionModelNumber", "catalogNumber", "deviceDescription", "deviceCount", "deviceCommDistributionStatus", "dunsNumber"]
    with zipfile.ZipFile(tmp_path / "g.zip", "w") as z:
        z.writestr("device.txt", "|".join(head) + "\n1|SECRETCO|B|M|C|D|1|In Commercial Distribution|999\nshort|row\n")
    assert list(listed(tmp_path / "g.zip")) == [["1", "B", "M", "C", "D", "1", "In Commercial Distribution"]]


def test_fit_learns_which_signal_matters():
    cases = [([{"di": "r", "signals": [1, i % 2, 0, 0, 0, 0, 0]}, {"di": "w", "signals": [0, 1 - i % 2, 0, 0, 0, 0, 0]}], "r") for i in range(20)]
    w = study.fit(cases)
    assert w[0] > w[1] + 1


def test_saved_study_beats_the_lookup():
    r = json.loads((ROOT / "study/results.json").read_text())["with a number"]
    assert r["devicematch"]["right_pct"] > r["catalogue number lookup"]["right_pct"] + 5
    assert r["devicematch"]["by_confidence"][0]["right_pct"] > 97


def test_command_line_errors(capsys, tmp_path, monkeypatch):
    assert cli.main(["match", "  "]) == 2 and "empty" in capsys.readouterr().err
    monkeypatch.setattr(cli, "ROOT", tmp_path)
    assert cli.main(["match", "pump"]) == 2 and "scripts/fetch.py" in capsys.readouterr().err


def test_demo_is_offline_and_self_contained(tmp_path):
    out = tmp_path / "index.html"
    run = subprocess.run([sys.executable, "-m", "devicematch.cli", "demo", "--out", str(out)], capture_output=True, text=True, timeout=60)
    assert run.returncode == 0 and "wrote" in run.stdout and "wrong" in run.stdout
    page = out.read_text()
    assert "/*DATA*/null" not in page and not re.search(r"(src|href)=|@import|url\(", page)
