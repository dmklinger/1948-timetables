# Brief for the index pages
You transcribe by eye the index pages at the front and back of two timetable books of 1948, in D:\timetables. They tell in which state each station lies, which company runs there and in which table it stands. No times here: these pages need their own short form. You need not read FORMAT.md.

Pages: `python tools/claim.py 4` (run in D:\timetables) gives you four pages that nobody else has. Do them one after the other, write each as soon as it is read, then stop. Each goes to transcripts/pages/NAME.txt (UTF-8).

Pictures: work/pages/NAME.jpeg, enlarged pieces with `python tools/crop.py NAME OUT.png x0 y0 x1 y1` (parts of the page from 0 to 1; OUT.png in work/crops/YOUR_LETTER/, make that folder). The print is small: read a column in about three pieces, each wide enough for one or two columns, never the whole page at once. Do not look at work/raw, data/, site-data/, docs/ or other people's transcripts: the value of your copy is that it was read from the picture alone.

Head, then one block `[index]` per list, one line per printed entry, in printed order (column by column, downwards), cells divided by ` | `:

    format: 2
    page: rail_1350
    printed: 1340
    kind: index
    text: INDEX OF RAILROAD STATIONS

    [signs]
    ▪ = (wording, only where the page itself explains it)

    [index] Glendale-Goff
    Glendale, Marshall Co., W. Va. | Balt. & Ohio▪ (a) (b)
    = (a) and (b) 100 yards apart
    Glendale Junction, Cal. | Southern Pacific▪ | Union Pacific▪
    Glendive, Mont. | North. Pac., 2, 21a, 28
    Glen Jean, O. | Detroit, Tol. & Iron (a) | Norfolk & West▪ (a)

- **Station indexes**: first cell town (county) and state as printed; then one cell per company, with its table numbers. A ditto mark (") under a town is another company of the same town: another cell, no new line. Lines that run on are joined. The small square is `▪`, the dagger `†`; letters such as (a) stay. Sentences between the entries begin with `= `.
- **Bus stations**: `Elmira, N.Y. | ▪Carpenter's Rapid Transit 2173 | ▪Central Grey 101-102-109 | Penn. Grey 10-39`; a town without company: `Emeigh, Pa. | 2034`. `(Cont'd)` at the head of a column belongs to the entry before it, if that is on your page; otherwise write `El Paso, Tex. (Cont'd) | ...`.
- **Index to Motor Coach Lines** (bus_0009-0033): `BLUE LINE, THE (BLi) | 2460e | 147 Pineywoods Ave., Springfield, 8, Massachusetts`: name with its letters, tables, office address; "See ..." lines as they are (`BURLINGTON TRAILWAYS | see National Trailways`). Leave out managers and other officers.
- **Bus depots** (bus_0929-0955): `PHILADELPHIA, PENNSYLVANIA | 1,931,334` and below it a line for each depot: `(a) | Bus Depot, Broad and Erie Ave., 3651 N. Broad St. | serves American-Burlington Buslines, Inc.; Frank Martz Coach Co., Inc.; Safeway Trailways | open daily 24 hours`. Agents and telephones are left out.
- **Points reached by water, air points, national parks, military posts, hospitals**: the same way: place | company or railroad station, tables or pages.
- Letters and figures exactly as printed, also where the spelling looks odd; what cannot be read is `?`, never a guess. States matter most: never supply one that is not printed.
- Advertisements and maps: one line `[skipped] what it is`.

After each page: `python tools/baseline.py NAME` (must say nothing is lost) and `work/venv/Scripts/python work/index_check.py NAME`: it lists lines of an old machine reading that it cannot find in yours. That reading is full of faults; look at those places in the picture again and correct only what the picture shows: mostly it is an entry that was skipped.

Be sparing with output, change no other files. At the end answer in at most eight lines: pages done, what could not be read.
