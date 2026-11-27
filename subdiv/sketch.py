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
