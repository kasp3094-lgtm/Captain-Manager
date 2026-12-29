# Source code map

Where each part of the game lives, and what it is for. The design docs in [`docs/`](../docs/) say what the game is; this page says where that is in the code. Every file also starts with a short comment saying what it does.

## How it fits together

```
index.html → main.tsx ─┬─ Game (play/game.ts) ── every frame: move the captain → run ship's time and the
                       │      │                   crew's day → play walk-by dialog → find whom the captain
                       │      │                   could talk to → aim the camera → draw → sounds → tell the
                       │      │                   interface what is going on
                       │      ├─ ship/     the ship as people move through it: floors, doors, ways (pure)
                       │      ├─ crew/     who is where, doing what, saying what (pure)
                       │      ├─ render/   the picture (Three.js): rooms, people, sky, light and lens
                       │      ├─ sound/    everything heard, made in the browser (Web Audio)
                       │      ├─ content/  data from content/*.yaml, checked against schemas
                       │      └─ sim/      game rules: ship's time, the crew's day, command meters, events,
                       │                   dialog matching, saved games (pure)
                       └─ App (ui/App.tsx) ── the React interface on top: title, HUD, scenes, the
                                              captain's tablet, pause menu, settings

content/ship/*.yaml → art/ (Python, by hand: rooms, props, baked light) → public/assets/ship/*
                      plan.json: what was measured on the finished rooms (floors, furniture, seats)
                    → ship/map.ts → where the captain and the crew can go
                    → render/ship.ts + room.ts → the rooms on screen
                    → ui/map/ → the ship map
content/ship/sounds.yaml → sound/mix.ts (how loud what is where) → sound/steady.ts + strikes.ts
content/crew/*.yaml → sim/crew.ts (the roster) + sim/schedule.ts (everyone's day) + sim/outfit.ts
                    → crew/life.ts (who walks where, who sits where)
                    → render/crowd.ts + render/crew/ (bodies, clothes, movement)
content/dialog/*.yaml → sim/dialog.ts (read, check, match) → crew/chatter.ts (who says what, when)
                    → play/bubble.ts → ui/Hud.tsx (speech bubbles)
content/events/**   → content/ink.ts (Ink compiled at build time) → sim/events.ts (when) +
                      sim/narrative.ts (the scene) + sim/command.ts (the meters)
                    → play/eventPlayer.ts → play/scene.ts + shots.ts (who stands where, the camera)
                      and ui/SceneView.tsx (words and choices); for a decision ui/Council.tsx (whom to
                      hear), then ui/DecisionView.tsx beside the scope that render/displays/scope.ts
                      draws from the event's situation
content/film.yaml   → sim/film.ts (which shot is on, what is written) → play/film.ts (ships, rooms and
                      camera) + render/displays/sheets.ts (the chart, the orders) → ui/FilmView.tsx (the
                      writing over it); sound/score.ts → sound/band.ts (its music)
saving:               sim/clock.ts + command.ts + events.ts → sim/save.ts (the save file, checked and
                      migrated) → saveSlots.ts (the browser's localStorage) → ui/SaveSlots.tsx
```

- `play/game.ts` is the one place where everything meets. It writes to small stores in `ui/state.ts`; React components and the sound read from them. Nothing in `ui/` reaches into the 3D scene.
- `sim/`, `ship/` and `crew/` are plain maths and rules: no Three.js, no React, no browser globals. The unit tests and `npm run validate` run them in Node. ESLint enforces it.
- `render/` draws what it is told and decides nothing about the game. Files in `render/crew/` that only compute (poses, holds, bones) have no Three.js in them either.
- The 3D rooms, props, people and textures are built ahead of time by the scripts in [`art/`](../art/) and stored in `public/assets/`; the game only loads them.
- Numbers a designer might tune, and anything about specific rooms or people, live in [`content/`](../content/), not in code.

Coordinates on the plan: x runs from the bow aft, y from starboard to port, z up (metres). In the 3D scene that is (x, z, y). A heading (`yaw`) is in degrees clockwise on the plan from starboard: 90 faces aft, 180 port, 270 forward.

## Files

| File | What it does |
|---|---|
| `main.tsx` | Entry point: reads URL parameters, shows the interface at once, loads the Game and hands the two to each other |
| `saveSlots.ts` | The save slots in the browser's localStorage: the autosave and three of the player's own |
| **play/** | **The running game** |
| `play/game.ts` | The Game: frame loop, modes (title, the captain's file, the opening film, walking, scene, tablet, pause), ship's time, saving and loading, what every button does |
| `play/film.ts` | Plays the opening film: from shot to shot, the ships and the camera of each, what is fetched ahead for the next |
| `play/showcase.ts` | The camera that shows our ship from outside, for the tablet: turned by hand, coming close to a part of her, and where the labels point |
| `play/world.ts` | The ship with the captain in it: walking, doors and lift, camera, the finished picture. Knows nothing of crew, story or interface |
| `play/captain.ts` | The captain seen from inside: walking, looking, eye height, sitting in their chair |
| `play/input.ts` | Keyboard and mouse state while walking |
| `play/target.ts` | Whom the captain is looking at, close enough to talk to |
| `play/closer.ts` | A closer look at a big display: the camera goes up to it until it fills the picture, and back |
| `play/readings.ts` | What the big displays are told, from the time, the traffic, the orders and how an event has things stand outside |
| `play/bubble.ts` | Where on the page a line of walk-by dialog shows: over the speaker's head, or as a subtitle |
| `play/eventPlayer.ts` | Plays events: the ship-wide call, where the captain is wanted, the crew walking there, the scene line by line, hearing people out and deciding, the outcome |
| `play/scene.ts` | A scene as it is shown: everyone put in place in the dark, looking at whoever speaks |
| `play/shots.ts` | The camera in a scene: close on whoever speaks, wide for the rest |
| `play/pad.ts` | What the captain's tablet says about the ship, the crew and the log (texts only) |
| `play/file.ts` | The captain's personnel file in words: every background, its traits and what each of them does |
| `play/marks.ts` | Places to jump to by name (`?cam=`, tests, screenshots): every room, `<shaft>-deck<N>`, `chair`, `spawn` |
| `play/params.ts` | URL parameters: `?debug`, `?seed`, `?cam`, `?autostart`, `?noui`, `?time`, `?timescale`, `?dialog`, `?event`, `?background`, `?film`, `?quality`, `?scale` |
| `play/settings.ts` | The player's settings, kept in the browser |
| `play/quality.ts` | What each picture quality switches on |
| `play/governor.ts` | Keeps the game smooth: fewer pixels when frames take too long, more when there is time to spare; says when that is not enough and an easier quality is needed |
| `play/hook.ts` | What tests and screenshots may ask of the running game (`window.__captain`) |
| **ship/** | **The ship to walk through (pure)** |
| `ship/map.ts` | Every room, passage, stairwell and the lift as a place with floors, stairs, furniture and doorways |
| `ship/ground.ts` | Where the captain's feet can go: walls, furniture, steps, people |
| `ship/loader.ts` | How the railgun's automatic loader moves: drum, ram, breech, and the picker that fetches slugs from the racks |
| `ship/grid.ts` | Where a person can stand in one place, and paths across it (A*, straightened) |
| `ship/routes.ts` | The crew's way from anywhere to anywhere: doorways, stairs, keeping to the right |
| `ship/wayfinding.ts` | The captain's way to a room: how far, the next doorway, a word on changing decks |
| `ship/screens.ts` | The big displays as things to look at: which one is before the captain's eyes, and from where it fills the view |
| `ship/chair.ts` | The captain's chair: where it stands, how the captain looks from it, and from where they can take it |
| `ship/sight.ts` | Which places show from where the captain stands, through doors, arches, windows and stairwells |
| `ship/doors.ts` | The hatches: the wheel spins and they slide open for whoever walks up, and shut behind them |
| `ship/lift.ts` | The lift: comes when called, waits, takes the captain to another deck |
| `ship/check.ts` | Checks that the finished 3D rooms still match the deck plans and the crew |
| **crew/** | **The crew's life (pure)** |
| `crew/life.ts` | Everyone going about their day: setting off on time, walking, taking a seat, a post or a bunk, making way for the captain |
| `crew/courtesy.ts` | The rules of that: who is in the captain's way, where they step to, who salutes and who nods |
| `crew/spots.ts` | Where people can be in each room and what they do there |
| `crew/chatter.ts` | Walk-by dialog as it happens: overheard conversations, remarks to the captain, answers when spoken to |
| `crew/staging.ts` | Who stands where in a scene, before the captain or round their chair |
| **render/** | **The picture (Three.js)** |
| `render/ship.ts` | The whole ship as drawn: loads rooms near the captain, draws those in sight, sets the exposure |
| `render/room.ts` | One room: a mesh per drawing pass, baked light, reflections, the light in its air |
| `render/roomWorker.ts`, `merge.ts`, `pack.ts` | Fetch a room and put it together in a worker; read the art pipeline's files |
| `render/refine.ts` | Turns the baked light sheets into colours as they load, and smooths them |
| `render/shipMaterial.ts`, `glsl.ts` | The one material of structure and furniture (and of ships seen from outside, with the sun's shadow), and shader code shared inside the ship |
| `render/outside.ts` | Ships in space, as seen from outside: a composition of models in front of the sky, the sun's shadow, a camera that goes round them |
| `render/air.ts` | The light in the air of a room, for people and moving things |
| `render/clocks.ts` | The hands of the clocks on the walls, which show the ship's time |
| `render/doors.ts` | The hatches as they are drawn: the leaf, its wheel, and the lift's plain leaves |
| `render/machines.ts` | Machines that move by themselves in a room (the railgun's loader), and the light that falls on moving parts |
| `render/displays/displays.ts` | The big displays on the bridge and in the combat centre: which of them is drawn anew when |
| `render/displays/pictures.ts` | What they show: the plot, the contact, the listening array, the course, our own ship |
| `render/displays/view.ts` | What is outside, as the camera over the brow and the long lens see it |
| `render/displays/lines.ts` | Ships as a line round them, from port or from above: how large they are, which side shows more, the drawing |
| `render/displays/sheets.ts` | The chart of the Republic and the typed orders in the opening film |
| `render/displays/scope.ts` | The scope on the decision screen: rings, beam, noise, contacts and what stands beside them |
| `render/displays/layout.ts` | How far the scope reaches, and where the writing on it and on the bridge's plot goes, clear of everything else (pure) |
| `render/displays/pen.ts`, `readings.ts` | Letters, lines, signs and colours of all of them; and what they have to be told |
| `render/sky.ts` | Outside the windows: planet, sun, stars, the Belt |
| `render/post.ts` | From the 3D scene to the screen: contact shadows, glow, depth of field, exposure, the look of film (muted colour, contrast, grain), smooth edges |
| `render/assets.ts` | Loads the shared textures and the prop library |
| `render/files.ts` | Addresses of the files in `public/assets/` (with their version), and trying again when one doesn't arrive |
| `render/crowd.ts` | The crew on screen: who is made ready, who is drawn, and what they act out |
| `render/studio.ts` | Takes the portraits for the crew files and for voices from elsewhere |
| `render/crew/person.ts` | One person: two meshes, a pose, what they hold or eat from, the light around them, eyes and expression |
| `render/crew/actor.ts` | Makes one person move: recorded movements, feet on the floor and on stairs, hands on things, breath, glances, speech |
| `render/crew/acts.ts` | What people do with their bodies at each kind of spot |
| `render/crew/holds.ts` | What hands do: where each wrist is, how the fingers curl |
| `render/crew/moves.ts` | The recorded movements (`moves.bin`) |
| `render/crew/skeleton.ts`, `turns.ts` | Bones, limbs that reach for a place, and quaternion maths (no Three.js) |
| `render/crew/recipe.ts` | From how someone is described to the parts, shapes and colours they are made of |
| `render/crew/compose.ts`, `bodyWorker.ts`, `parts.ts` | Put a person together from the parts in `crew.bin`, in a worker |
| `render/crew/eyes.ts` | Measures each face's eyes, so that everyone looks awake and every eye shuts all the way (no Three.js) |
| `render/crew/material.ts` | How skin, cloth, eyes and hair look |
| `render/crew/shadows.ts` | The shadows people cast on the floor |
| **sound/** | **What is heard (Web Audio, no recordings)** |
| `sound/sound.ts` | Follows the captain, the crew and the interface, and plays what belongs to them |
| `sound/mix.ts` | How loud what is where, and how it sounds from over there (pure, unit-tested) |
| `sound/desk.ts` | The mixing desk: a channel per kind of sound, the room's echo, one way to make any short sound |
| `sound/steady.ts` | What sounds all the time: the drive, air, pumps, fans, the reactor |
| `sound/strikes.ts` | Every short sound as a recipe: steps, doors, the lift, the interface |
| `sound/music.ts` | The title's music |
| `sound/score.ts` | The opening film's music, written down note by note: a piece for each mood |
| `sound/band.ts` | The band that plays it: strings, horn, bow, bells, drum, in a large hall |
| **content/** | **Content schemas and loading** |
| `content/registry.ts` | Which schema checks which content file, plus checks that span files |
| `content/symbols.ts` | The little pictures that stand for each room on the map, the minimap and the door signs (`content/ship/symbols.yaml`) |
| `content/gameContent.ts` | Loads content at build time and checks it at startup |
| `content/ship.ts` | Deck plans and the ship as a whole (`content/ship/`) |
| `content/vessels.ts` | Ships from outside: their models, what they carry and what to say about it (`content/vessels.yaml`) |
| `content/displays.ts` | The big displays: their numbers, names and what they are about (`content/ship/displays.yaml`); checks that each hangs somewhere |
| `content/sounds.ts` | How loud each kind of sound is in each room (`content/ship/sounds.yaml`) |
| `content/crew.ts` | Billets, named characters, name lists, uniforms, the daily routine (`content/crew/`) |
| `content/captain.ts` | Who the captain can be: genders, names, backgrounds and traits (`content/crew/captain.yaml`) |
| `content/film.ts` | The opening film, shot by shot (`content/film.yaml`) |
| `content/dialog.ts` | Walk-by dialog (`content/dialog/`) |
| `content/events.ts` | Event records (`content/events/`), with the situations outside |
| `content/ink.ts` | Compiles the events' Ink scripts, declaring the game's functions for them |
| `content/balance.ts` | `content/balance.yaml`: movement, ship's time, crew tuning, starting meters |
| **sim/** | **Rules (pure)** |
| `sim/rng.ts` | Seeded random numbers: same seed, same game |
| `sim/ship.ts` | Finding rooms and stairs on the deck plans, and the rules every plan must follow |
| `sim/crew.ts` | The roster: named characters and generated crew, watch sections, racks |
| `sim/captain.ts` | The captain: the words the crew use for them, what their traits do, whether a name will do |
| `sim/schedule.ts` | Everyone's day from the watch bill and the routine; the schedule rules |
| `sim/outfit.ts` | What someone has on: the first rule in `uniforms.yaml` that fits, and the check that everyone always wears an issued uniform |
| `sim/clock.ts` | Ship's time: day and minute |
| `sim/contacts.ts` | Who is out there and where: the ordinary traffic by the clock, whom an event has brought, bearings, ranges, who comes closer |
| `sim/film.ts` | The opening film as a matter of time: shots, light, writing, typing, how far the camera has come; and what is wrong with its script |
| `sim/dialog.ts` | Walk-by dialog: reads and checks scripts, matches entries to people, places and times |
| `sim/command.ts` | The command meters and flags: effects, a log of every change and why, requirements |
| `sim/events.ts` | When events happen, whom they need, whether they wait for the captain's chair, `#goto`, how things stand outside, restoring them between scenes, and the check of every record and script |
| `sim/narrative.ts` | Plays an event's Ink script: speakers, decisions with what they are about and who thinks what, choices with costs and locks, effects and notices |
| `sim/save.ts` | Save files: what one holds, making one, putting it back, migrations |
| **ui/** | **The interface (React)** |
| `ui/App.tsx` | Picks what to show for what the game is doing |
| `ui/Menus.tsx` | Title, loading, pause and error screens, and the pages they share |
| `ui/SaveSlots.tsx`, `ui/SettingsPage.tsx` | Saved games; settings |
| `ui/FileView.tsx`, `ui/Traits.tsx` | The file a new captain fills in: name, gender, background; and the traits, there and on the tablet |
| `ui/FilmView.tsx` | Over the opening film: dark bands, the writing, the canvas for chart and orders, the way out |
| `ui/Hud.tsx` | While walking: where the captain is wanted, whom they could talk to, speech, the lift, the small map |
| `ui/SceneView.tsx` | A scene: words, choices, notices, the outcome |
| `ui/Council.tsx` | Before a decision, round the captain's chair: who has something to say about it, and what can be asked |
| `ui/DecisionView.tsx` | The decision screen, a sensor display: the scope, what it is about, and the orders |
| `ui/pad/Pad.tsx` | The captain's tablet, with its pages: `MapPage`, `ShipPage`, `CrewPage`, `StatusPage`, `LogPage`; `Portrait` shows a crew member's picture, `callouts.ts` keeps the labels round the ship clear of each other |
| `ui/map/DeckPlan.tsx`, `MiniMap.tsx`, `labels.ts` | A deck drawn as a plan, the small map, and fitting names into rooms |
| `ui/icons.tsx` | The interface's own line drawings |
| `ui/Waiting.tsx` | Three small lamps for when something takes a while to load |
| `ui/DebugPanel.tsx` | Debug figures, with `?debug` |
| `ui/state.ts`, `store.ts` | The state the game shares with the interface, and the tiny store behind it |
| `ui/styles/` | One style sheet per part: `base` (type, colours, shared pieces), `hud`, `map`, `scene`, `decision`, `file`, `film`, `menus`, `pad` |
| **types/** | Lets TypeScript import `.yaml` and `.ink` files |

Outside `src/`: [`art/`](../art/) builds everything in `public/assets/` (its README explains how); [`tests/`](../tests/) holds unit tests (`unit/`, including every branch of every event), browser tests (`e2e/`: the captain's file and the opening film, the walk from the captain's quarters to engineering and back, the crew's change of watch and dialog, the bridge's displays and the captain's chair, the first mission played through, the map and tablet, saving and loading) and the screenshot script (`shots/`); [`tools/`](../tools/) holds the content validator.
