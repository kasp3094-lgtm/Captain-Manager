# The art pipeline

Everything you see aboard is built by the Python in this folder and lit by our own light baker,
then written as compact files under `public/assets/` that the game loads. Nothing here ships to
players except those files.

```
content/ship/*.yaml ──► rooms/base.py (walls, ceiling, deck, doors, windows)
                         + rooms/deck*.py, passages.py, shafts.py (what's in each) + props/*.py (the things)
                         ──► kit/bake.py + baker/ (light) ──► kit/export.py ──► public/assets/ship/rooms/
                         ──► tools/plan.py ──► plan.json (floors, furniture, seats and posts, for the game's rules)
graphics/*.mjs ──► signs, posters, labels, stains, display pictures ──► pictures.ktx2, screens.ktx2
textures/build.py ──► surfaces (paint, steel, wood, wool…) ──► surfaces_*.ktx2
people/*.py ──► the crew: bodies, faces, uniforms, hair, movement ──► public/assets/crew/
```

The game's sounds aren't here: they are synthesised in the browser (`src/sound/`).

## The look

A working warship, 38 years old and used hard. The owner asked for it to be **military and grounded, rough
but functional, with everyone in some kind of uniform**, with the new *Battlestar Galactica* as the
inspiration. That is about the mood; the designs are our own. Think of a destroyer's lower decks, a
submarine, an aircraft carrier's hangar.

- **You see how she is built.** Heavy frames, stiffened plate, straps and rivets, pipes, ducts and cable
  runs in the open. No smooth panelling, no false ceilings, nothing that looks like a hotel or an office.
- **Painted steel, many coats of it**: haze grey, gunmetal, olive, black. Worn to the metal where hands
  and boots pass, a little rust under old chips. Words are stencilled.
- **Light is scarce and practical.** Tubes behind wire and caged bulkhead lamps make pools of light with
  shadow between them; tungsten at desks and bunks. At night the ship goes to red light.
- **High technology in old, solid cases.** Sensors, computers and automatic machines do the work; people
  watch them, with switches, dials, handsets on cords and small screens in thick cases that show one
  colour. Nothing is done by hand that a warship among the stars wouldn't do by hand: no binoculars (nor
  anything that looks like a pair of them), rulers, chart tables, hand-written boards or shells carried to a
  gun. The owner asked for that.
- **Big displays only where the ship is fought**, on the bridge, which has no windows, and in the combat
  centre: plates of glass in a riveted frame, thin lines and plain letters on near black. No holograms, no
  slim monitors, and none in the other rooms.
- **Everything is issue**: steel racks, grey blankets, lockers, steel tables, benches that fold away. What
  is personal fits in a locker or inside a bunk: photographs, a pack of cards, letters.
- **No** plants, rugs, sofas, string lights, wooden floors, coloured walls or cheerful posters. The one
  exception is tradition: the captain's cabin and the wardroom have some old dark wood and leather.
- **No fire extinguishers** anywhere (the owner asked for that), nor red bottles or hose reels that
  could pass for one. Pale paint turns red under the night lamps too: gas bottles are dark, and none
  stand in the passages.
- **People wear a uniform**, whatever they are doing: duty dress, coveralls, fatigues; off duty and asleep
  an issued undershirt. They are always dressed, in previews too: look at a body only through its clothes.
  No cloth in the browns of skin either: across a room it looks like none (`tests/unit/outfit.test.ts`).

And how to make it look real:

- **Real sizes, always.** A door is 2.08 m, a table 0.74, a seat 0.46, a counter 0.92, a mug 95 mm.
- **Bevel everything.** Hard edges look fake. 2–4 mm on sheet metal, 5–10 mm on furniture.
- **Build it as it is really built**: legs, rails, brackets, feet, seams, hinges, handles, screws,
  a cable that goes to a socket. Parts with small gaps and overlaps, not one block.
- **Two or three materials per thing**, muted colours, one accent at most. Saturated colour is
  precious: a warning stripe, a lamp, a photograph.
- **Break the symmetry**: one drawer ajar, a chair turned, a cup left behind.
- **Tell small stories**: a wall of photographs of those who didn't come back, a half-finished card game,
  a "DO NOT TOUCH — Holm" note on a machine, boots in line under a rack.

The colours come from the `Style`s in `rooms/kit.py`; furniture should sit with them:

| Zone | Feel | Colours |
|---|---|---|
| Command (deck 1) | dark, tense, orderly | blue-grey steel, black, pale green screens; dark wood and leather in the captain's cabin and the wardroom |
| Habitation (deck 2) | cramped, worn, shared | haze grey, olive canvas, grey wool |
| Weapons & operations (deck 3) | stark, disciplined | gunmetal, olive, dull yellow warnings |
| Engineering (deck 4) | hot, oily, loud | dark steel, rust, ochre, copper |
| Medical | cold, clean, old | pale grey-green, steel |

## Setup

```sh
python3.13 -m venv ~/art-env/venv && ~/art-env/venv/bin/pip install -r art/requirements.txt
art/baker/build.sh          # the light baker: needs g++ and libembree-dev
npm ci                      # previews use the game's own renderer
```

On the machine this was built on: `. /home/user/art-env/venv/bin/activate`, tools in
`/home/user/art-env/bin`.

## Looking at your work

This is the most important tool. Make a thing, look at it, fix it, look again.

```sh
python art/tools/preview.py prop chair mug --out /tmp/a.png                       # props in a plain room
python art/tools/preview.py prop "bunk_stack~seed=3,levels=2" --out /tmp/a.png  # with options, commas between
python art/tools/preview.py prop console --at 0.9,2.2,1.3,-20,12 --out …  # your own camera
python art/tools/preview.py room crew-mess --at 30,6.3,1.65,60,4 --at 45,1.5,1.65,290,2 --out /tmp/b.png
```

`--at` is x, y, height, yaw, pitch: metres (for a room, on the deck plan), yaw in degrees
clockwise from starboard (0 looks to starboard, 90 aft, 180 to port, 270 forward), pitch
downwards. `--q good` for smooth light, `--night 1` for the night lamps, `--ev 2` brighter,
`--sheet` for all views in one picture. A preview never touches the game's files: it bakes the
room aside, at draft quality, in half a minute or so. Neighbouring rooms aren't loaded, so doorways
and archways look out on the stars.

Ships seen from outside (`ships/`) are built at once for the game, and looked at with `npx vite --port
5199` running:

```sh
python art/tools/ships.py patrol --q draft                                             # draft light
node art/tools/look.mjs /tmp/c.png "ships=patrol&yaw=38&pitch=14&far=165"              # from port, ahead
node art/tools/look.mjs /tmp/d.png "ships=patrol|sable-wren@0,-20,160,90&yaw=60&far=320"   # two of them
```

There `yaw` is where the camera is: 0 to port of the ship, 90 ahead of her, 180 to starboard, 270
astern; `far` is in metres; a ship stands at `@aft,up,port` of the middle, turned by the last number.

Judge every picture as a stranger would: *does this look like a photo of a real thing, or like a
toy made of blocks?* If a part looks wrong, zoom in on it with `--at`.

## Making a ship

Technology out there is far beyond an ocean navy's: **no masts, aerials, dishes, towers, railings, rungs or
rocket bells**. The shape has to say whose ship it is before you can read its number, and everything it
senses, sends or shoots with is let into the armour. Our own designs only: the feel of the great films, never
their ships, names or badges.

| Whose | Shape | Colours and light |
|---|---|---|
| Republic (`patrol.py`, the wreck and the fort in `frontier.py`) | flat, wide, forked daggers; a low citadel with a slit for eyes; drives in pods on swept wings | blue-grey steel, a navy band with an ochre line; blue light |
| Hegemony (`frontier.py`) | tall, narrow axes with two long jaws ahead, tapering aft | near black, three pale bars; one red seam |
| Traders (`others.py`) | six-sided cargo pods locked together round a spine, drives that don't match | patched paint in the colours of former owners; warm windows |

- **Build it at its real size**, x aft, y to starboard, z up from the lowest deck; `finish()` makes the model an
  eighth of that. For something very large, build it smaller and let it grow (`grown()` in `frontier.py`), so
  that its plates don't become too many.
- **Start with the hull**: a `Hull` (eight corners at every station) or a `Shell` (any corners). Its `core()` is the
  dark inside; `plates()` lays the armour on a facet, with holes for what goes in; `ends()` closes bow and stern.
- **Then let things in**: `trench()` with machinery at the bottom, `vent()`, `hatch()`, `lens()`, `flat_array()`,
  `gallery()` (a row of lit slits), `mouth()` for a drive (a flat, rounded opening with the glow deep inside). What
  has to stand out stays low: `turret()`, `collar()`, `jets()`.
- **Big, middle, small**: one shape you'd know from afar, a few large steps and gaps in it, and small detail only
  along seams and in trenches. Leave calm surfaces between.
- Lamps in the group `day` burn as hard as the engines do; `night` ones are always lit.
- When our own hull changes, so do the outlines on the deck plans (`tools/ships.py --decks`), the places of her parts
  in `content/vessels.yaml`, and her drawings in `graphics/lib.mjs`.

## Making a prop

A prop is a function returning a `Mesh`, registered with `@prop`. Read `props/reference.py` first:
four finished examples and what makes them work. The parts are in `kit/mesh.py`.

```python
@prop('stool', solid='box', spots=[{'x': 0, 'y': 0, 'pose': 'sit', 'seat': 0.46}])
def stool(seat='#8a4a35'):
    m = cushion(0.34, 0.34, 0.07).at(0, 0, 0.41).mat('leather', seat)
    m += cyl(0.02, 0.38, 14).at(0, 0, 0.03).mat('steel')
    m += lathe([(0, 0), (0.19, 0), (0.18, 0.018), (0.03, 0.04), (0, 0.04)], 24).mat('steel')
    return m
```

- **Axes**: metres, Z up, standing on Z = 0. **The front faces -Y** (towards you in previews), so
  a cabinet's doors, a chair's open side and a screen's face look along -Y. Wall-mounted things
  have their back at Y = 0 and stick out to -Y; put their height in `z` when placing them.
- **Lighting**: `lit='vertex'` (default) stores light at each corner: right for small or detailed
  things. A big flat panel with only four corners needs `lit='atlas'` (tables, lockers, beds,
  cabinets), which gives surfaces their own light texels (`density` per metre: 16–26).
- **Colour**: `.mat('paint', '#7d8a80')`. Surfaces are listed in `kit/materials.py`; look at
  `artifacts/art/textures/contact.png` (or run `python art/textures/build.py`). `paint_worn` is
  chipped and scratched; `.worn(0..1)` sets how far bevelled edges have worn through.
  Greys and colours are given as you'd see them (sRGB hex); real objects are rarely lighter than
  `#e8e8e8` or darker than `#1a1a1a`.
- **Glow**: `.glow('#ffd9a0', strength, 'day'|'night'|'always')`: 1.0 is as bright as a lit white
  wall, 2–4 an indicator light, 6–9 a lamp. Glow alone doesn't light the room: return lamps too
  (`return m, {'lamps': [lamp(c, u, v, '#ffd9a0', 6, group, way='down')]}`: a rectangle that shines
  one way; group 0 day, 1 night, 2 both). `python art/tools/lamps.py` finds the ones that shine into
  their own shade.
- **Pictures**: `decal('poster:3', w=0.42)` and `display('nav', w, h, strength)` from
  `kit/graphics.py`. Names are in `graphics/regions.json`; ones that don't exist yet draw nothing.
  Keep decals 1–2 mm off the surface behind them.
- **Glass**: `.mat('glass', tint)`; single-sided sheets, sparingly.
- **`solid`**: what the captain and crew can't walk through: `'box'` (its bounding box), a list of
  boxes, or `None` for things on tables, walls and ceilings.
- **`spots`**: where and how people use it. `x, y` is where their hips are over the floor (or
  feet, standing), `turn` which way they face (0 like the prop's front, 180 facing the prop),
  `seat` the height they sit at, `z` the height they lie at. Poses:
  `stand sit relax type work lean lie run cycle lift stretch play read cook wash kneel guard`.
  (`relax` is a sofa or armchair; `type` sits at a console; `work` stands with hands at a bench;
  `play` sits at a game.) Add `'item': 'mug'|'tablet'|'book'|'cards'|'tool'` if they hold one.
- **Options** as keyword arguments (colour, size, seed) so one function gives variety. Use
  `np.random.default_rng(int(seed))`, never unseeded randomness.
- **Up to the ceiling**: pipes, ducts and curtains that go up into it end at `ceil`, an option that
  says how high it is above the thing's own zero; the room fills it in. `collar(r)` closes the hole.
- **Budget**: triangles matter, since a room is drawn many times a second. Small clutter 50–400,
  chairs and small furniture 500–2,500, big furniture and machines 2,000–8,000, one hero piece per
  room up to 20,000. Round things: 8–12 sides for thin tubes, 16–24 for what you see up close.
  Never model what can't be seen.

## Dressing a room

`rooms/base.py` builds the shell from the deck plan; `rooms/deck2.py` and friends fill it:

```python
@room('crew-mess')
def crew_mess():
    r = plan('crew-mess')                       # x0, y0, x1, y1 are the inside corners on the plan
    shell(r, style, seed=11, floor_mat='vinyl') # walls, ceiling, deck, doors, windows, lamps
    r.put('mess_table', 33, 3.2, face='port')   # plan x, y; which way its front looks
    r.put('mug', 33.2, 3.1, z=0.745, face=40)   # degrees also work
    on_wall(r, 'fwd', 4.0, decal('poster:2', w=0.5), z=1.2, out=0.002)
    return r
```

- **Leave room to live**: 0.9 m walkways, nothing within 1.2 m of a door on its inside, every seat
  and post reachable on foot. People are 0.5 m wide.
- **Leave room to eat**: whoever eats has a steel tray in front of them, which the game brings and
  takes away (`tray` in `people/items.py`). It needs bare table: 35 cm wide, from 4 to 30 cm in from
  the edge. So mugs and papers go between the seats, sauce bottles down the middle. Where something
  is in the way, people have only a mug; `kit/spots.py` measures it (`clear` in `plan.json`).
- **Compose for the doorway**: what you see on walking in should have a focal point, something
  tall, something bright, and something human.
- **Light**: use `lights=[…]` to place ceiling lights where they matter, plus practicals (desk
  lamps, under-shelf strips, screens). Leave some places dimmer than others.
- **Layers of clutter**: big furniture, then equipment, then the things on it, then the things on
  the walls, then the odd thing on the floor. Walls and ceilings are never empty.
- Seeds for anything random. The same room must come out the same every time.
- **The helpers in `rooms/dress.py`** know the walls' pilasters, doors and windows. `d = Dress(r)`,
  then `d.against(wall, along, prop)` stands a thing against a wall, `d.hang(…)` hangs one,
  `d.poster`, `d.label` and `d.deck` put up paper, small signs and paint on the floor, `d.at(x, y,
  face).put(…)` places things relative to another, `d.lay` sets a table, `d.crew` puts a seat at a
  console, `d.use` marks a place for somebody to be, `d.hazard`, `d.rail`, `d.platform`, `d.strip`,
  `d.slats`, `d.partition` and `d.services` build what they say. `d.check()` at the end complains
  about things that overlap, seats nobody can reach and walkways that are too narrow.
- **Whose place it is**: in `content/crew/billets.yaml` a job's `post` is the name of the prop they
  work at. Where a room has several alike, `put(…, post='sensors')` gives one a name of its own.
- **Clocks** have a dial but no hands: the game draws those, and they show the ship's time
  (`src/render/clocks.ts`). `d.hang(…, 'clock', ahead=7)` hangs one that is seven hours ahead.
- **The passages** are in `rooms/passages.py`: each deck's colours (`STYLES`), where the walls stay
  plain or have no handrail (`FURNISHED`, `BARE`), and one dressing function per deck. The lit sign by
  every door comes from the deck plan and `content/ship/symbols.yaml`.

## Light, by day and by night

Every room is lit twice, for the day's lamps and the night's (a lamp's `group`: 0 day, 1 night,
2 both), and the game fades between them at 06:00 and 22:00.

- **By day** the tubes overhead do the work: `strength` is how strong they are, `dead=(2, 5)` which of
  them have given up, so that the room has pools of light and shadow between them. **At night** they go
  off and the thin red tube beside each comes on (`night=`, against the white; `Style.night`), so that
  what people leave on shows: desk lamps, bunk lamps, screens, the strips along the passages
  (`Style.strip`, a colour per deck). Where nobody leaves anything on, `d.night_lamps()` puts a small
  caged lamp over the doors, and `d.strip_by(…)` a low light along the bunks.
- **Keep things clear of the upright tubes in the passages** (one on every other frame, `frame_lights`):
  whatever stands within half a metre of one glows, cardboard and pale paint most of all, and at night
  it glows orange. Look along each passage from both ends, by day and by night.
- `outside(r)` lets the planet's glow in through a room's windows, and `sun=0.5` adds patches of
  sunlight; windows to other rooms are `panes` in the deck plan. The planet lights a room far more
  than it shows, so the baker dims it in the reflections: otherwise every table by a window has a
  white glare on it that nobody can see the reason for.
- The export works out how far the eye opens in each room, by day and by night (`exposure`): dim
  rooms are lifted most of the way, not all of it. At night the ship stays much darker than by day,
  but light enough to walk about in. Set `r.mood = 0.6` where a room is meant to be dark, like the
  combat centre.
- `r.reflect_at` says from where the room's reflections are caught: one point per three to five
  metres, at eye height, clear of furniture.
- Quality: `draft` for previews, `good` for the game, `final` when a room shows noise at `good`.
- Light is kept as grey pictures, three one under the other: how bright it is, how red and how blue
  (`encode_light` in `kit/export.py`, `src/render/refine.ts`). In colour pictures every browser
  rounds dim light a little towards green. Reflections are kept the same way.

## Building for the game

```sh
python art/tools/build.py bridge crew-mess      # these rooms, and the props that rooms share
python art/tools/build.py                       # the whole ship: about half an hour on four cores
python art/tools/plan.py                        # always afterwards: what the game's rules need to know
npm run validate                                # a bunk for every rack, a seat at every post
```

After changing walls, floors, door frames or ceilings, `python art/tools/holes.py [rooms]` looks for
gaps one could see the stars through (the whole ship in under a minute). It should find next to nothing.

Rooms whose shapes, colours and lamps haven't changed keep their light (`artifacts/art/baked/`), so
after changing a prop that many rooms use, simply build everything. `--keep-props` skips the shared
props when none of them changed.

| When you change | run |
|---|---|
| a surface (`textures/`, `kit/materials.py`) | `python art/textures/build.py --pack` |
| what a big display shows (`src/render/displays/`) | nothing: it is drawn while the game runs. Look at it with `node art/tools/look.mjs OUT.png "displays=all&time=490"` |
| a sign, poster, label or display (`graphics/`) | `node art/graphics/build.mjs --pack`; if pictures moved on their sheets, build the rooms too |
| a hatch or its wheel (`props/doors.py`) | `python art/tools/moving.py`, and `plan.py` if a deck's paint changed |
| bodies, hats, things in hands (`people/`) | `python art/people/build.py` (`--parts` for shapes, `--sheets` for colours); `skin.py` and `hair.py` paint theirs |
| clothes | `python art/people/garments.py` drapes them (4 minutes), `python art/people/wear.py` paints folds, seams and pockets, then `python art/people/build.py` |
| the folds of a garment | `python art/people/garments.py suit`, then `build.py` |
| movements | `python art/people/moves.py` |
| a ship seen from outside (`ships/`) | `python art/tools/ships.py [names] --q good` (20 seconds a ship); if a part moved, its place in `content/vessels.yaml` too |
| how far hands reach at a post (`kit/spots.py`) | `python art/kit/spots.py [rooms]`: no need to light them again |

The people start from MakeHuman's base mesh (CC0; a clone of `mpfb2`, `$MPFB`) and move with Carnegie
Mellon's recordings. Neither is needed to build the ship. See `CREDITS.md`.

## Files

| Path | What it is |
|---|---|
| `kit/mesh.py` | Modelling parts: box, cyl, lathe, pipe, sweep, extrude, cushion… |
| `kit/parts.py` | Ready-made details: handles, drawers, books, cloth, jackets, gauges, bottles… |
| `kit/materials.py` | The list of surfaces |
| `kit/cloth.py` | How cloth creases: long soft folds, for the ship's cloth and the crew's clothes |
| `kit/graphics.py` | Putting signs, posters and displays on things |
| `kit/scene.py` | Props, rooms, placing things, lamps |
| `kit/bake.py`, `baker/` | Lighting: layout of light texels, the C++ baker |
| `kit/spots.py` | Measures where hands go at every seat and post |
| `kit/export.py` | The compact file format; light sheets are AVIF |
| `props/*.py` | Things, by theme. `reference.py` sets the standard |
| `rooms/kit.py`, `rooms/base.py` | The ship's architecture: walls, ribs, doors, ceilings, windows, colours by zone |
| `rooms/deck*.py`, `passages.py`, `shafts.py` | Every room, passage and stairwell, dressed |
| `rooms/dress.py` | Helpers for dressing |
| `graphics/*.mjs` | Signs, posters, labels, papers, marks and displays, drawn as web pages; `regions.json` says where each is on its sheet |
| `textures/build.py` | The seamless surface textures |
| `people/human.py`, `shapes.py` | The body everyone starts from, and the shapes that blend it into anyone |
| `people/pattern.py`, `garments.py`, `gear.py`, `wear.py` | Uniforms: cut, draped by simulation; boots, belts, caps, vests and marks of rank; how they all look |
| `people/skin.py`, `hair.py`, `paint.py` | Skin, hair and beards, and the brushes |
| `people/items.py`, `lying.py` | What people hold or eat from, and people in bed under a blanket |
| `people/motion.py`, `moves.py` | Recorded movement, and the pieces of it the game uses |
| `people/parts.py`, `lod.py`, `build.py` | Fixes every piece to the body, makes lighter copies for afar, writes the files |
| `ships/hull.py` | Parts for ships seen from outside: a hull from stations, its plating, what is let into it (trenches, vents, hatches, lenses, flat arrays) and the little that stands out of it (turrets, collars) |
| `ships/outline.py` | The lines round a ship from port and from above, for the displays |
| `ships/*.py` | The ships themselves: ours, those we meet (`others.py`), and the big things on the frontier that show in the opening film (`frontier.py`); `__init__.py` lists them |
| `tools/build.py`, `plan.py`, `moving.py` | Build for the game |
| `tools/ships.py` | Lights and builds the ships seen from outside; `--decks` says how our hull runs round each deck, for the plans |
| `tools/painting.py` | Makes the oil painting of our ship out of a picture of her |
| `tools/preview.py` | Pictures of props and rooms while you work |
| `tools/holes.py` | Finds gaps in walls and floors |
| `tools/lamps.py` | Finds lamps that shine into their own shade |
| `tools/outside.py` | Finds furniture that stands in a wall or hangs through the ceiling, and lamps outside their room |
