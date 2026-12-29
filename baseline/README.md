# The two guides as data

One file per printed page: `pages/rail_0203.json` (Official Guide of the Railways, April 1948), `pages/bus_0468.json` (Official Motor Coach Guide, July 1948). They hold what is **printed**, cell by cell, and nothing that anybody concluded from it. All that comes later (trips, days, places, companies, connections) is derived from these files by program. The scans are not needed for it.

    scan  ->  transcripts/pages/*.txt  ->  baseline/pages/*.json  ->  trips and tables  ->  site
              read by eye,                 tokens: the same,          rules (may be wrong,
              FORMAT.md                    machine-readable           can be run again)

- A mistake in **reading** is corrected in the transcript, and nowhere else. A mistake in **understanding** is corrected in the rules. No later step changes a figure.
- `python tools/baseline.py` makes the files again, writes every page back from its JSON and compares it with the transcript line for line: it fails if a line was lost.

## A page

`page`, `scan` (picture), `book`, `format` (that of the transcript; 1: dots and dashes were not told apart yet), `head` (printed page number, kind, company, headings), `signs`, `tables`, `notes`, `equipment`, `fares`, `skipped` (what was left out, named). Every part has `line`, its line in the transcript, which is also the order of the page. `table` in a note is the table it stands behind (-1: before the first).

**signs**: `sign`, `text` (the full wording), `looks` (description where there is no such character).

**A table**: `type` (table, or train: one train printed as a list), `id` (printed number), `title`, `layout`:
- `columns`: a column is a train or bus, a row is a town
- `across`: a row is a trip, the towns stand on top
- `departures`: every figure is a trip of its own

`head` (`at`: where it stands on the page, as parts of the picture; `date`, `clock`, `company`, `reads` ...), `signs` (explained only there), `columns` (`head`: number above it, `side`: left or right of the towns, `days`), `about` (names, notes and kinds of columns: `what`, `columns`, `rows`, `text`), `rows`, and `uses`: every sign that occurs in the table, with its wording.

**A row** has a `type`: `stop`, `marks` (the line of AM and PM), `trip` (across), `rule` (line or gap across the table), `text` (words between the rows), `block` (another company or branch begins), `open` and `close` (rows held by a brace). A stop has `stop`: `name` as printed, `at` (lv, ar), `miles`, `marks` (signs beside it), `more` (elevation ...), `means` (what a short form stands for).

**A cell** has `c` (which column), `raw` (exactly what the transcript has) and `t`:

| t | is | also |
|---|---|---|
| `time` | a time | `h`, `m`, `pm`, `min` (minutes after midnight), `signs` |
| `dash` | – – : passes without stopping | |
| `dots` | ..... or blank: does not run here | |
| `nothing` | one of these two, not told apart (format 1) | |
| `sign` | a sign alone (flag stop without a time) | `signs` |
| `half` | AM, PM, Noon, Night | `half` |
| `head` | a train number inside a column | `text` |
| `arrow` | goes on in another column | |
| `text` | words or a date | `text` |
| `illegible` | cannot be read | |

`sure: false`: the reader was in doubt.
