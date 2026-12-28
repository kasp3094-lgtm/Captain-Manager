# content/

Game content as data: ship layout, crew, events, battles and balance numbers. Systems read these files; nothing about a specific room, character or event is hard-coded.

Every file here must match a schema registered in `src/content/registry.ts` (README files excepted). `npm run validate` checks them all and runs in CI.

| Path | What it holds | Since |
|---|---|---|
| `balance.yaml` | Every tunable number: movement, ship's time (and the time of the morning autosave), the crew's walking, the captain's starting meters | M0 |
| `ship/ship.yaml` | The ship as a whole: name, stairs and lift, the start room, what the title screen looks at | M0 (ship map) |
| `ship/deck1.yaml` … `deck4.yaml` | Deck plans: hull outline, rooms, doors, windows, racks. What stands in each room is in [`art/rooms/`](../art/README.md); after changing a plan, rebuild its rooms | M0 (ship map), M1 (3D) |
| `vessels.yaml` | Ships as seen from outside: which model, what they carry and where on the hull it is (the tablet's ship page); the ordinary traffic the sensors see; the patrol's standing orders and the leg's course | M3 |
| `ship/displays.yaml` | The big displays on the bridge and in the combat centre: their numbers, names and what stands beside them on a closer look | M3 |
| `ship/sounds.yaml` | What each room sounds like: ventilation, machines, consoles, and how loud each is | M3 |
| `ship/symbols.yaml` | The little picture that stands for each room on the map, the minimap and the signs by the doors | M3 |
| `crew/billets.yaml` | Every job aboard: how many hold it, department, watch, where they work, what they use there, patrols | M3 |
| `crew/characters.yaml` | The named characters: name, rank, job, watch section, berth, looks | M3 |
| `crew/names.yaml` | Given and family names for the generated crew | M3 |
| `crew/captain.yaml` | Who the captain can be: the genders and what the crew call them, names to suggest, the backgrounds, and the traits they leave behind with what each does | M3 |
| `crew/uniforms.yaml` | What people wear, by department, rank and what they are doing | M3 |
| `crew/routine.yaml` | How the day runs: the watch bill, day work, mealtimes, where each group sleeps, eats, washes and relaxes, and who salutes the captain | M3 |
| `dialog/*.yaml` | Walk-by dialog: what the crew say among themselves and to the captain. How to write it: [`dialog/README.md`](dialog/README.md) | M3 |
| `events/<leg>/*.yaml` + `.ink` | Events: when and where each starts and who takes part, and its scene in Ink. How to write them: [`events/README.md`](events/README.md) | M2 (the first, early) |
| `battles/` | Battle scenarios, ship and weapon stats | M5 |
| `sector/` | Sector map and High Command orders | M6 |
