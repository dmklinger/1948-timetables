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
