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

## State

**2027-01-01, 9:50 (written for whoever goes on):**
- All 2,130 queue pages are transcribed, the 13 airline pages too (rail 27-39; plane types on rail_0035-0037 as `kind` lines and signs). Trial 30 is the base: 151 of 801 reported checks wrong (work/fails_t30.txt). It was parsed before the George Washington fix was in parse.py and has no airline pages: the next full rebuild (trial 31) has both.
- **Point 2 is built:** tools/units.mjs, run by tools/share_runs.mjs between share() and parallel(), cuts every trip where its number changes and makes each branch its own trip: 14,128 -> 15,175. `kin` tells through.mjs that two parts of one trip go on into each other. Fast loop: `KEEP=1 node --max-semi-space-size=128 tools/share_runs.mjs` once after a join (65 s, writes work/runs1.json), then `ONLY=1 node ... tools/share_runs.mjs` (25 s), `node tools/sections.mjs` (13 s), `node tools/stamp.mjs`. Look at a whole with `node work/whole.mjs "Empire Builder"`.
- After it 153 of 801 wrong (work/fails_u1.txt). New ones to go through with work/compare_fails.py work/fails_t30.txt work/fails_u1.txt: some expect one trip across a change of number (Will Rogers 303/703, Meteor 310/610/710, Sunshine Special 21/31, Texas Special, Idahoan 11, Colorado Eagle 11): rewrite them to ask for linked trips; Viking and George Washington may be real.
- **Point 1 is half built** (docs/diagram.js, brackets.js, style.css): all rail solid, own stretch thick (6) and others thin (2.5), ferry light blue, key above the drawing, own bracket bold and no link, all others links. Seen in the preview for the Empire Builder only.
- Still to do in point 1: a bus page shows the one train it meets. Plan: after parallel() write for each bus the train trip and the junction into the site data; in Network.diagram(bus) add one lane for that trip, from the junction on (or up to it), its first stop with the train's own time; `others` of that lane gives the bracket with the link. Check a ferry (Oakland, Jersey City) and a bus (Lamy) in the preview, and a phone width.
- Seen on the Empire Builder: too many letters, for the cars now also count from the ends of the cut trips (St. Paul to Pasco, Minneapolis to Pasco, without a list): a way of cars that another one contains needs no letter. Union Pacific No. 457 stands before the eastbound one at Seattle, not on the way west: a joining fault. Great Northern should begin in St. Paul. The Erie Limited has neither ferry nor bus into New York.
- Then points 3 (returns), 4 (boards), 5, 6.
- User on the first look (2027-01-01): "excellent", far fewer spurious through trains. Asked for and done: links in "Runs as" always underlined; the own bracket has its own room, no overlap (Afternoon Hiawatha, desktop width; phone width not looked at yet).
