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

import math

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
        have = set(old)
        return list(old) + [x for x in new if x not in have]
    if mode == "remove":
        gone = set(new)
        return [x for x in old if x not in gone]
    return list(new)


class BrushPainter:
    """Paints a selection on the smooth surface: only what is visible under the brush.

    ``skin``: the surface (see :func:`subdiv.ops.build_skin`); ``sx, sy, front``: its
    points on screen; ``ray_at(px, py)``: the view ray through a pixel ``(origin,
    direction)``. Each dab returns the cage faces seen under the disc: every skin triangle
    whose middle lies in the disc is checked with a ray through that middle, and counts
    only if it is the nearest one there (an arm behind the body is not taken)."""

    def __init__(self, skin, sx, sy, front, ray_at, radius: float, through: bool = False) -> None:
        self.skin = skin
        self.through = bool(through)       # Select through: hidden parts are taken too
        self.ray_at = ray_at
        self.r = float(radius)
        tri = np.asarray(skin.tris)
        self.tri = tri
        sx, sy, front = np.asarray(sx, float), np.asarray(sy, float), np.asarray(front, bool)
        self.sx, self.sy = sx, sy
        tx, ty = sx[tri], sy[tri]
        self.cx, self.cy = tx.mean(axis=1), ty.mean(axis=1)
        self.x0, self.x1 = tx.min(axis=1), tx.max(axis=1)
        self.y0, self.y1 = ty.min(axis=1), ty.max(axis=1)
        self.ok = front[tri].all(axis=1)
        self.V = np.asarray(skin.verts, float)
        self.faces: set = set()

    def _nearest(self, cand, px, py):
        """The skin triangle (index) nearest along the ray through (px, py), or None."""
        o, d = self.ray_at(px, py)
        if o is None or d is None or not len(cand):
            return None
        o, d = np.asarray(o, float), np.asarray(d, float)
        a = self.V[self.tri[cand, 0]]
        e1 = self.V[self.tri[cand, 1]] - a
        e2 = self.V[self.tri[cand, 2]] - a
        p = np.cross(d, e2)
        det = np.einsum("ij,ij->i", e1, p)
        good = np.abs(det) > 1e-14
        inv = np.where(good, 1.0 / np.where(good, det, 1.0), 0.0)
        tv = o - a
        u = np.einsum("ij,ij->i", tv, p) * inv
        q = np.cross(tv, e1)
        w = (q @ d) * inv
        t = np.einsum("ij,ij->i", e2, q) * inv
        hit = good & (u >= -1e-7) & (w >= -1e-7) & (u + w <= 1 + 1e-7) & (t > 0)
        if not hit.any():
            return None
        return int(cand[int(np.argmin(np.where(hit, t, np.inf)))])

    def _nearest_many(self, cand, rays, pix):
        """For each ray ``(o, d)`` through pixel ``pix[i]``: the nearest triangle of
        ``cand`` it crosses, or -1. Only the triangles whose screen box holds the pixel
        are tested."""
        T = len(rays)
        out = np.full(T, -1, dtype=np.int64)
        if not len(cand) or not T:
            return out
        P = np.asarray(pix, float)
        x0, x1, y0, y1 = self.x0[cand], self.x1[cand], self.y0[cand], self.y1[cand]
        hold = ((x0[None] <= P[:, :1]) & (x1[None] >= P[:, :1])
                & (y0[None] <= P[:, 1:]) & (y1[None] >= P[:, 1:]))
        ti, ci = np.nonzero(hold)
        if not len(ti):
            return out
        tris = cand[ci]
        A = self.V[self.tri[tris, 0]]
        E1 = self.V[self.tri[tris, 1]] - A
        E2 = self.V[self.tri[tris, 2]] - A
        O = np.asarray([r[0] for r in rays], float)[ti]
        D = np.asarray([r[1] for r in rays], float)[ti]
        p = np.cross(D, E2)
        det = np.einsum("ij,ij->i", E1, p)
        good = np.abs(det) > 1e-14
        inv = np.where(good, 1.0 / np.where(good, det, 1.0), 0.0)
        tv = O - A
        u = np.einsum("ij,ij->i", tv, p) * inv
        q = np.cross(tv, E1)
        w = np.einsum("ij,ij->i", q, D) * inv
        t = np.einsum("ij,ij->i", E2, q) * inv
        hit = good & (u >= -1e-7) & (w >= -1e-7) & (u + w <= 1 + 1e-7) & (t > 0)
        if not hit.any():
            return out
        ti, tris, t = ti[hit], tris[hit], t[hit]
        order = np.lexsort((t, ti))                       # by ray, nearest first
        ti, tris = ti[order], tris[order]
        first = np.ones(len(ti), bool)
        first[1:] = ti[1:] != ti[:-1]
        out[ti[first]] = tris[first]
        return out

    def dab(self, px: float, py: float) -> set:
        """The visible cage faces under the brush at (px, py); also kept in ``faces``."""
        r = self.r
        near = np.nonzero(self.ok & (self.x1 >= px - r) & (self.x0 <= px + r)
                          & (self.y1 >= py - r) & (self.y0 <= py + r))[0]
        if not len(near):
            return set()
        tri_face = np.asarray(self.skin.tri_face)
        inside = near[np.hypot(self.cx[near] - px, self.cy[near] - py) <= r]
        if self.through:                                   # everything under the brush
            out = {int(f) for f in tri_face[inside].tolist()}
            if not out:                                    # a brush smaller than a triangle
                hold = near[(self.x0[near] <= px) & (self.x1[near] >= px)
                            & (self.y0[near] <= py) & (self.y1[near] >= py)]
                out = {int(f) for f in tri_face[hold].tolist()}
            self.faces |= out
            return out
        if len(inside) and self.faces:                    # faces already painted: skip them
            inside = inside[~np.isin(tri_face[inside], list(self.faces))]
        targets = [(float(self.cx[k]), float(self.cy[k]), int(k)) for k in inside.tolist()]
        targets.append((px, py, -1))                       # the centre (brush < a triangle)
        rays, keep, pix = [], [], []
        for qx, qy, k in targets:
            o, d = self.ray_at(qx, qy)
            if o is not None and d is not None:
                rays.append((o, d))
                keep.append(k)
                pix.append((qx, qy))
        best = self._nearest_many(near, rays, pix)
        out = set()
        for k, b in zip(keep, best.tolist()):
            if b >= 0 and (k < 0 or tri_face[b] == tri_face[k]):
                out.add(int(tri_face[b]))
        self.faces |= out
        return out

    def stroke_to(self, last, now) -> set:
        """Dabs every half radius from ``last`` to ``now``."""
        (x0, y0), (x1, y1) = last, now
        n = max(1, int(math.hypot(x1 - x0, y1 - y0) / max(2.0, self.r * 0.5)))
        got = set()
        for i in range(1, n + 1):
            t = i / n
            got |= self.dab(x0 + (x1 - x0) * t, y0 + (y1 - y0) * t)
        return got


def brush_items(kind, cage, painter, centres, radius) -> list:
    """What the painted faces give for the filter: the faces, or their points / edges that
    lie under the stroke (as they sit on the surface)."""
    faces = sorted(painter.faces)
    if kind == "faces":
        return [("f", f) for f in faces]
    path = np.asarray(centres, float).reshape(-1, 2)
    sx, sy = painter.sx, painter.sy

    def under(x, y):
        if not len(path):
            return False
        return bool(np.min(np.hypot(path[:, 0] - x, path[:, 1] - y)) <= radius)
    if kind == "points":
        vs = sorted({v for f in faces for v in cage.faces[f]})
        return [("v", v) for v in vs if under(sx[v], sy[v])]
    if kind == "edges":
        out, seen = [], set()
        curves = painter.skin.curves
        for f in faces:
            fv = cage.faces[f]
            for i in range(len(fv)):
                a, b = int(fv[i]), int(fv[(i + 1) % len(fv)])
                key = (min(a, b), max(a, b))
                if key in seen:
                    continue
                seen.add(key)
                chain = curves.get(key) or [a, b]
                if len(chain) >= 3:
                    m = chain[len(chain) // 2]
                    mx, my = sx[m], sy[m]
                else:
                    mx, my = (sx[a] + sx[b]) / 2, (sy[a] + sy[b]) / 2
                if under(mx, my):
                    out.append(("e", key[0], key[1]))
        return out
    raise ValueError(kind)


def visible_faces(skin, sx, sy, front, depth, cell: float = 3.0, tol: float | None = None):
    """The cage faces of which some part is seen on screen (not hidden behind another part).

    A coarse depth buffer: every skin triangle is laid on a grid of ``cell``-pixel squares
    over its screen box with its nearest depth; a triangle is seen when, at the square of
    its middle, nothing lies clearly in front of it (each triangle is laid with its far
    depth, so neighbours on a slope do not hide each other). ``depth``: distance of each skin point
    along the view."""
    tri = np.asarray(skin.tris)
    sx, sy = np.asarray(sx, float), np.asarray(sy, float)
    depth = np.asarray(depth, float)
    ok = np.asarray(front, bool)[tri].all(axis=1)
    tri, tri_face = tri[ok], np.asarray(skin.tri_face)[ok]
    if not len(tri):
        return set()
    tx, ty, tz = sx[tri], sy[tri], depth[tri]
    zmin = tz.min(axis=1)
    zmax = tz.max(axis=1)        # what a triangle hides is laid with its far depth: the same
    if tol is None:              # surface never hides itself on a slope, a real front does
        span = float(depth.max() - depth.min()) if len(depth) else 1.0
        tol = 0.004 * max(span, 1e-9)
    gx0 = np.floor(tx.min(axis=1) / cell).astype(np.int64)
    gx1 = np.floor(tx.max(axis=1) / cell).astype(np.int64)
    gy0 = np.floor(ty.min(axis=1) / cell).astype(np.int64)
    gy1 = np.floor(ty.max(axis=1) / cell).astype(np.int64)
    ox, oy = int(gx0.min()), int(gy0.min())
    W = int(gx1.max()) - ox + 1
    H = int(gy1.max()) - oy + 1
    if W * H > 4_000_000:                              # far too zoomed: give up the test
        return set(int(f) for f in tri_face)
    zbuf = np.full(W * H, np.inf)
    nx = np.minimum(gx1 - gx0 + 1, 40)
    ny = np.minimum(gy1 - gy0 + 1, 40)
    for dy in range(int(ny.max())):                    # splat each triangle on its squares
        for dx in range(int(nx.max())):
            m = (dx < nx) & (dy < ny)
            if not m.any():
                continue
            ix = gx0[m] + dx - ox
            iy = gy0[m] + dy - oy
            np.minimum.at(zbuf, iy * W + ix, zmax[m])
    cx = np.floor(tx.mean(axis=1) / cell).astype(np.int64) - ox
    cy = np.floor(ty.mean(axis=1) / cell).astype(np.int64) - oy
    seen = zmin <= zbuf[cy * W + cx] + tol
    return set(int(f) for f in np.unique(tri_face[seen]))


def keep_visible(items, cage, seen: set) -> list:
    """Only the items that belong to a face seen on screen."""
    if not items:
        return items
    vfaces = [cage.faces[f] for f in seen]
    verts = {v for f in vfaces for v in f}
    edges = set()
    for f in vfaces:
        for i in range(len(f)):
            a, b = int(f[i]), int(f[(i + 1) % len(f)])
            edges.add((min(a, b), max(a, b)))
    out = []
    for it in items:
        if it[0] == "f" and it[1] in seen:
            out.append(it)
        elif it[0] == "v" and it[1] in verts:
            out.append(it)
        elif it[0] == "e" and (min(it[1], it[2]), max(it[1], it[2])) in edges:
            out.append(it)
    return out
