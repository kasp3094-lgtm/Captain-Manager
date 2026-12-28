# Captain Manager *(working title)*

A story-driven, first-person command game. You are the new captain of a military patrol vessel with about a hundred people aboard, sent to a lawless frontier. Walk every deck of your ship, live with your crew, and make decisions that trade off your **discretionary budget**, **combat readiness**, and your standing with **your officers**, **your enlisted crew** and **High Command**. Battles are rare, and when one comes, everything you did before it decides how well your crew fights.

![The bridge of the Kestrel: the helm crew at work, and the captain's empty chair behind them](public/cover.jpg)

| | | |
|---|---|---|
| ![Lunch in the crew mess](docs/images/mess.jpg) | ![The bridge at the start of a watch](docs/images/bridge.jpg) | ![The main passageway when the sittings change](docs/images/passage.jpg) |
| ![The reactor hall](docs/images/reactor.jpg) | ![The tactical officer has an opinion](docs/images/scene.jpg) | ![The crew's files on the captain's tablet](docs/images/crew.jpg) |
| ![The combat information centre and its plotting table](docs/images/cic.jpg) | ![Red light for the night watches](docs/images/night.jpg) | ![Damage control watches every hatch aboard](docs/images/dc.jpg) |

**What's in it now:**

- **The whole ship**, bow to stern: four decks with some fifty rooms you can walk into, from the bridge to the reactor. She is an old, hard-used warship, rough but functional: bare frames, riveted plate, pipes and stencils, hard light by day and red light by night. Hatches open as you walk up to them; there are stairs, and a lift for the captain.
- **A crew of 99** with their own faces, jobs, watches and bunks, and all of them in uniform, with their rank on it. They go about their day by the ship's clock: on watch, at the gym, queueing for lunch, asleep in their racks, or hurrying past you in the passage. You overhear their conversations and can talk to them (E). Their lines live in [`content/dialog/`](content/dialog/README.md).
- **The first mission**: less than a minute after you take command, you're called to the bridge for a mayday from a "stranded" trader. How you answer it moves your budget, the ship's readiness, the crew's trust, High Command's view of you and what each officer thinks. Events live in [`content/events/`](content/events/README.md).
- **The captain's tablet** (Tab): a map of every deck, how the ship stands, files on the whole crew, and the log.
- **Saved games**: the game saves itself every morning, after each event, when you pause and when you leave the page, and there are three slots of your own (Esc).

**Still to come:** the day loop with morning reports and an evening log, more missions, drills and battle stations, then battles. The [build plan](docs/03-tech-and-build-plan.md) has the milestones.

**Play:** https://kasp3094-lgtm.github.io/Captain-Manager/ (updated automatically after every green CI run on the default branch). It needs a computer with a mouse and keyboard; if it isn't smooth, choose a lower picture quality in the settings.

## Run it locally

Needs Node.js 22 or later.

```sh
npm ci
npm run dev        # http://localhost:5173
npm run check      # typecheck, lint, unit tests, content validation
```

Other commands are listed in [CLAUDE.md](CLAUDE.md#commands).

## Documents

| Document | What's in it |
|---|---|
| [Game design](docs/01-game-design.md) | Vision, pillars, the day loop, the five command meters, choice rules, crew simulation, battles, art and audio direction |
| [Act 1 spec](docs/02-act1-content.md) | The ship deck by deck (76 racks for 100 crew), the cast, story outline, events, battles, endings |
| [Tech & build plan](docs/03-tech-and-build-plan.md) | Stack, architecture, data formats, and milestone-by-milestone build instructions with acceptance criteria |
| [Getting started & budget](docs/04-getting-started-and-budget.md) | What we need before day one, the timeline, and the cost of a finished Act 1 |
| [Art guide](art/README.md) | How the ship, its people and its light are made, and how to add to them |
| [Code map](src/README.md) | What every source file is for |
| [Credits](CREDITS.md) | Where the few third-party assets come from, and their licences |
| [References](docs/references/) | Mood board for the art style |
| [CLAUDE.md](CLAUDE.md) | Working rules for AI-assisted development in this repo |
