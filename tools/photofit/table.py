"""python tools/photofit/table.py fit.json model_fit.json [-o table.md] [--scale size|best]
Photos against the model, every measure of the subject, the worst first.

fit.json from fit.py; model_fit.json from model.py, or from fit.py again on marked pictures of the model (safest: the same eyes put the marks on both, what they do wrong they do wrong twice).
Everything is counted for the same size. --scale size: both have the size of the subject (a man of 1.80 m). --scale best: the one factor that brings most measures together, for a thing whose size is hard to mark (a hand: where does the wrist begin?). Default: what the subject says.

photos    mean of all photos, +- how well they know it (one standard error). Against model.py this holds what the eye does wrong every time as well ("eye" in the subject, found out in proof/): it is the reason to mark pictures of the model too, there it falls away
spread    how far single photos lie apart: different people, clothes, wrong marks
table     the value out of tables, only to compare; "tables" in the verdict means the photos say nothing and the number is the table's
OFF       the model lies further from the photos than twice the uncertainty and than the spread
doubtful  between once and twice the uncertainty: likely off, not proven
fits      within the uncertainty, and the photos know the measure to 6 % or better
too weak  within the uncertainty, but that is more than 6 %: no proof that it is right. More photos, other views, both turns of marks"""
import argparse, json, os, re, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from subject import Subject


def best_scale(photo, model):
    """factor for the photos' measures; both {name: value}, photo also with its relative uncertainty"""
    k = [(np.log(model[n] / v), 1 / max(u, .01) ** 2) for n, (v, u) in photo.items() if model.get(n)]
    k.sort()
    w = np.cumsum([b for _, b in k])
    return float(np.exp(k[int(np.searchsorted(w, w[-1] / 2))][0]))


def compare(fit, model, scale=None):
    S = Subject(fit["subject"])
    if "photos" in model:                                   # the model was marked on pictures
        model = dict(size=model["size"], measures={n: m["value"] if m["tables"] < .5 and not m.get("posture") else None for n, m in model["measures"].items()}, unc={n: m["unc"] for n, m in model["measures"].items() if m["value"]})
    scale = scale or S.js.get("scale", "size")
    M = fit["measures"]
    if scale == "best":
        k = best_scale({n: (m["value"], m["unc"] / m["value"]) for n, m in M.items() if m["value"] and m["tables"] < .5 and not m.get("posture")}, model["measures"])
    else:
        k = model["size"] / fit["size"]
    rows = []
    for n in list(S.measures) + list(S.postures):
        m, v = M.get(n, {}), model["measures"].get(n)
        post = n in S.postures
        t = None if post else float(S.value(S.measures[n], S.p0)) * k * fit["size"] / S.size["value"]
        r = dict(name=n, table=t, model=v, photos=None, unc=None, spread=None, n=m.get("n", 0))
        if m.get("value") is None or m["tables"] >= .5:
            r["verdict"] = "not measured: photos say nothing" + (", tables" if t else "")
            r["off"] = 0 if v is None or not t else (v / t - 1) * 100
        else:
            u = np.hypot(m["unc"], model.get("unc", {}).get(n, 0) / k)
            if not model.get("unc") and post:
                u = np.hypot(u, fit["size"] * S.js.get("eye", {}).get(n, .004))
            elif not model.get("unc"):                       # eyes on one side, points of a rig on the other: what eyes put wrong every time stays in
                eye = S.js.get("eye", {})
                section = all(j in S.sections for j in range(len(S.pn)) if re.search(r"\b" + S.pn[j] + r"\b", S.measures[n]))
                u = np.hypot(u, abs(m["value"]) * eye.get(n, eye.get("widths", .05) if section else eye.get("lengths", .05)))
            r.update(photos=m["value"] * k, unc=u * k, spread=(m["spread"] or 0) * k)
            if v is None:
                r["verdict"], r["off"] = "a posture: measure the model in its own pose (model.py)" if post else "not measured on the model", 0
            else:
                d = v - r["photos"]
                whole = r["photos"] if not post else model["size"]
                r["off"] = 100 * d / whole
                r["verdict"] = "OFF" if abs(d) > 2 * r["unc"] and abs(d) > r["spread"] else "doubtful" if abs(d) > r["unc"] else "fits" if r["unc"] < .06 * abs(whole) else "too weak"
        rows.append(r)
    order = {"OFF": 0, "doubtful": 1, "too weak": 2, "fits": 3}
    rows.sort(key=lambda r: (order.get(r["verdict"], 4), -abs(r["off"])))
    return rows, k, scale


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("fit"), ap.add_argument("model"), ap.add_argument("-o"), ap.add_argument("--scale", choices=["size", "best"])
    a = ap.parse_args()
    fit, model = json.load(open(a.fit)), json.load(open(a.model))
    rows, k, scale = compare(fit, model, a.scale)
    mm = lambda v: "" if v is None else "%.0f" % (1000 * v)
    out = ["%d photos, millimetres at the size of the model (%.0f mm)%s" % (len(fit["photos"]), 1000 * model["size"], "" if scale == "size" else "; sizes brought together by the measures themselves"), "",
           "| measure | photos | +- | spread | n | table | model | off | |", "|---|---|---|---|---|---|---|---|---|"]
    for r in rows:
        out.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (r["name"], mm(r["photos"]), mm(r["unc"]), mm(r["spread"]), r["n"] or "", mm(r["table"]), mm(r["model"]), "%+.1f %%" % r["off"] if r["model"] is not None and (r["photos"] is not None or r["table"]) else "", r["verdict"]))
    text = "\n".join(out)
    print(text)
    if a.o:
        open(a.o, "w", encoding="utf8").write(text + "\n")
