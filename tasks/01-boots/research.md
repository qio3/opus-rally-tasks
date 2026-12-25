# Что уже известно: ступня и ботинок
Собрано раньше по этой теме. **Начни отсюда и не ищи заново**: проверь только то, что вызывает сомнение, и добавляй новое. Таблицы частью на английском.

Мужчины 1,78–1,82 м, 78–82 кг, голые, 92 человек из 4082, [ANSUR II](https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv), мм:

| мера | столбец | среднее | 10–90 % |
|---|---|---|---|
| длина ступни | `footlength` | 274 | 261–287 |
| пятка — пучки | `balloffootlength` | 203 | 193–214 |
| ширина ступни | `footbreadthhorizontal` | 102 | 97–107 |
| ширина пятки | `heelbreadth` | 72 | 67–78 |
| ширина щиколотки | `bimalleolarbreadth` | 75 | 70–79 |
| высота наружной лодыжки | `lateralmalleolusheight` | 73 | 68–79 |
| обхват щиколотки | `anklecircumference` | 224 | 212–235 |
| обхват через пятку | `heelanklecircumference` | 343 | 328–357 |

Ботинок толще ступни: на глаз 3–5 мм с каждой стороны и 6–10 мм подошвы, проверь по фото разрезов и размерным сеткам. Нынешний ботинок: подошва 296 мм (верно), ширина 96 мм (уже голой ступни).

## Как ботинки ведут себя на педалях (по видео)
### What the boots establish

In the Hyundai side view the exposed left pedal is a reference. The left boot advances with the centre brake while the right boot stays on the throttle side. Three observed brake advances take 360, 160 and 200 ms. Heel trim rolls and shifts less horizontally than the toe. WF01 builds gradually then moves distinctly over the last 160 ms. The toe eases slightly before full release. In WF02 and WF04 the farther toe rocks back. WF03 suggests reapplication. Shoe motion can overlap, but simultaneous positive brake pressure and engine torque cannot be read from these pictures.

DirtFish shows a three-pedal technique. L alternates between brake and clutch. R stays in the throttle lane. The whole left knee follows a clutch push more than a small accelerator movement. At f4597–4604 and f7018–7025 the shoe crosses about one pedal spacing, roughly 70 inset pixels, in 234 ms. The next push begins before lateral motion finishes. Do not sum the full durations. No clear right-foot heel-and-toe action is established.

### Feet and body windows

Five centre-brake applications and six clutch advances can be distinguished. The three throttle-like advances are less certain. WF00 starts in an existing position and the head windows are excluded from the count. Inset assignments rely on toe alignment and which perforated pad remains exposed. Eyelet changes are image-y ranges relative to the other visible pedal.

| ID · clip | s | Frames | ms | Action | Observation | Confidence |
| --- | --- | --- | --- | --- | --- | --- |
| WF00 · W | 91.600–94.000 | 2290–2350 | 2400 | left held position | The left boot already covers the leftmost pedal. The orange heel stays near the floor strip, the right boot is partly hidden. No complete stroke observed. Do not count this as a fresh pedal application.  | high for pose only |
| WF01 · W | 106.120–106.480 | 2653–2662 | 360 | left brake application | The left forefoot and centre pad drive left and down in projection as the outside heel rolls forward and up. Most of the toe movement occurs from f2658 to f2662. The right toe simultaneously withdraws from sight behind the shin. A partial rebound follows, then a long taper through f2730. The leftmost pedal stays clear. follow f 2663/2730 | high for pedal direction, approximate timing |
| WF02 · W | 120.480–120.640 | 3012–3016 | 160 | left brake application | In this tighter shot the left toe and pad start a small quick squeeze as the right boot rocks back. The right shoe comes upright and exposes more hardware between the boots. The left heel moves less than the toe in x. Camera shake and glare make the subsequent hold hard to measure. follow f 3017/3026 | high for pedal direction, approximate timing |
| WH01 · W | 125.560–129.400 | 3139–3235 | 3840 |  head and torso | In a separate camera shot the helmet and mic move down with the seat edge around f3151. From f3187 through f3205 the chin lifts and the helmet turns slightly relative to the shoulder straps. It settles again by f3223. The torso remains braced. No pedal view is simultaneous.  | qualitative, includes camera motion |
| WF03 · W | 135.520–136.840 | 3388–3421 | 1320 | right probable throttle reapplication | The rear boot rocks forward while the foreground left toes recede from a braking pose. The right upper-toe detail shifts by about (-24,+19) px relative to the exposed clutch edge. The rear heel is obscured. The movement reverses as the next brake application starts.  | medium, shoe motion only |
| WF04 · W | 137.160–137.360 | 3429–3434 | 200 | left brake application | Left boot pushes the centre pedal while the right toe rocks back up. Heel trim remains low near the floor, but the heel patch slides and rolls with the shin. The pad stays near its new position through f3441 before the cut. follow f 3435/3441 | high for pedal direction, approximate timing |
| DF01 · D | 66.266–67.201 | 1986–2014 | 934 | left clutch application | Left boot already poised above the left pedal. The upper moves away in depth, the ankle and trouser cuff follow, and the knee moves forward. The centre brake is clear throughout. Right boot stays in the throttle lane and rocks back slightly. The left foot stays extended through at least f2088, then retracts by about f2148. L Δy px -58/-64 · R Δy px 5/6 · held to f2088 | medium-high for foot trajectory and assignment, pressure unknown |
| DF02 · D | 111.511–112.145 | 3342–3361 | 634 | left clutch application | The left boot leaves the brake region from f3334. The centre pedal reappears at f3337-3339. The foot is aligned over the clutch by f3342, then pushes progressively deeper, fastest at f3356-3360. The ankle advances and left knee extends. Brake stays uncovered while the right foot remains over the accelerator. transfer f 3334/3342 · return f 3426/3464 · held to f3425 | medium-high for foot trajectory and assignment, pressure unknown |
| DF03 · D | 114.047–115.249 | 3418–3454 | 1201 | right probable throttle reapplication | Two right lace eyelets move up the inset by about 11-14 px relative to the exposed centre brake while the left foot is still extended, then returning from the clutch. The right boot does not cross to the centre. The heel sole is hidden. R Δy px -11/-14 | medium, shoe motion only |
| DH01 · D | 150.817–156.423 | 4520–4688 | 5606 |  head and torso | The helmet turns as the left arm winds the wheel and the right hand reaches away. The helmet side rivet moves down, then left as more of the name becomes visible, then across to the right during the steering correction. The torso stays seated. Shoulder motion is smaller than the forearm sweep. Eye direction is hidden.  | qualitative pose, approximate image coordinates |
| DF04 · D | 151.218–152.152 | 4532–4560 | 934 | left brake application | The left ankle advances over the centre pedal and the knee follows slightly right. The leftmost clutch pad is exposed. Right lace features move in the opposite vertical direction, consistent with easing off the gas. Left boot holds through about f4596. L Δy px -28/-31 · R Δy px 5/11 · held to f4596 | medium-high for foot trajectory and assignment, pressure unknown |
| DF05 · D | 153.553–153.820 | 4602–4610 | 267 | left clutch application | The left knee moves out with a fast lateral transfer, sweeping both toe and heel left. The brake is visible again by f4602. The shoe advances over the clutch and settles by f4610. The right hand reaches the lever during the transfer, pulls during the clutch hold, and opens by f4652. The right foot stays on its own side. transfer f 4597/4604 · return f 4647/4692 · held to f4646 | medium-high for foot trajectory and assignment, pressure unknown |
| DF06 · D | 154.755–155.956 | 4638–4674 | 1201 | right probable throttle reapplication | The right instep moves forward while the left boot is still deep on the clutch. Much of this motion overlaps the gradual left-foot return. The hand releases the lever in the same interval. No pedal pressure or heel contact is visible. R Δy px -13/-16 | medium, shoe motion only |
| DF07 · D | 225.826–226.359 | 6768–6784 | 534 | left clutch application | After the left shoe retracts, it pushes forward again. The left toe goes deeper, the ankle and knee follow, and the centre pedal stays exposed. The right ankle rocks back. After a brief hold the left shoe retracts, sweeps right from roughly f6816 to f6831 and covers the centre pedal. L Δy px -47/-53 · R Δy px 10/12 · transfer f 6816/6831 · return f 6789/6816 | medium-high for foot trajectory and assignment, pressure unknown |
| DF08 · D | 231.631–232.566 | 6942–6970 | 934 | left brake application | The left foot presses farther into the centre position, with little sideways travel. The clutch pad stays clear. The right ankle rocks back, then stays nearly steady. Left knee is forward until the hand moves toward the lever. L Δy px -26/-22 · R Δy px 7/8 · held to f7017 | medium-high for foot trajectory and assignment, pressure unknown |
| DF09 · D | 234.334–234.534 | 7023–7029 | 200 | left clutch application | The left toe and heel sweep left together from the centre, with strong blur at f7020-7023. The centre brake reappears and the foot pushes deeper on the clutch as the right hand takes the lever. The left knee extends and stays forward while the right toe remains over the gas. Clutch recovery overlaps the hand leaving the lever. transfer f 7018/7025 · return f 7077/7107 · held to f7076 | medium-high for foot trajectory and assignment, pressure unknown |
| DF10 · D | 238.105–239.005 | 7136–7163 | 901 | left clutch application | A fresh clutch stroke after the left foot has returned. Right hand goes to the short gear knob. The left knee advances visibly and the cuff follows the boot. Right eyelets move back. The centre pedal stays clear. Recovery starts around f7177 and the file ends before a complete return. L Δy px -67/-71 · R Δy px 11/14 | medium-high for foot trajectory and assignment, pressure unknown |

**WRC tracking.** Native Δx/Δy in pixels, positive right/down after correction against a visible clutch feature. The axis joins the heel patch to the toe logo. WF02 has a tighter crop. Neither projected rotation nor image translation directly gives anatomical ankle motion.

| ID | Toe | Heel | Centre pad | Projected axis Δ° |
| --- | --- | --- | --- | --- |
| WF01 | -37/5 | -20/-20 | -14/19 | -4 |
| WF02 | -15/5 | -10/-3 | -9/12 | -0.9 |
| WF04 | -23/2 | -10/-12 | -11/13 | -2.7 |
