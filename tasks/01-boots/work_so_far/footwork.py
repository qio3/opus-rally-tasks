"""Feet and pedals in numbers (film axes, metres): where heel plate, pivots and pads are, how the foot turns about its heel so that the sole stays on the pad, and the leg above it.
Used by the builder of the pedal box and the boots (pedals.py), by the leg poses of the suit (lever_hand.py / driver_keys.py) and by the packer."""
import math, numpy as np
CX = -.37; ZH = .232                                                     # top of the heel plate
HEEL_F, HEEL_U, HEEL_R = -.050, -.070, .018                              # rounded heel in the frame of the foot (origin ankle joint, f along the sole, u up): centre and radius
HEEL_Y = .955                                                            # it stands here
GAS = dict(x=-.2070, foot_x=-.2070, piv=(1.0035, .2580), e=.0100, rest=64.5, travel=18.0, s0=.080, s1=.196, w=.056)     # pad: from s0 to s1 above the pivot, width
BRAKE = dict(x=-.3030, foot_x=-.3110, piv=(1.0035, .2580), e=.0160, rest=66.0, travel=9.0, s0=.098, s1=.180, w=.068)
CLUTCH = dict(x=-.4000, foot_x=-.4000, piv=(1.0035, .2580), e=.0160, rest=68.0, travel=0.0, s0=.098, s1=.176, w=.060)
THIGH, SHIN = .4447, .4526; HIP = {"R": np.array([-.256, .19, .425]), "L": np.array([-.484, .19, .425])}; SPLAY = {"R": .085, "L": -.150}      # knee out of the plane hip - ankle
def toe_board(y): return np.interp(y, [.60, .90, 1.03, 1.12, 1.165, 1.178], [.160, .163, .205, .31, .45, .60])
def sole(f):
    """underside of the boot: flat, a little proud under the ball, toe lifted"""
    f = np.asarray(f, float); return -.088 - .0020 * np.exp(-((f - .135) / .030) ** 2) + np.where(f > .160, ((f - .160) / .065) ** 2 * .014, 0)
F_ = np.linspace(-.050, .222, 400); SOLE = np.stack([F_, sole(F_)], 1)
def axes(phi): c, s = math.cos(phi), math.sin(phi); return np.array([c, s]), np.array([-s, c])
def ankle(phi): f, u = axes(phi); return np.array([HEEL_Y, ZH + HEEL_R]) - f * HEEL_F - u * HEEL_U
def pad_line(p, t):
    """point on the face at the pivot, direction up the pad, normal to the foot; t = travel 0..1"""
    a = math.radians(p["rest"] - p["travel"] * t); d, n = axes(a); return np.array(p["piv"]) + n * p["e"], d, n
def gap(p, t, phi): o, d, n = pad_line(p, t); f, u = axes(phi); q = ankle(phi) + SOLE[:, :1] * f + SOLE[:, 1:] * u; k = (q - o) @ d; return ((q - o) @ n)[(k > p["s0"]) & (k < p["s1"])]
def foot(p, t):
    """angle of the foot (radians, sole against the horizontal) with the sole just on the pad"""
    lo, hi = math.radians(20), math.radians(85)
    for _ in range(50):
        m = (lo + hi) / 2; g = gap(p, t, m); v = g.min() if len(g) else 1.0
        if v > 0: hi = m                                                 # a steeper foot comes off the pad towards the driver
        else: lo = m
    return (lo + hi) / 2
def leg(S, t):
    """foot angle, ankle, knee (car space) for pedal travel t: right foot on the gas, left foot on the brake"""
    p = GAS if S == "R" else BRAKE; phi = foot(p, t); a = ankle(phi); A = np.array([p["foot_x"], a[0], a[1]]); H = HIP[S]; v = A - H; d = np.linalg.norm(v); e = v / d; a_ = (THIGH ** 2 - SHIN ** 2 + d * d) / (2 * d); h = math.sqrt(max(THIGH ** 2 - a_ * a_, 1e-9)); up = np.array([0, 0, 1.0]); up -= e * (up @ e); up /= np.linalg.norm(up); si = np.cross(e, up); si = si if si[0] > 0 else -si; k = np.clip(SPLAY[S] / h, -.95, .95); return phi, A, H + e * a_ + (up * math.sqrt(1 - k * k) + si * k) * h
if __name__ == "__main__":
    for S, p, nm in (("R", GAS, "gas"), ("L", BRAKE, "brake")):
        for t in (0, .25, .5, .75, 1):
            phi, A, K = leg(S, t); o, d, n = pad_line(p, t); g = gap(p, t, phi); f, u = axes(phi); q = ankle(phi) + SOLE[:, :1] * f + SOLE[:, 1:] * u; top = o + d * p["s1"]; clear = [(toe_board_y - 0) for toe_board_y in ()]; tb = min((np.hypot(toe_y - top[0], toe_z - top[1]) for toe_y, toe_z in zip(np.linspace(.9, 1.178, 300), toe_board(np.linspace(.9, 1.178, 300))))); toe = q[-1]
            print(nm, t, "foot %.1f deg, pad %.1f deg, ankle %s knee %s, contact at f %.3f, gap %.2f mm, pad centre %s, pad top to toe board %.0f mm, toe tip %s" % (math.degrees(phi), p["rest"] - p["travel"] * t, A.round(3), K.round(3), F_[np.argmin(np.where(((q - o) @ d > p["s0"]) & ((q - o) @ d < p["s1"]), (q - o) @ n, 9))], g.min() * 1000, (o + d * (p["s0"] + p["s1"]) / 2).round(3), tb * 1000, toe.round(3)))
