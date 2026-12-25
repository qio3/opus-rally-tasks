# Что уже известно: кисть и гоночная перчатка
Собрано раньше по этой теме. **Начни отсюда и не ищи заново**: проверь только то, что вызывает сомнение, и добавляй новое. Таблицы частью на английском.

Мужчины 1,78–1,82 м, 78–82 кг, голые, 92 человек из 4082, [ANSUR II](https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv), мм:

| мера | столбец | среднее | 10–90 % |
|---|---|---|---|
| длина кисти | `handlength` | 196 | 189–204 |
| длина ладони | `palmlength` | 118 | 113–124 |
| ширина кисти по костяшкам | `handbreadth` | 88 | 84–93 |
| обхват кисти | `handcircumference` | 213 | 203–223 |
| обхват запястья | `wristcircumference` | 175 | 167–183 |

## Нынешняя перчатка против голой руки (ширина × высота, в скобках обхват, мм)
«before» — прежняя толстая перчатка, «now» — нынешняя.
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


## Кости и суставы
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
| thumb against that metacarpal in his picture | 72 | 3 |
| 45 degrees up after a fast turn, thumb in front: in space, in the picture | | 18 9 11, 6 |
| axis of the thumb to that of the index finger in his picture, end joint and tip | 41, 39 mm (after the first repair) | 30, 35 mm |


## Настоящие руки на руле
### Real hands on a wheel
Fourteen stills (list and addresses beside them, not in git), angle in the picture between thumb and the index finger's side of the hand, by eye, +-5 degrees: BMW M3 E30 at 9 o'clock 19, high 18, 24, 25; Puma Rally1 at 9 and 3 5 .. 11; Honda Civic on the top 13, letting go 44; bare palm on a bar of 28 mm 19. The thumb lies along the inside of the rim; over the top it goes round it and is not seen, or 2 .. 3 cm of it (BMW 1:20, Civic 1:22). Index and middle finger touch each other in every one. The web is a short curve with the rim pressed into it, one or two soft folds towards the thumb.


Angle = in the picture, between the thumb (knuckle to tip) and the edge of the hand on the index finger's side (seam of the glove along the metacarpal). Lines set by eye on stills of 640 pixels, about +-5 degrees. Left hands mirrored.

| still | clip, time | hand | angle | thumb | index and middle finger | web |
|---|---|---|---|---|---|---|
| fr/e30_77.6 | BMW M3 E30, https://www.youtube.com/watch?v=V4-oK2KNwA0 1:17.6 | left, at 9 | 19 | along the inside of the rim, tip on it | side by side, both go over the rim at the height of the web | short concave curve, rim lies in it |
| fr/e30_211.5 | the same, 3:31.5 | right, high (2 o'clock) | 18 | along the inside of the rim, on the spoke | side by side | seam runs in a tight U round the rim |
| fr/e30_212.5 | 3:32.5 | right, high | 24 | the same | side by side | the same |
| fr/e30_213.8 | 3:33.8 | left, high (10 o'clock) | 25 | along the inside | side by side | the same |
| fr/e30_80.0 | 1:20.0 | left, on the top | 56, a stub | along the rim under its inner edge, 2 .. 3 cm of it seen | four pipings at equal distance (48, 50, 45 pixels), no gap | hidden by the rim |
| fr/e30_214.6, 215.4 | 3:34.6, 3:35.4 | left, over the top, carried to the other side | not seen | behind the rim | row of knuckles, no gap | hidden |
| fr/eg6_82.2 | Honda Civic EG6, https://www.youtube.com/watch?v=MRjmwM6-40A 1:22.2 | left, on the top | 13, a stub | round the rim, a third of it seen beside the index finger | touch each other | rim comes straight out of the hand |
| fr/eg6_85.4 | 1:25.4 | left, on the top | not seen | round the rim | touch | hidden |
| fr/eg6_86 | 1:26.0 | left, letting go | 44 | open, stretched | touch | short curve |
| fr/puma_90 | Ford Puma Rally1, https://www.youtube.com/watch?v=oktLiPxv3jc 1:30 | both, at 9 and 3 | 5 .. 11 | up along the inside of the rim | touch | rim lies in it |
| fr/puma_43.7, 44 | 0:43.7, 0:44 | left, over the top | not seen | behind the rim | row of knuckles | hidden |
| fr/sol_19.4 | Skoda Fabia Rally2, https://www.youtube.com/watch?v=9Qxe4sXacUg 0:19.4 | left, across the top, 2 o'clock | not seen | behind the rim | row of knuckles | hidden |
| bare/f/vRG4AcUJ8PE_041 | bare hand on a bar of 28 mm, https://www.youtube.com/watch?v=vRG4AcUJ8PE about 2:41 | palm on the bar, fingers open | 19 | beside the fingers | touch | soft pocket, bar pressed into it, two folds towards the thumb |
| bare/f/vRG4AcUJ8PE_042 | the same, 2:45 | closed | crosses the tips | round the bar over index and middle finger | touch, all bent alike | a smooth curve, thenar bulges |

Numbers out of papers: docs/gloves.md, "The hand under the glove".


## Запястье и манжета у настоящих гонщиков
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


## Перчатки крупно
[OMP One Evo X](https://www.youtube.com/watch?v=ueHhcvHOoc4), [Sparco Lap](https://www.youtube.com/watch?v=xmglEbBcj-A)
