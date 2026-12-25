"""python tools/car/glove/sheet.py      -> out/sheet_gloves.jpg: both gloves alone from eight sides, closed, at the paddle, open, round the lever (game/car/visual/glove_sheet.gd)"""
import os, sys, cv2, numpy as np
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from shot import godot; from paths import REPO
D = os.path.join(REPO, "out", "gloves"); godot(["--windowed", "--resolution", "900x900", "--position", "6000,200", "--", "--window", "--test=res://game/car/visual/glove_sheet.gd", "--out=res://out/gloves"], quiet=True); rows = []
for n, t in enumerate(["closed round the rim", "index finger on its way to the paddle", "index finger on the blade, pulled", "let go, open", "round the lever"]):
    for h in (0, 1):
        if n == 4 and h == 0: continue
        r = [cv2.resize(cv2.imread(os.path.join(D, "g_%02d_%d_%d.png" % (n, h, k)))[90:810, 90:810], (480, 480), interpolation=cv2.INTER_AREA) for k in range(8)]; cv2.putText(r[0], ("left: ", "right: ")[h] + t, (8, 22), 0, .6, (120, 255, 120), 1, cv2.LINE_AA); rows.append(np.hstack(r))
cv2.imwrite(os.path.join(REPO, "out", "sheet_gloves.jpg"), np.vstack(rows), [1, 91]); print("sheet out/sheet_gloves.jpg")
