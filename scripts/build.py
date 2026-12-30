"""Builds data/devices.db from the two downloads. Takes about two minutes and 1 GB of disk."""

from pathlib import Path

from devicematch.build import build, listed
from devicematch.reports import read

DATA = Path(__file__).resolve().parents[1] / "data"
build(DATA / "devices.db", listed(DATA / "gudid.zip"), read(DATA / "device.zip"))
