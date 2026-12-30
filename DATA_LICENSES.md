# Data sources and licences

## Device list (GUDID)

- **Source:** AccessGUDID, https://accessgudid.nlm.nih.gov/download/delimited
- **File:** https://accessgudid.nlm.nih.gov/release_files/download/AccessGUDID_Delimited_Full_Release_20261201.zip, 409 MB. Its MD5 matches the site.
- **Fetched:** 2026-12-31, with `scripts/fetch.py`.
- **Terms** (https://accessgudid.nlm.nih.gov/terms, read 2026-12-31): the page asks for the notice shown in our README and demo. It also says "Developers may not use the NLM name and/or logo in conjunction with their applications", so we use neither beyond that notice.
- **Copyright** (https://www.nlm.nih.gov/web_policies.html, read 2026-12-31): "Works produced by the U.S. government are not subject to copyright protection in the United States."
- **Parts we do not use:** the terms say that Dun & Bradstreet data "shall neither be used for any commercial purposes nor further disclosed for any purpose", so company names and company numbers are not read. GMDN terms need a licence for uses like this one, so that file is not read either.

## Device reports (MAUDE)

- **Source:** FDA, https://www.fda.gov/medical-devices/medical-device-reporting-mdr-how-report-medical-device-problems/mdr-data-files
- **File:** https://www.accessdata.fda.gov/MAUDE/ftparea/device.zip, reports of 2026 so far.
- **Fetched:** 2026-12-31, with `scripts/fetch.py`.
- **Terms** (https://open.fda.gov/license/, read 2026-12-31, the FDA's page for the same reports in its openFDA service): "unless otherwise noted, the content, data, documentation, code, and related materials on openFDA are public domain and made available with a Creative Commons CC0 1.0 Universal dedication". GMDN is an exception there too, and we do not use it.
- **What is read:** brand, device type, maker, model number, catalogue number, identifier and date. No patient data and no report text.

## In the repo

- No downloaded file.
- `examples/lines.json`: eight report lines, the names of up to five listed devices for each, and the identifiers and our own scores of the others that were weighed.
- `study/`: fitted weights and results.
- The devices in `tests/` are made up.

The MIT licence covers the code only.
