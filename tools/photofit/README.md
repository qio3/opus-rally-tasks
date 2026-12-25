# photofit: true proportions out of ordinary photos, and a 3D model held against them

For a man, a hand, a car, a mirror, a chair. Python 3 with numpy, scipy, opencv, Pillow; no engine, no window, no network.

## The way
| | command (in `tools/photofit`) | what you do |
|---|---|---|
| 1 | `python marks.py words man` | read what every mark means **before** you look at a photo or at the model |
| 2 | write `refs.json`: `{"subject": "man", "size": 1.80, "photos": [{"name": "p0", "file": "p0.jpg", "url": "...", "view": "front-left"}]}` | 8 photos from all sides. `view`: which side **of the subject** the camera sees; `lens_mm` (36 mm film) if known, `cropped`, `mirror` (a left hand), `wide` (action camera) if so |
| 3 | `python marks.py contact refs.json -o c.jpg`, then `python marks.py rough refs.json s` | see them all; write rough places of the marks into `a0.txt` (form: `marks.py -h`), `python marks.py read refs.json marks.json s a0.txt`. On a plain ground `--snap` puts the ends of widths on the sharpest edge near them: error of a width 3.4 -> 1.9 % (man), 4.2 -> 2.8 % (hand) |
| 4 | `python marks.py sheet refs.json marks.json s --turn 1` | read the numbers off the enlarged pieces: **all** marks that can be seen, not only the suspected part; `read` them. Then `--turn 2`, without looking at the first answers. `python marks.py errors marks.json`, `show` |
| 5 | `python fit.py refs.json marks.json -o fit.json` | look again at the marks it names. A photo that DOES NOT FIT has right and left mixed up, a wrong view or shows another build |
| 6 | `python model.py model.json -o model_fit.json` | named points of the model where the **words** put them, not where the rig has its joints (`proof/man.json` is a pattern) |
| 7 | `python overlay.py refs.json marks.json fit.json model.json ov` | outline against outline, part by part, also for what has no mark. Pictures: `_line`, `_mix`, `_blink` |
| 8 | mark `ov/refs_model.json`, `ov/marks_model.json` (4 photos are enough) as in 4, `fit.py` on them | the same eyes on the model: what they do wrong falls out of the comparison |
| 9 | `python table.py fit.json ov/fit_model.json -o table.md` (postures: against `model_fit.json`) | every measure of the subject has a row. Change the model, begin again at 6 |

`sh example/run.sh`: the whole way on four pictures, one minute.

## What the numbers mean
`+-` is one standard error. `OFF` lies beyond two of them, `doubtful` between one and two, `too weak` means the photos do not know, `not measured` that the number is that of the tables. A change of the model is worth making when a measure is OFF, or doubtful and seen in the overlay too. Every photo has a camera and a pose of its own; only the proportions are shared, so tables and priors pull a measure only where the photos are silent.

## How exact it is
Proof on known truth (`proof/secret.py`): bodies and gloves with secretly changed proportions, random poses, lenses 24 .. 200 mm, 1 .. 8 m. Error in % of the measure: half of the cases below / nine of ten below.

| marks projected, noise of 3 pixels (last column 1 pixel) | 2 photos | 4 | 8 | 8, lens known | 8, 1 pixel |
|---|---|---|---|---|---|
| man: girth of thigh, knee, calf, ankle | 4 / 12 | 3 / 6 | 2 / 6 | 2 / 6 | 1 / 5 |
| man: girth of upper arm, forearm, wrist | 4 / 9 | 3 / 7 | 3 / 7 | 3 / 6 | 1 / 3 |
| man: hip to knee, knee to ankle, trunk | 1 / 5 | 1 / 3 | 0.9 / 2.3 | 0.8 / 1.8 | 0.8 / 1.9 |
| man: shoulder to elbow to wrist | 4 / 8 | 3 / 6 | 2 / 4 | 3 / 5 | 2 / 3 |
| man: head, three ways | 3 / 7* | 2 / 6 | 1 / 4 | 2 / 4 | 1 / 3 |
| man: hand, length and breadth | 4 / 11 | 2 / 7 | 2 / 6 | 2 / 4 | 2 / 4 |
| man: foot, length and breadth | 3 / 10 | 3 / 7 | 2 / 5 | 1 / 3 | 1 / 3 |
| man: waist breadth and depth | 3 / 8 | 3 / 7 | 2 / 5 | 1 / 5 | 2 / 4 |
| man: chest breadth and depth | 8 / 15* | 9 / 12* | 7 / 11 | 7 / 12 | 8 / 11 |
| man: head in front of the shoulders (% of the height) | 0.6 / 2.1 | 0.8 / 1.5 | 0.5 / 1.2 | 0.5 / 1.3 | 0.6 / 1.1 |
| hand: whole fingers and thumb | 4 / 12* | 2 / 7 | 2 / 6 | 2 / 6 | 2 / 7 |
| hand: single bones | 7 / 17* | 5 / 13 | 4 / 10 | 4 / 10 | 3 / 11 |
| hand: girth of fingers and thumb | 4 / 10 | 4 / 8 | 3 / 8 | 4 / 7 | 2 / 6 |
| car (stiff thing): all measures | 3 / 8 | 2 / 6 | 1 / 3 | 1 / 3 | 0.4 / 1.5 |

\* mostly from the tables: that many photos do not tell it. What the tools say themselves (`+-`) holds: 92 to 99 % of the errors lie within twice the stated uncertainty. 16 bodies, 24 hands, 12 cars. Knowing the lens helps little, more photos help much.

**With marks really set by looking** (one agent, pictures of 900 x 1200 and 1100 x 1100, eight photos, truth unread until the marks stood; second turn on five of the sixteen, the turns lie 1.6 to 2 pixels apart in the middle; the hip point of the model was put right after the first look at the truth, which changed the first line by nothing):

| | half / nine of ten (or worst) |
|---|---|
| man against named points of the model, 32 measures | 4.5 / 14 |
| man against pictures of the model marked by the same eyes (4 pictures) | 3.1 / 9 |
| of these: girths; head; breadth and depth of the trunk; lengths | 2.9 / 5; 1.9 / 2; 2.0 / 3; 4.7 / 15 |
| head in front of the shoulders, eight photos one by one | 7 mm / 13 mm, their mean 6 mm |
| hand against named points, 39 measures | 5.4 / 11 |
| of these: whole fingers and thumb; girths; single bones | 1.8 / 6; 4.3 / 8; 6.5 / 11 |

One man and one hand only, renders on a plain blurred ground: photos of dressed people will be worse.

**Count on** (eight photos, the same eyes on photos and model): girths and the size of the head to 3 .. 5 %, whole fingers and the thumb to 5 %, lengths between joints to 5 .. 10 %, the place of the head in front of the shoulders to 1 .. 2 cm. Weak: length of the foot (came out 8 to 10 % too long), chest breadth, length of the neck, height of the ankle, the knuckles in a photo of a whole man, 10 to 15 %: take photos of that part alone. A difference smaller than this cannot be seen this way, whatever the picture seems to say.

## Which view for which measure
From four photos all from one side (`secret.py views`); a view not named leaves the measure to the tables.

| measure | known from | not from |
|---|---|---|
| foot length, head front to back, waist depth | the side, half side | front, back (foot points at the camera) |
| foot breadth | front, half front | the side alone |
| breadth of head, waist, chest, ear to ear, shoulders | front, back, half front | the side |
| girth of thigh, calf, ankle, knee, neck | half sides best, or front **and** side: one view gives one of the two widths | front only, side only |
| head in front of the shoulders | the side, half sides (about 1 cm) | front, back: the number that comes out there is a usual pose, not a measure |
| hip to knee, trunk | every view with the limb across the line of sight, least the back | |
| hips across, both ways | hardly any: standing with the legs together, front and side | sitting, walking |
| hand of the whole man | front, side with the palm or back to the camera | from behind |
| breadth over fingers and knuckles | back, palm | from the thumb's side |
| length of fingers and thumb | thumb's side, half back; back only when they are stretched | palm alone (no joint is seen there) |
| thickness of the hand | the edge | back, palm |

So eight photos: front, back, both sides, four half sides, some with the limbs across the line of sight; for a hand back, palm, thumb's side, tips and between.

## Traps
- **Joints of a rig are not the joints one sees.** Hips, neck base and knuckles lie 2 to 3 cm apart; step 8 is there for that.
- **Right and left** are those of the subject. One pair mixed up spoils the photo.
- **Wide lenses near by** make hands and feet that reach forward big: never compare sizes in the picture, only results of the fit. Lens and distance are found only roughly (lens to a third); give `lens_mm` when the file knows it.
- **Limbs that point at the camera** say nothing about their length. `closer` tells which end is nearer when it could be mistaken.
- **Height unknown**: everything is a share of the size. Compare shares; a stated height of a known person is good to 2 cm.
- **Thick cloth, gloves, boots**: widths are those of the cloth. Hold the dressed model against dressed people, the bare one against bare ones.
- **Cropped photos** have lost the middle of the lens: say `cropped`.
- **Retouched, drawn, made by a picture model**: not a reference. A photo whose leftover stays high is out.
- **Different people**: the mean is no person; `spread` says how much they differ. Do not chase one photo.
- **Only the suspected part measured**: then the wrong scale goes unnoticed. All rows, every time, and by somebody who did not build the model.
- The outline of the subject comes from GrabCut: on a busy ground look at the red line and paint a mask.

## A new subject
Copy `subjects/car.json` (stiff) or `subjects/man.json` (joints). `params`: value, how far it may lie from it, source; `points`, `widths`, `outlines`: words first; `blur`: how exactly the place itself is defined, in metres; names in `_r` get their fellow in `_l`. Then `python proof/secret.py count car -o r.json` says what can be known from how many photos.
