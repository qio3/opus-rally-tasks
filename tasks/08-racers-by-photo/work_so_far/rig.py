"""The arm of driver_rig.gd in Python (right arm, axes of the film; the left one is its mirror about the middle of the seat)"""
import os, sys, json, math
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
from paths import REPO
UA, FA, CX = .285, .270, -.37
nrm = lambda v: v / np.linalg.norm(v)
def frame(x, y): x = nrm(x); y = nrm(y - x * (x @ y)); return np.stack([x, y, np.cross(x, y)], 1)
def rot(a, t): a = nrm(a); c, s = math.cos(t), math.sin(t); K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]]); return np.eye(3) + s * K + (1 - c) * K @ K
def twist(M, e): q = np.array([M[2, 1] - M[1, 2], M[0, 2] - M[2, 0], M[1, 0] - M[0, 1]]) / 2; return math.atan2(q @ e, (np.trace(M) - 1) / 2)
class Rig:
    def __init__(s):
        d = json.load(open(os.path.join(REPO, "assets", "car", "hands.json"))); s.base, s.arm, s.seat = (np.array(d[k]) for k in ("base", "arm", "seat")); s.W = np.array(d["wheel"]).reshape(3, 3); s.C = np.array(d["wheel_c"]); s.palm = np.array(d["palm"]); s.sho = np.array(d["shoulder"]); s.clock = d["clock"]; s.moves = {k: np.array(v["v"]) for k, v in d["moves"].items()}
    def calm(s, eff=.3): h, p = s.moves["hold"], s.moves["pull"]; c = h[int((.4 + .6 * eff) * 40)] + .8 * p[int(eff * 40)]; c = c.copy(); c[:15] = 0; return c
    def solve(s, h, old=False, ch=None):
        """right arm for the hand angle h (state.hand_angle); old: as the suit of the film was baked"""
        T = s.base if old else s.arm; ch = np.zeros(23) if ch is None or old else ch; x = min(max((-h + 85) / 5, 0), len(T) - 1.001); i = int(x); t = x - i; a = T[i] * (1 - t) + T[i + 1] * t; e1, e2, z = s.W.T; b, g, sw = np.radians([a[0] + ch[15], a[1] + ch[16], a[2] + ch[20]]); p = math.radians(s.clock + h); er = e1 * math.sin(p) + e2 * math.cos(p); up = e2 * math.sin(p) - e1 * math.cos(p); n = er * math.cos(b) + z * math.sin(b); d = (er * math.sin(b) - z * math.cos(b)) * math.cos(g) + up * math.sin(g); H = np.stack([d, np.cross(n, d), n], 1); q = s.C + er * .159; sh = s.sho + np.array([-a[3], a[4] + ch[21], a[5] + ch[22]]) * .001; at = s.palm; off = .031
        if not old: o = math.radians(a[0] - 15); q = q + ((er * math.cos(o) + z * math.sin(o)) * ch[18] - up * ch[17] + (z * math.cos(o) - er * math.sin(o)) * ch[19]) * .001; k = (s.seat[i] * (1 - t) + s.seat[i + 1] * t) * .001; at = s.palm - k[0] * np.array([math.cos(g), -math.sin(g), 0]); off += k[1]
        w = q + n * off - H @ at; return s.bones(sh, w, H, a[2] + (0 if old else ch[20]))
    @staticmethod
    def bones(sh, w, H, swing):
        v = w - sh; l = np.linalg.norm(v); e = v / l; l2 = min(l, (UA + FA) * .999); k = (UA ** 2 - FA ** 2 + l2 * l2) / (2 * l2); r = math.sqrt(max(UA ** 2 - k * k, 1e-9)); dn = np.array([.35, 0, -1.0]); u = nrm(dn - e * (dn @ e)); u = rot(e, math.radians(swing)) @ u; el = sh + e * k + u * r; w = sh + e * l2 if l > l2 else w; nn = nrm(np.cross(el - sh, w - el)); return dict(sh=sh, el=el, wr=w, H=H, Fu=frame(el - sh, nn), Ff=frame(w - el, nn))
    def turn(s, h, ch=None):
        """the five bones that carried the suit of the film from its baked pose to the one of the game: shoulder, upper arm, forearm (two halves), hand"""
        A, T = s.solve(h, True), s.solve(h, False, ch); tr = lambda R, a, b: np.c_[R, a - R @ b]; Ru, Rf, Rh = T["Fu"] @ A["Fu"].T, T["Ff"] @ A["Ff"].T, T["H"] @ A["H"].T; e = T["Ff"][:, 0]; tw = twist(Rh @ Rf.T, e)
        return [tr(np.eye(3), .5 * (T["sh"] - A["sh"]), np.zeros(3)), tr(Ru, T["sh"], A["sh"]), tr(rot(e, .25 * tw) @ Rf, T["el"], A["el"]), tr(rot(e, .70 * tw) @ Rf, T["el"], A["el"]), tr(Rh, T["wr"], A["wr"])], T
