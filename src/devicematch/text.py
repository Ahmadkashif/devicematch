"""Turns a messy line into plain words and possible catalogue numbers."""

import re
import unicodedata

COMMON = set("THE OF AND FOR WITH A AN IN TO BY ON OR EA EACH BX BOX CS CASE PK PACK QTY REF CAT NO NUM MODEL ITEM MFR MFG INC LLC LTD CO CORP CORPORATION COMPANY GMBH AG AB SA SAS SRL BV DBA LP LIMITED".split())


def plain(text):
    text = unicodedata.normalize("NFKD", re.sub(r"[®™©]", " ", text)).encode("ascii", "ignore").decode()
    return re.sub(r"\s+", " ", text.upper()).strip()


def words(text):
    """Letters-only words, without form words."""
    return [w for w in re.findall(r"[A-Z]{2,}", plain(text)) if w not in COMMON]


def number(text):
    """A catalogue number without spaces, dashes, dots or leading zeros."""
    return re.sub(r"[^A-Z0-9]", "", plain(text)).lstrip("0")


def numbers(text):
    """Every piece of a line that could be a catalogue number, also when it was split by a space."""
    parts = [p for p in re.split(r"[\s,;:()|\[\]]+", plain(text)) if number(p)]
    out = {}
    for i in range(len(parts)):
        for n in (1, 2, 3):
            piece = number("".join(parts[i:i + n]))
            if i + n <= len(parts) and 3 <= len(piece) <= 30 and re.search(r"\d", piece):
                out[piece] = max(out.get(piece, 0), 1 if n == 1 else 0)
    for p in parts:  # "N-TSF365" may be listed as "TSF-365"
        cut = p.split("-")
        for a in range(len(cut)):
            for b in range(a + 1, len(cut) + 1):
                piece = number("".join(cut[a:b]))
                if 5 <= len(piece) <= 30 and re.search(r"\d", piece):
                    out.setdefault(piece, 0)
    return out  # 1 when it was written as one piece
