# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""Selecting many things at once: a rectangle, a lasso or a brush stroke.

What is picked depends on the selection filter: points, edges or faces of the
piece being edited, or sketch curves. The rule follows the usual CAD habit:

* rectangle dragged left to right (window): what lies wholly inside;
* rectangle dragged right to left (crossing): what lies inside or touches it;
* lasso: what lies wholly inside the loop;
* brush: what the stroke passes over (within its radius).

Everything here works on screen positions (pixels) and is pure numpy, so it is
tested without Qt. ``to_px(points) -> (xs, ys, in_front)`` is the viewport's
projection; points behind the camera are never picked.
"""
from __future__ import annotations

import numpy as np

KINDS = ("points", "edges", "faces", "curves")
SHAPES = ("rect", "lasso", "brush")
BRUSH_PX = 14.0


def inside(shape: str, geom, xs, ys) -> np.ndarray:
    """Which screen points ``(xs, ys)`` the shape covers."""
    xs = np.asarray(xs, dtype=float)
    ys = np.asarray(ys, dtype=float)
    if shape == "rect":
        x0, y0, x1, y1 = geom
        lo_x, hi_x = min(x0, x1), max(x0, x1)
        lo_y, hi_y = min(y0, y1), max(y0, y1)
        return (xs >= lo_x) & (xs <= hi_x) & (ys >= lo_y) & (ys <= hi_y)
    if shape == "lasso":
        poly = np.asarray(geom, dtype=float)
        if len(poly) < 3:
            return np.zeros(len(xs), dtype=bool)
        res = np.zeros(len(xs), dtype=bool)
        px, py = poly[:, 0], poly[:, 1]
        qx, qy = np.roll(px, -1), np.roll(py, -1)
        for ax, ay, bx, by in zip(px, py, qx, qy):        # even-odd ray casting
            cond = (ay > ys) != (by > ys)
            with np.errstate(divide="ignore", invalid="ignore"):
                xc = ax + (ys - ay) * (bx - ax) / (by - ay)
            res ^= cond & (xs < xc)
        return res
    if shape == "brush":
        path, radius = geom
        path = np.asarray(path, dtype=float)
        if len(path) == 0:
            return np.zeros(len(xs), dtype=bool)
        if len(path) == 1:
            return np.hypot(xs - path[0, 0], ys - path[0, 1]) <= radius
        best = np.full(len(xs), np.inf)
        for (ax, ay), (bx, by) in zip(path[:-1], path[1:]):
            dx, dy = bx - ax, by - ay
            L2 = dx * dx + dy * dy
            t = np.zeros(len(xs)) if L2 < 1e-12 else np.clip(((xs - ax) * dx + (ys - ay) * dy) / L2, 0, 1)
            best = np.minimum(best, np.hypot(xs - (ax + t * dx), ys - (ay + t * dy)))
        return best <= radius
    raise ValueError(shape)


def _segment_hits_rect(ax, ay, bx, by, rect) -> bool:
    """A screen segment crosses the rectangle (for the crossing rule)."""
    x0, y0, x1, y1 = min(rect[0], rect[2]), min(rect[1], rect[3]), max(rect[0], rect[2]), max(rect[1], rect[3])
    t0, t1 = 0.0, 1.0                                     # Liang-Barsky clipping
    dx, dy = bx - ax, by - ay
    for p, q in ((-dx, ax - x0), (dx, x1 - ax), (-dy, ay - y0), (dy, y1 - ay)):
        if abs(p) < 1e-12:
            if q < 0:
                return False
            continue
        r = q / p
        if p < 0:
            t0 = max(t0, r)
        else:
            t1 = min(t1, r)
        if t0 > t1:
            return False
    return True


def crossing(geom) -> bool:
    """A rectangle dragged from right to left selects what it touches."""
    return geom[2] < geom[0]


def pick(kind: str, shape: str, geom, verts, faces=None, to_px=None) -> list:
    """The cage items the shape picks: ``("v", i)``, ``("e", a, b)`` or ``("f", i)``."""
    V = np.asarray(verts, dtype=float)
    if len(V) == 0:
        return []
    xs, ys, front = to_px(V)
    xs, ys, front = np.asarray(xs, float), np.asarray(ys, float), np.asarray(front, bool)
    cover = inside(shape, geom, xs, ys) & front
    cross = shape == "rect" and crossing(geom)
    if kind == "points":
        return [("v", int(i)) for i in np.nonzero(cover)[0]]
    faces = faces or []
    if kind == "faces":
        out = []
        for fi, f in enumerate(faces):
            f = list(f)
            if not all(front[v] for v in f):
                continue
            if shape == "brush":
                cx, cy = xs[f].mean(), ys[f].mean()
                hit = bool(inside(shape, geom, [cx], [cy])[0])     # painted over its middle
            elif cross:
                hit = bool(cover[f].any()) or any(
                    _segment_hits_rect(xs[f[i]], ys[f[i]], xs[f[(i + 1) % len(f)]],
                                       ys[f[(i + 1) % len(f)]], geom) for i in range(len(f)))
            else:
                hit = bool(cover[f].all())
            if hit:
                out.append(("f", fi))
        return out
    if kind == "edges":
        seen, out = set(), []
        for f in faces:
            for i in range(len(f)):
                a, b = int(f[i]), int(f[(i + 1) % len(f)])
                key = (min(a, b), max(a, b))
                if key in seen:
                    continue
                seen.add(key)
                if not (front[a] and front[b]):
                    continue
                if shape == "brush":
                    mx, my = (xs[a] + xs[b]) / 2, (ys[a] + ys[b]) / 2
                    hit = bool(inside(shape, geom, [mx], [my])[0])     # not edges that only touch the stroke
                elif cross:
                    hit = bool(cover[a] or cover[b]) or _segment_hits_rect(xs[a], ys[a], xs[b], ys[b], geom)
                else:
                    hit = bool(cover[a] and cover[b])
                if hit:
                    out.append(("e", key[0], key[1]))
        return out
    raise ValueError(kind)


def pick_curves(shape: str, geom, curves, to_px) -> list:
    """The ids of the sketch curves the shape picks (``curves``: dicts with ``id``, ``pts``)."""
    out = []
    cross = shape == "rect" and crossing(geom)
    for c in curves:
        P = np.asarray(c["pts"], dtype=float)
        if len(P) == 0:
            continue
        xs, ys, front = to_px(P)
        xs, ys, front = np.asarray(xs, float), np.asarray(ys, float), np.asarray(front, bool)
        cover = inside(shape, geom, xs, ys) & front
        if shape == "brush":
            hit = bool(cover.any())
        elif cross:
            hit = bool(cover.any()) or any(
                _segment_hits_rect(xs[i], ys[i], xs[i + 1], ys[i + 1], geom) for i in range(len(P) - 1))
        else:
            hit = bool(cover.all())
        if hit:
            out.append(c["id"])
    return out


def combine(old: list, new: list, mode: str) -> list:
    """Replace, add to or take from a selection, keeping its order."""
    if mode == "add":
        return list(old) + [x for x in new if x not in old]
    if mode == "remove":
        return [x for x in old if x not in new]
    return list(new)
