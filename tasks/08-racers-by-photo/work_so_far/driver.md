# The driver

A whole man of 1.80 m and 80 kg in an overall, with one skeleton: he sits and drives by hands and feet, and he can stand up. Hands and grips: [gloves.md](gloves.md). `game/car/visual/driver_body.gd` (`DriverBody`), `suit.gdshader`, `driver_out.gd` (`DriverOut`), `outdoor.gdshader`; tools in `tools/car/driver`; sources in `assets_src/car/driver`. Proportions are read from photos and held against him with [tools/photofit](../tools/photofit/README.md).

## Too thin: what was measured
Bare measures: mean of the 92 men between 1.78 and 1.82 m and 78 and 82 kg among 4082 in [ANSUR II](https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv) (`body.py`). Cloth: 31 mm more round the limb for three layers and what lies under them (5 mm all round, ours), the rest is air. Tape round the limb in mm, in brackets widest x narrowest, wheel straight (`measure.py`):

| | real man, bare | overall wanted | before | now |
|---|---|---|---|---|
| sleeve 25 mm behind the hem of the glove (120 from the wrist) | about 215 | 290 .. 310 | **230** (80 x 66) | 299 (105 x 82) |
| 45 mm behind it | about 235 | 310 .. 325 | **249** (83 x 74) | 317 (106 x 91) |
| middle of the forearm (170) | 260 | 335 | 298 (97 x 92) | 340 (121 x 84) |
| thickest place of the forearm | 302 tensed | 350 .. 360 | 350 | 359 (127 x 104) |
| upper arm, middle | 344 tensed | 385 .. 395 | 378 (127 x 112) | 387 (130 x 111) |
| across both shoulders | 499 | 525 .. 535 | 509 | 531 |
| shoulder joint to elbow | 300 (acromion to radiale 342, the joint lies 40 under it: ours) | | **285** | 300 |
| elbow to wrist | 273 | | 270 | 270, the forearm the gloves were made for |

So the upper arm of the film's suit was right, but it was 15 mm short, and the sleeve behind the glove was a quarter too thin: the shader drew it in to the hem and let it grow to its own width only within 9 cm. From the eyes one sees just that piece. The body under it had arms 12 to 16 % thinner than the mean.

In the picture, width of the sleeve 3 to 5 cm behind the hem against that of the hand over the knuckles (by eye on stills, +-0.05; ours worked out by projection):

| | |
|---|---|
| from the height of the eyes: [Skoda Fabia Rally2, Solberg](https://www.youtube.com/watch?v=9Qxe4sXacUg) 0:37 (camera on the helmet); [drift car](https://www.youtube.com/watch?v=4OGiBoHn9YA) 0:53, 2:26 (beside his head) | 1.35; 1.40, 1.32 |
| ours from the eyes before / now, wheel straight and hand 60 degrees up | 0.93, 1.20 / 1.28, 1.46 |
| from further back between the seats: [Peugeot 306 Maxi, Loeb](https://www.youtube.com/watch?v=Tt4eWUSv3Q0) 1:17, 1:28 (nearly our cabin camera) | 0.95, 1.00 |
| ours before / now | 0.98, 0.99 / 1.19, 1.21 |

What else these clips show: rolls of cloth across the forearm right behind the glove, a sharp fold at the bend of the elbow, a sleeve that hides the elbow; the elbow hangs under the wrist; belts and HANS cover the shoulder up to the seam of the sleeve.

## How he is made
| step | tool | what |
|---|---|---|
| body | `body.py` | mesh, rig, weights and targets of MakeHuman (CC0), brought to the measures above: arms, legs, waist, neck by the tape, upper arm by its length. Nobody sees it: it is the dummy for the pictures and gives the cloth its weights |
| pictures | `look.py`, `tools/gentex.py` | the body from three sides as the pose, dressed by the picture model (`overall_front/back/left.jpg`, prompt beside them): anthracite Nomex, epaulettes, belt, knitted cuffs, pale line round the sleeve as on the suit before |
| model | Tripo v3.1, shape only (`overall.glb`, 1 M triangles) | `raw.py` |
| fit | `fit.py` | every limb of cloth on its bone, tape as in `WANT`; weights from the skin under it |
| game mesh | `low.py mesh bake` | 23 500 points, 47 000 triangles, half of them on the arms; one cut along each limb on the side that looks to the seat; normals, room round the point and place on the model at 4096 |
| pictures of the cloth | `tex.py` | what differs from the even colour in the three pictures, laid on from their own sides; base colour, print (NIRFOLD) and line are those of the suit before |
| seat, light, file | `build.py seat light data` | below |

All of it: `python tools/car/driver/body.py`, `look.py` on `build/driver/body.npz` (only for new pictures), `python tools/bl.py --cpu tools/car/driver/raw.py assets_src/car/driver/overall.glb build/driver/raw.npz`, `fit.py`, `python tools/bl.py tools/car/driver/low.py mesh`, the same with `bake` (a run of its own: the first mesh must not stand in its light), `tex.py`, `build.py`, `tools/car/imports.py`: 6 minutes. `build.py` needs `build/car/mesh` (belts, HANS, seat: `mesh.py` of the car). `cut.py` takes the suit of the film out of `car.glb` once after `slim.py`.

## In the seat
- **Bones.** 26 carry the cloth: `Hips Spine Chest UpperChest Neck Head`, each side `Shoulder UpperArm UpperArmTwist LowerArm LowerArmTwist Hand UpperLeg UpperLegTwist LowerLeg Foot`. The skin follows them in the vertex shader, like the gloves: no compute pass, and the last picture's bones give smoothing and motion blur the way of every point.
- **Arms** (`arm()`): hand, wrist and elbow are those of the gloves, nothing about them has changed. The shoulder lies on the line from the elbow through the shoulder of the rig, as far off as his upper arm is long, so no limb is ever longer or shorter than its bone; it gives way by 17 mm at most on the way to the lever. The collar bone follows it. The turn of a limb about itself is shared out along it.
- **Legs** (`leg()`): the ankle sits in the race boot, the boot on its pedal; the knee follows from the lengths, knees apart beside the column.
- **Cloth gives way** (`seated`): a way for every point, worked out once, puts chest, shoulders and hips under belts and HANS and into the seat. A sleeve that would go into chest, belts or the wings of the seat lies against them: two small maps (`chest`, `wing`), read for the points of the arms only.
- **Glove.** Inside the cuff the sleeve is an oval tube, at the hem as wide as the glove, three centimetres on as wide as it is (`into_cuff()`).
- **Light.** What was baked for the suit of the film goes over: for every point the light round it as a value and a slope over the direction, read at its own normal; the slope also shades the folds of the normal map. All angles of the wheel, lever and both cameras as before.
- Belts, seat and door are the film's. HANS, its pads and the neck are a mesh of their own (`Worn`), the old collar is gone.

`python tools/car/driver/clear.py 6 300`: random driving with the keys, full lock both ways, lever at any moment, 721 pictures measured: no sleeve deeper than 1.5 mm in door, dash, column, tunnel, seat, lever or rim; to the legs never less than 8 mm. Against the front of belts, buckle and HANS 0.0 to 0.5 % of the points of the lower half of the arm lie behind it, on the inner side beside the armpit (the suit of the film: up to 13.6 %). Greatest change of the step between two pictures: elbow 22 mm on the left, 75 on the right on its way to the lever, shoulder 8 and 37.

## Out of the seat
`var out := DriverOut.new(car)`: skeleton, gloves, helmet, HANS and boots become one, light comes from the open air (`front.gd`), no table of the cabin is read any more. `out.body.skeleton` is a `Skeleton3D` with the names, axes and T-pose of `SkeletonProfileHumanoid` (58 bones: fingers and toes too, and six more that share the turn of arms and thighs, driven by `follow()`), so movements made for that profile fit him, others through Godot's bone map. After every change of it: `out.follow()`. `DriverOut.new(car, true)`: standing, arms 45 degrees down.

Pictures of him alone: `test_view.tscn -- --stand=0,45,90 --pose=rest|seat|easy|step --out=dir [--far=2.4 --up=1.35]`.

Not there yet, for the scene in which he gets out: the movement itself; the belts stay buckled where they are; the fingers have a pose of their own (`DriverOut.fingers`), they do not follow the finger bones; the visor still mirrors the cabin; no way back into the seat after `DriverOut` (a restart makes a new car); one light for the whole man, no shadow on the ground.

## Checked
Against main (83114bad), RTX 3080, 2560x1080.

| | |
|---|---|
| physics (`ref.py physics`) | 18 drives, 26 895 steps: bit for bit the same |
| card, whole drive (`ref.py speed`) | 4.770 -> 4.725 ms (-0.044, spread 0.022), 99 % 7.235 -> 7.229; standing -0.07 to +0.04; hitches 0 and 0 |
| processor | scripts 1.420 -> 1.420 ms, drawing 1.587 -> 1.581 |
| memory | textures +13 MB, what ships -29 MB (the poses of the suit of the film are gone) |
| gloves | the same pixels at the same moment of the same drive (three places) |
| `inside_test.py --count=36` | 7866 pixels (8130 with the driver before, [mirrors.md](mirrors.md)) |
| `play_test.py`, `play_stage.py tour` | through; from the start to the finish in 194 s, no error |
| Direct3D 12 | starts, frame 271 of the film looks the same as with Vulkan |
| the same drives before and now, picture by picture | `pair.py moments`, `pair.py film --now`: hard bends both ways, gears, handbrake, braking, jump, ford |

A trap: an array of uniforms handed to a function of a shader is copied for every point. With the 78 rows of the bones that cost 0.68 ms; the shader reads them in place.

## Known gaps
- The upper arm that crosses the top of the wheel turns by 80 degrees about itself; the cloth gathers at the seam of the sleeve like a pleated bag.
- Belts, HANS and seat belong to the film's slimmer trunk: where they lie the cloth is pressed in by up to 30 mm, and at the collar some 240 points stay in the HANS collar, out of sight.
- The light is that of the film's suit at the same place: thicker sleeves throw no wider shadow on wheel and seat.
- Helmet, HANS, boots, belts and seat are those of the film. The face under the balaclava is a dark mask.
- Folds are part of the model, they do not run over the cloth when an arm bends.
