# Что уже известно: размеры гонщика
Собрано раньше по этой теме. **Начни отсюда и не ищи заново**: проверь только то, что вызывает сомнение, и добавляй новое. Таблицы частью на английском.

- `candidates.csv`: 180 найденных снимков с Wikimedia Commons с размерами. Отбор ещё не сделан, начать с него.
- Инструмент проверен на фигурах с известными размерами, точность и какой вид что показывает — в его README.

Мужчины 1,78–1,82 м, 78–82 кг, голые, 92 человек из 4082, [ANSUR II](https://tools.openlab.psu.edu/publicData/ANSUR_II_MALE_Public.csv), мм:

| мера | столбец | среднее | 10–90 % |
|---|---|---|---|
| длина головы | `headlength` | 199 | 193–206 |
| ширина головы | `headbreadth` | 153 | 145–158 |
| обхват головы | `headcircumference` | 571 | 555–587 |
| обхват шеи | `neckcircumference` | 386 | 369–403 |
| между плечевыми отростками | `biacromialbreadth` | 418 | 402–435 |
| ширина в плечах | `bideltoidbreadth` | 499 | 480–518 |
| ширина груди | `chestbreadth` | 284 | 268–302 |
| глубина груди | `chestdepth` | 241 | 228–257 |
| обхват груди | `chestcircumference` | 1016 | 978–1050 |
| ширина талии | `waistbreadth` | 310 | 289–329 |
| обхват талии | `waistcircumference` | 889 | 816–945 |
| ширина таза стоя | `hipbreadth` | 341 | 325–358 |
| ширина таза сидя | `hipbreadthsitting` | 371 | 355–391 |
| обхват ягодиц | `buttockcircumference` | 991 | 965–1026 |
| обхват бедра вверху | `thighcircumference` | 600 | 579–624 |
| обхват над коленом | `lowerthighcircumference` | 396 | 378–414 |
| обхват голени | `calfcircumference` | 380 | 360–399 |
| обхват плеча, напряжено | `bicepscircumferenceflexed` | 344 | 322–369 |
| обхват предплечья, напряжено | `forearmcircumferenceflexed` | 302 | 286–321 |
| высота плеча | `acromialheight` | 1472 | 1445–1502 |
| высота паха | `crotchheight` | 872 | 844–907 |
| высота колена | `kneeheightmidpatella` | 500 | 480–523 |
| плечо — локоть | `shoulderelbowlength` | 371 | 359–384 |
| локоть — запястье | `radialestylionlength` | 273 | 258–288 |
| рост сидя | `sittingheight` | 935 | 907–962 |
| глаза сидя | `eyeheightsitting` | 820 | 788–847 |
| ягодица — колено | `buttockkneelength` | 626 | 604–644 |
| длина кисти | `handlength` | 196 | 189–204 |
| длина ладони | `palmlength` | 118 | 113–124 |
| ширина кисти по костяшкам | `handbreadth` | 88 | 84–93 |
| обхват кисти | `handcircumference` | 213 | 203–223 |
| обхват запястья | `wristcircumference` | 175 | 167–183 |
| длина ступни | `footlength` | 274 | 261–287 |
| пятка — пучки | `balloffootlength` | 203 | 193–214 |
| ширина ступни | `footbreadthhorizontal` | 102 | 97–107 |
| ширина пятки | `heelbreadth` | 72 | 67–78 |
| ширина щиколотки | `bimalleolarbreadth` | 75 | 70–79 |
| высота наружной лодыжки | `lateralmalleolusheight` | 73 | 68–79 |
| обхват щиколотки | `anklecircumference` | 224 | 212–235 |
| обхват через пятку | `heelanklecircumference` | 343 | 328–357 |

Комбинезон в три слоя добавляет к обхвату конечности около 31 мм плотно и ещё 20–50 мм складками.

## Рукав рядом с кистью, замеры по кадрам
In the picture, width of the sleeve 3 to 5 cm behind the hem against that of the hand over the knuckles (by eye on stills, +-0.05; ours worked out by projection):

| | |
|---|---|
| from the height of the eyes: [Skoda Fabia Rally2, Solberg](https://www.youtube.com/watch?v=9Qxe4sXacUg) 0:37 (camera on the helmet); [drift car](https://www.youtube.com/watch?v=4OGiBoHn9YA) 0:53, 2:26 (beside his head) | 1.35; 1.40, 1.32 |
| ours from the eyes before / now, wheel straight and hand 60 degrees up | 0.93, 1.20 / 1.28, 1.46 |
| from further back between the seats: [Peugeot 306 Maxi, Loeb](https://www.youtube.com/watch?v=Tt4eWUSv3Q0) 1:17, 1:28 (nearly our cabin camera) | 0.95, 1.00 |
| ours before / now | 0.98, 0.99 / 1.19, 1.21 |

What else these clips show: rolls of cloth across the forearm right behind the glove, a sharp fold at the bend of the elbow, a sleeve that hides the elbow; the elbow hangs under the wrist; belts and HANS cover the shoulder up to the seam of the sleeve.


## Статьи о размерах кисти, уже найденные
- [Hsiao и др. 2015, 855 мужчин](https://stacks.cdc.gov/view/cdc/36887), раскрытая кисть, длины и ширины пальцев.
- Aydinlioglu 1998, Tohoku J. Exp. Med. 185, 209: длины костей по рентгену, 50 мужчин.
- Открытые на PubMed Central: PMC3940744, PMC4574857, PMC5841599, PMC6339738.
- Buchholz 1992, доли длины кисти; Greiner 1991 (DTIC ADA244533), кисти военных США.
