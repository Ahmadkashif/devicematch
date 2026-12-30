# devicematch

Hospitals and suppliers describe the same bandage or pump in many ways, so an order line often does not say which exact product is meant. devicematch looks a messy line up in the FDA's public list of 5.3 million devices and gives the official device identifier, with a confidence.

![Demo page: a messy line for a blood tube adapter, the matched device and its identifier, and the test results](demo/screenshot.png)

## Quick start

```sh
uv run devicematch demo                                     # offline, writes demo/index.html

uv run python scripts/fetch.py                              # two downloads, about 520 MB
uv run python scripts/build.py                              # the search index, about 2 minutes and 1 GB of disk
uv run devicematch match "coated vicryl suture VCP945H"
uv run devicematch match - < lines.txt                      # one line each, add --json for a program
```

The answer is `match` (confidence 90% or more), `check` (a person should choose from the list) or `nothing found`.

## How it works

1. **Read the line.** Every piece that could be a catalogue number is tried without dashes, dots and leading zeros, also when a space cut it in two.
2. **Find up to 200 devices** that share a number or rare words with the line.
3. **Score them** with seven signals: the number, a second number, shared words, brand words, sizes, the maker, and whether the device is still sold. Which maker uses which identifier prefix is learned from earlier FDA reports.
4. **Give a confidence.** It is how often answers with a similar lead were right on earlier reports. If two listings look the same, the confidence drops.

The seven weights are fitted on 1,000 lines in seconds, and the confidence on 1,000 others. No language model is used.

## Measured results

The test lines come from FDA device reports that also state the identifier. Each line is the report's brand, device type, catalogue and model number, and maker. The setup used reports up to September 2026. The test used 2,000 devices first seen in this year's reports in October or November, one line each.

| Method | Exact device first | Same product first | In the first five |
|---|---|---|---|
| **devicematch** | **86.5%** | 91.3% | 94.2% |
| Look up the catalogue number, take the first hit | 74.3% | 78.3% | 89.5% |
| Count shared words | 16.4% | 17.9% | 34.2% |
| **devicematch, line without any number** | **23.2%** | 24.6% | 37.9% |
| Count shared words, line without any number | 10.8% | 11.8% | 27.1% |

"Same product" means the same brand and catalogue number, listed under another identifier.

| Confidence given | Lines | Average confidence | Really right |
|---|---|---|---|
| 90% or more (`match`) | 1,232 | 98.9% | 98.6% |
| 70 to 90% | 527 | 85.1% | 82.5% |
| 0 to 40% | 241 | 34.6% | 33.2% |

So it settles 62% of the lines by itself and sends the rest to a person. **Without a catalogue number it is not good enough to use alone**, and it never says `match` for such a line.

```sh
uv run devicematch study    # needs the downloads, about 2 minutes
```

## Limits

- **These are not purchase orders.** We found no public hospital orders, so FDA reports stand in. Their numbers are probably cleaner than those in real orders. Expect lower results there.
- **A quarter of the identifiers are not in the list.** Of 23,649 identifiers in the 2026 reports, 6,040 are not listed as a device's main identifier. They are left out of the test. For such a device the tool may still offer another one.
- A sure answer can be wrong: 17 of the 1,232 were.
- We take the identifier in the report as the truth, and reports can contradict themselves. The dental implant in the demo gives number XIFNT3285 but the identifier of XIFNT3211. We count that as our mistake.
- It does not read the unit of measure, prices or contracts.
- It is not medical advice. Never use it to pick a device for a patient.

## Data

The FDA's public device list and device reports. The downloads are not in this repo. See [DATA_LICENSES.md](DATA_LICENSES.md).

This product uses publicly available data from the National Library of Medicine (NLM), National Institutes of Health, Department of Health and Human Services; NLM is not responsible for the product and does not endorse or recommend this or any other product.

## Licence

MIT, for the code.
