# Side mirrors

On both doors; they show the real scene behind the car, with water, mud and leaves on the glass. `game/mirror/side_mirrors.gd` (`SideMirrors`) is hung into the car by `CarVisual`; `--nomirrors` leaves it out. From the driver's eyes the left one is in view, from the cabin camera half of the left one (behind the helmet) and half of the right one (edge of the 21:9 picture; at 16:9 it is outside).

## How it works
| part | files | idea |
|---|---|---|
| shell, stalk, foot | `assets/car/mirror.glb`, `mirror.json`, `mirror_shell.webp`, `shell.gdshader`; `tools/car/mirror/shell.py`, `views.py` | Tripo, from a picture made first (`tools/gentex.py`). Tripo took the glass for a hole and made a tube open on both sides: `shell.py` keeps the half with the glass and closes the nose with a new surface. 5968 triangles, scale by the glass, 174 mm wide. Light and mirror pictures of the bonnet (`front.gdshaderinc`). One mesh, mirrored for the left door |
| place | `MID`, `AIM`, `CURVE` | foot on the belt line at the front corner of the door. The left glass is set for the driver's eyes (`EYE`), 8.5 degrees out past the flank; the right one is its mirror image, as if set for the co-driver. Radius of the glass 1.4 m: assumed, not looked up |
| picture | `_draw`, `eye.gd`, `eye.glsl` | a small viewport for each mirror that is in the picture (`_on_screen`). Its camera stands where a convex glass shows the image of the eye and looks out through the glass. Size: 1.2 times the pixels that the glass covers (0.9 and 0.55 at quality 1 and 0), chosen once for a size of the window. An anti-aliasing and a motion blur of its own: the scene's would look for the mirrored world in the wrong place |
| when | `PAUSE`, `soon` | a mirror is drawn again after 20 ms, after 55 ms when both are in view, at most one in a picture of the game (at 60 pictures a second every second, every fourth). In between `glass.glsl: world()` looks up every point where it was in the last picture, by its distance (alpha of that picture; below 0: the own flank, which stands still). After a jump, a restart or a change of camera both are drawn in every picture, eight times |
| glass | `glass_pass.gd`, `glass.glsl` | in the scene the glass is a black sheet. After anti-aliasing and blur, before the spray in the air and before the panes, `glass.glsl` finds the place on the glass for every pixel, reflects the ray at the convex surface and reads the picture. Outline by formula; what stands before it by depth over 3 x 3 pixels |
| water and dirt | `GlassWater.small`, `PaneDirt` 3 | see below |
| plants | `wood.gd` (`MirrorWood`) | see below |
| sky | `dome.gdshader` | a sheet at the end of the world. The mirror's camera has an environment without a sky, so that the engine does not light the mirror map of the car anew for it |
| own flank | `flank.gdshader`, `_flank` | side of the body after the planes of `car_hull.gdshaderinc`; only mirrors see it |
| what belongs to the car | `on_mirror()` in `game/fx/post/motion.glslinc` | the shell stands outside the windows and was taken for the world by the motion blur |

Layers: bit 19 (`ONLY`) is what only mirrors show, bit 1 (`ASIDE`) what they leave out: inside of the car, debris, Flora's own draws, small stones of the river and things beside the road from 40 m on that have a coarse form (`river_stones.gd`, `stage_things.gd`). The camera of the game leaves out bit 19. New things of the world are in the mirror by themselves, new small things go to `ASIDE`.

## Water and dirt on the glass
The simulation of the panes ([fx.md](fx.md)) with a third pane, no code of its own. Both glasses lie on one pane of 384 x 128 mm (`SMALL` in `rain.glslinc`): the left one in the left half as one sees it, middle at x -96 / 96, y 56. So drops have their real size, sit, grow together, let go, run and shake loose by the same rules; there is no wiper and no closed sheet. 6144 places for drops instead of 32768, moved in every second picture and only while a mirror is in view.
- **Air**: the lee of the shell, a weak eddy; the whole weight of the water counts (`force_mirror`), nothing dries there as long as it rains.
- **Rain** (`FallingRain.behind`): the glass looks backwards. `strikes()` with its direction gives next to nothing; the drops of 2 to 3 mm that one sees come over the edge of the shell, a quarter of the water that it stops from ahead and from above. The quarter was set by eye. At the start the glass is as wet as after a minute in this rain.
- **Front wheels** (`_thrown`): water of pools and ford, mud and grass of the verge, dirty spray off a wet road, by what `CarState` says about these wheels. The amounts were set by eye. A branch that whips over the car leaves something here, too (`Stain.brush`).
- **Dirt** goes the ways of the panes: drops wash it, the rain takes it off three times as slowly as from a window, the ford cleans. `Stain.on_mirror()` puts something there; `Stain.MIRROR` is the number of the pane. The mirrors have dice of their own, so the panes keep theirs.
- **Picture** (`glass.glsl`): a drop is a prism before the silver, passed twice, so the world stands on its head in it; dirt after Kubelka and Munk with the silver behind it, the numbers of the panes.
- Mud on the shells: `muddy`, by the same causes, washed by rain and ford.

## Plants behind the car
Flora's draws hold what the eye itself sees. `MirrorWood` has rows of its own in ordinary MultiMeshes on layer `ONLY`: one for every 40 m of the road and kind, filled on a worker thread (1 to 2 ms each) from `places.bin` and `StagePlants.raw`, left out by the engine when they are not in the picture. 25 to 40 pieces are alive, 14 000 to 27 000 plants, 118 to 245 draws of a mirror with everything else.
- Trees and bushes: Flora's upright pictures from 2.5 to 4.5 m on (closer they would fill the glass as a flat sheet, so a bush right beside the car is missing), up to 420 / 320 / 220 m by quality.
- Low plants up to 13 m beside the middle of the road and 45 / 30 / 0 m away, half or a third of them: two clumps of level 1, one for all grass and heather, one for all ferns, each with the tint of its own plant.
- What the car has bent or felled stands upright here. Grass is somewhat darker than seen directly.
- `--mirrorwood=6` allows six pieces, 0 none.

No list is written by the graphics card. A version in which `plants.glsl` filled the lists (ae49f1d5, taken out in 78eb8688) was running when the graphics driver was reset on 25 December 2026 at 07:53 (event 153 of `nvlddmkm`); the cause was not found. Do not run it again.

## Checked
25 December 2026, against main a0ccaff (which differs by the repaired sun strip and docs only). No run left an event of `nvlddmkm`.

**Cost** (`passes.py --against`, 2560x1080, RTX 3080, weather of the film, steps of 1/60 s; everything about the mirrors together). Budget: card 0.7 ms median, 1.0 at 99 %, processor 0.2 ms.

| | card, median | card, 99 % value | wall time, mean |
|---|---|---|---|
| whole drive, both cameras in turns (11 400 pictures, one run each) | 4.63 -> 4.87, +0.24 | 7.20 -> 7.50, +0.30 | +0.58 |
| s 560 to 800 and 3380 to 3620, cabin camera (two runs each) | +0.22 | +0.17 | +0.29 |
| the same, driver's eyes | +0.05 | +0.31 | +0.24 |
| standing at 300 and 640 | +0.10 to +0.15 | up to +0.40 | +0.04 to +0.13 |
| standing in the ford (2752), cabin, eyes | +0.41, +0.16 | +0.43, +0.20 | +0.49, +0.26 |

- **The card is within the budget, the processor is not**: in a window of 640x360, where the card hardly holds it up, the mean picture takes 0.32 ms longer (3.44 -> 3.76; 0.2 ms of that is the card's time again), with most to do (finish, ford) up to 0.7. Scripts: 0.06 to 0.07 ms a picture, water of the third pane about 0.05 to 0.1, the rest is the engine.
- Of the card's time: glass 0.04 ms, picture put together 0.01 to 0.02, water 0.01 (0.05 while the ford washes it), the rest is the second look at the scene.
- No hitch: no picture over 12 ms in either version on the whole drive.
- Textures +28 MB, buffers +12 MB.
- With no mirror in the picture nothing of it runs but its part of `apply_state` (mud that is due); a drive without one in view was not timed.

**Outside of the mirrors nothing has changed**: `moves.py jumps,bushes,rest`, 38 drives, both versions picture by picture. Where the glass of the camera stands still and the water is not running the worst cell of 16 x 16 pixels beside the mirrors is off by 0.1 to 7 levels, mostly under 2, at most 59 pixels by more than 24. Larger ones, looked at one by one: the mirror itself in turned views, running water, and leaves on the glass in the drive `deep`, which differ as much between two runs of main. The car goes the same way in all drives, contacts of the plants are the same.
**Water of the panes**: `water_stats.py` with main as the reference, 6 random numbers: 114 numbers, none beyond 3 standard errors, one beyond 2. Dirt of the panes was looked at only (`dirt_l`, `dirt_r` of the drives above).
**Physics**: `ref_phys.gd` on both, 26 895 steps, bit for bit the same.
**Runs**: `play_test.py`; `inside_test.py --count=36`: 8130 pixels, 2097 with `--nomirrors` (the shell counts as the car, what is more are twigs before it: they lie where the mirrors are); whole drive to the finish with `play_stage.py tour`, 25 places from both cameras; Direct3D 12, qualities 0 and 1, 1920x1080: three places each, the same picture.
**Looked at**, pictures one after the other at 60 and 120 km/h from both cameras, standing, wood, shelf, ford, verge, dry, storm, cloudburst, restart and change of camera. Water, dirt and mud after a whole drive: speckled, still a mirror.

## Tools
`tools/fx/mirror_look.py` (pictures of the running game, cost, counts), `mirror_zoom.py` (the glass enlarged), `mirror_post.py` (below), `mirror_sheets.py` (`out/mirrors/1.jpg`, `2.jpg`).

**Is everything where a convex glass has to show it?** `mirror_post.py` works out by the law of reflection on the sphere where the posts behind the standing car (s 300) appear and looks for their red in the picture. Tops of the posts at 28, 22, 16 and 11 m: off by 0.7, 0.1, 0.5 and 1.4 pixels in height; sideways 0.5 and 0.6 pixels for the two that stand free (the other two cover each other). The feet stand in the grass.

## Not done
- Twigs go through the shell. The hull of the car that plants know is two convex shells for the whole body, used by every plant of the picture and by the contacts; a third one would cost there and change what `Flora.contacts` says.
- Drops on their way to the glass are not drawn in the air; there is no closed sheet of water on the glass in the ford, only many drops.
- The mud of the wheels gets to the glass by number, not by the flight of the single bits that one sees.
- Processor: above the budget of 0.2 ms, see above. Most of it is the engine going through the scene once more (0.16 ms and 1.7 us a draw, for each picture of a mirror).

For night, lamps and a camera outside: the picture comes from the real scene, so lamps show in it by themselves; the shell is whole from all sides; the flank becomes unnecessary when there is a whole car.

## References
Looked at only: helmet camera of a GR Yaris Rally2, [test by Fabio Schwarz](https://www.youtube.com/watch?v=2BIplAwA2_k) at 60, 150 and 300 s (mirror in the front lower corner of the side window, against the pillar, about a tenth of the picture wide, narrower to the outside); [Rallye Monte-Carlo 2023](https://www.youtube.com/watch?v=lP_8hj_D73Q) at 180 s. No mirror among the models of Poly Haven (522 looked through by name and tag); the search of Wikimedia Commons was too busy to answer.
