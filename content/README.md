# content/

Game content as data: ship layout, crew, events, battles and balance numbers. Systems read these files; nothing about a specific room, character or event is hard-coded.

Every file here must match a schema registered in `src/content/registry.ts` (README files excepted). `npm run validate` checks them all and runs in CI.

| Path | What it holds | Since |
|---|---|---|
| `balance.yaml` | Every tunable number: movement, ship's time (and the time of the morning autosave), the crew's walking, the captain's starting meters | M0 |
| `ship/ship.yaml` | The ship as a whole: name, stairs and lift, the start room, what the title screen looks at | M0 (ship map) |
| `ship/deck1.yaml` … `deck4.yaml` | Deck plans: hull outline, rooms, doors, windows, racks. What stands in each room is in [`art/rooms/`](../art/README.md); after changing a plan, rebuild its rooms | M0 (ship map), M1 (3D) |
| `vessels.yaml` | Ships as seen from outside: which model, what they carry and where on the hull it is (the tablet's ship page); the ordinary traffic the sensors see; the patrol's standing orders and the leg's course | M3 |
| `film.yaml` | The film a new game opens with, shot by shot: what is to be seen, what is written over it, how long. [How to change it](#the-opening-film) | M4 (early) |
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

## The opening film

`film.yaml` is the film between the captain's file and the first morning aboard. The game plays it live: its ships are the models in `vessels.yaml`, its rooms and crew are the ones you walk through, as they are at the film's `time`. Nobody speaks in it. The comment at the top of the file says what every line means; this is how to work with it.

**Look at it.** With `npm run dev` running, open `http://localhost:5173/?film=wreck&debug` to start at the shot called `wreck` (`?film` alone: from the start). Save the file, and the page comes back at that shot. To hold one moment, type `__captain.toShot('wreck', 4, true)` in the browser's console: that shot, four seconds into it.

**Change what is written.** Edit `text`. A line has to stay long enough to be read: 0.6 seconds and one more for every 16 letters. `{ship}`, `{captain}` and `{past}` stand for names and for the line of the captain's background (`film` in `crew/captain.yaml`); the longest of them counts.

```yaml
say:
  - { from: 1.2, to: 5, text: 'Thirty-eight years ago we fought them for it.' }
```

**Change where the camera is.** For a room, walk there in the game with `?debug`: the line at the top of the screen says where you stand, in metres from the bow and from starboard. `eye` is where the camera is, `look` what it looks at, and the third number of each is the height above the floor. Give it a `to` as well, and the camera goes there while the shot lasts. Outside, the camera goes round a point: `yaw` 0 looks from port, 90 from ahead, 180 from starboard, 270 from astern.

**Add, move or drop a shot.** Shots play in the order they stand in the file. Each shows exactly one of `outside`, `inside`, `chart` or `orders`. All of them together may last one to two and a half minutes. `music` changes the piece that is played (`src/sound/score.ts` has one for each word), and it goes on until another shot asks for something else. From `pulse` on there are two beats a second and the cuts fall on them, so keep those shots at whole and half seconds.

**Check it.** `npm run validate` finds lines that are gone before they can be read, or on top of each other, a camera outside its room, and ships, rooms or people there are not. `npm run shots -- -g film` takes a picture of every shot (`artifacts/shots/film/`).
