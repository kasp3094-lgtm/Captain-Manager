# Events

Missions, incidents, requests and story beats: anything where the captain decides something.
Each event is two files side by side in a folder per patrol leg:

- `<event>.yaml`: what it is, when and where it starts, and who takes part.
- `<event>.ink`: the scene itself, written in [Ink](https://github.com/inkle/ink/blob/master/Documentation/WritingWithInk.md):
  who says what, the choices, and what each choice changes.

`npm run validate` compiles every script and checks every name, room, meter and requirement in
it. The unit tests play every branch of every event to the end. The first event,
`leg1/stranded-trader`, is a worked example of everything below.

## The record

```yaml
id: stranded-trader              # unique; tests and ?event= use it
title: Mayday from the Sable Wren
brief: >-                        # what it is about, in a sentence or two: for the captain's tablet
  An independent hauler reports a dead drive and a coolant leak, and asks for help.
type: patrol-encounter           # story, officer-arc, request, mast, incident, patrol-encounter, high-command
script: stranded-trader.ink
trigger:
  day: 0                         # optional: which day aboard (0 is the first)
  after: '08:10'                 # it becomes due at this ship's time
  room: bridge                   # it starts when the captain walks in here,
  chair: true                    # or, with this, when they sit down in their chair there
  call: Captain to the bridge.   # optional: the ship-wide call when it becomes due
  situation: adrift              # optional: how things stand outside from the call on (see below)
summon: [okafor, ashford, sethi] # named crew who go to that room and wait there
cast:                            # voices from off the ship
  varga: { name: Captain Ilse Varga, role: Master of the Sable Wren }
```

When the event falls due, the ship makes the call, an objective tells the captain where to go,
and the summoned crew walk there. The scene opens when the captain arrives, or sits down in
their chair if the event is led from it: the summoned stand before them, and the camera turns to
whoever speaks. One event runs at a time, and each happens once.

**Anything about the ship and what is outside her is led from the captain's chair** (`chair:
true`; only the bridge has one). A talk in somebody's cabin or a scene in the mess isn't.

### Situations: how things stand outside

A situation is what the ship's sensors show: on the scope of the decision screen, and on the big
displays on the bridge. The record has a list of them by name; `trigger.situation` and
`#situation:<name>` in the script switch between them. The last one stays when the event is over,
until another event changes it.

```yaml
situations:
  tether:
    ours: Silent running
    contacts:
      - ship: sable-wren
        note: Taking cargo aboard
        at: [8, 600]
        seen:
          - [Length, 74 m]
          - [Drive, Silent]
      - ship: runner
        note: Lying cold, no transponder
        at: [8, 601]
        drift: [-200, 0]
        loud: 0.2
        seen:
          - [Length, 29 m]
    lines:
      - { from: sable-wren, to: runner, text: A line across }
    rocks:
      - { at: [12, 640], wide: 300 }
```

- `ours` says in a few words what we are doing ourselves. It stands below our name, in the middle of
  the scope.
- `contacts` are whom the sensors hold because of the event: each a `ship` from
  `content/vessels.yaml` (`others`), which also says whose side they are on, and so their sign and
  colour. The sensors watch the first one. The ordinary traffic is on the scope too, small and dim.
  - `note`: what they are up to, in a few words (at most 32 letters).
  - `at`: [bearing, kilometres], the bearing in degrees clockwise off our bow. The scope reaches as
    far as the farthest contact needs, and signs that would lie on each other move apart.
  - `drift`: how many kilometres an hour they move ahead and to starboard, as we see it: an arrow
    shows where they will be in half an hour. `loud` (0 to 1): how much the array hears of their
    drive. Both can be left out.
  - `seen`: what the sensors make of them, line by line, for the contact display on the bridge.
- `lines` join two of them (`ours` or a contact) with a few words (at most 28 letters). A line from
  `track`, our course, shows how far off it somebody lies.
- `rocks` are clouds of echoes: where, and how many kilometres across.

## The script

The captain never speaks: the choices are their words. A line with no `#speaker` is narration.

```ink
-> mayday

=== mayday ===
The captain has the conn. #speaker:quartermaster #situation:adrift
They report a dead drive coupling and a coolant leak. #speaker:ashford
"Our drive's dead and we're bleeding coolant." #speaker:varga
-> answer

= answer
Sable Wren, independent hauler. Three aboard, one a child. #brief
Reports her drive dead and coolant leaking. #brief
On the edge of the Belt since 0300. No call until we came into range. #brief
There's a kid aboard, Captain. If we're wrong, we can say sorry. If we're late, we can't. #advice #speaker:ashford
She called nobody until a warship came by. I'd go in with the guns warm. #advice #speaker:sethi
Do we answer the call? #decide

* [Play me the call again. #ask]
    "We need a coupling and forty litres of coolant, that's all. Please." #speaker:varga
    -> answer
+ [Best speed. We answer the call. #for:ashford]
    ~ fx("crew", 2)
    ~ fx("highCommand", -1)
    -> contact
+ [Battle stations first. Then we answer. #for:sethi]
    ~ fx("fatigue", 4)
    -> contact_armed
```

### Decisions

What the captain decides goes in two steps. First they hear people out: everyone with an `#advice`
line is on offer, those in the room in person and the others over the intercom, together with
whatever can be asked (`#ask`). Then comes the decision screen, a sensor display: the scope with the
situation, and beside it the question (`#decide`), what it is about point by point (`#brief`) and the
orders; below an order stands whoever the captain has heard speak for it (`#for`). They can go back
and forth between the two as often as they like.

A decision needs its `#decide` line, two to five `#brief` lines (six with one of the captain's own),
and at least one order besides what can be asked. Write a `#brief` like a signal, one short line for one thing: "Drive section stone
cold.", not "Her drive section is stone cold, as we can see from here." A few `#advice` lines make it
a dilemma: let people disagree, each for a reason of their own, and let nobody be simply right. Put it
all in a knot or stitch of its own, so that an `#ask` can lead back to it. Use `+` for the orders
there: a `*` is gone once it has been picked.

Choices without a `#decide` before them are small ones in the middle of a conversation; they show
right under what was said.

### Something for every captain

The player chose a background when the game began, and with it two traits
([`content/crew/captain.yaml`](../crew/captain.yaml)). They count in every mission: **whatever is led
from the captain's chair has something in it for each background**, and `npm run validate` says for which
it hasn't. `#trait:<id>` makes a line or a choice the captain's own: only a captain with that trait gets
it, with the trait's name on it.

```ink
Rocks on three sides of her. You would hide there too. #brief #trait:battle-tested
She looked at the recorder before she said it. She knows the name. #trait:ear-for-a-lie

* [One slug across her bow. You know how close it has to be. #trait:battle-tested]
    ~ fx("rel.sethi", 5)
    ~ fx("rel.okafor", -2)
    -> warning_shot
```

- On a `#brief` it is something they notice and others don't; two or three orders in a mission, and a
  point or two for everyone, are plenty.
- On a line of its own it is a thought of theirs.
- On a choice it is an order nobody else could give. It has its price like any other: a trait opens
  another way, not a better one.
- `{trait("ear-for-a-lie"): …}` asks for a trait, or for a background (`trait("reach-born")`), where the
  story needs to know: to set a flag, or to let somebody speak to the captain as one of their own.

What the traits do to the meters (a captain who knows the Reach pays less) happens by itself: write
effects and costs as for anybody.

### Tags

| Tag | Where | What it does |
|---|---|---|
| `#speaker:<id>` | a line | Who says it: a named character (`okafor`), a job (`quartermaster`: whoever holds it, on duty if possible), or one of the event's `cast`. The camera is on them if they are in the room; otherwise they come over the intercom |
| `#situation:<name>` | a line | How things stand outside from here on: a situation from the event's record |
| `#brief` | a line | A point of what the next decision is about, short like a signal (up to 70 letters). Nobody says it |
| `#advice` | a line with `#speaker` | What they think of the next decision, if the captain asks (up to 230 letters; about 150 read best) |
| `#decide` | a line | The question the captain decides (up to 56 letters) |
| `#ask` | a choice | It only asks something before a decision: it is offered with the people to hear, not among the orders |
| `#for:<ids>` | a choice | Who is in favour of this order, of those with an `#advice` line: `#for:moreau,haas` |
| `#trait:<id>` | a line or a choice | Only for a captain with this trait, and shown under its name (see above) |
| `#cut` | a line of narration | Time passes: the picture goes dark, the line stands alone, and the scene goes on when the next one comes. People the script has sent for or sent away meanwhile have come or gone |
| `#goto:<room>` | a line | After this line the panel closes and the captain must walk to the room (an objective says where); the scene goes on there |
| `#req:<requirement>` | a choice | The choice is locked, and shown greyed out with the reason, unless the requirement is met |
| `#cost:budget:<credits>` | a choice | Shows the cost and locks the choice if the budget can't pay it. Take the money with `fx("budget", -…)` in the choice |

Requirements: `budget>=300`, `readiness>=60`, `crew>=good`, `highCommand>=respected`,
`rel.delgado>=trusted`, `flag:wren_seized` or `!flag:wren_seized`. A choice that needs a flag
stays hidden until the flag is set: a secret that earlier decisions open up.

### Functions

| Function | What it does |
|---|---|
| `~ fx("crew", 2)` | Changes a meter: `budget` (credits), `readiness` (%), `crew`, `highCommand`, `fatigue`, or `rel.<character id>`. The player sees who noticed, not the number (except budget and readiness) |
| `~ flag("wren_seized")` | Remembers something for later events |
| `{has("wren_seized")}` | True if a flag is set |
| `{meter("readiness")}`, `{tier("rel.holm")}` | A meter's value, or its tier (`trusted`, `steady`…) |
| `~ summon("mensah", "hangar")` | Sends a named crew member to a room to wait for the captain. In a scene they are there from the next `#cut` |
| `~ leave("mensah")` | Lets them go about their day again; after the next `#cut` they are gone, and speak over the radio |
| `{name("okafor")}`, `{last("okafor")}` | A person's rank and name, or surname: names are placeholders, so use these |
| `{ship()}` | The ship's name as the crew say it |
| `{trait("knows-the-reach")}` | True if the captain has this trait, or comes from this background |
| `{sir()}` | What the crew call the captain to their face: "ma'am", "sir" or "Captain". "Captain" itself is always right, too |
| `{captain("family")}` | The captain's own `given` or `family` name or `rank`; or `they`, `them` or `their`, as people speak of them |

### Writing rules

From the design doc: every major choice trades off at least two meters, with no free wins.
Effects are small (±1–5), major (±10–20) or defining (±25 or more, plus flags). Each officer
reacts in their own voice (Act 1 spec §4).

## Saving

The game can be saved between an event's scenes (while the captain is on the way to its room,
or after a `#goto`), never during one. A save made part way through an event remembers where
the script had got to and how things stood outside; if you change that script, the event starts
over from its call when the save is loaded.

## Trying an event out

Open the game with `?event=<id>`: the event is called at once, whatever the time. Add
`&cam=chair` to start in the captain's chair, or `&cam=<room>` in any room, and
`&background=reach-born` to be a captain from there. In the scene, Space or
Enter goes on and 1–9 pick whom to hear, or a choice; on the decision screen Esc goes back to the
chair.
