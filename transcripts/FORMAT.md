# How a page is transcribed  (format 2)

These files are the ground everything else is built on: `tools/baseline.py` turns each into `baseline/pages/NAME.json`, every cell a token, and trips are derived from those and never from the scans again. So what a page says about service must be in here, **as it is printed**: what it means is decided later.

One text file per scanned page: `transcripts/pages/rail_0203.txt` (UTF-8). Copy what is **printed**, from the picture, never from the old software reading (`work/raw`, `data/pages`, `site-data`) and never from memory. A figure you cannot make out gets `?` after it (`1159?`), or `?` alone. Never guess silently.

## Head of the file

    format: 2
    page: rail_0203
    printed: 193                         page number as printed
    kind: timetable                      timetable | through | equipment | notes | air | ship | fares | stations | index | officers | map | ad | blank   (several: "timetable, equipment")
    company: New York Central System     the heading of the page
    text: The Water Level Route          any other heading or slogan that says something about the service

## Signs

    [signs]
    * = Daily
    b = Stops on signal to discharge revenue passengers from beyond Indianapolis
    □ = Motor train between Indianapolis and Springfield

Every sign that the page explains, with its **full wording**. Signs explained only for one table go under that table. A line of signs that belongs to the whole guide counts too. Where a sign has no exact character take the nearest and describe it once: `◗ (half moon) = ...`. Use the same character in the table. A sign that is used but explained nowhere: `x = ? not explained`. Where two tables of a page use one sign for different things, put it under each table.
The same character for the same sign on every page: `* † ‡ § ¶ ‖ # ◊ ♦ ◆ ■ □ ▲ △ ▼ ▽ ● ○ ⊙ ⊡ ★ ☆ ◗ ❡ ✠ ✤ ♮ ♯ ⁑ ø ♟ ☗`, an hourglass or bow tie `⧗`, a rail-auto or car sign `{rail-auto}`, a crossed knife and fork `{meal}`.

## Tables

    [table 15] Indianapolis and Cleveland
    at: 0.10 0.12 0.62 0.95              where the table stands on the page, about: left, top, right, bottom as parts of the scan from 0 to 1
    date: 1948-02-29
    clock: Central; from Ansonia Eastern
    company: ...                         only if it is not that of the page
    reads: down                          only if the columns on the right are read downwards too, or `up` if all are read upwards
    cols: 420 38 304 | 307 41 423        numbers above the columns, left side | right side.  No number: -
    days: Dly ExS SO | Dly - -           only if printed as a row or beside the numbers
    note 38 = The Missourian. Does not stop at Cleveland. Thru St. Louis-Cleveland cars handled in No. 420 from Indianapolis.
    name 38 = The Missourian
    PM PM PM | ^ LEAVE (Central time) ARRIVE | AM AM PM
    *1100p *1040p *950p | 252.2 lv Indianapolis | 620 640 1010p
    - - . | 261.5 Lawrence {elev 836} | - - f951p

- **A row** is `left cells | miles station | right cells`. One cell per column, separated by spaces, in the order of `cols`. A side whose cells are all empty can be written `~`. Tables with columns on one side only have one `|`: `cells | station` when the columns stand left of the names, `| station | cells` when right of them.
- **A cell**: signs first, then the hour and minutes without space or colon, then `p` for PM: `f1217p`, `*615`. In both guides PM is bold and AM light: `p` says that the figure is **printed as PM**; where that cannot be right keep it and say so in a `[note] MISPRINT?`. Noon is `1200p`, midnight `1200`. Where a table prints 24-hour times (`1900`) write them the same way as all others (`700p`; `0015` is `1215`), and add to the head of that table `text: printed in 24-hour time`. A sign printed between hour and minutes goes in front. A sign alone (flag stop without a time): `f`. An arrow: `↓` or `↑`. Two times side by side in one cell (the column is split in two for a few rows): `k530/y536`; if one half has dashes or dots: `345/-`, `./536`. If a column is split all the way down it is two columns (`375`, `375@2`), and a figure printed once for both stands in both, with a `note 375,375@2`. A sign printed with dashes or dots instead of a time: `v-`, `■.`. Something printed beside a figure, after it: `1205{PM}`, `840{»}`. Something else, without spaces: `Bus`, `via_Troy`, `[155]` for a train number standing in the middle of a column, and `[Bus]` where the column goes on as a bus (with `kind COLUMN rows X to Y = Bus`).
- **12 00** is written as it is printed, bold `1200p` and light `1200`, even where noon is light or midnight bold: the program finds out from the times beside it which one is meant. No note is needed.
- **"Then every half hour until"**, between two columns or in a sentence: do not write out the trips. `note 5 = Then every half hour until` (or `note #5`) says that they run so from column 5 to the next one. A `[table said]` made of such a sentence has a column for each time that is named, with these notes between them, and an `ar` line if the running time is given (example: rail_0133).
- **Two kinds of nothing, always kept apart**: `-` where **dashes** are printed (`– –`: the train passes and does not stop), `.` where **dots** are printed or the space is blank (`.....`: the train does not run here). Where the train begins, ends and is cut in two is read from these. Where a name printed sideways covers the column write `-` if the train runs there. In the **bus guide** an empty place is often filled with a dashed line (`-----`): what counts is the meaning in that table, so `.` where the bus does not run and `-` where it passes; say in a `[note]` how the table prints it if you are in doubt.
- **The marks AM and PM** that stand in the columns are rows of their own, where they are printed: `PM AM . | ^ | AM PM .`, also `Noon`, `Night`. Text in the middle of such a line (LEAVE, ARRIVE, the clock) goes after the `^`.
- **A heavy black bar inside a column** (bus guide) ends one bus; the one below it is another, mostly with days of its own. The bar is the cell `▬` in the row where it stands, and the new heading is one cell in the row just above the first time below it: `[Dly_AM]`, `[ExS_PM]`, `[¶_PM]` (also where no bar is printed). Not in a note: the program cuts the column there and gives the days to the bus below.
- `lv` or `ar` before the station if printed (Lve., Arr.); on both sides if it is printed on both: `ar Trinidad lv` (the second is for the columns on the right). Miles only if printed. Write the station **as printed**, shortened or not, with what stands in brackets: `Phila. (30th St.)`; only the dots that fill the line go. Where the short form could be misunderstood add what it stands for: `Un. Dep. {= Union Depot}`. For ditto marks write what they repeat and add `{ditto}`. Signs beside a station come after it in braces, also those printed before it: `Cleveland {+ ♁ rail-auto}`, never `+ Cleveland`. Words like `lve. down, arr. up` are no part of the name: `{lv down, ar up}`. Two stations held by a brace with one line of times: `Webb City; Carterville {one line of times}`. What further columns of the table say of the station goes there too, with the head of the column: `{elev 836}`, `{fare .60}`. Signs that stand in a line above or below the numbers of the columns are a row of marks too: `■ . ■ | ^ | . ■ .`.
- **Everything that breaks a table is a line of its own, where it stands**: `---` a rule across the table or a clear gap between blocks; `= Eastern time` a line of text between rows; `<< Motor Coach` and `>>` before and after rows held by a brace with that label; `== via Pennsylvania R.R.` a line that begins the block of another company or branch.
- **Text printed sideways or across a column** goes to `note COLUMN = text`, a train's name to `name COLUMN = text`. If it holds only for some rows say so: `note 38 rows Muncie to Sidney = Via Greyhound Lines`. Two columns with one number: `38@2` is the second. A column without number: `#4` is the fourth column counted from the left, right side included.
- A column with the days of an example journey (`Example`: Su, Mo, Tu ...) is a column of its own, `Ex`, with `kind Ex = example day`; its cells `Su`, `»`.
- What is said of a train's kind goes to `kind COLUMN = Diesel` (also: electric, streamliner, mixed, motor car, bus, ship, plane type as printed), but only where the page says it.
- **One trip per line** (towns across the top): head the table `[table 2441 across] ...`, give `cols: Trip | lv New Bedford | lv Woods Hole | ...` with `|` between the heads, and rows `1 | 845 | 1000 | ...`, cells with `|` between them.
- **Lists of departures** (figures under a town or a direction, each one a bus or train of its own, none belonging to the figure below it): head the table `[table 2420 departures] ...`. The columns and rows as printed; only the clock of a column says nothing about one trip.
- **A single train printed as a list** ("Pacific Express, Train No. 7, Daily"): a table with one column and the heading in full: `[train] Pacific Express | No. 7 | Daily | New York-Jamestown-Chicago | Diesel Powered`, then `1130p | lv New York, Rockefeller Center Terminal, 11 Rockefeller Plaza`.
- **Trips that are printed only in a sentence** ("Additional train leaves Salt Lake City 10 30 p.m., arrives Ogden 11 20 p.m.", "Buses leave Fellsmere ..."): keep the sentence whole as a `[note]`, and right below it give its trips as a table with one column each, only with the times that the sentence prints:

      [table said] Fellsmere-Sebastian
      from: note
      cols: - -
      †900 *245p | lv Fellsmere
      935 320p | ar Sebastian

  A bus or a ferry gets `kind #1,#2 = Bus`. A sentence without clock times ("connecting buses meet all trains") stays a note only.
- Two or more small tables standing side by side are separate tables. Read every one, also those printed sideways.

## Everything else

    [note] any text about service: connections, extra trains, dates of running, stops, reservations, baggage, sleeping-car hours, bus or ferry connections, time zones
    [equipment] The Knickerbocker, No. 24, Daily
    Sleeping car | St. Louis to New York | 10 roomette, 6 double bedroom | from No. 12 at Indianapolis
    Coach | St. Louis to Cleveland | reclining seat
    [fares] title, then rows with | between the cells
    [skipped] map of the system; list of officers; advertisement for ...

Nothing that concerns running is left out, and what could be of use later is not either: ticket offices and stations with their addresses, hotels the buses stop at, connections, rules for baggage, meals, reservations. Not transcribed, only named under `[skipped]`: advertisements, maps, officers and agents with their telephones, freight rates and freight connections; empty columns. Not kept at all: bold type in names of stations, ornaments.

# How to work

For each page, one after the other:

1. Look at the whole page: `D:\timetables\work\pages\NAME.jpeg` (Read). For dense or small print cut it into pieces and look at those: `python tools/crop.py NAME OUT.png 0 0 1 0.5`, then `0 0.5 1 1`; smaller pieces for the smallest print; `--turn 90` or `--turn -90` for text that runs sideways. Figures are to be read from a picture in which they are plain.
2. Write the transcript in one go. The figures come from the picture only. Do not open the old software readings.
3. `python tools/baseline.py NAME` (turns the page into tokens and says what it does not understand; correct that), then `python tools/transcript.py check NAME`. Look at the scan again (a small crop) for each place where the software read something else, for each clock that goes back, and for each column it calls missing. Where the picture shows that you were wrong correct it; where you are right leave it: the software is often wrong. Do not change a figure only to make the check quiet. The software knows no signs, no text and no small tables, so a quiet check says nothing about these: go over them yourself against the picture.
4. Correct, and go on. No summary of the page, no copies of it in the answer.

If the print itself has an evident misprint, keep it and say so: `[note] MISPRINT? ...`, with the table, the train, the station, what is printed and what is surely meant and why (`No. 8 at Albany, Ga.: printed 955 A M, meant 9 55 PM, between 9 10 and 10 20 PM`). The transcript keeps the print; the correction is made after it, in `tools/misprints.txt`, and the site shows the right time with a note that the Guide has it wrong.
At the end answer in a few lines: the pages done, what could not be read, and whatever is new or odd and matters for the operation of trains, buses, ships or planes.
