"""Reads device lines from FDA report files. Only the fields that describe the device are kept."""

import io
import re
import zipfile

FIELDS = {"brand": "BRAND_NAME", "generic": "GENERIC_NAME", "maker": "MANUFACTURER_D_NAME", "model": "MODEL_NUMBER", "catalog": "CATALOG_NUMBER", "di": "UDI-DI", "month": "DATE_RECEIVED"}
EMPTY = {"", "NA", "N/A", "UNKNOWN", "UNK", "NI", "*", "NONE", "ASKU", "SEE H10", "NOT APPLICABLE", "NOT AVAILABLE", "UNKNOWN DEVICE"}


def read(path):
    """Yields reports that give a brand and a device identifier."""
    with zipfile.ZipFile(path) as z, io.TextIOWrapper(z.open(z.namelist()[0]), "latin-1", newline="\n") as f:
        head = next(f).rstrip("\r\n").split("|")
        at = {k: head.index(v) for k, v in FIELDS.items()}
        for line in f:
            r = line.rstrip("\r\n").split("|")
            if len(r) != len(head):
                continue
            x = {k: "" if r[i].strip().upper() in EMPTY else r[i].strip() for k, i in at.items()}
            x["month"] = x["month"][:7].replace("/", "-")
            if x["brand"] and re.fullmatch(r"[0-9A-Z]{6,25}", x["di"]):
                yield x


def prefix(di):
    """The part of an identifier that belongs to the maker, roughly."""
    return di[1:8] if di.isdigit() and len(di) == 14 else di[:4]


def line(x, with_numbers=True):
    """The report as one messy line, the way a buyer would type it."""
    parts = [x["brand"], x["generic"][:60]]
    if with_numbers:
        parts += [x["catalog"], x["model"] if x["model"] != x["catalog"] else ""]
    return " ".join(p for p in [*parts, x["maker"]] if p)
