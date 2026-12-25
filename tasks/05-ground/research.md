# Что уже известно: земля в горах осенью
Собрано раньше по этой теме. **Начни отсюда и не ищи заново**: проверь только то, что вызывает сомнение, и добавляй новое. Таблицы частью на английском.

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

## Фото, на которые смотрели
- https://commons.wikimedia.org/wiki/File:2015_366_310_Still_Raining_(30714193151
- https://commons.wikimedia.org/wiki/File:Canopied_lane_of_laurels,_Nuthurst,_West_Sussex,_England_1.jpg
- https://commons.wikimedia.org/wiki/File:Cockington_Lane_-_geograph.org.uk_-_1561634.jpg
- https://commons.wikimedia.org/wiki/File:Floods_after_a_storm_at_Lampeter_(1547153
- https://commons.wikimedia.org/wiki/File:Haltern_am_See,_Silbersee_III,_Pf%C3%BCtze_--_2020_--_7714.jpg
- https://commons.wikimedia.org/wiki/File:Haltern_am_See,_Westruper_Heide,_Pf%C3%BCtze_--_2024_--_5602-6.jpg
- https://commons.wikimedia.org/wiki/File:Leaves_on_a_wet_road_-_geograph.org.uk_-_1567985.jpg
- https://commons.wikimedia.org/wiki/File:Moss_Down_The_Middle%5E_-_geograph.org.uk_-_571797.jpg
- https://commons.wikimedia.org/wiki/File:Pf%C3%BCtze_bei_Regen,_abgedeckter_Anh%C3%A4nger,_Tauberbischofsheim.jpg
- https://commons.wikimedia.org/wiki/File:Puddles_of_rain.webm
- https://commons.wikimedia.org/wiki/File:Rain_falling_on_road_-_gnangarra.webm
- https://commons.wikimedia.org/wiki/File:Roadside_puddle_on_Sedgwick_Lane,_Nuthurst,_West_Sussex_01.jpg
- https://commons.wikimedia.org/wiki/File:Wet_Leaves.jpg
- https://commons.wikimedia.org/wiki/File:Wet_lane_near_Bailies_Muir_-_geograph.org.uk_-_1563989.jpg
- https://commons.wikimedia.org/wiki/File:Wet_leaves_(29494112458
- https://commons.wikimedia.org/wiki/File:Wet_leaves_at_Island_Cottage_Woods_(1394329282

## Что уже выяснено
- Земля в игре мокрая и тёмная, дорога и камни рядом серые, цвет торфа почти чёрно-коричневый; яркий сухой песок и рыжая земля выглядят чужими.
- Цвет при приближении не должен меняться: средний цвет текстуры сверху и под малым углом одинаковый.
- Одинаковый рисунок заметен, если на участке есть один приметный камень или лист.
