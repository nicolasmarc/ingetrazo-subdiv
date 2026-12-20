# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""Values typed while sketching: lengths, two sizes, or a number of sides.

``600`` is a length in the document's unit (a unit typed with it wins: ``60cm``,
``2'``); ``600;400`` (or ``600x400``) two sizes, for a rectangle or an ellipse;
``8s`` a number of sides (polygon) or segments (circle, ellipse) — ``8c``,
``8 côtés``, ``8 sides`` and ``8 lados`` are read the same.

Pure (no Qt): :func:`read` gives ``{"count": n}``, ``{"sizes": [metres, ...]}``
or None; :func:`measure_text` the readout shown beside the cursor.
"""
from __future__ import annotations

import math
import re

from . import valuetag

_COUNT = re.compile(r"^\s*(\d+)\s*(s|c|p|pts?|points?|puntos?|sides?|lados?|c[oô]t[eé]s?|seg(ments?)?)\s*$", re.I)
_SPLIT = re.compile(r"\s*[;x×*]\s*", re.I)

#: The tools that take two sizes, one, or a count.
TWO_SIZES = ("rect", "ellipse")
ONE_SIZE = ("poly", "spline", "polygon", "circle")
COUNTED = ("polygon", "circle", "ellipse", "circle3")


def read(text: str):
    """What was typed, or None if it cannot be read."""
    text = (text or "").strip()
    if not text:
        return None
    m = _COUNT.match(text)
    if m:
        n = int(m.group(1))
        return {"count": n} if n >= 3 else None
    parts = [p for p in _SPLIT.split(text) if p != ""]
    if not 1 <= len(parts) <= 2:
        return None
    sizes = [valuetag.parse("length", p) for p in parts]
    if any(s is None for s in sizes):
        return None
    return {"sizes": sizes}


def measure_text(tool: str, pts, cursor, count=None, T=lambda s, **k: s.format(**k)) -> str:
    """The readout beside the cursor while drawing (``""``: nothing to show).
    ``pts``: the points clicked so far, ``cursor``: where the next one would go
    (2D, in the sketch plane)."""
    n = len(pts)
    side = T("{n} sides", n=count) if count else ""
    if tool in ("poly", "spline"):
        if n and cursor is not None:
            return valuetag.format_length(math.dist(pts[-1], cursor))
        return ""
    pts_n = T("{n} pts", n=count) if count else ""
    if tool in TWO_SIZES:
        if n and cursor is not None:
            w = abs(cursor[0] - pts[0][0])
            h = abs(cursor[1] - pts[0][1])
            text = f"{valuetag.format_length(w)} × {valuetag.format_length(h)}"
            return text + (f" · {pts_n}" if tool == "ellipse" and pts_n else "")
        return pts_n if tool == "ellipse" else ""
    if tool in ("polygon", "circle"):
        if n and cursor is not None:
            r = valuetag.format_length(math.dist(pts[0], cursor))
            extra = side if tool == "polygon" else pts_n
            return f"R {r}" + (f" · {extra}" if extra else "")
        return side if tool == "polygon" else pts_n
    return ""


#: The values of each tool, in the order Tab goes through them: "size" fields take a
#: length, "count" fields a whole number (points or sides).
FIELDS = {"rect": ("w", "h"), "ellipse": ("w", "h", "n"), "circle": ("r", "n"),
          "polygon": ("r", "n"), "circle3": ("n",), "poly": ("len",), "spline": ("len",)}


def field_kind(name: str) -> str:
    return "count" if name == "n" else "size"


def read_field(name: str, text: str):
    """A value typed in one field: a whole number for a count (``24``), a length for a
    size (``600``, ``60cm``); the old forms still work (``24p``, ``600;400``)."""
    text = (text or "").strip()
    if not text:
        return None
    if field_kind(name) == "count":
        m = re.match(r"^\s*(\d+)\s*$", text)
        if m:
            n = int(m.group(1))
            return {"count": n} if n >= 3 else None
    return read(text)


def field_parts(tool: str, pts, cursor, count=None, typed=None,
                T=lambda s, **k: s.format(**k)) -> list:
    """One text per field of ``tool`` (see :data:`FIELDS`), the typed values shown in
    place of the measured ones."""
    typed = typed or {}
    names = FIELDS.get(tool, ())
    out = []
    n = len(pts)
    for name in names:
        if name in typed:
            v = typed[name]
            if name == "n":
                out.append(T("{n} sides", n=v) if tool == "polygon" else T("{n} pts", n=v))
            else:
                out.append(("R " if name == "r" else "") + valuetag.format_length(v))
            continue
        if name == "n":
            out.append((T("{n} sides", n=count) if tool == "polygon" else T("{n} pts", n=count))
                       if count else "")
        elif not n or cursor is None:
            out.append({"w": "↔", "h": "↕", "r": "R", "len": "—"}[name])
        elif name == "len":
            out.append(valuetag.format_length(math.dist(pts[-1], cursor)))
        elif name == "r":
            out.append("R " + valuetag.format_length(math.dist(pts[0], cursor)))
        elif name == "w":
            out.append(valuetag.format_length(abs(cursor[0] - pts[0][0])))
        else:
            out.append(valuetag.format_length(abs(cursor[1] - pts[0][1])))
    return out


def point_at(start, toward, length: float):
    """The point ``length`` away from ``start`` in the direction of ``toward`` (along
    +u when the two are the same point)."""
    dx, dy = toward[0] - start[0], toward[1] - start[1]
    d = math.hypot(dx, dy)
    if d < 1e-12:
        dx, dy, d = 1.0, 0.0, 1.0
    return (start[0] + dx / d * length, start[1] + dy / d * length)


def corner_at(start, toward, width: float, height: float):
    """The opposite corner of a ``width`` × ``height`` box from ``start``, on the side
    of ``toward`` (to the right and up when it gives no side)."""
    sx = -1.0 if toward is not None and toward[0] < start[0] else 1.0
    sy = -1.0 if toward is not None and toward[1] < start[1] else 1.0
    return (start[0] + sx * abs(width), start[1] + sy * abs(height))
