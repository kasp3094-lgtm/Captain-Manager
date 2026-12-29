# CLAUDE.md

Working rules for Claude Code, and anyone else, building this game.

## Project

*Captain Manager* (working title) is a first-person, story-driven ship-command game. The design docs in `docs/` are the source of truth:

- `docs/01-game-design.md`: what the game is. Read it before making design decisions.
- `docs/02-act1-content.md`: the Act 1 ship, cast, story, events and battles.
- `docs/03-tech-and-build-plan.md`: stack (Three.js, React, Vite), architecture and milestones. Read it before writing code.
- `docs/04-getting-started-and-budget.md`: open decisions, timeline and budget.
- `src/README.md`: the code map, i.e. what every source file is for.
- `art/README.md`: the art pipeline. How the rooms, things, people and light are made, the look we are after, and how to preview your work.
- `content/dialog/README.md`: how to write the crew's walk-by dialog.
- `content/events/README.md`: how to write events (missions, incidents, story beats): a YAML record plus an Ink scene.

## How we work

- Build milestone by milestone (tech plan §7). A milestone is done when every acceptance criterion passes. Don't start the next one without the user's go-ahead.
- Keep the simulation (rules and state, `src/sim/`) free of rendering and DOM code so it runs headless in Node. Every rule gets a unit test.
- Content is data: ship layout, crew, events, battles and balance numbers live in `content/`, not in code.
- Story text is written in Ink (`content/events/**/*.ink`), in each character's voice as described in the Act 1 spec. Walk-by dialog (what the crew say in passing, with no choices) is plain YAML in `content/dialog/`, in the same voices; its README explains the format.
- After any visual change, look at pictures before saying it works: `npm run shots` for the game, `art/tools/preview.py` for a room or a prop you are building.
- If the implementation has to diverge from a doc, update the doc in the same commit and say why in the commit message.
- Names marked *(placeholder)* can change. No code may depend on a specific character or ship name.
- The repo is public: only commit assets whose licence allows redistribution (CC0, CC-BY, or our own), and record every third-party asset in `CREDITS.md`.
- No fire extinguishers aboard, nor red things that look like them (the owner asked for that). People are always dressed.
- Ships have no masts, aerials, dishes, towers or railings (the owner asked for that: technology is far beyond an ocean navy's). `art/README.md` ("Making a ship") says how each side's ships look; the feel of the great films, but our own designs.

## Commands

| Command | What it does |
|---|---|
| `npm run dev` | Dev server at http://localhost:5173 |
| `npm test` | Unit tests (Vitest, `tests/unit/`) |
| `npm run validate` | Checks every file in `content/` against its schema (`src/content/registry.ts`) |
| `npm run e2e` | End-to-end tests in headless Chromium against a production build (`PW_SKIP_BUILD=1` reuses `dist/`) |
| `npm run shots` | Screenshots of the interface and of every room from its viewpoint into `artifacts/shots/`; look at them after visual changes |
| `npm run build` | Production build into `dist/` |
| `npm run typecheck`, `npm run lint`, `npm run format` | Static checks and formatting |
| `npm run check` | Typecheck, lint, format check, unit tests and content validation in one go |

`npm run sim` (headless playthrough bots) arrives in M2.

Keys in the game: WASD walk, mouse look, Shift walk faster, E talk to someone, take the captain's chair on the bridge, or look closer at a big display (then 1–6 for another one, E or Esc back), Tab the captain's tablet (M opens it at the map), Esc or P pause (and save, load or change settings from there). In the chair, 1–6 look at a display and E or WASD get up. In the lift, 1–4 pick a deck. Space or Esc skips the opening film. In a scene, Space or Enter goes on and 1–9 pick an answer. Before a decision 1–9 hear what somebody thinks and Space goes to the decision screen; there 1–9 give the order and Esc goes back to the chair. Doors open by themselves.

URL parameters (`src/play/params.ts`): `?debug` shows the debug panel, `?seed=42` fixes the random seed, `?cam=<viewpoint>` starts at a viewpoint (any room id such as `junior-berthing-a`, a shaft stop such as `ladder-fwd-deck2` or `lift-deck3`, `chair` for the captain's chair, or `spawn`), `?autostart` skips the title screen, `?noui` hides the interface, `?time=1555` starts at that ship's time, `?timescale=20` runs time and the crew 20 times faster (`0` freezes them, for screenshots), `?dialog=<entry id>` plays a walk-by dialog entry as soon as people who fit it are on the captain's deck, `?event=<id>` calls an event at once (for example `?event=stranded-trader&cam=chair`), `?background=<id>` gives the captain a past without filling in their file (ids in `content/crew/captain.yaml`; with `?autostart`), `?film=<shot>` starts with the opening film at that shot (ids in `content/film.yaml`; `?film` alone: from the start; without `?autostart` it ends at the title screen), `?quality=low|medium|high` sets the picture quality whatever the settings say, `?scale=0.5` draws half as many pixels each way (tests on slow machines).

## Conventions

- The deck plans in `content/ship/` are the one source for the ship's layout. The map is drawn from them at run time; the 3D rooms are built from them ahead of time by the Python in `art/`, which also furnishes them (`art/rooms/`), bakes their light and writes `public/assets/ship/`. After changing a deck plan or a room, rebuild it (`art/README.md`) and run `art/tools/plan.py`, which writes down what was measured on the finished rooms (`plan.json`: floors, furniture, seats and posts).
- `npm run validate` checks the layout rules in `src/sim/ship.ts` (rooms inside the hull, doors that lead somewhere, every room reachable, enough racks) and, in `src/ship/check.ts`, that the finished rooms match the plans: a bunk for every rack, a seat and a post for everyone who works there, everything within reach.
- `src/sim/` (rules), `src/ship/` (the ship as people move through it) and `src/crew/` (who is where, doing what) are plain maths with no Three.js, React or browser globals, so the validator and unit tests run them in Node. ESLint enforces it. `src/render/` draws, `src/ui/` is the interface, `src/sound/` is everything heard, `src/play/` ties them together.
- The bridge has no windows (the owner asked for that): the big displays there and in the combat centre are drawn while the game runs (`src/render/displays/`) from what `src/play/readings.ts` tells them. What each is about is in `content/ship/displays.yaml`, who is out there in `content/vessels.yaml`, and which walls they hang on in `art/rooms/deck1.py`. Nothing aboard is done by hand that sensors or machines would do: no binoculars, rulers or grease pencils.
- Dilemmas are led from the captain's chair (the owner asked for that): events with `trigger.chair` start when the captain sits down, people say what they think if asked, and the decision screen (`src/ui/DecisionView.tsx`) sums it up beside a scope with the contacts of the event's current `situation` (`src/render/displays/scope.ts`). It looks like a sensor console, simple and military (the owner asked for that too): black and green, thin lines, plain capitals, no scenery, portraits or cards. `content/events/README.md` explains how to write one.
- How loud each kind of sound is in each room is in `content/ship/sounds.yaml`; the little picture that stands for each room (map, minimap, door signs) is in `content/ship/symbols.yaml`.
- The crew is content too: every job aboard is in `content/crew/billets.yaml`, the named characters in `characters.yaml`, what they wear in `uniforms.yaml`, and the day (watch bill, meals, where each group sleeps, eats and relaxes, who salutes the captain) in `routine.yaml`. `npm run validate` checks that no rack has two sleepers at once, that everyone is in exactly one place at a time, and that every dialog entry can actually happen.
- Who the captain is: a new game begins with a file the player fills in (`src/ui/FileView.tsx`: name, gender, background). What there is to choose from, the traits and what each does are in `content/crew/captain.yaml`; the rules are in `src/sim/captain.ts` and `command.ts` (`Nature`). A trait shows in missions as lines and orders marked `#trait:<id>` (every event led from the chair needs something for every background; `npm run validate` checks), and in walk-by dialog as `captain: <background or trait>`. Never write "sir", "she" or "he" for the captain: use the placeholders ({sir}, {they}, …).
- The opening film is played live by the game (`src/play/film.ts`), shot by shot from `content/film.yaml`; `content/README.md` explains how to change it, and `npm run validate` finds lines that are gone before they can be read and cameras outside their room. Nobody speaks in it. Its music is written down note by note in `src/sound/score.ts`, one piece for each `music` in the script; strokes and cuts of the `pulse` part fall on its beat (two a second), so keep those shots at whole and half seconds.
- Saved games live in the browser's localStorage (`src/saveSlots.ts`); what a save holds is `src/sim/save.ts`. When new game state needs to survive a save, add it there, raise `SAVE_VERSION` and add a migration so older saves still load.
- Every source file starts with a comment saying what it does. When you add a file, add it to the table in `src/README.md`.
- `@playwright/test` is pinned to the version whose Chromium is preinstalled in Claude's cloud sandbox (1.56.1). Upgrade the two together, and with them the Ubuntu version in `ci.yml` and `screenshots.yml`: it has to be one that Playwright version knows.
- CI (`.github/workflows/ci.yml`: checks, unit tests, validation, build and end-to-end tests) runs on every push. `deploy.yml` publishes the default branch to GitHub Pages after CI passes. `screenshots.yml` takes the review screenshots on every push, shared out over several machines, without holding up the deploy; they're in each run's `screenshots` artifact.
