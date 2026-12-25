"""Relief of the hillsides of the long stage and what grows and lies on it: hummocks and hollows, knolls, cut banks of peat beside the road, slides of bare earth, runnels, patches of heather, bracken, straw grass and rushes.
One set of functions with fixed seeds for layout.height() (what the wheels stand on), land_ground.py (what lies there), plants_place.py (what grows there) and things_make.py (stones in the runnels, pipes). xy = world, east and north; s = stage metre, sd = side (-1 left, 1 right), a = metres outside the
verge that carries a car. Nothing of it lies on the verge, in rock, in the gorge, at the ford or within 11 m of the river, nothing before s 912; from 912 it comes over 40 m."""
import numpy as np
smooth = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((np.asarray(x, float) - a) / (b - a), 0, 1))
_f = {}


def _fbm(*a):
    if not _f: from frame import fbm; _f["f"] = fbm          # only here: frame reads the line of the film
    return _f["f"](*a)


# station, side it comes down on, depth (m) of the runnel, metres it goes up the hillside, slant of its way (m along the road per m up)
RUNNELS = [(948.0, -1, .70, 60, .10), (1003.0, -1, .85, 70, -.22), (1061.0, -1, .75, 60, .16), (1118.0, -1, .90, 70, -.10), (2052.0, -1, .80, 55, .20), (2108.0, -1, .95, 75, -.15), (2183.0, -1, .75, 60, .12), (2246.0, -1, .85, 70, .05), (2301.0, -1, .75, 50, -.2),
           (2583.0, -1, .60, 50, .1), (2637.0, -1, .60, 55, -.18), (2866.0, 1, .55, 45, .14), (2921.0, 1, .85, 70, -.12), (2988.0, 1, .80, 70, .16), (3084.0, 1, .90, 75, -.1), (3141.0, 1, .75, 60, .18), (3262.0, 1, .70, 55, -.12), (3322.0, 1, .70, 50, .1), (3431.0, 1, .75, 55, -.16), (3512.0, 1, .65, 50, .1)]


def runnel(s, sd, a):
    """how deep a runnel cuts here (m), how near its bed is (1 = in it), and which"""
    s, a = np.asarray(s, float), np.asarray(a, float); dep, bed, who = np.zeros(len(s)), np.zeros(len(s)), np.full(len(s), -1)
    for i, (s0, side, D, L, sl) in enumerate(RUNNELS):
        j = np.where((np.abs(s - s0) < 30) & (sd == side) & (a < L + 6) & (a > -.6))[0]
        if not len(j): continue
        q = np.maximum(a[j], 0); u = s[j] - path(i, q); w = 1.05 + .018 * q; g = np.exp(-(np.abs(u) / w) ** 2.2) * smooth(-.4, 1.3, a[j]) * smooth(L, L * .55, a[j]); up = D * (1 + .10 * np.sin(q * .9 + i)) * g; k = up > dep[j]; dep[j[k]] = up[k]; b = smooth(.62, .22, np.abs(u)) * smooth(-.3, .8, a[j]) * smooth(L * .92, L * .75, a[j]); bed[j] = np.maximum(bed[j], b); who[j[b > .02]] = i
    return dep, bed, who


def path(i, a):
    """station of the middle of runnel i, a metres above the verge"""
    s0, side, D, L, sl = RUNNELS[i]; a = np.asarray(a, float); return s0 + sl * a + .85 * np.sin(a * .31 + i * 1.7) * smooth(.8, 7, a) + 1.3 * np.sin(a * .117 + i) * smooth(3, 18, a) - 1.3 * np.sin(i) * smooth(3, 18, a)


def scar(xy, slope):
    """slides: bare peat where the hillside is steep, 0..1"""
    return smooth(.30, .46, _fbm(xy, 17.0, 4301, 3)) * smooth(.30, .46, slope)


def bank(s, sd):
    """height of the cut bank beside the road on the uphill side, in stretches"""
    s = np.asarray(s, float); n = _fbm(np.stack([s, 97.0 * np.asarray(sd, float) + 0 * s], 1), 34.0, 4311, 3); return .78 * smooth(-.20, .24, n) + .07


def hollow(xy):
    """hummocks and hollows, -1 .. 1: round tops, narrow wet hollows between them"""
    n = _fbm(xy, 8.8, 4321, 2) / 1.5; return 1 - 3.1 * np.abs(n + .05)


def add(xy, h, o, rock, far_ford, wall_h):
    """h with the relief. o = what layout.compose() knows about the place; far_ford = metres to the middle of the ford; wall_h = height of the cut above the road"""
    a, b, s, sd, e = o["a"], o["b"], o["s"], o["side"], o["e"]; f = o["f"]; up = ~o["face"]; dist = np.minimum(a, b); on = smooth(912, 952, s) * smooth(1262, 1238, s) + smooth(2006, 2040, s); on = on * smooth(98, 126, far_ford) * smooth(11, 24, f) * smooth(3760, 3735, s); soft = np.clip(1 - rock * 1.6, 0, 1) * np.where(o["face"], smooth(.45, .20, o["c"]), smooth(5.5, 3.5, wall_h)); k = on * soft * smooth(118, 92, dist)
    j = np.where(k > 1e-3)[0]
    if not len(j): return h
    p, a, s, sd, k, up = xy[j], a[j], s[j], sd[j], k[j], up[j]; z = np.zeros(len(j)); hol = hollow(p)
    z += 1.05 * _fbm(p, 33.0, 4331, 3) * smooth(5, 24, a) + .64 * (hol * .62 - .02) * smooth(.25, 3.2, a) * np.where(a < 14, 1.0, .8) + .10 * _fbm(p, 2.7, 4341, 2) * smooth(.2, 1.6, a)
    hp = smooth(2322, 2312, s) + smooth(2556, 2566, s); z += np.where(up, bank(s, sd) * smooth(3.0, 1.9, wall_h[j]) * smooth(.02, .62, a) * smooth(9.5, 2.2, a) * np.minimum(hp, 1), 0)
    z -= .55 * scar(p, .45 + 0 * a) * smooth(5, 11, a) * smooth(75, 50, a) * up; z -= runnel(s, sd, a)[0] * np.minimum(hp, 1); out = h.copy(); out[j] += z * k; return out


# ---------------------------------------------------------------- what grows: patches of one kind each, 6 .. 25 m wide, with ragged but clear edges
def cover(xy, slope, wet_up):
    """shares of heather, bracken, straw grass, rushes, short turf (sum 1). slope of the land, wet_up = metres above the river"""
    p = np.asarray(xy, float); n1, n2, n3 = _fbm(p, 27.0, 4401, 3), _fbm(p, 25.0, 4411, 3), _fbm(p, 18.0, 4421, 3); r = .16 * _fbm(p, 3.1, 4431, 2); hol = hollow(p); lo = smooth(-.05, -.75, hol)
    rush = smooth(.16, .34, n3 + r + .22 * lo - .55 * smooth(.25, .6, slope)); he = smooth(.10, .20, n2 + r - .10 * lo) * (1 - rush); br = smooth(.02, .12, n1 + r + .18 * smooth(.25, .6, slope) - .8 * smooth(3.0, 1.0, wet_up)) * (1 - rush) * (1 - he); tu = smooth(.20, .32, -n1 + .5 * n3 + r - .3 * smooth(.35, .7, slope)) * (1 - rush) * (1 - he) * (1 - br); st = np.clip(1 - rush - he - br - tu, 0, 1); return np.stack([he, br, st, rush, tu], -1)
