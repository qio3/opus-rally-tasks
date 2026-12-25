"""Setting marks on photos by somebody who sees pictures but cannot click.

python tools/photofit/marks.py words man                        what every mark means: read this before the first look at a photo
python tools/photofit/marks.py contact refs.json -o contact.jpg     all photos on one sheet; warns when the subject is too small
python tools/photofit/marks.py rough refs.json out/             a whole photo each with a grid of numbers: out/<photo>_0.png
python tools/photofit/marks.py sheet refs.json marks.json out/ --turn 1     enlarged pieces round the places known so far: out/<photo>_1a.png ..
python tools/photofit/marks.py read refs.json marks.json out/ answers.txt   coordinates read off a sheet -> marks.json
python tools/photofit/marks.py show refs.json marks.json out/   the marks drawn back, to be looked at: out/<photo>_marks.jpg
python tools/photofit/marks.py errors marks.json                how far the two turns lie apart

answers.txt: a line with the name of the sheet, then one line for each mark, in the numbers written on that sheet:
    p0_1a
    knee_r 512 340
    calf_r 480 610 560 624        (a width: one outline, the other outline, square to the limb)
    closer wrist_l elbow_l        (what lies nearer to the camera, where it could be mistaken)
Leave out what cannot be seen. Every sheet has its own scale and shift, so the numbers of the second turn cannot be copied from the first.
Turn 0 (rough) only says where to look. marks.json keeps all turns; the fit takes the mean of 1 and 2 and their distance as the error."""
import argparse, json, os, sys, zlib
import cv2
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subject import Subject

SHEET = 1500                                                # longest side of a sheet: larger pictures are made smaller before anybody sees them


def grid(im, x0, y0, scale, step=50):
    """im: piece already enlarged; numbers are those of the sheet"""
    h, w = im.shape[:2]
    over = im.copy()
    for k in range(0, w, step):
        cv2.line(over, (k, 0), (k, h), (255, 255, 255) if k % 100 == 0 else (0, 0, 0), 1)
    for k in range(0, h, step):
        cv2.line(over, (0, k), (w, k), (255, 255, 255) if k % 100 == 0 else (0, 0, 0), 1)
    return cv2.addWeighted(over, .38, im, .62, 0)


def label(sheet, step=100):
    h, w = sheet.shape[:2]
    for y in range(0, h, step):
        for x in range(0, w, step):
            for t, c in ((3, (0, 0, 0)), (1, (0, 255, 255))):
                if y % 200 == 0 or x % 200 == 0:
                    cv2.putText(sheet, "%d,%d" % (x, y), (x + 2, y + 11), cv2.FONT_HERSHEY_SIMPLEX, .36, c, t, cv2.LINE_AA)
    return sheet


def picture(refs, r):
    im = cv2.imread(os.path.join(os.path.dirname(os.path.abspath(refs)), r["file"]))
    if im is None:
        sys.exit("cannot read " + r["file"])
    return im


def write_sheet(im, pieces, name, out, full=SHEET):
    """pieces [(x0, y0, x1, y1)] of the photo side by side; remembers where they lie"""
    cells, at, X, Y, row = [], [], 0, 0, 0
    side = full // 2 if len(pieces) > 1 else full
    n = 2 if len(pieces) > 1 else 1
    H = side * ((len(pieces) + n - 1) // n)
    sheet = np.full((H, side * n, 3), 40, np.uint8)
    used = [0, 0]
    for i, (x0, y0, x1, y1) in enumerate(pieces):
        s = min(side / (x1 - x0), side / (y1 - y0))
        M = np.float32([[s, 0, -x0 * s], [0, s, -y0 * s]])
        w, h = int((x1 - x0) * s), int((y1 - y0) * s)
        p = cv2.warpAffine(im, M, (w, h), flags=cv2.INTER_CUBIC if s > 1 else cv2.INTER_AREA, borderValue=(40, 40, 40))
        X, Y = side * (i % n), side * (i // n)
        sheet[Y:Y + h, X:X + w] = p
        at.append([X, Y, X + w, Y + h, x0, y0, s])
        used = [max(used[0], X + w), max(used[1], Y + h)]
    sheet = grid(sheet[:used[1], :used[0]], 0, 0, 1)
    for X, Y, x1, y1, *_ in at:
        cv2.rectangle(sheet, (X, Y), (x1 - 1, y1 - 1), (0, 200, 255), 2)
    cv2.imwrite(os.path.join(out, name + ".png"), label(sheet))
    json.dump(at, open(os.path.join(out, name + ".json"), "w"))


def known(d):
    """newest place of every mark in photo d, whatever turn"""
    out = {}
    for t in ("0", "1", "2"):
        for k, v in d.get("turns", {}).get(t, {}).items():
            out[k] = np.array(v, float)
    return out


def average(S, d, usual=3.0):
    """turns 1 and 2 -> marks with their error; usual: that of the other photos, for one that was marked only once"""
    a, b, out = d["turns"].get("1", {}), d["turns"].get("2", {}), {}
    for k in list(a) + [k for k in b if k not in a]:
        both = [np.array(t[k], float) for t in (a, b) if k in t]
        m = np.mean(both, 0)
        if len(both) == 1:
            e = 1.5 * d.get("typical", 3.0)
        elif S.kind[k] == "width":
            e = abs(np.linalg.norm(both[0][2:] - both[0][:2]) - np.linalg.norm(both[1][2:] - both[1][:2])) / np.sqrt(2)
        else:
            e = np.linalg.norm(both[0] - both[1]) / 2
        out[k] = m.tolist() + [float(e)]
    e = np.array([v[-1] for v in out.values()])
    if a and b:                                             # two turns can agree by chance: no error under two thirds of the usual one
        d["typical"] = float(np.sqrt(np.mean(np.minimum(e, 4 * np.median(e)) ** 2))) + 1e-6
    elif a:
        d["typical"] = usual
        out = {k: v[:-1] + [1.5 * usual] for k, v in out.items()}
    lo = .67 * d.get("typical", 3.0)
    d["marks"] = {k: v[:-1] + [max(v[-1], lo)] for k, v in out.items()}


def snap(im, v, reach=.10):
    """the two ends of a width moved to the sharpest edge near them, along the line through them"""
    a, b = np.array(v[:2]), np.array(v[2:4])
    d = (b - a) / max(np.linalg.norm(b - a), 1e-6)
    r = max(3.0, reach * np.linalg.norm(b - a))
    g = cv2.GaussianBlur(im, (0, 0), 1.2).astype(np.float32)
    n = np.array([-d[1], d[0]])
    out = []
    for e in (a, b):
        t = np.arange(-r, r + .01, .5)
        q = [cv2.remap(g, (e[0] + t * d[0] + s * n[0]).astype(np.float32)[None], (e[1] + t * d[1] + s * n[1]).astype(np.float32)[None], cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)[0] for s in (-2, 0, 2)]
        k = np.linalg.norm(np.gradient(np.mean(q, 0), axis=0), axis=1) * np.exp(-(t / r) ** 2)
        i = k.argmax()
        out += (e + (t[i] if k[i] > 2.5 * np.median(k) else 0) * d).tolist()
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("do", choices=["words", "contact", "rough", "sheet", "read", "show", "errors"])
    ap.add_argument("files", nargs="+")
    ap.add_argument("-o", default="contact.jpg"), ap.add_argument("--turn", type=int, default=1), ap.add_argument("--photo", default="", help="only these, with commas")
    ap.add_argument("--snap", action="store_true", help="read: move the ends of widths to the sharpest edge near them (plain grounds only)")
    a = ap.parse_args()
    if a.do == "words":
        S = Subject(a.files[0])
        print(S.js["about"])
        for g, ms in S.groups.items():
            print("\n" + g)
            for m in ms:
                print("  %-13s %-8s %s" % (m, S.kind[m], S.words[m]))
        return
    if a.do == "errors":
        for n, d in json.load(open(a.files[0], encoding="utf8"))["photos"].items():
            print("%-10s %2d marks, usual error %.1f pixels; worst: %s" % (n, len(d["marks"]), d.get("typical", 0), ", ".join("%s %.0f" % (k, v[-1]) for k, v in sorted(d["marks"].items(), key=lambda v: -v[1][-1])[:4])))
        return
    refs = json.load(open(a.files[0], encoding="utf8"))
    S = Subject(refs["subject"])
    photos = [r for r in refs["photos"] if not a.photo or r["name"] in a.photo.split(",")]
    if a.do == "contact":
        cells = []
        for r in photos:
            im = picture(a.files[0], r)
            h, w = im.shape[:2]
            if max(h, w) < 700:
                print("%s is small: %d x %d; two pixels are %.1f %% of the subject at best" % (r["name"], w, h, 200 / max(h, w)))
            s = 460 / max(h, w)
            c = np.full((490, 460, 3), 30, np.uint8)
            t = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
            c[:t.shape[0], :t.shape[1]] = t
            cv2.putText(c, "%s  %dx%d  %s" % (r["name"], w, h, r.get("view", "?")), (4, 482), 0, .5, (0, 255, 255), 1, cv2.LINE_AA)
            cells.append(c)
        while len(cells) % 4:
            cells.append(np.zeros_like(cells[0]))
        cv2.imwrite(a.o, np.vstack([np.hstack(cells[i:i + 4]) for i in range(0, len(cells), 4)]))
        return
    out = a.files[-1] if a.do != "read" else a.files[2]
    os.makedirs(out, exist_ok=True)
    if a.do == "rough":
        for r in photos:
            im = picture(a.files[0], r)
            write_sheet(im, [(0, 0, im.shape[1], im.shape[0])], r["name"] + "_0", out, 1000)
        return
    mf = a.files[1]
    marks = json.load(open(mf, encoding="utf8")) if os.path.exists(mf) else {"subject": refs["subject"], "photos": {}}
    if a.do == "sheet":
        for r in photos:
            d, im = marks["photos"][r["name"]], picture(a.files[0], r)
            rng = np.random.default_rng(zlib.crc32(("%s %d" % (r["name"], a.turn)).encode()))
            K, pieces = known({"turns": {"0": d["turns"].get("0", {})}} if a.turn < 3 else d), []
            for g, ms in S.groups.items():
                q = [K[m].reshape(-1, 2) for m in ms if m in K]
                if len(q) < (2 if len(ms) > 2 else 1):
                    continue
                q = np.concatenate(q)
                lo, hi = q.min(0), q.max(0)
                side = max((hi - lo).max() * 1.12, 60) + .10 * max(im.shape[:2])
                side *= rng.uniform(1.0, 1.15)
                c = (lo + hi) / 2 + rng.uniform(-.04, .04, 2) * side
                pieces.append((c[0] - side / 2, c[1] - side / 2, c[0] + side / 2, c[1] + side / 2))
            for k in range(0, len(pieces), 4):
                write_sheet(im, pieces[k:k + 4], "%s_%d%s" % (r["name"], a.turn, "abcdefgh"[k // 4]), out)
            print(r["name"], "sheets:", (len(pieces) + 3) // 4)
    elif a.do == "read":
        at = None
        for line in open(a.files[3], encoding="utf8"):
            t = line.split("#")[0].split()
            if not t:
                continue
            if len(t) == 1:
                sheet = t[0]
                name, turn = sheet.rsplit("_", 1)
                at = json.load(open(os.path.join(out, sheet + ".json")))
                ref = [r for r in refs["photos"] if r["name"] == name][0]
                im = picture(a.files[0], ref)
                d = marks["photos"].setdefault(name, {"size": [im.shape[1], im.shape[0]], "turns": {}})
                T = d["turns"].setdefault(turn[0], {})
                seen = {}
                continue
            if t[0] == "closer":
                d.setdefault("closer", []).append(t[1:3])
                continue
            v = [float(x) for x in t[1:]]
            if t[0] not in S.kind or len(v) != (4 if S.kind[t[0]] == "width" else 2):
                sys.exit("%s: cannot use '%s'" % (sheet, line.strip()))
            q = []
            for x, y in zip(v[::2], v[1::2]):
                c = [c for c in at if c[0] <= x <= c[2] and c[1] <= y <= c[3]]
                if not c:
                    sys.exit("%s: %s lies outside of the pieces" % (sheet, line.strip()))
                X, Y, _, _, x0, y0, s = c[0]
                q += [x0 + (x - X) / s, y0 + (y - Y) / s]
            if a.snap and S.kind[t[0]] == "width" and turn[0] != "0":
                q = snap(im, q)
            if t[0] in seen:                                # the same mark in two pieces of a sheet: their mean
                q = np.mean([q] + [seen[t[0]]], 0).tolist()
            seen[t[0]] = T[t[0]] = q
        P = list(marks["photos"].values())
        P.sort(key=lambda d: "2" not in d["turns"])
        for d in P:
            twice = [x["typical"] for x in P if "2" in x["turns"] and "typical" in x]
            average(S, d, np.median(twice) if twice else 3.0)
        json.dump(marks, open(mf, "w", encoding="utf8"), indent=1)
    elif a.do == "show":
        for r in photos:
            im, d = picture(a.files[0], r), marks["photos"][r["name"]]
            K = {k: np.array(v[:-1]) for k, v in d["marks"].items()} or known(d)
            s = 1300 / max(im.shape[:2])
            im = cv2.resize(im, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
            for k, v in K.items():
                p = (v.reshape(-1, 2) * s).round().astype(int)
                c = (80, 255, 80) if k.endswith("_r") else (80, 160, 255) if k.endswith("_l") else (0, 255, 255)
                if len(p) == 2:
                    cv2.line(im, p[0].tolist(), p[1].tolist(), c, 1, cv2.LINE_AA)
                for x in p:
                    cv2.circle(im, x.tolist(), 3, c, 1, cv2.LINE_AA)
                q = p.max(0) if len(p) == 2 else p[0]
                for t, cc in ((3, (0, 0, 0)), (1, c)):
                    cv2.putText(im, k, (int(q[0]) + 5, int(q[1]) + 4), 0, .38, cc, t, cv2.LINE_AA)
            cv2.imwrite(os.path.join(out, r["name"] + "_marks.jpg"), im)


if __name__ == "__main__":
    main()
