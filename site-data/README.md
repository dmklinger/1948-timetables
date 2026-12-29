# 1948 timetable data

Parsed from the Official Guide of the Railways (April 1948) and the Official Motor Coach Guide (July 1948).

| File | Contents |
|---|---|
| `places.json` | `[id, town, state, [table ids]]`: start here for a city search |
| `tables.json` | one summary line per timetable (operator, title, first and last town) |
| `operators.json` | companies and how many tables each has |
| `t/<page>.json` | full timetables; a table id such as `bus_0304_2` lives in `t/bus_0304.json` |

Each table has `mode` (bus, train, air), `operator`, `operator_from` (how the company was identified), `effective`, `timezone` and `source` (book and PDF page).
Each trip has `number`, `days`, `direction`, `confidence` and `segments`. Segments are separate legs or connections in one printed column, so do not assume one vehicle runs through all of them.
Times are 24-hour. `printed` is the scanner's raw reading. `days: null` means the running days were not read, not that it ran daily.

A stop with `"uncertain": true` was hard to read on the scan: show it, but mark it (about 1.6% of train times).

`confidence` matters. Hand-checked against random scans:

| Trips | Times right (hour, minute, AM/PM and station) |
|---|---|
| train, high | about 98% (12 wrong in roughly 510) |
| train, medium | about 90% (38 wrong in roughly 355), mostly whole columns sitting one line off |
| train, low | poor: do not rely on these |
| bus, high | about 99% |

Air tables were not checked. Known gaps: roughly 4% of clearly printed train times are missing, mostly tables printed sideways or with one train per row (PDF pages 303, 362, 385, 1199).
