"""Downloads the two public files into data/, once: the device list (409 MB) and this year's device reports (106 MB)."""

import shutil
import urllib.request
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data"
FILES = {"gudid.zip": "https://accessgudid.nlm.nih.gov/release_files/download/AccessGUDID_Delimited_Full_Release_20261201.zip",
         "device.zip": "https://www.accessdata.fda.gov/MAUDE/ftparea/device.zip"}

DATA.mkdir(exist_ok=True)
for name, url in FILES.items():
    path = DATA / name
    if not path.exists():
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "devicematch-fetch/0.1"}), timeout=120) as r, open(path.with_suffix(".part"), "wb") as f:
            shutil.copyfileobj(r, f)
        path.with_suffix(".part").rename(path)
    print(name, path.stat().st_size, "bytes")
