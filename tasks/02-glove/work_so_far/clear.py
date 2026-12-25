"""python tools/car/glove/clear.py [minutes] [first seed]    random driving with the keys in the twin of the simulation (steering, gas, brake, handbrake, paddles at any moment, 3..45 m/s and in reverse, full lock both ways),
the two arms posed as the game shows them, 60 pictures a second: least room between the gloves, glove in rim, covers, blades, sleeves. RALLY_GD = folder with other versions of the simulation, --plan = only the grips,
--steps = nothing jumps: greatest change of the step between two pictures (wrist, elbow, direction of the hand, angles of index, middle finger and thumb)."""
import os, sys, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); T_ = os.path.dirname(os.path.dirname(HERE)); sys.path[:0] = [HERE, os.path.dirname(HERE), T_, os.path.join(T_, "physics")]
def drive(sd):
    """one drive of eight seconds: rows [steer, hl, hr, state l r, phase l r, seed l r, finger l r, blade l r, travel l r, effort, lever, pull, grip l r]"""
    from play import play, inputs, C, Track, RAW, KEYS
    global TR
    if "TR" not in globals(): TR = Track(); TR.things = False
    rng = np.random.default_rng(sd); n = 960; I = np.zeros((n, 6)); kind = sd % 4; hold = {0: (20, 160), 1: (8, 60), 2: (60, 300), 3: (12, 110)}[kind]
    for col, a, b, p in ((0, *hold, None), (1, 20, 200, .6), (2, 20, 200, .15), (3, 5, 110, .16)):
        k = 0
        while k < n: q = int(rng.integers(a, b)); I[k:k + q, col] = rng.choice([-1, 0, 1], p=[.42, .16, .42]) if col == 0 else float(rng.random() < p); k += q
    I[:, 4] = rng.random(n) < 1.2 / 120; I[:, 5] = (rng.random(n) < 1.0 / 120) & (I[:, 4] == 0); mode = KEYS
    if kind == 3: mode = RAW; t = np.arange(n) / 120; I[:, 0] = np.clip(sum(rng.uniform(.2, .8) * np.sin(2 * np.pi * rng.uniform(.1, 1.1) * t + rng.uniform(0, 6.28)) for _ in range(3)), -1, 1)
    r = play(TR, rng.uniform(0, 700), 0., rng.uniform(3, 45) if kind != 2 else rng.uniform(2, 14), I, mode=mode, auto=int(sd % 5 == 0)); m = n if r.X[-1, C.CRASH] < .5 else int(np.argmax(r.X[:, C.CRASH] > .5)); o = []
    F = (lambda i, N: C.finger_now(i, 0., N)) if hasattr(C, "finger_now") else (lambda i, N: C.finger(N[C.N_T + i], N[C.N_O + i]) if N[C.N_T + i] < C.T_REST else 0.)
    for k in range(0, m, 2):
        N, a = r.N[k], r.X[k, C.ST]; h = [C.angle(i, a, 0., N) for i in (0, 1)]; lp = N[C.N_LP]; lev = C.soft(lp); st = [int(N[C.N_S + i]) for i in (0, 1)]
        if lp > 0: st[1] = 4
        bl = [0 if C.settled(i, N) == 2 or (i == 1 and lp > 0) else C.blade_at(i, a - h[i]) for i in (0, 1)]; pd = [0., 0.]
        for i in (0, 1): b = int(N[C.N_B + i] > 1.5); pd[b] = max(pd[b], C.blade(N[C.N_T + i]))
        o.append([a, *h, *st, *[min(N[C.N_P + i], 1) if st[i] else 0 for i in (0, 1)], N[C.N_SE], N[C.N_SE + 1], F(0, N), F(1, N), *bl, *pd, N[C.N_EF], lev, C.soft(N[C.N_LD]), N[C.N_G], N[C.N_G + 1]])
    return np.array(o)
_S = None
def measure(sd):
    global _S
    import arms, glove as G
    if _S is None: _S = arms.Arms(4)
    s = _S; D = drive(sd); s.reset(); o = np.full((len(D), 8), .2)
    for k, r in enumerate(D):
        a = r[0]; H = []; c = arms.close(r[1], r[2], r[16]); s.beside = r[1] - r[2]
        for i in (0, 1): b = int(r[11 + i]); H.append(s.hand(i, r[1 + i], a, int(r[3 + i]), r[5 + i], r[15], r[7 + i], max(r[9 + i], 0), None, r[13 + (i if (a - r[1 + i]) * (1 if i else -1) < 62 else 1 - i)], r[16] if i else 0., r[17], delta=1 / 60, close=c))
        near = r[1] - r[2] > 40 or r[1] - r[2] < -120 or r[16] > 0
        if near: o[k, 0], o[k, 1], o[k, 2] = s.room(*H)
        if k % 3 == 0:
            for i in (0, 1):
                if i and r[16] > .30: continue
                q = (H[i][0] - s.C) @ s.W; qb = G.turn(q, np.radians(a)); o[k, 3 + i] = G.tube(q).min(); o[k, 5] = min(o[k, 5], G.covers(qb).min()); o[k, 6] = min(o[k, 6], G.blade(qb, r[14], True).min(), G.blade(qb, r[13], False).min())
    return sd, D, o
def steps(sd):
    global _S
    import arms
    if _S is None: _S = arms.Arms(40)
    s = _S; D = drive(sd); s.reset(); L = [[], []]; R2D = 180 / np.pi
    for k, r in enumerate(D):
        a = r[0]; c = arms.close(r[1], r[2], r[16]); s.beside = r[1] - r[2]
        for i in (0, 1): b = int(r[11 + i]); X, N, w, el = s.hand(i, r[1 + i], a, int(r[3 + i]), r[5 + i], r[15], r[7 + i], max(r[9 + i], 0), None, r[13 + (i if (a - r[1 + i]) * (1 if i else -1) < 62 else 1 - i)], r[16] if i else 0., r[17], delta=1 / 60, close=c); L[i].append(np.r_[w * 1000, el * 1000, s.H[:, 0], s.q[i][0] * R2D, s.q[i][1] * R2D, s.q[i][4] * R2D])
    o = np.zeros(6)
    for q in L:
        q = np.array(q)
        if len(q) < 4: continue
        d = np.diff(q, 2, axis=0); o = np.maximum(o, [np.linalg.norm(d[:, a:b], axis=1).max() * f for a, b, f in ((0, 3, 1), (3, 6, 1), (6, 9, R2D), (9, 14, 1), (14, 19, 1), (19, 24, 1))])
    return o
if __name__ == "__main__":
    from multiprocessing import Pool
    t0 = time.time(); a = [x for x in sys.argv[1:] if not x.startswith("--")]; mins = float(a[0]) if a else 4; s0 = int(a[1]) if len(a) > 1 else 0; n = int(mins * 60 / 8); sd = range(s0, s0 + n)
    if "--steps" in sys.argv:
        drive(s0)
        with Pool(3) as p: O = np.array(p.map(steps, range(s0, s0 + 24)))
        print("greatest change of the step between two pictures, 24 drives: wrist %.0f mm, elbow %.0f mm, direction of the hand %.0f, index finger %.0f, middle finger %.0f, thumb %.0f degrees" % tuple(O.max(0))); sys.exit()
    if "--plan" in sys.argv: drive(s0); res = [(s, drive(s), None) for s in sd]
    else:
        drive(s0)                                                            # compiles once
        with Pool(3) as p: res = p.map(measure, sd, chunksize=2)
    A = np.vstack([r[1] for r in res]); on = A[:, 16] <= 0; d = (A[:, 1] - A[:, 2])[on]; print("%d drives, %.1f min, wheel %.0f..%.0f deg. The hands towards each other over the top: %.0f deg at most (sum of both), more than 90 in %.1f %% of the pictures; at the bottom %.0f" % (len(res), len(A) / 3600, A[:, 0].min(), A[:, 0].max(), d.max(), 100 * (d > 90.5).mean(), d.min()))
    if res[0][2] is not None:
        O = np.vstack([r[2] for r in res]); S = np.concatenate([[r[0]] * len(r[1]) for r in res]); K = np.concatenate([np.arange(len(r[1])) for r in res]); names = ["glove to glove", "glove to the other sleeve", "sleeve to sleeve", "left glove to rim", "right glove to rim", "covers of the spokes", "blades"]
        for j, nm in enumerate(names):
            i = int(O[:, j].argmin()); q = O[:, j] * 1000; print("%-26s least %6.1f mm (drive %d picture %d: wheel %.0f hands %.0f %.0f states %d %d phases %.2f %.2f fingers %.2f %.2f lever %.2f); under 0: %.2f %%, under -1.5: %.2f %%, under -4: %.2f %%" % (nm, q[i], S[i], K[i], *A[i, [0, 1, 2]], *A[i, [3, 4]].astype(int), *A[i, [5, 6, 9, 10, 16]], 100 * (q < 0).mean(), 100 * (q < -1.5).mean(), 100 * (q < -4).mean()))
        np.savez(os.path.join(os.path.dirname(os.path.dirname(HERE)), "..", "build", "glove", "clear.npz"), A=A, O=O, S=S, K=K)
    print("%.0f s" % (time.time() - t0))
