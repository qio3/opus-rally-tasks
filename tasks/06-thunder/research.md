# Что уже известно: гром
Собрано раньше по этой теме. **Начни отсюда и не ищи заново**: проверь только то, что вызывает сомнение, и добавляй новое. Таблицы частью на английском.

## Записи, которые уже использованы (CC0)
| автор | запись |
|---|---|
| Aidref | [Thunder.wav](https://freesound.org/s/195259/) |
| Dave Welsh | [Thunder Clap OWB KY 441x16.wav](https://freesound.org/s/194364/) |
| elmoustachio | [thunder long tail](https://freesound.org/s/476738/) |
| Fission9 | [Distant Thunder 4](https://freesound.org/s/581125/) |
| Emulius | [Thunder 07](https://freesound.org/s/744722/) |

Их брали сжатыми копиями для прослушивания и резали на куски. Возможно, поэтому гром вялый, это не проверено. Можно взять их снова в полном качестве, но нужны ещё пять других.

## Как игра строит раскат

`game/audio/thunder.gd` reads `Weather.strokes`. Nothing in it is a recording of a whole thunder:
- **The channel lies in space**: from the foot to the height of the stroke, a corner every 130 m, then 0.7 to 2.3 km level and crooked through the cloud in one or two arms that never come nearer (strength decides; invented, the picture shows only what is under the cloud). Every part has a chance strength; what lies across the line to the ear claps, what points to the ear only draws it out.
- **Every part comes when its sound has made its way** to where the car is by then, distance / 343 m/s, worked out anew in every picture. So the nearest is first, the farthest last, and a car that drives towards the stroke hears it earlier and shorter. Return strokes run through the lower channel once more.
- **Air takes the high notes**: a part is a clap with the chance 2.2 exp(-way / 2200 m), else a peal (nearly nothing above 1 kHz), with every second one a roll (below 200 Hz). Level (1 km / way)^0.55: less than nature takes, or a stroke 3 km away would drown in the engine. Chance shapes the thunder, but the strongest part of a stroke is always as loud as its strength and distance say. All are filtered as through a closed car.
- **The gorge answers**: 16 rays round the car look where the ground stands up (`Track.land_at`, one ray a picture while thunder is on its way). The one or two best walls give a strong part back after (way to the wall + wall to ear - straight way) / 343 m/s, from their side.
- 15 claps, 10 peals and 10 rolls out of five recordings, none twice in a row, pitch 0.76 to 1.18. Strokes overlap as they come. After a restart what rolls dies in 0.7 s and what is on its way is forgotten.

`thunder.mp3`: a car that stands, then 50 and 80 km/h, four strokes, a click at the moment of each flash.

| Stroke, distance to its foot | distance / 343 m/s | heard after | loudest | against the rest, octaves from 50 Hz, first 3 s |
|---|---:|---:|---:|---|
| 2100 m, strength 1, standing | 6.1 s | 5.7 s | -12.7 dBFS in 0.1 s | +15 +15 +15 +14 +9 0 |
| 3000 m, 0.8, 50 km/h | 8.7 s | 8.8 s | -17.8 | +6 +4 +2 -4 -9 -16 |
| 2400 m, 1, 80 km/h | 7.0 s | 6.7 s | -14.8 | +13 +7 +13 0 -9 -19 |
| 3200 m, 0.7, while the one before still rolls | 9.3 s | 9.0 s | -18.0 | +3 +3 +3 -3 -10 -17 |

It may come up to half a second before the distance to the foot says: the channel leans and the car drives towards it. Each rolls for 5 to 9 s. With the real lightning of `mod/weather-sky` (6ce5497, merged for one drive, s 1390 to 2100, storm): stroke 2732 m away with its foot, heard after 7.5 s, loudest -17.3 dBFS, 3 to 9 dB over everything else from 50 to 800 Hz. The strokes of `game/world/lightning.gd` (2000 to 3200 m to a channel that is seen, 3000 to 6500 m in the clouds) are heard after 6 to 19 s.

В игре звук ещё раз фильтруется как сквозь закрытую машину, поэтому записи нужны чистые, без такого фильтра.
