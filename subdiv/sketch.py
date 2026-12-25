"""Sketch curves for SubD: plain 3D polylines drawn on a working plane.

A curve is a JSON-safe dict saved in the document:

    {"id": 3, "name": "Polyline 3", "kind": "poly",
     "view": "top", "offset": 0.0,           # the working plane it was drawn on
     "pts": [[x, y, z], ...],                # world points, metres (straight segments)
     "closed": False}

Round shapes (circle, arc) are stored already cut into small straight segments: SubD
modelling only ever wants straight segments. This module is pure (numpy only).

Working planes (world axes: X forward, Y sideways, Z up):

    top    X-Y plane at z = offset      (u = X, v = Y, normal Z)
    side   X-Z plane at y = offset      (u = X, v = Z, normal Y)
    front  Y-Z plane at x = offset      (u = Y, v = Z, normal X)
"""
from __future__ import annotations

import math

import numpy as np

PLANES = ("top", "side", "front")
_AXES = {"top": (0, 1, 2), "side": (0, 2, 1), "front": (1, 2, 0)}      # u, v, normal (world indices)
KINDS = ("poly", "rect", "circle", "circle3", "arc3")


def plane_axes(view):
    return _AXES.get(view, _AXES["top"])


def view_of_points(pts, view="top", flat=0.05) -> str:
    """The sketch plane a curve lies in: its own ``view`` when it is flat across that
    plane, otherwise the Top, Side or Front plane it is flattest across (a curve taken
    from a SubD piece, drawn in 3D)."""
    P = np.asarray(pts, dtype=float).reshape(-1, 3)
    if len(P) < 2:
        return view
    ext = P.max(axis=0) - P.min(axis=0)
    size = float(ext.max()) or 1.0
    if ext[plane_axes(view)[2]] <= flat * size:
        return view
    k = int(np.argmin(ext))
    return {2: "top", 1: "side", 0: "front"}[k]


def plane_origin(view, offset) -> np.ndarray:
    o = np.zeros(3)
    o[plane_axes(view)[2]] = float(offset)
    return o


def plane_normal(view) -> np.ndarray:
    n = np.zeros(3)
    n[plane_axes(view)[2]] = 1.0
    return n


def to_world(view, offset, uv) -> np.ndarray:
    """2D points (u, v) on the plane -> world points, shape (N, 3)."""
    uv = np.atleast_2d(np.asarray(uv, dtype=float))
    iu, iv, inn = plane_axes(view)
    out = np.zeros((len(uv), 3))
    out[:, iu], out[:, iv], out[:, inn] = uv[:, 0], uv[:, 1], float(offset)
    return out


def to_plane(view, pts) -> np.ndarray:
    """World points -> (u, v) on the plane, shape (N, 2)."""
    pts = np.atleast_2d(np.asarray(pts, dtype=float))
    iu, iv, _ = plane_axes(view)
    return pts[:, [iu, iv]]


# ---- shapes (all in the plane's (u, v) coordinates) -----------------------------------
def rect_pts(a, b) -> np.ndarray:
    (u0, v0), (u1, v1) = a, b
    return np.array([(u0, v0), (u1, v0), (u1, v1), (u0, v1)], dtype=float)


def circle_pts(centre, radius, n=48) -> np.ndarray:
    n = max(6, int(n))
    t = 2.0 * math.pi * np.arange(n) / n
    cu, cv = centre
    return np.stack([cu + radius * np.cos(t), cv + radius * np.sin(t)], axis=1)


def circle_from_3(p1, p2, p3):
    """Centre and radius of the circle through three points, or ``None`` if they line up."""
    ax, ay = p1
    bx, by = p2
    cx, cy = p3
    d = 2.0 * (ax * (by - cy) + bx * (cy - ay) + cx * (ay - by))
    if abs(d) < 1e-12:
        return None
    a2, b2, c2 = ax * ax + ay * ay, bx * bx + by * by, cx * cx + cy * cy
    ux = (a2 * (by - cy) + b2 * (cy - ay) + c2 * (ay - by)) / d
    uy = (a2 * (cx - bx) + b2 * (ax - cx) + c2 * (bx - ax)) / d
    return (ux, uy), math.hypot(ax - ux, ay - uy)


def arc_pts(p1, p2, p3, step_deg=7.5) -> np.ndarray | None:
    """Points of the arc from ``p1`` through ``p2`` to ``p3`` (straight segments of at
    most ``step_deg`` degrees); ``None`` when the three points line up."""
    hit = circle_from_3(p1, p2, p3)
    if hit is None:
        return None
    (cu, cv), r = hit
    a1 = math.atan2(p1[1] - cv, p1[0] - cu)
    a2 = math.atan2(p2[1] - cv, p2[0] - cu)
    a3 = math.atan2(p3[1] - cv, p3[0] - cu)
    ccw = (a2 - a1) % (2 * math.pi) < (a3 - a1) % (2 * math.pi)       # p2 lies on the ccw way
    span = (a3 - a1) % (2 * math.pi) if ccw else -((a1 - a3) % (2 * math.pi))
    n = max(2, int(math.ceil(abs(math.degrees(span)) / max(0.5, step_deg))) + 1)
    t = a1 + span * np.linspace(0.0, 1.0, n)
    pts = np.stack([cu + r * np.cos(t), cv + r * np.sin(t)], axis=1)
    pts[0], pts[-1] = p1, p3                                           # exact ends
    return pts


# ---- curves ---------------------------------------------------------------------------
def new_curve(cid, kind, view, offset, pts3, closed, name=None):
    return {"id": int(cid), "name": name or f"{kind} {cid}", "kind": kind, "view": view,
            "offset": float(offset), "pts": [[float(c) for c in p] for p in pts3],
            "closed": bool(closed)}


def next_id(curves) -> int:
    return 1 + max((int(c.get("id", 0)) for c in curves), default=0)


def segments(curve):
    """The curve's straight segments as pairs of world points."""
    p = curve["pts"]
    n = len(p)
    out = [(p[i], p[i + 1]) for i in range(n - 1)]
    if curve.get("closed") and n > 2:
        out.append((p[-1], p[0]))
    return out


def snap_point(world, candidates, pixel_of, mouse, tol=10.0):
    """The candidate world point nearest to the mouse on screen (within ``tol`` pixels),
    or ``None``. ``pixel_of(points)`` maps world points to ``(px, py, in_front)``."""
    if len(candidates) == 0:
        return None
    pts = np.asarray(candidates, dtype=float)
    px, py, front = pixel_of(pts)
    d = np.hypot(np.asarray(px) - mouse[0], np.asarray(py) - mouse[1])
    d = np.where(np.asarray(front), d, np.inf)
    i = int(np.argmin(d))
    return pts[i] if d[i] <= tol else None


def ortho(last_uv, uv):
    """Constrain ``uv`` to the horizontal or vertical line through ``last_uv``."""
    du, dv = uv[0] - last_uv[0], uv[1] - last_uv[1]
    return (uv[0], last_uv[1]) if abs(du) >= abs(dv) else (last_uv[0], uv[1])


# ---- more shapes ----------------------------------------------------------------------
def ellipse_pts(a, b, n=48) -> np.ndarray:
    """Ellipse inscribed in the box with opposite corners ``a`` and ``b`` (2D)."""
    cx, cy = (a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0
    rx, ry = abs(b[0] - a[0]) / 2.0, abs(b[1] - a[1]) / 2.0
    t = np.linspace(0.0, 2 * math.pi, int(n), endpoint=False)
    return np.column_stack([cx + rx * np.cos(t), cy + ry * np.sin(t)])


def polygon_pts(centre, vertex, sides) -> np.ndarray:
    """Regular polygon: ``centre`` and one ``vertex`` (2D); the vertex is the first corner."""
    cx, cy = centre
    r = math.hypot(vertex[0] - cx, vertex[1] - cy)
    a0 = math.atan2(vertex[1] - cy, vertex[0] - cx)
    t = a0 + np.arange(int(sides)) * 2 * math.pi / int(sides)
    return np.column_stack([cx + r * np.cos(t), cy + r * np.sin(t)])


def spline_pts(ctrl, per_span=8, closed=False) -> np.ndarray:
    """Centripetal Catmull-Rom curve through the control points, cut into straight
    segments (``per_span`` per span). Works in 2D or 3D."""
    P = np.asarray(ctrl, dtype=float)
    n = len(P)
    if n < 3:
        return P.copy()
    if closed:
        ext = np.vstack([P[-1:], P, P[:2]])
        spans = n
    else:
        ext = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
        spans = n - 1
    out = []
    for i in range(spans):
        p0, p1, p2, p3 = ext[i], ext[i + 1], ext[i + 2], ext[i + 3]
        t0 = 0.0
        t1 = t0 + max(np.linalg.norm(p1 - p0), 1e-9) ** 0.5
        t2 = t1 + max(np.linalg.norm(p2 - p1), 1e-9) ** 0.5
        t3 = t2 + max(np.linalg.norm(p3 - p2), 1e-9) ** 0.5
        for k in range(int(per_span)):
            t = t1 + (t2 - t1) * k / int(per_span)
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    if not closed:
        out.append(P[-1])
    return np.array(out)


# ---- editing curves --------------------------------------------------------------------
def length_of(pts, closed=False) -> float:
    P = np.asarray(pts, dtype=float)
    if closed and len(P) > 2:
        P = np.vstack([P, P[:1]])
    return float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))


def resample(pts, n, closed=False) -> np.ndarray:
    """``n`` points evenly spaced along the curve (ends kept when open)."""
    P = np.asarray(pts, dtype=float)
    n = int(n)
    Q = np.vstack([P, P[:1]]) if closed and len(P) > 2 else P
    seg = np.linalg.norm(np.diff(Q, axis=0), axis=1)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    total = cum[-1]
    if total < 1e-12 or n < 2:
        return P.copy()
    s = np.linspace(0.0, total, n, endpoint=not (closed and len(P) > 2))
    return np.column_stack([np.interp(s, cum, Q[:, k]) for k in range(Q.shape[1])])


def area2d(p) -> float:
    p = np.asarray(p, dtype=float)
    x, y = p[:, 0], p[:, 1]
    return 0.5 * float(np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y))


def offset2d(p, d, closed) -> np.ndarray:
    """Parallel curve at distance ``d``: outward for a closed shape, to the left of the
    walking direction for an open one (negative: the other side)."""
    p = np.asarray(p, dtype=float)
    n = len(p)
    if n < 2:
        return p.copy()
    if closed and area2d(p) > 0:
        d = -d                             # a counter-clockwise shape: outward is to the right
    elif not closed:
        d = d
    # left normals of each segment
    nxt = np.roll(p, -1, axis=0)
    seg = nxt - p
    ln = np.linalg.norm(seg, axis=1)
    ln[ln < 1e-12] = 1.0
    nl = np.column_stack([-seg[:, 1], seg[:, 0]]) / ln[:, None]
    # for a closed counter-clockwise shape the left normal points inward; d was flipped above
    out = np.zeros_like(p)
    for i in range(n):
        if closed:
            n0, n1 = nl[i - 1], nl[i]
        elif i == 0:
            n0 = n1 = nl[0]
        elif i == n - 1:
            n0 = n1 = nl[n - 2]
        else:
            n0, n1 = nl[i - 1], nl[i]
        dot = float(n0 @ n1)
        k = 1.0 / max(1.0 + dot, 0.25)     # miter, limited
        out[i] = p[i] + d * k * (n0 + n1)
    return out


def _unit2(v):
    n = math.hypot(v[0], v[1])
    return (v[0] / n, v[1] / n) if n > 1e-12 else (0.0, 0.0)


def round_corners(p, idx, r, nseg=6, chamfer=False, closed=False):
    """Fillet (or chamfer) the vertices ``idx`` of the 2D polyline ``p`` with radius
    (or distance) ``r``. Returns the new point list."""
    pts = [tuple(map(float, q)) for q in p]
    n = len(pts)
    for i in sorted(set(idx), reverse=True):
        if not closed and (i <= 0 or i >= n - 1):
            continue
        a, b, c = pts[(i - 1) % len(pts)], pts[i], pts[(i + 1) % len(pts)]
        u1 = _unit2((a[0] - b[0], a[1] - b[1]))
        u2 = _unit2((c[0] - b[0], c[1] - b[1]))
        cosv = max(-1.0, min(1.0, u1[0] * u2[0] + u1[1] * u2[1]))
        th = math.acos(cosv)
        if th < 1e-3 or th > math.pi - 1e-3:
            continue
        la, lc = math.hypot(a[0] - b[0], a[1] - b[1]), math.hypot(c[0] - b[0], c[1] - b[1])
        t = r if chamfer else r / math.tan(th / 2)
        t = min(t, 0.5 * la, 0.5 * lc)
        t1 = (b[0] + u1[0] * t, b[1] + u1[1] * t)
        t2 = (b[0] + u2[0] * t, b[1] + u2[1] * t)
        if chamfer:
            new = [t1, t2]
        else:
            rr = t * math.tan(th / 2)
            bis = _unit2((u1[0] + u2[0], u1[1] + u2[1]))
            cen = (b[0] + bis[0] * rr / math.sin(th / 2), b[1] + bis[1] * rr / math.sin(th / 2))
            a1 = math.atan2(t1[1] - cen[1], t1[0] - cen[0])
            a2 = math.atan2(t2[1] - cen[1], t2[0] - cen[0])
            sw = (a2 - a1 + math.pi) % (2 * math.pi) - math.pi
            new = [(cen[0] + rr * math.cos(a1 + sw * k / nseg), cen[1] + rr * math.sin(a1 + sw * k / nseg))
                   for k in range(nseg + 1)]
        pts[i:i + 1] = new
    return np.array(pts)


def sharp_corners(p, closed, min_turn_deg=20.0):
    """Indices of the vertices where the polyline turns by more than ``min_turn_deg``."""
    p = np.asarray(p, dtype=float)
    n = len(p)
    out = []
    for i in range(n):
        if not closed and (i == 0 or i == n - 1):
            continue
        a, b, c = p[i - 1], p[i], p[(i + 1) % n]
        v1, v2 = b - a, c - b
        l1, l2 = np.linalg.norm(v1), np.linalg.norm(v2)
        if l1 < 1e-12 or l2 < 1e-12:
            continue
        cosv = float(v1 @ v2) / (l1 * l2)
        if math.degrees(math.acos(max(-1.0, min(1.0, cosv)))) > min_turn_deg:
            out.append(i)
    return out


def mirror_pts(pts, axis) -> np.ndarray:
    """Reflect world points through the plane where world coordinate ``axis`` (0, 1, 2)
    is zero."""
    P = np.array(pts, dtype=float)
    P[:, int(axis)] *= -1.0
    return P


def mirror_about(pts, point, normal) -> np.ndarray:
    """Reflect world points through the plane through ``point`` with ``normal``."""
    P = np.array(pts, dtype=float)
    n = np.asarray(normal, dtype=float)
    n = n / (np.linalg.norm(n) or 1.0)
    d = (P - np.asarray(point, dtype=float)) @ n
    return P - 2.0 * np.outer(d, n)


def rotate_about_line(pts, point, direction, angle_deg) -> np.ndarray:
    """Rotate world points about the line through ``point`` along ``direction``."""
    a = math.radians(angle_deg)
    k = np.asarray(direction, dtype=float)
    k = k / (np.linalg.norm(k) or 1.0)
    P = np.array(pts, dtype=float) - np.asarray(point, dtype=float)
    c, s = math.cos(a), math.sin(a)
    R = P * c + np.cross(k, P) * s + np.outer(P @ k, k) * (1.0 - c)
    return R + np.asarray(point, dtype=float)


def revolve_rings_about(pts, point, direction, angle=360.0, segments=12):
    """Copies of the curve turned about any line: (rings, path_closed)."""
    full = abs(angle) >= 359.999
    n = int(segments) if full else int(segments) + 1
    rings = [rotate_about_line(pts, point, direction, angle * k / int(segments))
             for k in range(n)]
    return rings, full


def project_pts(pts, view, offset) -> np.ndarray:
    P = np.array(pts, dtype=float)
    P[:, plane_axes(view)[2]] = float(offset)
    return P


def _split_vertices(P, closed, idx):
    """Cut the polyline at the vertices ``idx``; returns the pieces (arrays)."""
    n = len(P)
    idx = sorted(i for i in set(idx) if 0 <= i < n)
    if closed:
        if not idx:
            return [P]
        idx = idx + [idx[0] + n]
        ext = np.vstack([P, P])
        return [ext[a:b + 1] for a, b in zip(idx, idx[1:]) if b > a]
    idx = [i for i in idx if 0 < i < n - 1]
    cuts = [0] + idx + [n - 1]
    return [P[a:b + 1] for a, b in zip(cuts, cuts[1:])]


def cut_at_vertices(pts, closed, idx):
    return _split_vertices(np.asarray(pts, dtype=float), closed, idx)


def _insert(P, closed, hits):
    """Insert points on segments. ``hits``: list of (segment, t). Returns the new array
    and the indices of the inserted points."""
    n = len(P)
    by = {}
    for s, t in hits:
        by.setdefault(s, []).append(t)
    out, new_idx = [], []
    for i in range(n):
        out.append(P[i])
        for t in sorted(by.get(i, [])):
            if 1e-9 < t < 1 - 1e-9:
                q = P[i] + (P[(i + 1) % n] - P[i]) * t
                new_idx.append(len(out))
                out.append(q)
    return np.array(out), new_idx


def cut_at_plane(pts, closed, axis, value):
    """Cut the polyline where world coordinate ``axis`` equals ``value``."""
    P = np.asarray(pts, dtype=float)
    n = len(P)
    last = n if closed else n - 1
    hits, exact = [], []
    for i in range(last):
        a, b = P[i, axis] - value, P[(i + 1) % n, axis] - value
        if abs(a) < 1e-9:
            exact.append(i)
        elif a * b < 0:
            hits.append((i, a / (a - b)))
    Q, ins = _insert(P, closed, hits)
    shift = [sum(1 for j in ins if j <= e + k) for k, e in enumerate(exact)]
    exact2 = [e + sum(1 for s, _t in hits if s < e) for e in exact]
    return _split_vertices(Q, closed, ins + exact2)


def seg_intersect2d(a, b, c, d):
    """Intersection of segments ab and cd (2D): (t, u) or None."""
    r, s = b - a, d - c
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-12:
        return None
    q = c - a
    t = (q[0] * s[1] - q[1] * s[0]) / den
    u = (q[0] * r[1] - q[1] * r[0]) / den
    if -1e-9 <= t <= 1 + 1e-9 and -1e-9 <= u <= 1 + 1e-9:
        return t, u
    return None


def crossings(A, closedA, B, closedB, view):
    """Where two curves (world points on the same plane) cross: hits as
    (segment, t) lists for A and for B."""
    A, B = np.asarray(A, dtype=float), np.asarray(B, dtype=float)
    a2, b2 = to_plane(view, A), to_plane(view, B)
    na, nb = len(A), len(B)
    la = na if closedA else na - 1
    lb = nb if closedB else nb - 1
    ha, hb = [], []
    for i in range(la):
        for j in range(lb):
            h = seg_intersect2d(a2[i], a2[(i + 1) % na], b2[j], b2[(j + 1) % nb])
            if h is not None:
                ha.append((i, h[0]))
                hb.append((j, h[1]))
    return ha, hb


def split_at_hits(P, closed, hits):
    """Cut the polyline ``P`` at the given (segment, t) hits."""
    Q, ins = _insert(np.asarray(P, dtype=float), closed, hits)
    return _split_vertices(Q, closed, ins)


def cut_at_intersections(A, closedA, B, closedB, view):
    ha, hb = crossings(A, closedA, B, closedB, view)
    return split_at_hits(A, closedA, ha), split_at_hits(B, closedB, hb)


def weld_chain(curves, sel_id, tol):
    """Join the selected open curve to every open curve whose end lies within ``tol`` of
    one of its ends, then close it when its two ends meet. Returns (points, closed, used
    ids) or None when nothing could be joined."""
    by = {c["id"]: c for c in curves}
    cur = np.array(by[sel_id]["pts"], dtype=float)
    used = [sel_id]
    changed = True
    while changed:
        changed = False
        for c in curves:
            if c["id"] in used or c.get("closed"):
                continue
            q = np.array(c["pts"], dtype=float)
            for qq in (q, q[::-1]):
                if np.linalg.norm(cur[-1] - qq[0]) <= tol:
                    cur = np.vstack([cur, qq[1:]])
                elif np.linalg.norm(cur[0] - qq[-1]) <= tol:
                    cur = np.vstack([qq[:-1], cur])
                else:
                    continue
                used.append(c["id"])
                changed = True
                break
            if changed:
                break
    closed = len(cur) > 2 and np.linalg.norm(cur[0] - cur[-1]) <= tol
    if closed:
        cur = cur[:-1]
    # drop consecutive duplicates
    keep = [0] + [i for i in range(1, len(cur)) if np.linalg.norm(cur[i] - cur[i - 1]) > 1e-9]
    cur = cur[keep]
    if len(used) == 1 and not closed and len(cur) == len(by[sel_id]["pts"]):
        return None
    return cur, closed, used


# ---- from a curve to a SubD cage ------------------------------------------------------
_HAND = {"top": 1.0, "side": -1.0, "front": 1.0}      # sign of (u x v) . normal


def _clean(P, closed):
    keep = [0]
    for i in range(1, len(P)):
        if np.linalg.norm(P[i] - P[keep[-1]]) > 1e-9:
            keep.append(i)
    P = P[keep]
    if closed and len(P) > 2 and np.linalg.norm(P[0] - P[-1]) <= 1e-9:
        P = P[:-1]
    return P


def _fan(ring, centre, flip):
    """Quad cap (centre + two edges per quad) for an even ring, else one polygon."""
    n = len(ring)
    if n % 2 == 0 and n >= 4:
        faces = [(centre, ring[2 * i], ring[2 * i + 1], ring[(2 * i + 2) % n]) for i in range(n // 2)]
    else:
        faces = [tuple(ring)]
    return [tuple(reversed(f)) if flip else f for f in faces]


def cage_from_curve(pts, closed, view, distance, segments=1, caps=True, direction=None,
                    both=False, scale_end=1.0):
    """Vertices and faces of a SubD cage made from a sketch curve.

    ``distance == 0``: a flat cap (closed curve) lying on the plane.
    Otherwise the curve is extruded by ``distance`` along ``direction`` (a world vector;
    default: the plane's normal), on both sides when ``both``, narrowing to ``scale_end``
    of its size at the far end. A closed curve gives a band of quads, closed at both ends
    with ``caps``; an open curve gives a strip.
    """
    P = _clean(np.asarray(pts, dtype=float), closed)
    n = len(P)
    iu, iv, inn = plane_axes(view)
    N = np.zeros(3)
    N[inn] = 1.0
    seg = max(1, int(segments))
    if distance == 0:
        if not closed or n < 3:
            return [], []
        uv = to_plane(view, P)
        if area2d(uv) * _HAND.get(view, 1.0) < 0:
            P = P[::-1]
        centre = P.mean(axis=0)
        verts = [tuple(p) for p in P] + [tuple(centre)]
        faces = _fan(list(range(n)), n, False) if n % 2 == 0 and n >= 4 else [tuple(range(n))]
        return verts, faces

    D = N if direction is None else np.asarray(direction, dtype=float)
    D = D / max(np.linalg.norm(D), 1e-12)
    dn = float(D @ N)
    if abs(dn) < 0.05:
        raise ValueError("The direction lies in the plane of the curve")
    V = D * float(distance)
    if closed:
        uv = to_plane(view, P)
        orient = (1.0 if area2d(uv) > 0 else -1.0) * _HAND.get(view, 1.0) * (1.0 if dn * distance > 0 else -1.0)
        if orient < 0:
            P = P[::-1]
    c0 = P.mean(axis=0)
    start = -V if both else np.zeros(3)
    span = V * (2.0 if both else 1.0)
    rings = []
    for k in range(seg + 1):
        t = k / seg
        sc = 1.0 + (float(scale_end) - 1.0) * t
        rings.append(c0 + start + span * t + (P - c0) * sc)
    verts, faces = [], []
    for r in rings:
        verts += [tuple(p) for p in r]
    m = n if closed else n - 1
    for k in range(seg):
        for j in range(m):
            a = k * n + j
            b = k * n + (j + 1) % n
            faces.append((a, b, b + n, a + n))
    if closed and caps and n >= 3:
        cb = len(verts)
        verts.append(tuple(rings[0].mean(axis=0)))
        verts.append(tuple(rings[-1].mean(axis=0)))
        faces += _fan(list(range(n)), cb, True)
        faces += _fan([seg * n + j for j in range(n)], cb + 1, False)
    return verts, faces


def faces_from_rings(rings, ring_closed=True, path_closed=False, caps=False):
    """Quads between consecutive rings of equal size. Returns (verts, faces)."""
    rings = [np.asarray(r, dtype=float) for r in rings]
    n = len(rings[0])
    verts = [tuple(p) for r in rings for p in r]
    faces = []
    last = len(rings) if path_closed else len(rings) - 1
    m = n if ring_closed else n - 1
    for k in range(last):
        k2 = (k + 1) % len(rings)
        for j in range(m):
            a, b = k * n + j, k * n + (j + 1) % n
            faces.append((a, b, k2 * n + (j + 1) % n, k2 * n + j))
    if caps and ring_closed and not path_closed and n >= 3:
        cb = len(verts)
        verts.append(tuple(rings[0].mean(axis=0)))
        verts.append(tuple(rings[-1].mean(axis=0)))
        faces += _fan(list(range(n)), cb, True)
        faces += _fan([(len(rings) - 1) * n + j for j in range(n)], cb + 1, False)
    return verts, faces


def rotate_about_axis(pts, axis, angle_deg):
    """Rotate world points about the world axis (0, 1, 2) through the origin."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    i, j = [(1, 2), (2, 0), (0, 1)][int(axis)]
    P = np.array(pts, dtype=float)
    u, v = P[:, i].copy(), P[:, j].copy()
    P[:, i], P[:, j] = c * u - s * v, s * u + c * v
    return P


def revolve_rings(pts, axis, angle=360.0, segments=12):
    """Copies of the curve turned about a world axis: (rings, path_closed)."""
    full = abs(angle) >= 359.999
    n = int(segments) if full else int(segments) + 1
    rings = [rotate_about_axis(pts, axis, (angle * k / int(segments))) for k in range(n)]
    return rings, full


def loft_order(curves_pts):
    """Indices that put the curves in order along the direction they are spread in."""
    C = np.array([np.mean(np.asarray(p, dtype=float), axis=0) for p in curves_pts])
    ext = C.max(axis=0) - C.min(axis=0)
    return list(np.argsort(C[:, int(np.argmax(ext))]))


def open_strip_rings(curves_pts, segments=1):
    """Rings for a loft through open curves: resampled alike, turned to match, with
    ``segments`` linear steps between curves."""
    m = max(len(p) for p in curves_pts)
    if len({len(p) for p in curves_pts}) == 1:   # as many points each: kept as they are
        rs = [np.asarray(p, dtype=float) for p in curves_pts]
    else:
        rs = [resample(p, m, False) for p in curves_pts]
    for k in range(1, len(rs)):
        if np.linalg.norm(rs[k][0] - rs[k - 1][0]) > np.linalg.norm(rs[k][-1] - rs[k - 1][0]):
            rs[k] = rs[k][::-1]
    out = [rs[0]]
    for k in range(1, len(rs)):
        for t in range(1, int(segments) + 1):
            out.append(rs[k - 1] + (rs[k] - rs[k - 1]) * (t / int(segments)))
    return out


# ---- a closed block from silhouettes ------------------------------------------------------
def point_in_polygon(pts2, poly) -> np.ndarray:
    """Even-odd test of 2D points against one polygon (vectorised)."""
    P = np.asarray(pts2, dtype=float)
    Q = np.asarray(poly, dtype=float)
    x, y = P[:, 0], P[:, 1]
    inside = np.zeros(len(P), dtype=bool)
    n = len(Q)
    for i in range(n):
        x1, y1 = Q[i]
        x2, y2 = Q[(i + 1) % n]
        cond = (y1 > y) != (y2 > y)
        with np.errstate(divide="ignore", invalid="ignore"):
            xc = (x2 - x1) * (y - y1) / (y2 - y1) + x1
        inside ^= cond & (x < xc)
    return inside


def silhouette_inside(world, sil) -> np.ndarray:
    """Is each world point inside every silhouette? ``sil`` maps a view ("side", "top",
    "front") to a list of 2D polygons (a point is inside a view when it is inside any of
    that view's polygons)."""
    W = np.asarray(world, dtype=float)
    ok = np.ones(len(W), dtype=bool)
    for view, polys in sil.items():
        uv = to_plane(view, W)
        hit = np.zeros(len(W), dtype=bool)
        for poly in polys:
            hit |= point_in_polygon(uv, poly)
        ok &= hit
    return ok


def silhouette_bounds(sil):
    """Bounding box (lo, hi) of the block the silhouettes allow, world axes."""
    lo = np.full(3, -np.inf)
    hi = np.full(3, np.inf)
    for view, polys in sil.items():
        allp = np.vstack([np.asarray(p, dtype=float) for p in polys])
        iu, iv, _ = plane_axes(view)
        for k, ax in ((0, iu), (1, iv)):
            lo[ax] = max(lo[ax], allp[:, k].min())
            hi[ax] = min(hi[ax], allp[:, k].max())
    return lo, hi


def box_surface(nx, ny, nz):
    """The surface of a unit box [-1, 1]^3 cut into nx * ny * nz quads per direction:
    (verts (N, 3), faces) with every face seen from outside counter-clockwise."""
    verts, index, faces = [], {}, []

    def vid(p):
        k = tuple(np.round(p, 9))
        if k not in index:
            index[k] = len(verts)
            verts.append(p)
        return index[k]

    def grid(axis, sign, na, nb):
        a1, a2 = [(1, 2), (2, 0), (0, 1)][axis]          # right-handed with the axis
        for i in range(na):
            for j in range(nb):
                quad = []
                for di, dj in ((0, 0), (1, 0), (1, 1), (0, 1)):
                    p = np.zeros(3)
                    p[axis] = sign
                    p[a1] = -1 + 2 * (i + di) / na
                    p[a2] = -1 + 2 * (j + dj) / nb
                    quad.append(vid(p))
                faces.append(tuple(quad) if sign > 0 else tuple(reversed(quad)))
    n = (nx, ny, nz)
    for axis in range(3):
        a1, a2 = [(1, 2), (2, 0), (0, 1)][axis]
        for sign in (1.0, -1.0):
            grid(axis, sign, n[a1], n[a2])
    return np.array(verts), faces


def block_from_silhouettes(sil, divisions=(12, 6, 5), steps=96):
    """A closed quad cage that follows the intersection of the extruded silhouettes.
    A regular box grid is shrunk on to the block along rays from its middle. Returns
    (verts, faces)."""
    lo, hi = silhouette_bounds(sil)
    if not np.all(np.isfinite(lo)) or np.any(hi <= lo):
        raise ValueError("The silhouettes do not overlap")
    # a point inside the block: the middle of the box, else the nearest inside sample
    centre = (lo + hi) / 2.0
    if not silhouette_inside([centre], sil)[0]:
        g = np.array([[x, y, z] for x in np.linspace(lo[0], hi[0], 15)
                      for y in np.linspace(lo[1], hi[1], 15) for z in np.linspace(lo[2], hi[2], 15)])
        ins = g[silhouette_inside(g, sil)]
        if len(ins) == 0:
            raise ValueError("The silhouettes do not overlap")
        centre = ins[np.argmin(np.linalg.norm(ins - centre, axis=1))]
    unit, faces = box_surface(*[max(1, int(d)) for d in divisions])
    half = (hi - lo) / 2.0
    target = (lo + hi) / 2.0 + unit * half           # the grid fitted to the bounding box
    d = target - centre
    t = np.ones(len(unit))
    ts = np.linspace(0.0, 1.0, int(steps) + 1)[1:]
    found = np.zeros(len(unit), dtype=bool)
    prev = np.zeros(len(unit))
    for s in ts:
        pts = centre + d * s
        ok = silhouette_inside(pts, sil)
        newly = (~ok) & (~found)
        # refine between the last inside step and this one by bisection
        if newly.any():
            a, b = np.full(newly.sum(), prev[0] if False else 0.0), np.full(newly.sum(), s)
            a = prev[newly].copy()
            dn = d[newly]
            for _ in range(24):
                m = (a + b) / 2.0
                inside = silhouette_inside(centre + dn * m[:, None], sil)
                a = np.where(inside, m, a)
                b = np.where(inside, b, m)
            t[newly] = a
            found |= newly
        prev = np.where(ok & ~found, s, prev)
    verts = centre + d * t[:, None]
    return [tuple(map(float, v)) for v in verts], faces


#: A point of a sketch where the outline turns by more than this is a corner of the
#: surface made from it (the outline is followed exactly); gentler turns stay smooth.
CORNER_DEG = 25.0


def through_points(P, corners, closed=True, rounds: int = 40):
    """Control points whose smoothed outline passes through the points ``P``.

    Along a smooth stretch of a subdivision boundary, the limit point of a cage point
    is (previous + 4 x it + next) / 6: the outline runs inside the sketch. Solving it
    back (a few correction rounds; corners stay where they are) puts the cage points
    a little outside, so the smoothed edge goes through every sketched point."""
    P = np.asarray(P, dtype=float)
    n = len(P)
    fixed = set(corners)
    if not closed:
        fixed |= {0, n - 1}
    C = P.copy()
    for _ in range(int(rounds)):
        L = C.copy()
        for i in range(n):
            if i in fixed:
                continue
            L[i] = (C[i - 1] + 4.0 * C[i] + C[(i + 1) % n]) / 6.0
        C = C + (P - L)
    return C


def corner_points(pts, closed, limit_deg: float = CORNER_DEG) -> list:
    """Indices of the points of a sketch outline that are corners: the turn there is
    sharper than ``limit_deg``. The ends of an open outline are corners too."""
    P = _clean(np.asarray(pts, dtype=float), closed)
    n = len(P)
    out = []
    for i in range(n):
        if not closed and i in (0, n - 1):
            out.append(i)
            continue
        a, b = P[i] - P[i - 1], P[(i + 1) % n] - P[i]
        na, nb = np.linalg.norm(a), np.linalg.norm(b)
        if na < 1e-12 or nb < 1e-12:
            continue
        turn = np.degrees(np.arccos(np.clip(float(a @ b) / (na * nb), -1.0, 1.0)))
        if turn > limit_deg:
            out.append(i)
    return out
