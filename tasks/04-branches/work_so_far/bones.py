"""How a plant can bend: every stem, bough, frond and dead branch is one curved rod ("bone") that grows out of a stem or out of the ground. The game bends the rods (game/flora/flora_touch.glsl), cards and rings ride on them.
Table per species, 16 floats per bone (Godot axes, metres of the unscaled plant): root xyz, parent (-1 = ground) | chord root -> tip xyz, place on the parent 0..1 | sag of the middle over the chord xyz, radius at the root | kind, reach of its twigs, level (0 stem, 1 upper stem, 2 bough), share of its stem's mass (trunk and stem: first child and number of children in the places of reach and mass).
Bones are sorted by level and parent, so the children of a stem are neighbours."""
import numpy as np
KIND = dict(trunk=0, stem=1, branch=2, bough=3, dead=4, frond=5, dry=6, heather=7, gorse=8)
nrm = lambda v: v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
gd = lambda a: np.stack([a[..., 0], a[..., 2], -a[..., 1]], -1)
def rods(P):
    """polylines (n,k,3) -> root, chord, sag of the parabola that fits best"""
    P = np.asarray(P, float); O = P[:, 0]; C = P[:, -1] - O; L2 = np.maximum((C * C).sum(1), 1e-9); t = np.clip(((P - O[:, None]) * C[:, None]).sum(2) / L2[:, None], 0, 1); r = P - O[:, None] - C[:, None] * t[..., None]; w = 4 * t * (1 - t)
    S = (r * w[..., None]).sum(1) / np.maximum((w * w).sum(1), 1e-6)[:, None]; return O, C, S - C * ((S * C).sum(1) / L2)[:, None]
class Bones:
    def __init__(s): s.rows = []; s.n = 0
    def add(s, P, r, kind, spread, level, parent=-1, x=0.0, mass=0.0):
        """one bone per polyline; returns their numbers (before sorting)"""
        O, C, S = rods(P); n = len(O); b = lambda a: np.broadcast_to(np.asarray(a, float), (n,)); s.rows.append(np.concatenate([O, b(parent)[:, None], C, b(x)[:, None], S, b(r)[:, None], b(KIND[kind])[:, None], b(spread)[:, None], b(level)[:, None], b(mass)[:, None]], 1)); s.n += n; return np.arange(s.n - n, s.n)
    def split(s, P, r, kind, cut):
        """a stem as two bones, the lower one up to the height share cut (0..1 along the line); returns (lower, upper) numbers and the cut"""
        P = np.asarray(P, float); K = P.shape[1]; x = np.linspace(0, 1, K); lo, up = np.linspace(0, cut, 5), np.linspace(cut, 1, 7); at = lambda q: np.stack([[np.interp(q, x, p[:, k]) for k in range(3)] for p in P], 0).transpose(0, 2, 1); a = s.add(at(lo), r, kind, 0, 0); return a, s.add(at(up), np.asarray(r) * (1 - .8 * cut), kind, 0, 1, a, 1.0)
    def table(s):
        """sorted table and the new number of every bone"""
        T = np.concatenate(s.rows); o = np.lexsort((np.arange(len(T)), T[:, 3], T[:, 14])); new = np.empty(len(T), int); new[o] = np.arange(len(T)); T = T[o]; k = T[:, 3] >= 0; T[k, 3] = new[T[k, 3].astype(int)]; o2 = np.lexsort((np.arange(len(T)), T[:, 3], T[:, 14])); assert (np.diff(T[:, 14]) >= 0).all()
        if (o2 != np.arange(len(T))).any(): m = np.empty(len(T), int); m[o2] = np.arange(len(T)); T = T[o2]; k = T[:, 3] >= 0; T[k, 3] = m[T[k, 3].astype(int)]; new = m[new]
        for i in np.where(T[:, 12] <= KIND["stem"])[0]: c = np.where((T[:, 3] == i) & (T[:, 14] == 2))[0]; assert len(c) == 0 or np.ptp(c) == len(c) - 1; T[i, 13], T[i, 15] = (c[0], len(c)) if len(c) else (0, 0)
        T[:, :3], T[:, 4:7], T[:, 8:11] = gd(T[:, :3]), gd(T[:, 4:7]), gd(T[:, 8:11]); return T, new
