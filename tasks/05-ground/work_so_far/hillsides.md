# The hillsides: relief, stones, water, fences

What makes the land between the wood and the shelf (860 .. 1240) and the open stretches (2000 .. 2320, 2520 .. 3580) look grown and used instead of smooth. It lies on top of parts A ([land.md](land.md)) and D ([plants.md](plants.md)).

![before, after](hillsides.jpg)

## What the photographs have and the game did not
80 photographs of single track and forest roads in Scotland, Wales and Norway (Wikimedia Commons, only looked at), put beside pictures of the game from the driver's seat. Sorted by how much of it one sees at 40 .. 100 km/h:

| | real | game before | now |
|---|---|---|---|
| 1 | one kind of plant covers 6 .. 25 m, its edge is clear: rust, straw, dark heather, wet green | every square metre the same mix | `land_relief.cover()` |
| 2 | short green turf 1 .. 2 m wide along the tarmac, then the high grass begins at once | high grass from the edge on | the rows of grass in `plants_place.py`; high in the hollows, short on the humps |
| 3 | hillside in humps and hollows, cut bank of black peat under hanging turf, slides | .2 m of noise on an even slope | `land_relief.add()` |
| 4 | further up the slope the same moor goes on | from 30 .. 80 m on a dark picture of a wood, also where no tree stood; every slope over 32 degrees bare earth | the picture only where trees stand, earth from 46 degrees on |
| 5 | wood ends in felled ground: stumps, brash, snags, seedlings, single trees, then bushes that get fewer | a line of trees, then grass | `FELLED` in `things_scatter.py`, `seedling`, `snag`, `fringe` in `plants_place.py` |
| 6 | boulders, crags in the bank, stones in the grass, in fields with empty ground between them | none outside the gorge | `things_scatter.py` |
| 7 | fence for sheep, poles, a heap of road stone | one deer fence | `sheep()` in `things_make.py`, lines and heaps in `things_scatter.py` |
| 8 | water comes down in runnels, stands in the ditch, goes under the road | nothing | `RUNNELS`, `StageRunnels` |
| 9 | grass between the wheel tracks of a gravel road | bare | `plants_place.py`, "the green line" |

## How it works
- **`tools/stage/land_relief.py`** holds everything as functions of the place with fixed seeds: `add()` is called by `layout.height()` (so the wheels stand on it: humps and hollows +.4 .. -.8 m on 9 m, knolls of 1 m on 33 m, cut banks .1 .. .85 m, 20 runnels .55 .. .95 m deep), the same `runnel()`, `scar()`, `bank()`, `cover()` tell `land_ground.py` what lies there and `plants_place.py` what grows there. Nothing of it on the verges, in rock, in the gorge, within 11 m of the river or 98 m of the ford; it begins at s 912. Where the run ends beside the road (`limit`) is still measured on the land without it.
- **`land_ground.py`** writes `tint` (colour of the patches per metre, used by `land_hill` and `land_verge`) and `wood0`; `plants_place.py` cuts the picture of the wooded slope to the places where its trees stand (to 130 .. 230 m from the road, further out it is as before).
- **`things_scatter.py`**: stones in fields, along runnels and round crags, stumps, trunks, brash, poles, heaps -> `build/stage/scatter.npz`; `plants_light.py` calls its `pack()`, which adds the light and writes `assets/stage/things/scatter.*`. Each piece follows the slope and is let down until none of twelve points round its foot stands over the ground. What stands 13 cm .. 1.1 m high is filled with circles for `data/stage_obstacles.bin`, under the film's names (`BOULDER_B_near`, `OUTCROP_A_near`, `STUMP_A_near`, `LOG_A_near`), so sounds and splinters know it.
- **`StageRoadside`** draws them as finished lists in cells of 64 m of the road (both sides in one: every list is a call, and calls cost the processor), near and far mesh. `stage_things.gdshader`: `mossy` lays moss and lichen on what looks up.
- **`StageRunnels`** (`land_runnels.gd`, child of `StageLand`): ribbon and pipe as at the waterfall, water `land_water.gdshader`.

After a change of `land_relief.py`: `export.py`, `land_all.py 72` (Python with embreex), `plants_all.py`, `--headless --import`, then `check.py`, `sight.py --game`. After a change of stones or plants only: `plants_all.py`. `river_maps.py`, `stage_force_rocks.py` and `land_road.py` are not needed: bed, water, stones of the river and the road are bit for bit the same.

## Measured (RTX 3080, 1920x1080, other programs on the machine)
**Film:** stills 1, 97, 271, 466 of the world against d365699: 0 pixels differ; at 600 9397 pixels by 1 of 255, two runs of one and the same state differ there by 9666. `check.py`: ALL OK (film's rows bit for bit, Godot = twin).
**River views:** SIGHT OK; best 0.79 % at 1446 (cabin), 0.71 % at 1326 (eyes).
**Driven with real key presses** (bot of `play_stage.py`): 860 .. 1260, 1995 .. 2330, 2560 .. 2720, 2830 .. 3560 without leaving the road. Off the road at 45 km/h into a boulder: the car stops, sound of rock; along the low fence: two spans and their wires fall.
**Cost**, driver's eyes, standing, lower quarter:

| s | card, d365699 | card, now | processor without / with stones, poles, water |
|---|---|---|---|
| 930 | 3.98 ms | 3.90 | |
| 1040 | 3.80 | 4.14 | 3.88 / 4.26 ms |
| 2060 | 3.12 | 2.93 | 3.65 / 4.00 |
| 2150 | 3.43 | 3.05 | 3.46 / 3.46 |
| 2250 | 3.04 | 3.66 | 3.22 / 3.34 |
| 3060 | 3.35 | 3.56 | 2.80 / 3.06 |

48 .. 103 calls more per picture. Video memory + 41 MB. Files + 12.5 MB (the repository is at 671 MB, 658 before).

## Tools
```
python tools/stage/things_src.py                                 # scans from Poly Haven into build/things_src (100 MB, not in the repository)
python tools/bl.py --cpu tools/stage/things_scan.py              # scans -> assets_src/stage/things_scans.npz
python tools/stage/things_scatter.py [--pictures]                # places; --pictures: the textures again
python tools/stage/things_cost.py --at 1040,2060,3060            # processor and card with and without them
```

## Known gaps
- Bushes, fern, heather and grass are the film's species; no real rushes (long green grass), no moss cushions, no wind-bent trees, no sheep paths, no gate in the low fences.
- Fern seen from 2 m is a flat brown card; higher up than 60 m from the road the moor is a picture with single clumps on it.
- Gravel thrown on the edge of the tarmac is as before; the road itself was not touched.
- The change from near to far mesh and the end of their range have not been looked for in a film picture by picture.
- The steep bank of the river opposite the river road is still a smooth face of gravel with some boulders in it.
- No heavy trunk lies across a verge; the crown of the felled ones is missing.
