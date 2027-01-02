# Trip redesign: plan and state (begun 2027-01-01)
The user's rules, word for word, are in the memory note timetables-trip-redesign. What exists already helps: every drawing knows whose each hop is (`whose`, `others`, `mine` in docs/network.js), and the page already has brackets ("runs as") with links.

**Unit:** one train + one route + one operator + one number between two stations = one trip, one page. A change of operator or number ends it; a branch with cars of its own is a trip of its own. Trips link at junctions.

1. **Drawing** (docs/diagram.js, trip.js): all rail trips of the whole solid; only ferry (light blue, generic) and bus dotted, both in the key. Every stretch has a bracket with name and number that links to its trip; the bracket of the page itself is no link and looks it. The stretch of this page stands out without crowding. A bus shows only the ONE trip it meets, not the whole train; the train shows the bus the same way.
2. **Trips** (tools/join_runs.mjs, parallel.mjs, trips.mjs, mirrors.mjs, network.js): cut trips at changes of operator and number, branches to trips of their own; keep the links. The joining itself must stay right: coherent branches over all sub trips. Requirements: the failing checks (latest work/fails_t*.txt).
3. **Returns:** only where there is a specific one; none for trips in big groups (the timetable shows the frequency).
4. **Departure boards** (board.js, network.js): all final destinations of the through cars; bus/ferry by the three cases in the note; the Erie only "via ferry".
5. **Afterwards:** city umbrella (North Philadelphia etc.), unverified stops (Grey. Post House) grey and without link, Ship and Air, traction labels.
6. tools/check.mjs: checks that expect one trip across a change of number or operator are rewritten to ask for linked trips, never just dropped.

Old site data of the last good build stays in docs/data in git until a build with the new trips passes.

7. **One file with all the words of the site** (user, 2027-01-01): "building the site so that there is a localization file that lets me customize all the text, fix up odd wordings, etc. this should also include the abbreviations, so I can tweak them, commit, and see my changes reflected". So: one plain file in docs/, read by the page itself, with every sentence, label, heading, button and note, and the short and full names of the companies; no rebuild needed after an edit, and no rebuild may overwrite it. Sentences with gaps use named ones ({town}, {train}), singular and plural apart. What the build writes as finished text today (notes, guesses, misprints, abbreviations in sections.json) must come from it too, or be stored as key and values. A check: every key used exists, none is unused, every gap is filled; a broken or missing entry falls back to the built-in wording and never breaks the page. Best after points 1-4, whose wording still changes; new text from now on is written so that it is easy to move there.
   And on returns (point 3): where a pair goes by different lines, say so: "Goes out by Milwaukee and comes back by Janesville and Beloit" (Capitol 400, Nos. 155 and 500, C&NW), instead of a list of towns. A lopsided pair is a question to check against the page, not a fault.

8. **Going live** (user's "vague plan", 2027-01-01; nothing decided or built, GitHub Pages stays off until the user says so): Vite or the like to bundle and compress, the result in an orphaned deploy branch, Pages from that branch, so that no change on main changes production. The user writes the main readme before that. To settle with the user then: address, rights to the guides, loading time (about 24 MB of data uncompressed), whether docs/data still has to be on main. To test: the site under a subfolder address.

## State

**2027-01-01, 15:40 (newest first):**
- **Buses of the trains.** The Erie's midtown coaches were lost from its trains (the user saw it): `coaches.py` took only the buses of the old hand list (`worded`). Now a bus is tied to the train (a) that is at the junction at its minute, going the same way, and (b) whose number stands over its column: parse.py `meets` -> from_baseline.py `beside` -> publish -> `col[2]` in build_site -> coaches.py. Look with work/erie.mjs (built data) and work/tied.py (trips before the naming, SAVE3=work/keep3.pkl). Shuttles out and back in one column are two buses (Bisbee, Grand Canyon).
- **Names of trains** come from the transcripts: tools/names.py (step `names`, since Jan 1 evening with the heading reader of 1,908 numbers; the railroads' own lists) and a new, short `settle()` in trains.py: a printed name stays; an unnamed train gets one from the same number at the same minutes, or from the list. Spellings: tools/train_names.txt. Try it alone with work/name_try.py, compare with work/nt_gone.py; WHY_NAME / WHY_NOT explain one train.
- Trial 35 (work/data_t35): 103 reported checks wrong (work/fails_t35.txt), from 112. Trial 36 has the buses and the names.
- Small: "Lloydminster, SK" of p. 1176 is shown as "East Lloydminster" (the map's name; printed.txt 435/436 fail on it).

**2027-01-01, 14:00 (newest first):**
- **Points 1 to 4 are built and committed.** Point 1: a bus page shows the one train it meets (`site.m`, Network.shown), ferry and bus dotted, fewer letters, phone width looked at. Point 3: `tables.specific(v)` decides whether a trip has a return of its own, `tables.lines(v, w)` the sentence "Goes out by ... and comes back by ...". Point 4: `Network.finals(v, p, min)` finds all ends of the cars that go through a town, from the drawing of the page; `fed(p)` adds the trains that a bus from here goes to (Santa Fe); a row whose train ends here and where only the ferry goes on is left out (Jersey City: 636 -> 436 rows). Tools: work/board_try.mjs, all_boards.mjs (156,473 rows, 470 without an answer), null_try.mjs, rides.mjs.
- Trial 32 (from parse) has the clock fix and the feeder fix; trial 33 (from parse) is to bring the trains that stand in a town (Viking), buses with one printed end, "bus available" and the rest.
- Open: Idahoan 12 ends at Pocatello (the next table is titled "Idahoan-Overland"); Palmland 10 begins with a stray Jacksonville 6:30; 37 buses that meet a train are not drawn; lanes that end in a small town where the cars surely go on ("Odem, TX", "Texas City Junction, TX" on the Southwestern Limited; "Wayne Junction, PA" on the Capitol Limited) to look at; trains still in two halves (work/halves.mjs).

**2027-01-01, 9:50 (written for whoever goes on):**
- All 2,130 queue pages are transcribed, the 13 airline pages too (rail 27-39; plane types on rail_0035-0037 as `kind` lines and signs). Trial 30 is the base: 151 of 801 reported checks wrong (work/fails_t30.txt). It was parsed before the George Washington fix was in parse.py and has no airline pages: the next full rebuild (trial 31) has both.
- **Point 2 is built:** tools/units.mjs, run by tools/share_runs.mjs between share() and parallel(), cuts every trip where its number changes and makes each branch its own trip: 14,128 -> 15,175. `kin` tells through.mjs that two parts of one trip go on into each other. Fast loop: `KEEP=1 node --max-semi-space-size=128 tools/share_runs.mjs` once after a join (65 s, writes work/runs1.json), then `ONLY=1 node ... tools/share_runs.mjs` (25 s), `node tools/sections.mjs` (13 s), `node tools/stamp.mjs`. Look at a whole with `node work/whole.mjs "Empire Builder"`.
- After it 153 of 801 wrong (work/fails_u1.txt). New ones to go through with work/compare_fails.py work/fails_t30.txt work/fails_u1.txt: some expect one trip across a change of number (Will Rogers 303/703, Meteor 310/610/710, Sunshine Special 21/31, Texas Special, Idahoan 11, Colorado Eagle 11): rewrite them to ask for linked trips; Viking and George Washington may be real.
- **Point 1 is half built** (docs/diagram.js, brackets.js, style.css): all rail solid, own stretch thick (6) and others thin (2.5), ferry light blue, key above the drawing, own bracket bold and no link, all others links. Seen in the preview for the Empire Builder only.
- Still to do in point 1: a bus page shows the one train it meets. Plan: after parallel() write for each bus the train trip and the junction into the site data; in Network.diagram(bus) add one lane for that trip, from the junction on (or up to it), its first stop with the train's own time; `others` of that lane gives the bracket with the link. Check a ferry (Oakland, Jersey City) and a bus (Lamy) in the preview, and a phone width.
- Seen on the Empire Builder: too many letters, for the cars now also count from the ends of the cut trips (St. Paul to Pasco, Minneapolis to Pasco, without a list): a way of cars that another one contains needs no letter. Union Pacific No. 457 stands before the eastbound one at Seattle, not on the way west: a joining fault. Great Northern should begin in St. Paul. The Erie Limited has neither ferry nor bus into New York.
- Then points 3 (returns), 4 (boards), 5, 6.
- User on the first look (2027-01-01): "excellent", far fewer spurious through trains. Links in "Runs as" are underlined only under the mouse (always underlined was tried and taken back the same day: uneven and crowded); the own bracket has its own room, no overlap (Afternoon Hiawatha, desktop width; phone width not looked at yet).

## Jan 1, 5:25 PM (rebuild 39 under way, log work/log_t39.txt)
- Done and pushed: last/first far hops of overviews go to the train that makes them (assemble.mjs "LAST HOP", trips.mjs "OVER"); links take the whole joined train (Royal Gorge at Hoisington); Princeton/Flemington shuttles (from_baseline STUBS); names in shared headings only when undisputed (train_list: Chief is no longer No. 42); B&O keeps its last miles to New York; hotel stops of its coach lie in New York; Erie coaches checked on the page (good).
- Base for comparing: work/data_t38, work/fails_t38.txt (113 wrong). Trial of the trips step alone: `sh work/try_share.sh`, then sections in the copy, result in work/data_s (111 wrong).
- Real faults found, still open: Sportsman 46 ends at Kenova and lacks Portsmouth/Norfolk (47 has it); Royal Palm 3 lacks the Detroit cars; Mexico City printed straight after Galveston (MP 21); T&P 11 still has "Texarkana 5:30 > Marshall 8:40"; Cuba No. 1 cut at San Luis; Newport on p. 1180 (Quebec Central) is Newport, VT; C&O 42 from St. Louis; Paul Revere 97 in three pieces (Boston-Albany, 63 between, Toledo-Chicago); SF Overland 28 begins at Idaho Falls.

## Jan 1, evening (rebuilds 40 and 41)

- Erie coach: all corners, its train on its page, page quick again (rebuild 40, checked on :8948).
- Lackawanna (asked Jan 1): the Hudson Tubes (33rd St. & 6th Ave., Cortlandt St.) are a local line and no ferry; the way into New York is the railroad's own ferry, Barclay St. and Christopher St. (`untubed()` in tools/from_baseline.py). In rebuild 41; to check after it: Nos. 2, 5, 8, 24, 26 (`node work/piers.mjs "^Delaware, Lack"`).
- By the notes of their pages: UP 11/12 west of Green River (`STRETCH`), T&P 11 from Marshall and UP 53 from North Platte (`THENCE`). Cuba by the lines of its way (`WAYS`). Columbine, Cuba and the Sunday Crusader come with rebuild 42.
- Names: a train gets the name over its column only if it or the one that comes back has it elsewhere.
- Open: the Paul Revere's stretch west of Toledo is also a trip "97 Water Level" (trace with work/trace.py).

## State, 2027-01-01 about 23:00 (rebuilds 41–47)

- Names come from the companies' lists in the transcripts (tools/names.py); every trip has one name and one number; A-B-C = B leaves A, runs by itself, and joins C (tools/parallel.mjs joins them by the column's own heading).
- tools/hours.mjs: a trip that leaves or joins another one has the hour of its own column there (`runs.hr`; a page that parallel.mjs has written has it in its own times already).
- tools/unseam.mjs: trains that were put together between two towns that no column has one after the other are cut there (26 trains), and the waiting of cars at a junction has both times (446).
- tools/parse.py: in tables with one trip per line the first column may be the town where it begins (the North Shore Line), or the days (buses 425, 238, 239). It was read as the train's number before, and the departure from Chicago was lost.
- tools/city_stops.txt: the rapid transit stations of the North Shore Line in Chicago, by the printed running times; the missing southbound locals are guessed in mend.guessed() (tools/guessed.txt), as exact mirrors.
- Still to do: a train that only changes its number on the way is split in two trips, after looking in the transcript whether the change is real.

## Loading only what a page needs (asked by the user 2027-01-01)

Now every page loads places, network, runs, sections (24 MB, 5.4 MB packed) and builds the whole Network. Measured with work/perf.mjs: Chicago 1.45 s on this computer, of it parse .4, Network .1, departures .33, addresses .26.
Plan: the ids stay as they are, the Network is filled in parts.
1. tools/split.mjs after `stamp`'s input is ready: `head.json` (tables, companies, names, stations, the lengths of all runs so that line numbers hold), and parts of the runs and of the services by ranges of their numbers, some 60 KB each.
2. What a page looks up over all trains is worked out in the build: the address of each trip (and small files address -> trip), the trains and buses that call at a town (one small file per group of towns), for a departure page its rows with their last stops (finals, by, once) and the directions.
3. ui.js: `need(page)` fetches head + the parts of this page, and only then draws; the search for journeys between two towns is the one page that needs everything.
4. A check draws pages from the parts and from the whole and compares the two; a line that is not loaded throws, and is never read as 0.
Places that look at all lines: addresses(), named(), minuteIndex(), filled(), steady(), coach() (calls at a place), departures(), fed(), formerly(), routes; in timetables.js directions(), pairs.

## Opened rows of the departure board (asked by the user 2027-01-02)

An opened departure shows the connected trips too, not only the run itself: all stations on paths that lead through the station of the board.
- From the station on: every branch to its end (Sunshine Special at Pittsburgh: on to Houston and Fort Worth; Clevelander at Pittsburgh: to Cleveland and to Akron).
- "Show the whole trip" adds what comes before the station on those paths (New York and Washington to Pittsburgh). What never reaches the station is left out (the branch Lancaster - Columbia).
- Stations and times are enough, no branching letters.
- The link "Page of the ..." at the top goes away; the column "Runs as" of the trip page takes its place.

Number changes (user, 2027-01-02): where a train switches its number, like the Texas Zephyr (p. 1040: 21-1), each number gets its own trip page, linked to the other. It was most likely an operational change and is worth showing. 21 is the Colorado & Southern from Denver to Texline, 1 the Fort Worth & Denver from there to Dallas.

## Loading less (2027-01-02)

- **Stage 1, built:** a departure page loads only `data/head.json` (companies, colours, short names) and the file of its town in `data/towns/` (docs/rows.js makes the rows, tools/split.mjs writes them, step `split` after `sections`; towns with more than 150 departures have a file of their own, the others share 1,024 shelf files). Chicago: 0.1 s with 37 KB packed instead of 5 MB. An opened row, the search field (on focus) and every other page load the big files as before.
- `docs/data/towns/` (102 MB) is not in git; every build makes it. It belongs to the deploy branch later (point 8).
- **Stage 2, open:** names.json for the search, trip and timetable pages from parts, a check that compares pages from parts with pages from the whole.
- **Rebuilds no longer touch the site until they are whole:** the steps read and write `work/building/` (setting `DATA`), and after `split` everything goes to docs/data at once. Before that the site was broken for half an hour during every rebuild (the user saw it: routing did not work).
- Routes: a train that itself runs from the one town to the other is always listed, even if it takes a day longer (Exposition Flyer, 69 h: it waits in Denver for the daylight). A hop of 400 miles and more that looks too quick gets a day more before AM and PM are swapped (Salt Lake City 8:30 to San Francisco 8:50).

## State, 2027-01-02 00:35 (rebuild 49 under way, log work/rebuild49.txt)

- Base to compare with: work/data_t48, runs0_t48.json, trains_t48.json, cars_t48.json, work/fails_t48.txt (77 lines). Save 49 as t49 and run `sh work/checks.sh work/data_t49 work/fails_t48.txt 230 60`.
- New in 49 (tools/parse.py): after a ruled line a bus block that leaves a town already passed is a branch; a train block that leaves another town is one if the column has the departure from the town of arrival further on (`goes_on`). Before, 1,500 bus blocks and 180 trains were glued together (Sunshine Special + George Washington, PRR 3 + B&O 3 + Texas Special, a bus "Chicago to Chicago"). Also: the star names the Electroliners; pieces that only return to their own start join their trip (units.mjs); hops over 400 miles get a day before AM/PM are swapped.
- To look at in 49: Nos. 3/539 and the Sunshine Special (`node work/pieces_of.mjs "Sunshine Special"`), George Washington 41/42, Electroliners on the pages of the North Shore, RioGrande 5-1 named Exposition Flyer, "Southern Scenic 232" (a trip whose lane is not drawn), `node work/too_fast.mjs 75 train` and `70 bus` (53 and 82 impossible hops in 48).
- The towns added to tools/places_on_page.txt (Atlanta Terminal Station, Baltimore Pennsylvania Station, Victoria and others) may need one more rebuild from `publish`.
- The preview :8948 shows work/data_u1 (build 47) until 49 is whole: then take "work/data_u1" out of .claude/launch.json for "site" and start it again.
- Loading less, stage 2 (trip and timetable pages from parts) waits for point 8 (going live): the browser now keeps the large files until the next edition, and a route search takes 0.1 to 0.3 s once they are loaded.

### State, 2027-01-02 03:00

- Build 50 (80 wrong) is on :8948. Build 51 was stopped. Build 52 has all that follows but perhaps the last point.
- **Parser:** a train that is more than 15 hours between two printed stops is one train if the towns are as far apart as that (`days_ride`, tools/big_towns.txt); one that leaves its first town again is another one; a connection that stands between two lines of a train (Galveston in the Alamo's column) does not take the rest of it.
- **Baseline:** "ar"/"lv" in the middle of a printed line (Houston arr. (Grand Central Sta.), Ar▲Akron, Canton lv {▲} A) is a sign and no part of the town: 259 lines on 106 pages.
- **Numbers of parts** (units.mjs, `number_`): what the company's full tables print over most of the way. No. 5 from Minneapolis to Marmarth, Florida Special 187. `work/numbers.mjs` lists what is left (about 200 stretches, many of them one hop).
- `tools/number_of.py`: branches in a train's column get the number of their own table.
- **Checks rewritten** because a trip has one number and one name: Florida Special. Still to look at: Alamo, Morning Hiawatha (No. 5 beyond Minneapolis), Texan/T&P 15 and 21-11, Colorado Eagle 11.

### State, 2027-01-02 05:20

- Checks that fail: build 52: 71, 53: 67, 54: 65 (saved as t52, t53, t54: work/data_t54, runs0/trains/cars_t54.json, work/fails_t54.txt). 55 = 54 with the trips step again (pieces merged, see below).
- **tools/restore.mjs** (first thing of the trips step, `LOOK=1 node work/try_restore.mjs runs0 dir` tries it in 8 s): `restore` puts back stops that a full table prints and no drawing shows, a last stop too (Mountaineer, Minneapolis 9:20 PM); `onward` lets a train go on where the same number of the same company leaves the town within the hour, or within five hours if any printed column runs through (Alamo in Houston); `fold` takes away a second line with the same stops.
- **tools/units.mjs**: a piece on another train's drawing that goes with a trip of the same number all the way is that trip (`same`). tools/trips.mjs `ghosts` does it before the cutting by number.
- **tools/join_runs.mjs** `sworn`: a name that a train's own columns give on three pages and more stays (Sunshine Special No. 1).
- **Measures** (DATA=dir node work/X.mjs 0): `cuts` one train cut in two (134 in t52, 127 now; many of them rightly: other days, loops, trains that turn back), `twins` ghosts (76 to 58), `lost` stops on no page (105 to 84 trains with three or more).
- Next: what is left of cuts and twins; the failures that came with 53: Scout cars from San Francisco drawn twice, Sunshine Special name on Nos. 101, 125, 821, 822, Water Level/Paul Revere leftover Syracuse to Rochester, No. 514 Clinton to Chicago (a leftover has the last hop), San Francisco Overland name on UP 28 and 36 from West Yellowstone, Champion 105/2507.
- Build 55 is on :8948 (65 wrong, saved as t55), looked at: Chicago, North Coast Limited, Mountaineer, Alamo (one train now). Not in it yet: `ghosts` by the numbers of the full tables (commit 2c56725, tried on t54: 28 merged, 65 wrong, nothing new).
- The Mountaineer's page says "only in a sentence, times are our estimate" though p. 813 prints No. 403 in full from 12:30: look at it.
