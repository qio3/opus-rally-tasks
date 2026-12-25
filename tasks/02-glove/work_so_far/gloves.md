# The driver's hands

Gloves with five separate fingers, how they hold, how they move. Study of real onboards: [HANDS.md](HANDS.md); contract with the simulation: [CONTROLS.md](CONTROLS.md).

## What was wrong (owner, 23.12.2026)
| he saw | cause |
|---|---|
| four fingers, some grown together | the film's glove was cut on a closed fist: the sculpt shows four fingers, they and the thumb are one skin where they touch |
| one hand lies on the other | the planner knew no other hand. A new grip was chosen for the reach of the arm alone: the right hand went to 1 o'clock while the left one had come up to 1 o'clock with the rim. Random driving: up to 190 degrees "towards each other" (90 is the least room two gloves need), more than 90 in 11 % of the pictures |
| the hand bent at the wrist like an S, the entry of the glove huge | the film's elbow stands 29 cm out from the middle of the seat, 6 cm under the hand: the forearm came in from the side and the hand turned back by 30 degrees; the cuff is that of a welder's glove, a cone from 77 to 123 mm |
| fingers too sharp in a gear change | finger from the rim to the blade in 75 ms with full speed at once, three poses joined by straight lines (corners), back in 190 ms; and when the wheel turned the blade out of range in a pull the finger jumped from the blade to 30 % of the way |

### 25.12.2026: hand over the top, thumb and index finger
| he saw | cause |
|---|---|
| thumb bent away far too much, "some extra thing" between thumb and index finger | the rim lay in the wrong place of the hand: 45 degrees along it at 9 and 3, 24 .. 31 over the top, so that its middle passed 9 mm in front of the knuckle of the index finger, but 13 mm behind that of the middle and 46 mm behind that of the little finger (measured at 9 and 3; -4, -14, -27 over the top). A finger with the bar under its first bone can bend 14 .. 27 degrees at the knuckle and no more, while the others close to 41 .. 95. Now 9, 21, 30, 30 mm behind them. The solver added its part: every finger was solved alone, a neighbour only pushed away, never held close |
| the same, the thumb | nail and hinges of the thumb looked 38 degrees away from the back of the hand and stayed there, so it could not turn towards the fingers; the size fit had squeezed it across the nail instead of on it; a spoke under the hand sent it to a rest stretched along the rim, 67 degrees off the metacarpal of the index finger |
| the web a straight high wall | border of the skin weights between thumb and hand as sharp as at a joint |
| hem of the cuff a sharp corner | hem as wide as the tube (77 x 62 mm), the sleeve behind it drawn in by its creases |
| print on the cuff torn | not the ribs: the smoothing over time (`game/fx/post/motion.glslinc`) took everything near the wheel for a part of it. While the wheel runs through a hand, or the hand along the rim, it joined the cuff with the wrong place of the last picture; the letters of the display shone through the cuff for the same reason |

Second look, the same day, by somebody else, in the game itself (rain, road, 2560 x 1080, a drive with real keys picture by picture):

| seen | cause |
|---|---|
| with a spoke under the hand the thumb was a hook, its tip in the air | the end joint alone was bent, by 45 degrees, to bring the tip back over the rim; 16 mm of air to the index finger |
| in every fast turn the thumb hung straight down or stood off for 5 pictures | it was round the rim and swung out over the top when the spoke came; while a grip changed it stayed half way, for as long as the fingers were half open |
| at the lever the thumb stuck out like a beak, across the ring finger | its rest was bent far under the palm, end 17 mm off the lever |
| a bent index finger (every change of gear) had a cap standing over its middle joint | a fold of the sculpt's thick cloth, 2.4 mm high, over the back of every finger joint; there in the glove before, too |
| something like a hole beside the little finger in every hand over the top | the rest of a print, ragged light edges in colour and relief |

## Real sizes (owner, 24.12.2026: "a little smaller, they look like thick winter gloves")
The first five-finger glove came from a picture of a welder's glove: quilted suede, gathered wrist, strap. Measured on the open glove (`fit.py`, slices across the finger; breadth x height in mm, in brackets round the finger) against a man's hand in a thin glove:

| | before | bare hand | with a thin glove | now |
|---|---|---|---|---|
| wrist to the tip of the middle finger | 208 | 197.6 | 199 | 196 |
| over the knuckles, hand opened | 109 x 45 (265) | 96 .. 97 x 29 | 99 x 32 | 98 x 31 (225) |
| wrist | 85 x 64 | 62 x 42 | 69 x 51 on the cuff of the suit | 69 x 50 |
| edge of the cuff | 88 x 71 | | | 77 x 62, hem 72 x 57 since 25.12.2026 |
| index, middle joint | 30.0 x 28.9 (93) | 22.7 x 19.5 | 25.3 x 21.7 | 25.2 x 21.7 (75) |
| index, end joint | 28.8 x 25.9 (88) | 20.0 x 16.8 | 22.6 x 19.0 | 22.7 x 18.9 (65) |
| index, half way to the tip | 27.2 x 23.0 (80) | 18.4 x 15.0 | 21.0 x 17.2 | 21.2 x 16.4 (60) |
| middle finger, middle and end joint | 26.8 x 31.6, 26.6 x 26.4 | 22.4 x 19.3, 19.7 x 16.6 | 25.0 x 21.5, 22.3 x 18.8 | 24.9 x 21.7, 22.1 x 18.5 |
| ring finger | 26.7 x 30.0, 26.3 x 25.1 | 21.7 x 18.7, 19.1 x 16.1 | 24.3 x 20.9, 21.7 x 18.3 | 24.1 x 21.0, 21.5 x 17.5 |
| little finger | 25.9 x 27.7, 25.4 x 23.0 | 19.8 x 17.0, 17.4 x 14.7 | 22.4 x 19.2, 20.0 x 16.9 | 21.6 x 19.8, 19.2 x 16.5 |
| thumb, end joint and tip | 31.0 x 33.5, 24.1 x 28.0 | 24.4 x 20.0, 22.0 x 16.6 | 27.0 x 22.2, 24.6 x 18.8 | 27.2 x 22.3, 23.5 x 18.9 |

So the hand is 6 % shorter and 10 % narrower, the fingers are a fifth to a quarter thinner round, and the triangles that sculpted the quilting are gone (20 000 instead of 26 000, 12 000 points on the card instead of 15 500).
Bare hand: breadths and lengths from [Hsiao and others 2015](https://stacks.cdc.gov/view/cdc/36887) (855 men, hand opened), which has no heights: those are 0.86 of the breadth of the middle joint there and 0.74 at the end joint, thickness of the hand 29 mm, wrist 62 x 42 mm: common proportions, not from that study. Stills of the clips below show the same: the knuckles stand out through the cloth, the wrist is the narrowest place.

## Gloves
`assets/car/glove.bin`, `glove.json`, `glove_a.webp` (colour), `glove_n.webp` (normal, creases), `glove_mark.png`; `game/car/visual/glove.gd`, `glove.gdshader`; tools in `tools/car/glove`.

- One model of an open flat hand (own picture of a thin racing glove from both sides, Tripo; `assets_src/car/glove/glove_slim.*`), 10 000 points, 20 000 triangles, the left hand is its mirror. Fine knit on the back, thin suede on palm and pads, seams outside, the prints of the glove before.
- `fit.py`: one smooth map gives every finger length, breadth and height at four places and the hand breadth and thickness (table above); the palm stays where the rim touches it, so arms and sleeves did not have to move. `calm()` in `glove.py` takes out the rolls the sculpt has at the joints and round the wrist.
- The backs of the finger joints are drawn tight from bone to bone (`calm()` in `glove.py`, last part). `mend()` in `pack.py` lays plain knit over the rest of a print beside the little finger.
- Colour (`pack.py tex`): lifted to that of the first glove; the light strips between back and palm go down to the grey of the knit, the darker suede stays darker. `cuff()`: the cuff is a ribbed knit of its own, sewn on at the wrist, drawn over the picture by the place of every texel on the arm (the model carried the finger strips on down to the hem with a seam that ran in waves).
- 17 bones: cuff, hand, three joints for each finger and the thumb. Weights by the place along the finger (`glove.py`), dual quaternions in the shader: no joint collapses.
- The hand frame (wrist, direction of the knuckles, back of the hand) comes from `driver_rig.gd` (with the seat of the rim in the hand), the fingers are angles: 5 for each finger (spread, twist, three hinges).
- `grips.py` solves the angles with the points of the glove against rim, covers of the spokes, paddles and lever: `fists` (every 5 degrees up the rim), `spokes` (how the four fingers together give way, every 5 degrees of the wheel under the hand; the thumb only goes its way), `blades` (index finger on its way, on the blade, blade pulled; the middle finger makes room), `lever`, and the same for the hand frames of the film (`pack.py film`).
- A movement closes the fingers by a share (`close` in `glove.json`, from the study's poses). The thumb does not stretch, it goes to where it is when it lets go.
- Light: nine numbers for every direction, for each of the six pictures of the surroundings, 15 angles of the wheel and the lever, fitted to the light that was baked for the first gloves with their own shadow taken out (60 .. 84 % explained); shadow of the new glove from its points, open and closed.
- The sleeve runs into the cuff and fills it to the edge (`into_cuff()` in `suit.gdshader`), behind the hem it swells to its own width within three centimetres ([driver.md](driver.md)). The arms give a little on bumps and in bends (`DriverRig.sway`), the palm stays on the rim.

## The hand under the glove
The anatomy is the frame, the rim decides inside it (`grips.py`, first lines; `skeleton.py` `anatomy()`; `fit.py` `arch()`).

| | number | from |
|---|---|---|
| knuckle, middle, end joint of index, middle, ring, little finger round a bar | 10 mm: 66 106 48, 76 105 65, 77 111 57, 64 93 66; 60 mm: 40 48 35, 46 48 35, 39 49 27, 35 33 30 degrees; between them for 33 mm: 54 79, 62 79, 59 82, 52 66 | read: [CT of ten men gripping cylinders, 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6339738/), table 2; the values for 33 mm are drawn between them |
| end joint to middle joint | .58 round 10 mm, .80 round 60 mm, here .62 | the same, table 6; 2/3 in [Lin, Wu, Huang 2000](https://scispace.com/pdf/modeling-the-constraints-of-human-hand-motion-1xf28leghh.pdf) (read in a paper that quotes it) |
| most a finger can bend | knuckle 80 .. 87, middle 104 .. 107, end 66 .. 70 | read there too; limits here -20 .. 90, 0 .. 110, 0 .. 80 |
| spread at the knuckle | 20 to both sides stretched, a tenth of it bent | common figure of hand models, given with the task, not looked up |
| saddle joint of the thumb | flexion 53, abduction 42, turn about itself 17; out of the palm 61 (50 .. 71), to the side 63 (53 .. 71) in 100 people | abstracts only: Cooney and others 1981 (quoted in a search result); [The range of movement of the thumb, 2013](https://pmc.ncbi.nlm.nih.gov/articles/PMC3653006), 100 people |
| it turns the thumb as it swings, nobody does that alone | nail looks away from the back of the hand by 50 + .65 x (out of the palm) + .35 x (31 - to the side) | 50 measured on the sculpt, 66 on the [open hand of the WebXR profiles](https://github.com/immersive-web/webxr-input-profiles) at rest; the slope between them and full opposition (90 .. 100) is ours |
| bones | first bone of the index finger 46.5, middle 49.5, ring 44.8, little finger 39.5 mm; metacarpal and first bone of the thumb 44.7, 37.1 | shares of the hand's length after Buchholz 1992 (.245 .266 .244 .204, .251 .196) from memory, table not found; the fingers agree with the WebXR hand (to the same length) within 4 mm, its metacarpal of the thumb is shorter, 34. A table found since: X-rays of 50 men, [Aydinlioglu 1998](https://www.jstage.jst.go.jp/article/tjem/185/3/185_3_209/_article), first bones of the fingers 41, 46, 43, 34, thumb 46, 31 and 23 (metacarpal, first, last bone): against it the first bone of our thumb is 6 mm (a fifth) too long, the fingers 2 to 6 mm |
| arch of the palm | roots of the outer metacarpals bend and roll: index 2, -2, ring 3, 4, little finger 7, 10 degrees | half of the way a closing hand makes, common figure |
| fingers side by side | axes .93 of both half breadths apart | cloth gives, ours |

**Skeleton.** The knuckles lay in the crease of the cloth and in the middle of its thickness; bones turn 3.5 mm nearer to the wrist and 1 .. 2.5 mm nearer to the back. Saddle joint 17 mm in front of the wrist (22 before).
**Seat.** `SEAT`, `TILT` in `hand_rig.py`, `seat` in `hands.json`: the rim lies 5 .. 9.5 mm nearer to the wrist and 3 mm further off the palm than in the grips the sleeve was baked with, and at most 29 degrees along the hand. Rim to web as before, 2 .. 6 mm. So it crosses the roots of all four fingers.
**Fingers.** Four at once (`cup`): touch, coupling of the joints, neighbours bent alike (10 degrees free) and side by side, all in one sum.
**Thumb.** Three parts: closed (`thumb_rest`): at the side of the wheel along the inside of the rim, over the top round it; its way off the rim (`OUT`, thirteen poses): out round the rim, back in front of it; in front of the rim (`aside`): at the side up along it, from 40 degrees up flat over the rim at the side of the index finger, as in a grip with the thumb on the side of the fingers. For that its metacarpal goes 14 .. 16 degrees behind the plane of the palm (what a thumb does that is lifted off a table; the amount is ours, not looked up), knuckle and end joint bend 20 and 12. Let go (`loose`): a little further off.
**When.** `DriverGlove.ahead`: a hand that goes up the rim faster than 250 degrees a second has its thumb in front from the side of the wheel on, where it only rolls over the edge, and keeps it there until it is below 40 degrees again. With keys that is nearly every turn. A thumb round the rim over the top is left for slow turns; there it still swings out when a spoke comes (`LIFT`, 0.09 s). It goes its way or it does not (`sharp`, `HIGH`), it never rests half way.

| right hand, wheel at its own spoke | before | now |
|---|---|---|
| knuckle of index, middle finger at 0, 45, 107 degrees up | 15 41, 15 44, 24 56 | 38 48, 37 48, 39 51 |
| ring, little finger there | 81 95, 82 95, 74 85 | 56 62, 57 66, 60 58 |
| index to middle finger, axes at the middle and the end joint | 31 .. 40, 34 .. 44 mm | 25, 23 .. 24 mm |
| end joint to middle joint of the index finger | .38 .. .57 | .58 .. .62 |
| thumb: metacarpal, first bone, last bone against the index metacarpal, in space, 0 and 107 degrees up | 8 49 64, 34 53 56 | 40 52 48, 46 47 51 |
| the same in the owner's picture (107 degrees up, wheel turned on by -41) | 52 67 65 | 20 8 8 |
| thumb against that metacarpal in his picture | 72 | 3 |
| 45 degrees up after a fast turn, thumb in front: in space, in the picture | | 18 9 11, 6 |
| axis of the thumb to that of the index finger in his picture, end joint and tip | 41, 39 mm (after the first repair) | 30, 35 mm |

### Real hands on a wheel
Fourteen stills (list and addresses beside them, not in git), angle in the picture between thumb and the index finger's side of the hand, by eye, +-5 degrees: BMW M3 E30 at 9 o'clock 19, high 18, 24, 25; Puma Rally1 at 9 and 3 5 .. 11; Honda Civic on the top 13, letting go 44; bare palm on a bar of 28 mm 19. The thumb lies along the inside of the rim; over the top it goes round it and is not seen, or 2 .. 3 cm of it (BMW 1:20, Civic 1:22). Index and middle finger touch each other in every one. The web is a short curve with the rim pressed into it, one or two soft folds towards the thumb.

## Wrist and cuff
### Real drivers
Lines through the middle of the hand and of the forearm, drawn on stills of onboards (watched for the pose only, nothing of them is in the game). "Arm" = lean of the forearm in the picture against straight down, outwards; "bend" = between the two lines.

| clip | time | hand | arm | bend |
|---|---|---|---|---|
| [Ford Escort, Chimay, helmet camera](https://www.youtube.com/watch?v=1ZVY_nAwzoY) | 6:20 left, right; 3:51 left | wheel straight | 16, 22, 17 | 4, 1, 3 |
| | 5:14 left, 4:57 left, 3:35 right | high | 45, 39, 41 | 15, 12, 19 |
| [Ford Puma Rally1, eye camera](https://www.youtube.com/watch?v=oktLiPxv3jc) | 0:12 left | straight | -5 | 1 |
| | 1:36 left, 2:06 left | high | 50, 35 | 19, 24 |
| [Ferrari 296 GT3, helmet camera](https://www.youtube.com/watch?v=vHDYyAO9GXo) | 2:27 left | straight | 1 | 1 |
| | 1:42 left | high | 17 | 8 |
| [Skoda Fabia Rally2, helmet camera](https://www.youtube.com/watch?v=53OnvZPeZ0Q) | 0:37 left | straight | 4 | 7 |
| [drift car, camera between the seats](https://www.youtube.com/watch?v=4OGiBoHn9YA) | 4:38 right | straight | | 2 |
| | 2:26 right | high | | 15 |

- Wheel straight: hand and forearm are one line (0 .. 7 degrees), the arm leaves the picture nearly straight down, up to 22 degrees outwards: elbows hang under the wrists, no wider than the shoulders. From the eyes the thumb side of the hand is seen, so this is the extension of the wrist.
- A hand that goes up over the rim turns back by 8 .. 24 degrees, the elbow follows it up and out. A hand across the top at 2 o'clock is again one line with its arm (Puma, 0:48).
- The thumb lies along the inner edge of the rim or on the spoke, stretched.
- Cuffs (the same clips; [OMP One Evo X](https://www.youtube.com/watch?v=ueHhcvHOoc4), [Sparco Lap](https://www.youtube.com/watch?v=xmglEbBcj-A)): a tube with an elastic edge, not a cone. Wrist 0.7 .. 0.9 of the width over the palm, edge 1.0 .. 1.15 of the wrist, 5 .. 10 cm long behind the wrist. The sleeve of the suit goes into the glove or ends at its edge and is wider than the cuff behind it. The cuff goes with the forearm when the wrist bends.

Second look, other clips (same way of measuring; the lines are in `out/wrist_sheet.jpg`):

| clip | time | hand | arm | bend |
|---|---|---|---|---|
| [Skoda Fabia Rally2, Solberg, helmet camera](https://www.youtube.com/watch?v=9Qxe4sXacUg) | 0:31 left, right; 1:02 left | wheel straight | 24, 11, 20 | 8, 7, 9 |
| | 0:45 right | high | 31 | 3 |
| | 0:19 left | across the top, at 2 o'clock | 62 | 4 |
| [BMW M3 E30, driver camera](https://www.youtube.com/watch?v=V4-oK2KNwA0) | 1:18 left | straight | | one line down to the edge of the picture |
| | 3:35.0 left | on the top | 42 | 9 |
| | 3:35.4 left | across, at half past one | 48 | 0 |
| [Honda Civic EG6, rallycross, driver camera](https://www.youtube.com/watch?v=MRjmwM6-40A) | 1:07 left, 1:23 right | high | 37, 51 | 2, 3 |
| [Peugeot 306 Maxi, Loeb, camera between the seats](https://www.youtube.com/watch?v=Tt4eWUSv3Q0) | 0:20 right | straight, seen from behind | 30 | 36 |

- The cuff of a real rally glove (OMP One of the Fabia) may well be wide and 10 cm long. What never shows is an opening: the sleeve is as wide as the edge and as bright as the rest of the arm.
- Palm, wrist and cuff make one curve; glove and sleeve lie in rolls and creases behind the wrist.
- The arm that crosses the top is one line with its hand, the thumb is not seen or lies along the inside of the rim.

### In the game
| | film's arm | now |
|---|---|---|
| wheel straight, seen from the eyes: arm out, bend | 43, 29 | 21, 7 |
| hand 45 degrees up the rim: arm out, bend | 52, 23 | 38, 11; since 25.12.2026 34, 18 |
| hand 90, 110, 128 degrees up: bend | | 5, 4, 14; since 25.12.2026 15, 4, 8 |
| angle between hand and forearm in space, wheel straight | 31 | 10 (7 to the thumb, 6 back) |
| the same from 85 degrees down to 60 up the rim | 24 .. 33 | 9 .. 18; since 25.12.2026 2 .. 20 (13 towards the little finger at most, a hand can do 30 .. 45) |
| the same from 60 to 130 up (left hand at 2 o'clock) | 24 .. 34 | 18 .. 26 (back 18 .. 25, to the thumb 13 at most) |
| the same on the way to the lever and round it | 23 .. 40 | 6 .. 25 |
| elbow, wheel straight: out from the middle of the seat, height under the wrist | 287, 64 mm | 185, 103 mm; since 25.12.2026 176, 115 |
| elbow in random drives: speed (99 %, most), change of speed (99.9 %) | 2.6, 4.5 m/s, 119 m/s2 | 2.0, 3.7 m/s, 72 m/s2 |
| cuff: wrist, edge, length behind the wrist | 77, 123 x 82, 117 mm | 69 x 50, 72 x 57 (tube before it 76 x 61), 96 mm |

- `ELBOW` and `TILT` in `tools/car/hand_rig.py`: plane of the elbow and how far the hand lies along the rim, for every place on it; `hand_rig.py arm` writes them into `hands.json` (`arm`; `base` stays what the sleeve was baked with, the bones of `driver_rig.gd` carry it over). The palm keeps its place on the rim.
- Over the top and low down the hand lies nearly straight over the rim, so its thumb reaches some 9 degrees of the rim further. Where the other hand is near (`DriverRig.CLOSE`: 66 .. 78 of the 84 degrees they may come towards each other), it turns along the rim by up to 10 degrees and its thumb comes closer (`aside`).
- The poses of the film keep hand and shoulder; the arm turns about the line between them by the same angle (`DriverRig.moved`).
- At the lever the baked poses keep hand and shoulder too; `grips.py elbows` turns the arm in by 15 .. 36 degrees (`lever_line`, `lever_point` in `glove.json`; the body takes the elbow from there).
- `cuff.py`: one smooth map of the points behind the wrist, tangents with it: 69 x 50 mm at the wrist, 76 x 61 before the hem, on the cuff of the suit; the hem is an elastic edge and draws in to 72 x 57. The mark is drawn on it by the shader.
- `suit.gdshader`: inside the cuff the sleeve is an oval tube, behind the hem it is as wide as the sleeve of a real overall ([driver.md](driver.md)); the folds there are part of the model.
- `car_way.gdshaderinc`: gloves and sleeves write their own way since the last picture into signs and lowest bits of their colour, against the turning wheel or the standing cabin, whichever is nearer; `arm_way()` in `game/fx/post/motion.glslinc` reads it for smoothing and motion blur. Off without ScenePass and on poses of the film.
- `tools/car/sleeve.py`, `sleeve.bin` (`assets_src/car/first`): the light of the sleeve was baked with the first gloves, whose cuffs reached 117 mm behind the wrist; under them it is black. Points nearer than 150 mm read the light of points further up on the same side of the arm; the light of the new sleeve is fitted to that.
- `glove.gdshader`: the nine numbers of the light do not go below 22 % of their mean, or the dark side of the left glove shows a black slit under the ball of the thumb.

## Room between the hands
`python tools/car/glove/arms.py` prints the room between the two gloves for every pair of places. They need 65 degrees of the rim over the top (72 the thick glove before; `APART` = 84: grip of the right hand minus that of the left one), 70 at the bottom (`UNDER`). `DriverHands.room_for` limits every new grip, also while a hand is on its way. So no hand crosses the other: the one below the top waits or feeds until the upper one has gone back.

`python tools/car/glove/clear.py 3` drives at random with keys (full lock both ways, reverse, paddles, lever at any moment), poses both arms 60 times a second and measures glove to glove, sleeves, rim, covers, blades; `--plan` only the grips, `RALLY_GD=folder` another version of the simulation.

## Paddles
| s after the order | |
|---|---|
| 0 - 0.112 | finger starts softly, reaches out beside the end of the blade and hooks behind it |
| 0.080 - 0.140 | the blade gives way, stop and click at 0.135; its switch gives the order at 0.1125 |
| 0.147 | dogs in, `gear` changes (0.03 later than before) |
| 0.165 - 0.235 | blade back; the next order may begin |
| 0.22 - 0.60 | finger back on the rim; from 0.45 on the hand may set off |

Speed of the finger and its change start and end at 0; a pull that begins while the finger is still coming back takes over its place and speed. How long it stays, how slowly it returns and the way it takes differ every time. Middle finger, back of the hand and elbow go along a little. The drive of the film keeps the times of its gears bit for bit (`N_CV`, `FILM`).

## Nothing jumps
- `DriverGlove.calm`: a finger turns by 1700 degrees a second at most (all its angles together). Where the tables change within one picture (a spoke or a blade that runs under the hand at 900 degrees a second) it takes two or three.
- Way to the lever (`CarVisual._arm`): the four parts of the flight get time by their length and the hand slows down before it arrives (`THERE`, `SHUT`); before, a hand from high up on the rim covered the first part in one picture.

| greatest change of the step between two pictures, 60 a second, 24 random drives (`clear.py 9 300 --steps`) | first gloves | 23.12.2026 | 25.12.2026 (the grips before it with the same drives) |
|---|---|---|---|
| wrist | 157 mm | 94 mm | 95 (95) mm |
| elbow | 118 mm | 68 mm | 78 (70) mm |
| direction of the hand | 78 degrees | 41 degrees | 32 (23) degrees |
| index finger, middle finger (all angles) | 144, 134 degrees | 55, 56 degrees | 56, 55 (54, 57) degrees |
| thumb | | | 57 (37) degrees |

## Measured
| random keys with full lock both ways, `clear.py 9 300` | first gloves | 23.12.2026 | thin glove, 24.12.2026 | anatomy, 25.12.2026 |
|---|---|---|---|---|
| hands towards each other over the top | up to 190 degrees, over 90 in 11 % of the pictures | 84 at most | 84 at most | 84 at most |
| glove to glove | through each other | tips of the thumbs touch in 8 pictures of 10 000 (at most 7.6 mm) | clear of each other, 7.5 mm at the least (3.9 on the day after, same drives, same glove) | never nearer than 42 mm |
| glove in the rim deeper than 1.5, 4 mm (right hand) | | 1.12, 0.04 % | 1.12, 0.05 % (a finger still at a blade when the hand leaves for the lever, once 16 mm) | 0.58, 0.07 % (the same finger); left hand 0.63, 0.02 % (1.76, 0 before) |
| fingers in the cover of a spoke deeper than 1.5, 4 mm | | 6.2, 2.5 % | 3.6, 2.4 % | 1.0, 0.3 % |
| at the own spoke deeper than 2 mm: index, middle, ring, little finger | | 3, 13, 3, 14 % of the places | 1, 3, 0, 3 % | 0, 1.7, 0, 0.6 % |
| in a blade deeper than 1.5 mm | | 7.8 % | 1.7 % (3.4 mm at the most) | 3.1 % (3.4 mm at the most) |
| thumb on its way off the rim, deepest in it | 2.0 mm | 0.3 mm | 0.2 mm | 0.7 mm; 3.6 at the lowest place of the rim |

Since the finger tables were made for a slimmer hand, `grips.py tidy` pushes fingers that the smoothing had put back into a cover out of it again. From the simulation, not from the glove: finger lands beside the blade in 3 of 64 orders in a slalom (16 before), greatest change of speed of the finger 460 /s2, rising from 0.

## Known gaps
- Fingers in a spoke cover deeper than 4 mm in 0.3 % of the pictures (behind the rim, while the wheel turns a spoke through a hand).
- A hand on the top or beyond it is still bent back by 25 degrees (real ones 8 .. 24); 128 degrees up and with the other hand near it also bends 23 degrees to the thumb, for as long as the other one is there.
- The hand flies from the rim to the lever in 0.16 s, which the simulation asks for: from the far side of the wheel that is 8 m/s, faster than a real arm.
- With the hand more than 100 degrees up the rim the index finger stops 4 .. 7 mm short of the blade, up to 22 mm when the wheel has turned the blade 12 degrees away from it (1 mm with the hands at 9 and 3).
- The heel of the palm is pressed flat by up to 4 mm where the rim lies in it, in every pose, also when the hand is open.
- Index, middle and ring finger touch a blade more often than before (3.1 instead of 1.7 % of the pictures, never deeper than it is thick): the hand reaches further round the rim, and fingers that open in a change of grip pass the blade behind it.
- Over the top the thumb is seen in front of the rim after a fast turn. On the stills of real drivers it is mostly behind the rim there, or a third of it is seen; none shows it flat beside the index finger. Ours has to, because a spoke runs through that place in every turn to full lock.
- After a slow turn a spoke that comes under a hand over the top still makes the thumb swing out once, as far as a thumb can.
- At 9 to 2 o'clock the thumb follows the rim within 1 .. 18 degrees in the picture, but stands 38 .. 56 degrees off the metacarpal of the index finger there (real ones 5 .. 25): our hand lies 28 degrees along the rim, a real one with the thumb up some 45, which costs the index finger its bend.
- Four fingers in the palm's arch: its half of the way is built in, it does not deepen when the hand closes.
- The hand on its way to the lever is blurred along its way (8 m/s): in one picture of the drive the blur ended at the straight edge of a block. Fault of the blur at such speeds (`game/fx/post`), blocks showed in fast turns before, too.
- A hand in flight or at the lever has the light of its place on the rim or of the lever, nothing between.

## Rebuild
`python tools/bl.py tools/car/glove/raw.py assets_src/car/glove/glove_slim.glb build/glove/raw_a`, `skeleton.py` (joints read off the picture, then `anatomy()`; sizes: `fit.py`), `python tools/bl.py tools/car/glove/low.py assets_src/car/glove/glove_slim.glb build/glove`, `glove.py`, `frames.py` (needs `keys.npz` of `driver_keys.py`, `CAR_BUILD=folder`), `grips.py palm fists spokes lever blades`, `pack.py film light mesh tex data`. After a change of angles only: `pack.py data`. After a change of `ELBOW` alone: `hand_rig.py arm`; of `TILT`: `hand_rig.py arm`, `grips.py palm fists spokes blades`, `pack.py mesh data`, then `clear.py` (`palm` presses the points of `points.npz` in place: keep a copy, `points_open.npz`, and start from it); of the cuff: `pack.py mesh data`. After another length of the cuff: `into_cuff()` in `suit.gdshader`.
After a change of the thumb's way alone: `grips.py fists lever thumbs`, `pack.py data` (two minutes; fingers and blades stay as they are).
Pictures: `round.py` (both hands at twelve places round the rim, both cameras and three sides; `--fast`: as after a fast turn), `round.py owner` (the owner's picture of 25.12.2026), `sheet.py`. `fists` prints the grips in numbers (`report`).
