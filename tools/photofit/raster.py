"""A mesh as a picture without any engine: triangles from far to near, one flat colour each. Pixels: x to the right, y down."""
import cv2
import numpy as np


def paint(size, xy, z, tri, colour=None, value=None, ground=None):
    """size (w, h); xy [N, 2] pixels, z [N] distance, tri [T, 3]; colour [T, 3] or value [T] (numbers of parts) -> picture, or picture of the numbers (0 = nothing)"""
    w, h = size
    t = tri[(z[tri] > .05).all(1)]
    keep = (z[tri] > .05).all(1)
    p = xy[t]
    inside = (p[..., 0].max(1) > 0) & (p[..., 0].min(1) < w) & (p[..., 1].max(1) > 0) & (p[..., 1].min(1) < h)
    order = np.argsort(-z[t].mean(1)[inside])
    p = np.round(np.clip(p[inside][order], -4e4, 4e4) * 16).astype(np.int32)
    if value is None:
        im = np.zeros((h, w, 3), np.uint8) if ground is None else ground.copy()
        c = colour[keep][inside][order]
        for q, k in zip(p, c.tolist()):
            cv2.fillConvexPoly(im, q, k, cv2.LINE_8, 4)
    else:
        im = np.zeros((h, w), np.uint16)
        for q, k in zip(p, value[keep][inside][order].tolist()):
            cv2.fillConvexPoly(im, q, k, cv2.LINE_8, 4)
    return im


def shade(X, tri, base=(150, 150, 150), light=(.4, -.8, -.6)):
    """colour of every triangle from points X in the frame of the camera (y down, z away)"""
    n = np.cross(X[tri[:, 1]] - X[tri[:, 0]], X[tri[:, 2]] - X[tri[:, 0]])
    n /= np.linalg.norm(n, axis=1, keepdims=True) + 1e-12
    n *= -np.sign((n * X[tri[:, 0]]).sum(1, keepdims=True))
    l = np.array(light) / np.linalg.norm(light)
    k = .38 + .62 * np.maximum(n @ l, 0) + .12 * np.maximum(n @ (-l * [1, 0, 0]), 0)
    b = np.atleast_2d(base)
    return np.clip(b * k[:, None], 0, 255)


def outline(mask):
    c, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    return np.concatenate([q[:, 0] for q in c if len(q) > 30]).astype(float) if c else np.zeros((0, 2))
