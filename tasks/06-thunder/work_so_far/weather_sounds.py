"""python tools/audio/weather_sounds.py [drops] [beds] [outside] [thunder] [--import]      the sound of rain on the car and round it, and of thunder: assets/audio/weather
drops    single drops on roof, windscreen, bonnet and both side windows, heard from inside the bare cabin; cut one by one out of recordings
beds     the same drops strewn by chance: patter (tens to hundreds a second), roar (more than a thousand, large ones), hiss (thousands of small ones)
outside  rain on wood, road, rock and river round the car, through its body
thunder  pieces of real thunder: clap (near, still bright), peal, roll (far, only the low end); game/audio/thunder.gd lays a stroke together from them
--import: gives new files their .import (PCM) with an id from a temporary project
Everything is in one measure: a drop is stored with the gain that gives it the energy 1 (sum of its squares over a second), a bed with the gain that gives it a mean square of 1. So n drops
a second played with gain g are as loud as a bed at g sqrt(n), and the player can go over from one to the other without a step.
Sources: CC0 recordings in assets_src/audio/rain and thunder, takes of ElevenLabs in assets_src/licensed/weather (docs/credits/audio.md)."""
import json
import sys
from functools import lru_cache

import numpy as np
from scipy import signal as sig
from scipy.io import wavfile
from scipy.ndimage import maximum_filter1d, uniform_filter1d

import astra_dsp as d
import contact_sounds as cs
import tyres as ty

SR = d.SR
DEST = d.OUT / "weather"
book = {}


@lru_cache(None)
def take(name):
    """A recording by the number of its page or by the name of the take, stereo."""
    for place in ("audio/rain", "audio/thunder", "licensed/weather"):
        found = list((d.SRC / place).glob(name + "*.mp3"))
        if found:
            return d.decode(found[0].read_bytes())
    raise SystemExit("missing source " + name)


def write(name, x, rate=0, loop=True, **more):
    """Gain in the book: brings a drop to energy 1, a bed to mean square 1, a peal of thunder to 1 in its loudest tenth of a second."""
    rate = rate or (32000 if name.startswith("front") else 16000 if name.startswith("bonnet") else 24000)
    if rate != SR:
        x = sig.resample_poly(x, rate, SR, axis=0, padtype="wrap" if loop else "constant")
    if loop:
        x = x - x.mean(0)
        x = np.roll(x, -int(np.argmin(uniform_filter1d((x ** 2).mean(1), round(.03 * rate), mode="wrap"))), axis=0)
        x = x / d.rms(x)
    elif "loudest" in more:
        x = x / np.sqrt(uniform_filter1d((x ** 2).mean(1), round(.1 * rate)).max())
        more = {}
    else:
        x = x / np.sqrt((x ** 2).mean(1).sum() / rate)
    top = abs(x).max() / .96
    book[name] = dict(db=round(20 * np.log10(top), 4), **({"len": len(x)} if loop else {}), **more)
    pcm = np.rint(x / top * 32767).astype("<i2")
    wavfile.write(DEST / f"{name}.wav", rate, np.vstack((pcm, pcm[:32])) if loop else pcm)


# ---------------------------------------------------------------- single drops out of recordings
def quiet(x, noise, over=1.6):
    """Takes away what sounds behind the drop (its spectrum a moment before), so that a hundred of them do not add up to a hiss of their own."""
    n = 512
    f, t, z = sig.stft(np.r_[np.zeros(n), x, np.zeros(n)], SR, nperseg=n, noverlap=3 * n // 4)
    _, _, q = sig.stft(noise, SR, nperseg=n, noverlap=3 * n // 4)
    floor = np.sqrt((abs(q) ** 2).mean(1))[:, None]
    gain = np.sqrt(np.clip(1 - (over * floor / (abs(z) + 1e-9)) ** 2, .02, 1))
    _, y = sig.istft(z * gain, SR, nperseg=n, noverlap=3 * n // 4)
    return y[n:n + len(x)]


@lru_cache(None)
def drops(names, least, long=.16, low=180):
    """Drops that stand alone: nothing as loud in the 25 ms before and the 60 ms behind them."""
    out = []
    for name in names:
        x = sig.sosfiltfilt(sig.butter(2, low, "high", fs=SR, output="sos"), take(name).mean(1))
        e = cs.level(sig.sosfiltfilt(sig.butter(2, [400, 9000], "bandpass", fs=SR, output="sos"), x), 1.5)
        floor = cs.level(x, 400) * .6
        pk, _ = sig.find_peaks(e, distance=round(.02 * SR), height=least * np.median(e))
        for k in pk:
            a, b = k - round(.004 * SR), k + round(long * SR)
            if a < round(.07 * SR) or b + 10 > len(x):
                continue
            near = np.r_[e[k - round(.025 * SR):k - round(.006 * SR)], e[k + round(.022 * SR):k + round(.06 * SR)]].max()
            if e[k] < 1.9 * near or e[k] < 2.2 * floor[k]:
                continue
            y = quiet(x[a:b], x[a - round(.055 * SR):a])
            t = np.arange(len(y)) / SR
            tail = cs.level(y, 6)
            top = tail.argmax()
            ends = np.flatnonzero(tail[top:] < .05 * tail[top])                # where it has sunk into the noise of the recording
            end = min(t[top] + (ends[0] / SR if len(ends) else long) + .012, t[-1])
            y *= d.ease(t / .0012) * d.ease((end - t) / .02)
            out.append(y[:round(end * SR) + 1])
    out = [x for x in out if len(x) > .012 * SR]
    assert len(out) >= 12, (names, len(out))
    return tuple(x / np.sqrt((x ** 2).sum() / SR) for x in out)


STEEL, GLASS, PLASTIC = ("834232", "steel_1", "steel_3"), ("18413", "867606", "glass_1", "glass_2", "glass_3"), ("plastic_1", "plastic_2")
# shares of the octaves from 50 Hz on, dB. Steel and glass after cabins in the rain (docs/audio_reference.md, "Rain")
WANT = {
    "roof": ([-15, -8, -5.5, -4.5, -8, -13, -19, -24], [-14, -8, -6, -4.5, -7.5, -12, -17, -22], [-30, -20, -12, -7.5, -5, -6.5, -10.5, -16]),
    "front": ([-22, -13, -8.5, -6, -5, -7.5, -12, -18], [-19, -11, -8, -6, -5, -7.5, -11.5, -17], [-36, -26, -17, -10, -6, -4.5, -6.5, -11]),
    "bonnet": ([-14, -8, -5, -4, -9, -17, -26, -36],) * 2,
    "side": ([-26, -14, -7, -5, -5, -9, -15, -21],) * 2,
}


def strewn(rng, bag, rate, seconds, pitch, spread, wide=.8, lean=0.0):
    """Drops at chance times, places and strengths; the ring closes on itself."""
    x = np.zeros((round(seconds * SR), 2))
    n = round(rate * seconds)
    for t, k, p, g, s in zip(rng.uniform(0, seconds, n), rng.integers(len(bag), size=n), 2 ** rng.normal(0, pitch[1], n) * pitch[0], 10 ** (rng.normal(0, spread, n) / 20), np.clip(rng.uniform(-wide, wide, n) + lean, -.95, .95)):
        y = bag[k]
        y = np.interp(np.arange(0, len(y) - 1, p), np.arange(len(y)), y) * g
        i = round(t * SR)
        at = np.arange(i, i + len(y)) % len(x)
        x[at, 0] += y * np.sqrt(.5 - .5 * s)
        x[at, 1] += y * np.sqrt(.5 + .5 * s)
    return x


def shaped(x, want, room=16, trust=.9):
    """Both ears through the same filter."""
    y = ty.shape(x.mean(1), want, room, trust)
    a, b = np.fft.rfft(x.mean(1)), np.fft.rfft(y)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    grid = np.geomspace(30, 23000, 160)
    w = lambda p: np.maximum(np.interp(grid, f, uniform_filter1d(abs(p) ** 2, max(3, len(p) // 4000))), 0)
    g = np.sqrt(w(b) / (w(a) + 1e-30))
    h = np.interp(np.log(f + 1), np.log(grid + 1), g)
    return np.fft.irfft(np.fft.rfft(x, axis=0) * h[:, None], len(x), axis=0)


def round_off(x, k):
    """No crest far above k times the mean level."""
    e = np.sqrt((x ** 2).mean())
    top = maximum_filter1d(abs(x).max(1), round(.004 * SR), mode="wrap")
    g = uniform_filter1d(1 / np.sqrt(1 + (top / (k * e)) ** 4) ** .5, round(.002 * SR), mode="wrap")
    return x * g[:, None]


def singles():
    rng = np.random.default_rng(4411)
    for name, bag, count, pos in (("roof", drops(STEEL, 3.2), 24, .55), ("front", drops(GLASS, 3.0), 24, .6), ("bonnet", drops(STEEL, 3.2), 10, .4), ("side_l", drops(PLASTIC, 2.6), 10, -.72), ("side_r", drops(PLASTIC, 2.6), 10, .72)):
        order = sorted(range(len(bag)), key=lambda k: -abs(bag[k]).max())[:max(count, 3 * len(bag) // 4)]          # the clearest ones
        order = [order[k] for k in np.linspace(0, len(order) - 1, count).astype(int)] if len(order) >= count else [order[k % len(order)] for k in range(count)]
        kind = name.split("_")[0]
        seen = {}
        for i, k in enumerate(order):
            seen[k] = seen.get(k, 0) + 1
            x = bag[k]
            p = (1.12 if kind == "bonnet" else 1.0) * (2 ** rng.uniform(-.35, .35) if seen[k] > 1 else 1.0)
            x = np.r_[np.interp(np.arange(0, len(x) - 1, p), np.arange(len(x)), x), np.zeros(round(.03 * SR))]
            x = d.region(np.r_[x, np.zeros(SR // 2)], *{"roof": (150, 7000), "front": (260, 11000), "bonnet": (120, 1500), "side": (240, 6500)}[kind], 2)[:len(x)]
            # half of the way to the balance of its surface: the drops keep their own voices
            x = cs.bands(x, WANT[kind][0], 10, .5)
            t = np.arange(len(x)) / SR
            at = pos if kind == "side" else rng.uniform(-pos, pos)
            write(f"{name}_drop_{i}", d.cabin(np.r_[np.zeros(round(.018 * SR)), x * d.ease((t[-1] - t) / .02)], at, .13), loop=False)          # begins with 18 ms of silence: rain_sound.gd starts it somewhere in there


def ring(name, a, b, seconds):
    """A stretch of an even recording as a ring, swells taken down."""
    x = take(name)[round(a * SR):round(b * SR)]
    n = round(seconds * SR)
    x = d.wrap(x[:n + round(1.2 * SR)], n)
    e = uniform_filter1d((x ** 2).mean(1), round(.6 * SR), mode="wrap")
    return x * ((e / e.mean()) ** -.35)[:, None] / d.rms(x)


def beds():
    rng = np.random.default_rng(90125)
    steel, glass, plastic = drops(STEEL, 3.2), drops(GLASS, 3.0), drops(PLASTIC, 2.6)
    # patter: one hears that they are many, and still some of them by themselves
    write("roof_patter", d.cabin(round_off(shaped(strewn(rng, steel, 95, 13.3, (1.05, .30), 5.0), WANT["roof"][0]), 10), 0, .13, True), n=95)
    write("front_patter", d.cabin(round_off(shaped(strewn(rng, glass, 110, 12.1, (1.05, .30), 5.0), WANT["front"][0]), 10), 0, .13, True), n=110)
    # roar: drops without number over a real shower on a roof and on a windscreen of that strength
    roof = shaped(strewn(rng, steel, 1500, 14.7, (.95, .35), 4.0), WANT["roof"][1])
    write("roof_roar", d.unit(roof) * .8 + .6 * d.unit(shaped(ring("344460", 1, 30, 14.7), WANT["roof"][1])))
    front = shaped(strewn(rng, glass, 1500, 13.9, (1.0, .35), 4.0), WANT["front"][1])
    write("front_roar", d.unit(front) * .75 + .66 * d.unit(shaped(ring("855678", 20, 50, 13.9), WANT["front"][1])))
    # hiss: the small ones
    write("roof_hiss", shaped(strewn(rng, [x[:round(.03 * SR)] * d.ease((round(.03 * SR) - np.arange(min(len(x), round(.03 * SR)))) / (.02 * SR)) for x in steel], 2600, 11.3, (1.9, .3), 3.5), WANT["roof"][2]))
    write("front_hiss", shaped(strewn(rng, [x[:round(.03 * SR)] * d.ease((round(.03 * SR) - np.arange(min(len(x), round(.03 * SR)))) / (.02 * SR)) for x in glass], 2600, 11.9, (1.8, .3), 3.5), WANT["front"][2]))
    write("bonnet", d.cabin(round_off(shaped(strewn(rng, steel, 220, 12.7, (1.1, .3), 4.0, .5), WANT["bonnet"][0]), 7), 0, .13, True), n=220)
    for s, lean in (("l", -.72), ("r", .72)):
        write(f"side_{s}", d.cabin(round_off(shaped(strewn(rng, plastic, 170, 11.7 if lean < 0 else 12.5, (1.05, .3), 4.0, .22, lean), WANT["side"][0]), 7), 0, .13, True), n=170)


def outside():
    """Heard through sheet and panes: dull, wide, no drop by itself."""
    write("out_wood", shaped(ring("865323", 30, 60, 16.3), [-22, -16, -10.5, -7, -5.5, -6.5, -10, -17]))
    write("out_road", shaped(.8 * ring("572701", 12, 40, 15.1) + .5 * ring("rock_2", 2, 21, 15.1), [-19, -14, -10, -7, -6, -7, -10, -16]))
    write("out_rock", shaped(ring("rock_1", 7, 25, 14.3), [-18, -13, -8, -5.5, -5.5, -8, -11, -17]))
    write("out_river", shaped(ring("river_2", 1, 24, 15.7) + .5 * ring("river_1", 1, 24, 15.7), [-24, -16, -9, -5, -5, -8, -13, -20]))


# ---------------------------------------------------------------- thunder
CLAPS = [("195259", 1.9, 2.4), ("195259", 3.7, 2.2), ("195259", 5.3, 2.6), ("195259", 7.2, 2.8), ("195259", 94.8, 2.4), ("195259", 97.3, 2.6), ("194364", 13.5, 2.2), ("194364", 15.1, 2.4), ("194364", 16.4, 2.4), ("581125", 4.3, 2.2), ("581125", 6.9, 1.8), ("476738", 1.2, 2.5), ("476738", 3.7, 2.4), ("476738", 10.2, 2.6), ("744722", 5.7, 1.5)]
ROLLS = [("195259", 9.8, 3.6), ("195259", 13.4, 3.8), ("195259", 16.4, 3.6), ("195259", 72.0, 4.0), ("195259", 77.0, 4.2), ("195259", 100.6, 4.0), ("194364", 21.4, 4.2), ("194364", 26.6, 4.4), ("476738", 5.6, 3.8), ("476738", 8.2, 3.4)]


def piece(name, start, long, rise, fall):
    """From the steepest rise within 0.4 s of the place on."""
    x = take(name)[round((start - .1) * SR):round((start + long + .5) * SR)]
    e = cs.level(x.mean(1), 30)
    r = e[round(.06 * SR):round(.5 * SR)] / (e[:round(.44 * SR)] + 1e-4)
    a = max(0, int(r.argmax()) + round((.05 - rise) * SR)) if rise < .1 else 0
    x = x[a:a + round(long * SR)]
    t = np.arange(len(x)) / SR
    x = sig.sosfiltfilt(sig.butter(2, 28, "high", fs=SR, output="sos"), x, axis=0)
    return x * (d.ease(t / rise) * d.ease((t[-1] - t) / fall))[:, None]


def tuned(x, want, trust):
    y = np.vstack((x, np.zeros((SR // 2, 2))))
    return shaped(y, want, 30, trust)[:len(x)]


def thunder():
    # through the air of some kilometres and then through the closed car: near, further, far
    for i, (n, a, s) in enumerate(CLAPS):
        x = piece(n, a, s, .03, s * .6)
        x = .5 * x + .5 * np.tanh(3 * x / abs(x).max()) * abs(x).max() / 3          # the top of a recorded clap stands far above the rest
        write(f"clap_{i}", tuned(x, [-7.5, -4.5, -4.5, -8, -14, -23, -36, -50], .85), 16000, False, loudest=1)
        if i % 3 != 2:
            write(f"peal_{i - i // 3}", tuned(piece(n, a, s * 1.15, .06, s * .75), [-7, -4.5, -4.5, -8.5, -18, -32, -48, -60], .9), 16000, False, loudest=1)
    for i, (n, a, s) in enumerate(ROLLS):
        write(f"roll_{i}", tuned(piece(n, a, s, .7, s * .55), [-3, -4, -11, -24, -40, -55, -60, -65], .9), 8000, False, loudest=1)


def finish():
    old = json.loads((DEST / "weather.json").read_text()) if (DEST / "weather.json").exists() else {}
    old.update(book)
    have = {p.stem for p in DEST.glob("*.wav")}
    (DEST / "weather.json").write_text(json.dumps({k: v for k, v in old.items() if k in have}, indent="", sort_keys=True) + "\n", newline="\n")
    print(len(have), "files,", round(sum(p.stat().st_size for p in DEST.iterdir()) / 1e6, 2), "MB")


if __name__ == "__main__":
    DEST.mkdir(exist_ok=True)
    parts = {"drops": singles, "beds": beds, "outside": outside, "thunder": thunder}
    for w in [] if sys.argv[1:] == ["--import"] else [a for a in sys.argv[1:] if not a.startswith("--")] or parts:
        parts[w]()
    finish()
    if "--import" in sys.argv:
        cs.imports(DEST, "weather/")
