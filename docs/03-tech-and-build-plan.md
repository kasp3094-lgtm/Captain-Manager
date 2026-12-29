# Tech & Build Plan

> Draft v0.2 · December 2026. These are the build instructions: follow the milestones in order (§7).
>
> **What changed since.** You asked for a ship that is "much more military and grounded … rough but functional", with everyone in some kind of uniform. The rooms, props, surfaces, signs, uniforms, picture, interface and sound were redone for that; the engine, the rules and the story stayed as they were, and so did this plan.
>
> **What changed in v0.2.** You asked for much better graphics, a ship that feels lived in and a clear interface, with a free choice of engine. The presentation was rebuilt from scratch: Three.js with our own renderer in place of Babylon.js, rooms modelled and lit ahead of time by our own art pipeline in place of boxes generated in the browser, people with motion-captured movement, a new interface and sound. The rules, the story and the crew's data stayed as they were; deck plans lost their furniture fields, because rooms are now dressed in `art/`.

## 1. Recommended stack

| Layer | Choice | Why |
|---|---|---|
| Language | TypeScript (strict) | One language for the game, tools and tests |
| 3D engine | Three.js, with our own materials and post-processing | Small, fast and leaves the look to us: rooms are lit ahead of time (baked light, reflections), so they look rich and still run on a laptop |
| Art | Our own pipeline in `art/`: Python modelling and texture scripts, a C++ light baker, Blender's library for the people | Every room, prop, texture and face is generated from code in this repo, so Claude can build, look at and change all of it |
| Sound | Web Audio, everything synthesised in the browser | Nothing to license or download; every sound follows what happens |
| Story | Ink + inkjs | Built for branching narrative with state; the free Inky editor lets a writer work without code |
| UI | React overlay (HTML/CSS) | Scenes, the captain's tablet, menus and HUD are easier in HTML than in 3D |
| Build / dev server | Vite | Fast and standard |
| Tests | Vitest (unit, content, headless runs) and Playwright (end-to-end, screenshots) | Everything runs in CI and in Claude's cloud sandbox |
| CI / hosting | GitHub Actions + GitHub Pages | Free for this public repo; every green push to the default branch becomes a playable link |
| Desktop release | Electron wrapper + Steamworks bindings (e.g. steamworks.js) | The same build, shipped on Steam |
| Content tools | Inky (story), Blender (optional, models), any text editor (data) | All free |

**Why browser-first.** Claude can build, run, test and screenshot the whole game inside its cloud sandbox (Node and headless Chromium are already there), which makes AI-assisted development fast and checkable. Every build is a link: you and your playtesters play it with nothing to install. Because light is worked out ahead of time, the browser has little left to do for a rich picture.

**Alternatives considered for the rebuild.** Godot, Unity and Unreal would each give a visual editor, but none of them can be built, run and looked at properly in the cloud sandbox, and their web builds are large. Three.js keeps the link, the tests and the tools.

## 2. Architecture

```
            ┌────────────── content/  (data + Ink) ───────────────┐
            ▼                                                     ▼
   ┌─────────────────────┐   actions   ┌──────────────────────────────────┐
   │ Presentation        │ ──────────► │ Simulation  (src/sim)            │
   │  src/play  the loop │             │  pure TypeScript, no DOM, no 3D  │
   │  src/render    (3D) │             │  state · effects · events        │
   │  src/ui     (React) │ ◄────────── │  crew · battle · campaign        │
   │  src/sound          │ state+events│  with src/ship and src/crew:     │
   └─────────────────────┘             │  ways through the ship, who is   │
                                       │  where, doing what               │
                                       └──────────────────────────────────┘
                                         also runs headless in Node:
                                         tests · playthrough bots · balancing
```

Rules:

1. **The simulation owns all game state** and changes it only through actions and effects. It never imports Three.js, React or the DOM, so tests and bots can play the whole game without rendering anything.
2. **Deterministic.** All randomness comes from a seeded generator stored in the save. Same seed + same choices = same game.
3. **Content is data.** Systems read `content/`; nothing about a specific room, character or event is hard-coded.
4. **The ship is generated from deck plans.** One data source drives the 3D rooms, the deck map, crew locations, the ways the crew walk, and validation (rack count, reachability). The rooms themselves are built ahead of time (`art/`); `npm run validate` fails when a plan has changed and its room hasn't been rebuilt.

### 2.1 Modules

| Module | Responsibility |
|---|---|
| `src/sim/command` | The meters, relations and flags; applying and clamping changes; tiers; the change log; requirement checks for gated choices (the planned `state` and `effects` modules in one, so far) |
| `src/sim/state` | Game state for saves: the command state plus reputation, supplies, time, crew records, RNG (so far `src/sim/save` gathers it from the clock, the command state and the events) |
| `src/sim/events` | Event registry, trigger evaluation (by ship's time, room and the captain's chair, so far), how things stand outside, scheduling of delayed consequences |
| `src/sim/narrative` | Ink runtime binding: external functions (`fx`, `flag`, `has`, `meter`, `tier`, `summon`, `leave`, `name`, `last`, `ship`) and tags (who speaks, `#cut`, `#goto`, `#situation`; a decision's `#brief`, `#advice` and `#decide`; a choice's `#req`, `#cost`, `#ask` and `#for`) |
| `src/sim/crew`, `schedule`, `clock` | Roster generation, watch rotation, rack assignment; everyone's day (duty, patrols, meals, leisure, sleep) and where they are at any minute; ship's time |
| `src/sim/dialog` | Walk-by dialog: reads and checks the scripts, finds entries that can never happen, matches entries to people, places and times |
| `src/sim/battle` | Fixed-step deterministic battle simulation: orders, AI, damage, casualties |
| `src/sim/campaign` | Days, command time, patrol legs, sector map, stations, budget cycle, endings |
| `src/sim/save` | Versioned save files and migrations: what a save holds, making one and putting it back, reading one back (the browser's save slots are in `src/saveSlots.ts`) |
| `src/sim/contacts` | Who is out there: the ordinary traffic by the clock, whom an event has brought, bearings, ranges |
| `src/sim/film` | The opening film as a matter of time: which shot is on, what is written over it, how much of the orders is typed; and what is wrong with its script |
| `src/sim/ship` | Ship layout queries (room at a point, nearest point of interest) and the deck-plan rules checked by `npm run validate` |
| `src/ship` | The ship as people move through it: places, doorways, stairs, floors and furniture (measured on the finished rooms), ways from anywhere to anywhere, doors, the lift, the captain's chair, what can be seen from where |
| `src/crew` | Who is where, doing what: setting off on time, seats and posts, walking and making way, walk-by dialog, who stands where in a scene |
| `src/play` | The running game: the frame loop, the captain, scenes and their camera, settings, quality |
| `src/render` | The picture: streaming rooms with baked light, the crew's bodies and movement, sky, lens; the ships outside, and the live displays on the bridge |
| `src/sound` | Everything heard: ambience by room, footsteps, doors, the interface. No speech |
| `src/render/tactical` *(M5)* | Tactical plot and external battle camera |
| `src/ui` | Scenes, the decision screen, the captain's tablet, HUD, menus, settings, debug panel |
| `src/ui/map` | The minimap and the full ship map (M), drawn from the deck plans |
| `art/` | The art pipeline: rooms, props, textures, signs, people, movement, the light baker ([its guide](../art/README.md)) |
| `tools/` | Content validator; later the playthrough bots |

### 2.2 Repository layout

```
content/
  ship/ship.yaml                    the ship as a whole: stairs, lift, start room, title view
  ship/deck1.yaml … deck4.yaml      deck plans: rooms, doors, windows, racks
  ship/sounds.yaml, symbols.yaml    how each room sounds; the little picture that stands for it
  ship/displays.yaml                the big displays on the bridge and in the combat centre
  vessels.yaml                      ships from outside, the ordinary traffic, the leg's course
  film.yaml                         the opening film, shot by shot
  crew/billets.yaml                 every job aboard: how many, department, watch, station
  crew/characters.yaml              named characters
  crew/names.yaml                   name lists for generated crew
  crew/routine.yaml                 the watch bill, mealtimes, where each group sleeps and eats
  crew/uniforms.yaml                who wears what, when
  dialog/*.yaml                     walk-by dialog (format in dialog/README.md)
  events/<leg>/<event>.yaml + .ink  event data and scripts
  battles/*.yaml                    battle scenarios; ship and weapon stats
  sector/map.yaml                   sector map and High Command orders
  balance.yaml                      every tunable number
src/        sim/  ship/  crew/  play/  render/  sound/  ui/  content/   (see §2.1 and src/README.md)
art/        rooms/  props/  people/  textures/  graphics/  baker/  kit/  tools/   (art/README.md)
public/     assets/                 what the art pipeline made, as the game loads it
tools/      validate · bots
tests/      unit/  e2e/  shots/
docs/
CREDITS.md                          every third-party asset and its licence
```

## 3. Data formats (sketches)

The deck-plan format is fixed (schema in `src/content/ship.ts`); the others show intent and are fixed in M2 and M3. All are validated in CI.

**Deck plan** (`content/ship/deck2.yaml`, abridged). Metres on a top-down plan: x from the bow, y from starboard.

```yaml
deck: 2
name: Habitation
hull: [[62.6, 19.3], [84.4, 18], [93.1, 15.7], …]   # her outline at this height, for the map (art/tools/ships.py --decks)
rooms:
  - id: junior-berthing-a
    name: Junior enlisted berthing A
    spoken: junior berthing A         # in the middle of a sentence
    short: Junior berthing A          # label on the map
    code: 2-30-2-L                    # deck-frame-position-use
    type: berthing                    # sets the map colour
    rect: [30, 10, 10.5, 6.5]         # x, y, width, depth
    doors: [[35.4, 10]]               # door centres, on the room's edge; a third number is a wide archway
    racks: 12
    hotRacked: true
    has: [Watch bill, Card table]     # what the map says is there
```

The stairs and the lift are defined once in `content/ship/ship.yaml`, with the decks they serve. The crew take the stairs; the lift is the captain's.

What is in a room is written in Python (`art/rooms/deck1.py` … `deck4.py`), one function per room, placing props from `art/props/` around the doors and windows of the plan. This plan first sketched furniture templates in YAML; dressing a room by hand, with a story in every corner, is what makes the ship feel lived in, and it reads better as code. Seats, bunks and posts come with the props, and the build measures where people can sit, stand and walk (`public/assets/ship/plan.json`), so the crew always find their places.

**Crew** (`content/crew/`). Jobs, not people, are the data: each billet says how many hold it and where they work, the named characters take their billets first, and everyone else is generated from a fixed seed, with a name, a look, a watch section and a rack (juniors share theirs with someone from another section). `routine.yaml` holds the watch bill, mealtimes and where each group sleeps, eats, washes and relaxes, and `src/sim/schedule.ts` turns it into everyone's day.

```yaml
# billets.yaml
- id: helmsman
  title: Helmsman
  department: operations
  group: junior
  count: 3
  watch: rotating            # one holder in each watch section, A, B and C
  station: bridge
  post: helm                 # the furniture they use there
  ranks: [Spacer]

# characters.yaml
- id: kowalski
  name: Kit Kowalski
  rank: Spacer
  billet: navigation-rating
  section: B
  look: { skin: 1, hair: brown, style: short }
```

Traits, skill and status (fit, injured, in the brig…) join the crew records with the simulation state in M2.

**Walk-by dialog** (`content/dialog/*.yaml`). Short lines the crew say in passing: no choices, so plain YAML rather than Ink. Each entry says who speaks (a group, department, job or named character per speaker), and optionally where, when and doing what; the game plays an entry when people who fit it are near the captain. The full format is in `content/dialog/README.md`.

```yaml
- id: mess-coffee
  where: crew-mess
  who: [anyone, anyone]
  doing: [eat, leisure]
  lines: |
    1: Who made the coffee?
    2: Engineering. They ran it through the coolant loop.
    1: Tastes like it.
```

**Event** (`content/events/leg1/drill.yaml` and `drill.ink`; the full format is in `content/events/README.md`, and `leg1/stranded-trader` is the first real one). Relations are named by character id, as in the dialog files. `leg`, `slot` and a command-time `cost` join the trigger with the day loop.

```yaml
id: drill
title: The drill
type: story
script: drill.ink
trigger: { day: 2, after: '09:00', room: bridge, chair: true, call: Captain to the bridge. }
summon: [okafor, delgado, sethi]
```

```ink
=== drill ===
The captain has the conn. #speaker:quartermaster
Readiness {meter("readiness")} percent. A warship on patrol wants 60. #brief
The Commander asks for 24 hours of general quarters. #brief
They'll hate it today, Captain, and be alive because of it later. #advice #speaker:okafor
They've had two bad months. Let me run it my way and you'll still have a crew after. #advice #speaker:delgado
How do we drill them? #decide
+ [Do it. #for:okafor]
    ~ fx("readiness", 8)
    ~ fx("fatigue", 15)
    ~ fx("crew", -6)
    ~ fx("rel.okafor", 5)
+ [Live fire. Make it real. #cost:budget:1500 #for:sethi]
    ~ fx("budget", -1500)
    ~ fx("readiness", 12)
    ~ fx("crew", 3)
    ~ fx("rel.sethi", 8)
+ [Let the Master Chief run it her way. #req:rel.delgado>=trusted #for:delgado]
    ~ fx("readiness", 7)
    ~ fx("crew", 2)
    ~ fx("fatigue", 8)
    ~ fx("rel.okafor", -3)
- -> END
```

Convention: the game checks `#req` and `#cost` tags. Unmet choices are shown greyed out with the reason and can't be picked; a choice that needs a flag stays hidden until the flag is set. `#goto:<room>` pauses the scene until the captain walks there (and, on the bridge, sits down). `#brief`, `#advice` and `#decide` make a decision out of the choices that follow: `narrative.ts` hands them to the game as one beat, which is first a panel of people to hear and then the decision screen (design doc §6.1). Scripts are compiled at build time, so the game carries only the Ink runtime.

**Situation** (in an event's record: `situations`). How things stand outside at a point of the story, as the sensors have it: whom they hold (bearing, range, drift, how loud, a note of what they are up to), what we are doing ourselves, lines between them, and rocks. The script switches between them with `#situation:<name>`; the last one stays after the event. The bridge's displays and the decision screen are drawn from the same readings (`src/play/readings.ts`); the scope on the decision screen is a 2D canvas (`src/render/displays/scope.ts`), so nothing of the 3D scene is drawn while the captain decides. (It was a picture of the ships in 3D at first; you asked for a plain sensor display in December 2026.)

**Save file** (`src/sim/save.ts`; kept as JSON in the browser's localStorage by `src/saveSlots.ts`: an autosave and three slots). A save holds ship's time, where the captain stands (beside their chair, if they sit in it), the command state (every meter and relation, the flags and the change log) and the events: those done, the one under way with where its Ink script had got to and who it summoned, and how things stand outside. The crew aren't saved: ship's time and their plan of the day say where everyone is. Saves are made between an event's scenes, never in the middle of one. Reading a save checks it against the schema; to change what a save holds, raise `SAVE_VERSION` and add a migration from the old version, so older saves still load.

```json
{
  "version": 3,
  "savedAt": "2026-10-11T09:00:00.000Z",
  "place": "Main passageway, deck 1",
  "seed": 42,
  "clock": { "day": 0, "minute": 498.5 },
  "captain": { "deck": 1, "x": 30.4, "y": 8, "z": 10.5, "yaw": -90, "pitch": 4 },
  "command": {
    "values": { "budget": 6000, "readiness": 52, "crew": 47, "rel.okafor": -10 },
    "flags": [],
    "log": [{ "target": "crew", "amount": 2, "before": 45, "after": 47, "cause": "Mayday from the Sable Wren" }]
  },
  "events": {
    "done": [],
    "active": {
      "id": "stranded-trader", "status": "away", "room": "hangar",
      "story": "<Ink's saved state>", "script": "<fingerprint of the compiled script>",
      "logStart": 0, "summoned": [["okafor", "bridge"], ["mensah", "hangar"]]
    },
    "standing": { "event": "stranded-trader", "situation": "in-range", "since": 498.5 }
  }
}
```

## 4. Verification: how we know it works

| Check | Command | What it proves |
|---|---|---|
| Unit tests | `npm test` | Rules: effects, tiers, gating, schedules, battle maths, saves |
| Content validation | `npm run validate` | Every file matches its schema; every Ink script compiles; every referenced room, character, meter and flag exists; ≥ 50 racks; every room reachable; no rack double-booked in any watch; every dialog entry can happen |
| Playthrough bots | `npm run sim` | 1,000 headless runs with random and greedy choices: no crashes or dead ends; every event and ending reachable; meters stay in their designed ranges |
| End-to-end | `npm run e2e` | The real game in headless Chromium: boot, walk, open the tablet, play an event, save and load |
| Screenshots | `npm run shots` | A fixed viewpoint for every room and shaft, and the main UI states, saved for review |
| Performance | `npm run perf` | Frame times on a scripted walk through every deck |

All of these run in GitHub Actions on every push. The default branch must always be green and deployable.

Debug tools: `?debug` in the address shows a panel (frame rate, draw calls, resolution, seed and where you are); `?cam=`, `?time=`, `?timescale=`, `?event=` and `?dialog=` start the game at any place, time, event or conversation. Still to come: setting meters and jumping to any day.

## 5. Performance budget

- 60 fps at 1080p in Chrome on a mid-range laptop with integrated graphics (e.g. Apple M1, Intel Iris Xe), at medium quality. The game draws fewer or more pixels by itself to stay smooth and, unless the player has picked a quality, changes to an easier one where that isn't enough (`src/play/governor.ts`).
- Rooms within reach are kept loaded (8 to 14, by quality) and only those in sight, through doors, arches, windows and stairwells, are drawn (`src/ship/sight.ts`).
- Light is baked: no shadow maps and no lights to add up at run time, whatever is in a room. One material and a handful of draw calls per room; under ~300 draw calls per view with a crowd.
- Up to 36 people drawn at once; those far away use simpler bodies. Everyone's day is simulated for the whole ship.
- About 50 MB before the game starts (30 MB of surfaces and signs the whole ship shares, 11 MB of crew, the first rooms); every further room is 0.3 to 4 MB, most of them under 1 MB, and loads as the captain comes near.

## 6. Art pipeline

The guide is [`art/README.md`](../art/README.md); this is the outline.

- **Everything is made by code in this repo.** Rooms and props are modelled by Python scripts at real sizes, with bevelled edges and real construction; surfaces, signs, posters, papers and display pictures are drawn by scripts; the people are built from MakeHuman's CC0 body and faces, dressed in uniforms cut for them, and move with motion-captured movement. No kits, no AI-generated images.
- **Light is baked** by our own path tracer (`art/baker/`), once for the day's lamps and once for the night's, with the direction it comes from (so scratches and seams catch it), reflections, and light in the air for the people.
- **Look at everything.** `art/tools/preview.py` takes a picture of a prop or a room in the game's own renderer within a minute; nothing counts as done until someone has looked at it.
- **The repo is public**, so paid assets whose licence forbids redistribution are never committed.
- Every third-party asset is listed in `CREDITS.md` with its licence.

## 7. Milestones: the build instructions

Each milestone ends with a playable build at the hosted link and a short report (what changed, screenshots, what's next). Don't start the next milestone until every acceptance criterion passes and the user has had a look.

Durations assume daily Claude Code sessions plus 10–15 hours a week of your time for direction, review and playtesting.

### M0 — Foundations (2–4 days)

Build:

- Vite + TypeScript (strict) + a 3D engine (Babylon.js then, Three.js now) + React overlay; ESLint and Prettier.
- Vitest and Playwright; GitHub Actions running typecheck, lint, tests and build; deploy to GitHub Pages from the default branch once CI passes.
- Debug-flag system, seeded RNG, empty `content/` with schemas wired into `npm run validate`.
- The commands section of `CLAUDE.md`.

Done when:

- [x] CI is green, and the Pages link shows a lit test room you can walk around (WASD + mouse, pointer lock).
- [x] `npm test`, `npm run validate`, `npm run e2e` and `npm run shots` all run locally and in CI.

### M1 — Walkable greybox ship (1–2 weeks)

Build:

- The deck-plan format and schema; a generator for floors, walls, ceilings, doors and hatches, signs with compartment numbers, and lights.
- Room templates that place furniture by room type (rack stacks with lockers, mess tables, consoles…).
- First-person controller: walk, look, interact; ladder and lift transitions between decks; collisions.
- All four decks of the *Kestrel* greyboxed per the [Act 1 spec](02-act1-content.md#3-the-ship-cns-kestrel).
- A 2D deck-map renderer (SVG) from the same data; a room-name HUD when entering a room. *(Done early, with the ship map: deck plans for all four decks, the minimap and the full map.)*

How it is built, since the rebuild: `art/rooms/base.py` turns the deck plans into walls, ceilings, decks, doorways, windows and lamps, `art/rooms/deck*.py` and `passages.py` furnish each room, `art/kit/bake.py` lights it, and `art/kit/spots.py` measures where people can walk, sit and stand. The game streams the finished rooms (`src/render/ship.ts`, `room.ts`) and walks on what was measured (`src/ship/map.ts`, `ground.ts`, `routes.ts`).

Done when:

- [x] Every room in the Act 1 spec exists, is signed, and is reachable from the captain's quarters (validator, plus the walk tests in `tests/unit/walking.test.ts`).
- [x] The validator counts 76 racks (and fails if it ever drops below 50). Every one of them is built in 3D.
- [x] An end-to-end test walks captain's quarters → bridge → engineering by ladder, and back by lift (`tests/e2e/route.spec.ts`).
- [x] A screenshot of every room is produced (`npm run shots` → `artifacts/shots/rooms/`).
- [ ] 60 fps on the reference laptop while walking all four decks. *(Can't be measured in the cloud sandbox, which renders in software. Check with `?debug`: the panel shows the frame rate and draw calls.)*

### M2 — Command core (1–2 weeks)

*Started early, at your request (October 2026), with the first mission, the Sable Wren's mayday: the command meters with their change log and tiers (`src/sim/command.ts`, starting values in `balance.yaml`), Ink with the game's functions and tags, events called by ship's time and played where they happen (`src/sim/events.ts`, `narrative.ts`), and the dialogue panel with greyed-out locked choices, notices and an outcome card. Saves came next: an autosave every morning (at `time.autosave` in `balance.yaml`), after each event, on pausing and on leaving the page; three slots of the player's own, saved and loaded from the pause screen; Continue and Load on the start screen. A save loads in place, without reloading the page (`src/sim/save.ts`, `src/saveSlots.ts`). In December 2026 the captain got a file of their own to begin with (`content/crew/captain.yaml`, `src/sim/captain.ts`): name, gender, and a background whose traits bend the meters, open orders (`#trait` in the scripts) and change what the crew say; and an opening film that the game plays live (`content/film.yaml`, `src/play/film.ts`, design doc §4.3). The rebuild (December 2026) added the captain's tablet (ship map, the ship from outside with her weapons and the current mission, how we stand, crew files with portraits, the log) and staged scenes: whoever speaks is there in person, filmed close, so scenes need no painted portraits. Then, at your request, dilemmas moved to the captain's chair: hear people out, then decide at a sensor display that shows who is out there and sums it up (design doc §6.1). Still to do: the rest of the tablet (daily report, budget), the day loop and command time, the evening log and the headless runner.*

Build:

- Simulation state: meters, per-character relations, tiers, flags, reputation, supplies, time, RNG.
- Effects engine with a change log; requirement checks; event triggers; scheduling of delayed consequences.
- Ink integration with external functions; dialogue UI with portraits, greyed-out locked choices with their reasons, and "X will remember that" notices.
- The captain's tablet: daily report, crew, officers, ship status, budget, log, deck map.
- The day loop with command time; the evening captain's log; sleep; autosave and manual saves.
- The headless runner (`npm run sim`).

Done when:

- [ ] Three sample events, including *The drill*, play end to end in the browser. *(One so far: the Sable Wren's mayday, played through by `tests/e2e/mission.spec.ts`; every branch is played by `tests/unit/events.test.ts`.)*
- [ ] 1,000 headless runs of three days finish without errors.
- [x] Save → load reproduces an identical state; older saves load through migrations. *(`tests/unit/save.test.ts`: a save made half way through the mission loads into an identical state and plays on exactly as the original; migrations bring a save up one version at a time, tested with a made-up older format since version 1 is the first. `tests/e2e/save.spec.ts` saves mid-mission, reloads the page and carries on.)*
- [ ] Unit-test coverage of `src/sim` is at least 80 %.

### M3 — Living crew (1–2 weeks)

*Started before M2, at your request (October 2026): the crew going about their day and their walk-by dialog came first. General quarters and the live noticeboards are still to do, and the barks will react to story state once M2 brings it.*

Build:

- The roster: 100 crew from `characters.yaml` plus seeded generation. *(Done: 99 aboard plus the captain, from the jobs in `billets.yaml`.)*
- The watch rotation ([design doc §8](01-game-design.md#8-the-crew)) and hot-rack assignment. *(Done.)*
- People at duty stations, seats and racks for each watch; idle, sit, sleep, work and walk animations; a few ambient walkers on the navigation mesh. *(Done, and more than a few walkers: everyone walks to wherever their day takes them, on ways measured on the finished rooms, by the stairs between decks; the lift is the captain's.)*
- Talk to anyone: state-driven barks; named characters have their own positions and greetings. *(Done, without the story state: walk-by dialog in `content/dialog/`, overheard conversations, remarks as you pass, and answers when you talk to someone with E.)*
- General quarters: alarm, red lighting, crew moves to battle stations.
- Noticeboards show the live watch bill.

How it is built: `src/sim/crew.ts` makes the roster and `schedule.ts` everyone's day; `src/crew/spots.ts` says where people can be (every seat, bunk, console, post and patch of open floor) and `src/ship/routes.ts` how they get there; `src/crew/life.ts` moves everyone through their day by ship's time, setting off early enough to arrive on time (the watch stays at its post until relieved), with rounds for the guards, engineers and laundry. `src/render/crowd.ts` and `render/crew/` give them bodies: put together from shared parts, recorded movement blended with hands that reach what they use, eyes that find you. `src/crew/chatter.ts` plays the dialog.

Done when:

- [x] Validator: no rack has two sleepers in the same watch, and everyone has exactly one location per watch.
- [x] The 1600 shift change visibly reshuffles the crew (`tests/unit/life.test.ts`, `tests/e2e/crew.spec.ts`).
- [ ] 60 fps with all 100 crew aboard. *(Can't be measured in the cloud sandbox, which renders in software; check with `?debug` on real hardware.)*

### M4 — Vertical slice: "First Watch" (2–3 weeks) ★ prototype checkpoint

Build:

- The prologue and Leg 1 Days 1–3 (through the *Taurus* inspection), fully written and playable. *(So far the captain's file and the opening film stand in for the prologue.)*
- A first art pass on four rooms (bridge, captain's quarters, crew mess, junior berthing) and the start of the modular kit. *(Done early, for the whole ship, with the rebuild of December 2026.)*
- Placeholder portraits for the five main characters; ship ambience; one music track; a title screen. *(Done early: people play their own scenes; ambience, music and a title screen are in.)*

Done when:

- [ ] A 30–45-minute build is on the hosted link.
- [ ] 3–5 playtesters have finished it and answered a short survey.
- [ ] Go / no-go review with you: what's fun, what to cut, whether the budget and timeline still hold.

### M5 — Tactical battles (2–4 weeks)

Build:

- A deterministic battle simulation (fixed step, seeded) with ship, weapon, sensor and damage data.
- Orders through officer panels; enemy behaviours; the tactical plot and external camera; pause and speed control.
- Modifiers from readiness, fatigue, officer relations and morale.
- Compartment damage → named casualties → the aftermath aboard (visible damage, sickbay, memorial).
- Battle 1 (*Cutter*), including its tutorial.

Done when:

- [ ] Battle 1 plays start to finish and its result flows back into the story.
- [ ] Same seed + same orders = same result (unit test).
- [ ] Balancing harness: at 80 % readiness the player wins at least 25 percentage points more often than at 30 %.

### M6 — Strategic layer and economy (1–2 weeks)

Build:

- Sector map, routes, travel time and fuel; High Command orders per leg.
- Station visits: debrief, resupply, refits, shore leave, personnel; the monthly allotment; audits.

Done when:

- [ ] Leg 1 → station → Leg 2 plays through.
- [ ] Across 1,000 bot runs the budget stays within its designed band and never blocks progress.

### M7 — Act 1 content production (8–12 weeks, the long pole)

Build:

- All ~55 events, officer arcs, barks and tablet text; Battles 2 and 3; all five endings.
- Ship exteriors and a last pass on the art; full audio (6–8 music cues; more effects).
- Workflow: you approve each chapter's outline → Claude drafts it in Ink → you edit → bots check reachability.

Done when:

- [ ] Every event and every ending is reached in bot runs.
- [ ] No placeholder art or text is left.
- [ ] A full playthrough takes 3–4 hours.

### M8 — Beta, polish and release (4–6 weeks)

Build:

- Two playtest rounds (10–20 players), balancing, bug fixing.
- UX and accessibility pass (settings, rebinding, text size), performance pass, save compatibility.
- If shipping on Steam: the Electron build, Steamworks (achievements, cloud saves), store page, trailer and screenshots.

Done when:

- [ ] No known crashes or progression blockers; at least 99 % of beta sessions crash-free.
- [ ] The release checklist for the chosen store (itch.io and/or Steam) is complete.

## 8. Risks

| Risk | Mitigation |
|---|---|
| Scope creep | Milestone gates, the cut list below, the M4 go / no-go review |
| Writing volume and quality (~70k words) | Claude drafts, you edit; a voice sheet per character; budget for a human editor |
| The look drifts as rooms are added | One set of surfaces, colours by zone, one guide (`art/README.md`), and pictures of every room to compare |
| Walking becomes tedious | Compact layout, fast travel to visited rooms, events that pull you around the ship |
| Space battles are hard to read | 2D plane, naval symbols, pause, officers who call out what matters |
| 100 animated people hurt performance | Draw only those in sight, simpler bodies far away, a quality setting that adjusts itself |
| An AI can't feel whether it's fun | Human playtests at M4, during M7 and at M8; screenshots on every visual change |
| Asset licences | CC0 by default; licence register in `CREDITS.md`; no restricted assets in the public repo |

**Cut list**, in this order if time or money runs short: Battle 2 → the free-form sector map (becomes fixed legs) → ambient walkers → controller support → the desktop/Steam build (itch.io only).
