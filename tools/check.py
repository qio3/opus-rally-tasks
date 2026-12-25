"""python tools/check.py 01     is the result of a task complete and within its numbers? The limits stand in tasks/<nn>-*/spec.json. Green here means "can be looked at", not "good": that is judged by eye."""
import csv, glob, json, os, sys, wave
import numpy as np
sys.stdout.reconfigure(encoding="utf8"); ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bad = 0
def say(ok, text):
    global bad; bad += not ok; print("  ok  " if ok else " FAIL ", text)
def glb(f, q):
    import trimesh
    m = trimesh.load(f, force="mesh", process=False); s = 1000 * m.extents; n = os.path.basename(f); say(np.isfinite(m.vertices).all(), f"{n}: {' x '.join('%.0f' % x for x in s)} mm, {len(m.faces)} triangles")
    if "triangles" in q: say(len(m.faces) <= q["triangles"], f"{n}: at most {q['triangles']} triangles")
    for axis, (lo, hi) in q.get("size_mm", {}).items(): say(lo <= s["xyz".index(axis)] <= hi, f"{n}: {axis} {s['xyz'.index(axis)]:.0f} mm, wanted {lo} .. {hi}")
    if q.get("uv"): say(getattr(m.visual, "uv", None) is not None, f"{n}: has texture coordinates")
def picture(f, q):
    import cv2
    a = cv2.imread(f, cv2.IMREAD_UNCHANGED); n = os.path.basename(f)
    if a is None: return say(False, f"{n}: cannot be read")
    say(min(a.shape[:2]) >= q.get("min", 1), f"{n}: {a.shape[1]} x {a.shape[0]}, at least {q.get('min', 1)}")
    if q.get("tile"):
        b = a.astype(float).reshape(a.shape[0], a.shape[1], -1); inside = max(np.abs(np.diff(b, axis=0)).mean(), np.abs(np.diff(b, axis=1)).mean(), .5); seam = max(np.abs(b[0] - b[-1]).mean(), np.abs(b[:, 0] - b[:, -1]).mean()); say(seam < 1.8 * inside, f"{n}: seam {seam:.1f} against {inside:.1f} inside")
def sound(f, q):
    w = wave.open(f); n = os.path.basename(f); b = w.getsampwidth(); raw = np.frombuffer(w.readframes(w.getnframes()), np.uint8); x = np.zeros(len(raw) // b, np.int32)
    for k in range(b): x |= raw[k::b].astype(np.int32) << (8 * (4 - b + k))
    x = x / 2 ** 31; peak = 20 * np.log10(np.abs(x).max() + 1e-9); say(w.getframerate() == 48000 and w.getnchannels() == 1 and b in (2, 3), f"{n}: 48 kHz, mono, {8 * b} bit, {w.getnframes() / 48000:.1f} s"); say(-9 <= peak <= -.5, f"{n}: peak {peak:.1f} dBFS, wanted -9 .. -0.5"); say((np.abs(x) > .999).sum() < 4, f"{n}: not clipped")
def table(f, q):
    r = list(csv.reader(open(f, encoding="utf8"))); say(len(r) > q.get("rows", 1), f"{os.path.basename(f)}: {len(r) - 1} rows, at least {q.get('rows', 1)}"); miss = [c for c in q.get("columns", []) if c not in r[0]]; say(not miss, f"{os.path.basename(f)}: columns {'complete' if not miss else 'missing ' + ', '.join(miss)}")
d = glob.glob(os.path.join(ROOT, "tasks", sys.argv[1].zfill(2) + "-*"))[0]; S = json.load(open(d + "/spec.json", encoding="utf8")); R = d + "/result/"; print(os.path.basename(d))
for q in S["files"]:
    F = sorted(glob.glob(R + q["name"], recursive=True)); say(len(F) >= q.get("count", 1), f"{q['name']}: {len(F)} files, at least {q.get('count', 1)}")
    for f in F: {".glb": glb, ".wav": sound, ".csv": table}.get(os.path.splitext(f)[1], picture if f.lower().endswith((".png", ".jpg", ".webp")) else lambda *a: None)(f, q)
big = [f for f in glob.glob(R + "**", recursive=True) if os.path.isfile(f) and os.path.getsize(f) > 45e6]; say(not big, "no file over 45 MB" + "".join(" " + os.path.basename(f) for f in big)); print("FINISHED:", "all right" if not bad else f"{bad} to repair"); sys.exit(bad > 0)
