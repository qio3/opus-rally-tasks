"""python tools/car/glove/round.py [name] [--g=0,-60] [--places=0,45,125]     -> out/grip/<name>.jpg: both hands at twelve places round the rim, enlarged, as the game draws them: from the driver's eyes, from the camera of the film,
then from the back, from the thumb and from the fingertips of the hand with nothing but the wheel (game/car/visual/glove_round.gd). g: how far the wheel is turned on under the hand (degrees; 0 = own spoke). Each row is
one hand at one place; run it before and after a change and lay the sheets side by side.
python tools/car/glove/round.py owner [name]       -> out/grip/<name>.png: the owner's picture of 25.12.2026, right hand over the top at ten o'clock, same wheel, same eyes"""
import os, sys, glob
import cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from shot import godot; from paths import REPO
VIEW, SIZE = "res://game/car/visual/test_view.tscn", 720; O = os.path.join(REPO, "out", "grip")
OWNER, CUT = "fp:271:steer=-148:hh=-107:hl=-66", (540, 500, 1150, 930)     # wheel, hands; the part of a picture of 1920 x 1080 that he sent
def run(args, size): return [l for l in godot([VIEW, "--windowed", "--resolution", size, "--position", "6000,200", "--"] + args, quiet=True, timeout=420) if "SCRIPT" in l or "SHADER" in l or "HELD" in l]
def owner(name):
    print("\n".join(run(["--out=res://out/grip/%s_" % name, "--shots=" + OWNER], "1920x1080"))); x0, y0, x1, y1 = CUT; im = cv2.imread(os.path.join(O, name + "_", "v_00.png")); cv2.imwrite(os.path.join(O, name + ".png"), im[y0:y1, x0:x1]); return im[y0:y1, x0:x1]
def rows(name, more=(), px=300):
    d = os.path.join(O, name + "_"); [os.remove(f) for f in glob.glob(os.path.join(d, "*.png"))]; print("\n".join(run(["--round=res://out/grip/%s_" % name, *more], "%dx%d" % (SIZE, SIZE)))); r = {}
    for f in glob.glob(os.path.join(d, "*.png")): g, u, h, k = os.path.basename(f)[:-4].split("_"); r[float(g), float(u), int(h), int(k)] = cv2.resize(cv2.imread(f), (px, px), interpolation=cv2.INTER_AREA)
    o = []
    for g, u in sorted({k[:2] for k in r}):
        s = np.hstack([r[g, u, h, k] for h in (1, 0) for k in range(5)]); cv2.putText(s, "%d degrees up the rim%s" % (u, ", wheel turned on by %d" % g if g else ""), (6, 20), 0, .5, (120, 255, 255), 1, cv2.LINE_AA); o.append(s)
    return o
if __name__ == "__main__":
    a = [x for x in sys.argv[1:] if not x.startswith("--")]; os.makedirs(O, exist_ok=True)
    if a and a[0] == "owner": owner(a[1] if len(a) > 1 else "owner")
    else: n = a[0] if a else "round"; cv2.imwrite(os.path.join(O, n + ".jpg"), np.vstack(rows(n, [x for x in sys.argv[1:] if x.startswith("--")])), [1, 90]); print("sheet out/grip/%s.jpg" % n)
