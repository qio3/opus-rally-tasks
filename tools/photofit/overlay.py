"""python tools/photofit/overlay.py refs.json marks.json fit.json model.json out/ [--photo p0,p1] [--mask folder] [--own]
The model laid over each photo, in the camera and pose found for it.

out/<photo>_line.jpg   photo with the outline of the model (green) and that of the subject (red)
out/<photo>_mix.jpg    model half transparent over the photo
out/<photo>_blink.gif  photo and model in turn
out/<photo>_model.jpg  the model alone on a grey ground, same camera and pose: mark it like a photo (refs_model.json, marks_model.json with rough places beside it) and give both fits to table.py
and in numbers how far the two outlines lie apart, in % of the size, for every part: + the model sticks out, - it is too thin.

The subject's outline comes from GrabCut, started from the marks; look at the red line first. Where it is wrong, put a mask of your own (white = subject) into --mask as <photo>.png.
--own: the model keeps its own proportions but takes the pose again so as to lie best on the marks (without it the angles found for the photos are kept, and lengths that differ show themselves at hands, feet and head)"""
import argparse, json, os, sys
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fit import Photo, settle
from marks import picture
from model import Model
from raster import outline, paint, shade
from subject import rot


def subject_mask(im, S, marks, size_px):
    """GrabCut: limbs drawn through the marks are surely subject, far away from them is surely ground"""
    s = 700 / max(im.shape[:2])
    small = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    sure, wide = np.zeros(small.shape[:2], np.uint8), np.zeros(small.shape[:2], np.uint8)
    P = {k: (np.array(v[:-1]).reshape(-1, 2).mean(0) * s) for k, v in marks.items()}
    W = {k: np.linalg.norm(np.array(v[:2]) - np.array(v[2:4])) * s for k, v in marks.items() if S.kind[k] == "width"}
    t = max(3, int(size_px * s * .02))
    for g, ms in S.groups.items():
        q = [m for m in ms if m in P]
        c = np.array([P[m] for m in q], np.float32)
        if len(c) > 2:
            cv2.fillConvexPoly(wide, cv2.convexHull(c).astype(np.int32), 255)
        for n in S.js.get("lines", []):
            a, b = [x if x in P else None for x in n]
            if a and b:
                cv2.line(sure, P[a].astype(int).tolist(), P[b].astype(int).tolist(), 255, t)
                cv2.line(wide, P[a].astype(int).tolist(), P[b].astype(int).tolist(), 255, t)
    for m, w in W.items():
        cv2.circle(sure, P[m].astype(int).tolist(), int(w * .36), 255, -1)
        cv2.circle(wide, P[m].astype(int).tolist(), int(w * .55), 255, -1)
    r = int(size_px * s * .06) | 1
    wide = cv2.dilate(wide, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    m = np.where(sure > 0, cv2.GC_FGD, np.where(wide > 0, cv2.GC_PR_FGD, cv2.GC_BGD)).astype(np.uint8)
    cv2.grabCut(small, m, None, np.zeros((1, 65)), np.zeros((1, 65)), 6, cv2.GC_INIT_WITH_MASK)
    out = ((m == cv2.GC_FGD) | (m == cv2.GC_PR_FGD)).astype(np.uint8) * 255
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
    out = cv2.morphologyEx(cv2.morphologyEx(out, cv2.MORPH_OPEN, k), cv2.MORPH_CLOSE, k)
    n, lab, st, _ = cv2.connectedComponentsWithStats(out)
    keep = [i for i in range(1, n) if (sure[lab == i] > 0).any()]
    return (cv2.resize(np.isin(lab, keep).astype(np.float32), (im.shape[1], im.shape[0]), interpolation=cv2.INTER_LINEAR) > .5)


def seen(S, names):
    """parts that can be laid over the photo: those with a mark beyond their own joint. A hidden arm would hang anywhere"""
    ok = np.zeros(len(S.nn), bool)
    for m in names:
        i = S.marks.index(m)
        n = S.node[i]
        ok[n] |= bool(S.C[i].any() or S.M[i].any() or S.isw[i])
        n = S.nodes[n][0]
        while n >= 0:
            ok[n], n = True, S.nodes[n][0]
    return ok


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("refs", "marks", "fit", "model", "out"):
        ap.add_argument(k)
    ap.add_argument("--photo", default=""), ap.add_argument("--mask"), ap.add_argument("--own", action="store_true")
    a = ap.parse_args()
    refs, marks, fit = (json.load(open(f, encoding="utf8")) for f in (a.refs, a.marks, a.fit))
    M = Model(a.model).fit()
    S = M.S
    k = fit["size"] / M.measures()["size"]                  # the model in the size of the subject
    W = M.weights().argmax(1)
    os.makedirs(a.out, exist_ok=True)
    all_, mr, mm_ = {}, [], {}
    for r in refs["photos"]:
        if r["name"] not in fit["photos"] or a.photo and r["name"] not in a.photo.split(","):
            continue
        f, im = fit["photos"][r["name"]], picture(a.refs, r)
        if r.get("mirror"):
            im = im[:, ::-1].copy()
        h, w = im.shape[:2]
        q, c, R = np.radians([f["pose"][n] for n in S.qn]), np.array(f["camera"]), np.array(f["turn"])
        c[:3] = 0
        if a.own:
            ph = Photo(S, r, marks["photos"][r["name"]])
            q, c, R, _ = (x[0] for x in settle(ph, M.p * k, q[None], c[None], R[None], 30))
            R, c = rot(c[:3]) @ R, np.r_[np.zeros(3), c[3:]]
        X = M.posed(q) * k
        Z = np.exp(c[5] + c[6])
        X = X @ R.T + [c[3] * np.exp(c[5]), c[4] * np.exp(c[5]), Z]
        xy = S.project(X[None], c[None])[0] * f["half"] + f["mid"]
        tri = M.tri[seen(S, [n for n in marks["photos"][r["name"]]["marks"] if n in S.kind])[W[M.tri]].all(1)]
        body = paint((w, h), xy, X[:, 2], tri, value=np.full(len(tri), 1))
        part = paint((w, h), xy, X[:, 2], tri, value=W[tri[:, 0]] + 1)
        look = paint((w, h), xy, X[:, 2], tri, shade(X, tri, (170, 170, 170)), ground=np.full((h, w, 3), 120, np.uint8))
        mm = os.path.join(a.mask, r["name"] + ".png") if a.mask else ""
        px = fit["size"] * f["half"] * np.exp(-c[5])        # the subject's size in pixels
        mk = {n: v for n, v in marks["photos"][r["name"]]["marks"].items()}
        if r.get("mirror"):
            mk = {n: [w - x if i % 2 == 0 and i < len(v) - 1 else x for i, x in enumerate(v)] for n, v in mk.items()}
        mask = cv2.imread(mm, 0) > 127 if os.path.exists(mm) else subject_mask(im, S, mk, px)
        A, B = outline(body > 0), outline(mask)
        inside = lambda q: (q[:, 0] > 2) & (q[:, 0] < w - 3) & (q[:, 1] > 2) & (q[:, 1] < h - 3)
        A, B = A[inside(A)], B[inside(B)]
        d = cv2.distanceTransform((mask == 0).astype(np.uint8), cv2.DIST_L2, 5) - cv2.distanceTransform((mask > 0).astype(np.uint8), cv2.DIST_L2, 5)
        e = cv2.distanceTransform((body == 0).astype(np.uint8), cv2.DIST_L2, 5) + cv2.distanceTransform((body > 0).astype(np.uint8), cv2.DIST_L2, 5)
        ai, bi = A.astype(int), B.astype(int)
        da, db = d[ai[:, 1], ai[:, 0]] / px * 100, e[bi[:, 1], bi[:, 0]] / px * 100
        n = part[ai[:, 1], ai[:, 0]].astype(int) - 1
        for i in np.unique(n[n >= 0]):
            if (n == i).sum() > 15:
                all_.setdefault(S.nn[i], []).append(float(np.median(da[n == i])))
        both = np.r_[abs(da), db]
        print("%-10s outlines apart: mean %.2f %%, 95 of 100 under %.2f %% of the size" % (r["name"], both.mean(), np.percentile(both, 95)))
        line = im.copy()
        for q_, col in ((B, (60, 60, 255)), (A, (60, 255, 60))):
            for p in q_.astype(int):
                cv2.circle(line, p.tolist(), max(1, round(max(h, w) / 900)), col, -1)
        mix = np.where((body > 0)[..., None], (im * .5 + look * .5).astype(np.uint8), im)
        for t, i in (("line", line), ("mix", mix), ("model", look)):
            cv2.imwrite(os.path.join(a.out, "%s_%s.jpg" % (r["name"], t)), i, [cv2.IMWRITE_JPEG_QUALITY, 90])
        from PIL import Image
        g = [Image.fromarray(cv2.resize(i, None, fx=(z := min(1, 800 / max(h, w))), fy=z, interpolation=cv2.INTER_AREA)[..., ::-1]) for i in (im, np.where((body > 0)[..., None], look, im))]
        g[0].save(os.path.join(a.out, r["name"] + "_blink.gif"), save_all=True, append_images=g[1:], duration=700, loop=0)
        mm_[r["name"]] = dict(size=[w, h], turns={"0": {n: v[:-1] for n, v in mk.items()}}, marks={})
        mr.append(dict(name=r["name"], file=r["name"] + "_model.jpg", view=r.get("view", ""), lens_mm=round(float(18 * np.exp(c[6])), 1)))
    json.dump(dict(subject=refs["subject"], photos=mr), open(os.path.join(a.out, "refs_model.json"), "w"), indent=1)
    json.dump(dict(subject=refs["subject"], photos=mm_), open(os.path.join(a.out, "marks_model.json"), "w"), indent=1)
    print("\nedge of the model against that of the subject, median over the photos, in % of the size (+ sticks out):")
    for n, v in sorted(all_.items(), key=lambda x: -abs(np.median(x[1]))):
        print("  %-12s %+.2f   %s" % (n, np.median(v), " ".join("%+.2f" % x for x in v)))


if __name__ == "__main__":
    main()
