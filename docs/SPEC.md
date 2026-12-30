# devicematch: spec

**User.** Someone at a medical supply distributor who gets order lines in free text and needs the exact device behind each one.

**Core idea.** The FDA publishes a list of devices with official identifiers. FDA device reports hold messy descriptions together with the right identifier, so the matching can be measured.

## Acceptance criteria

1. A catalogue number is found with or without dashes, spaces, dots and leading zeros.
2. When two makers use the same number, the words of the line decide.
3. On devices first reported after the setup period, the exact device comes first more often than with a plain catalogue number lookup.
4. The confidence is honest: answers given 90% or more are right at least 90% of the time on the test lines.
5. A doubtful line gets `check` and a short list, not a sure answer. This includes listings that look the same, and lines without a number.
6. Restricted parts of the device list (company names, licensed terms) are not read.
7. Bad input gives a clear error, and the demo runs offline.

## Out of scope

- Unit of measure, prices and contracts.
- Devices that are not in the public list.
- Any advice on which device to use.
