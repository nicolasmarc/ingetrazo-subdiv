# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""Toolbar icons for the subdivision-modelling tools.

Same house style as :mod:`views.icons` — drawn with QPainter, ink follows the
theme, orange accent for what the tool acts on — so they need no image files.
Every icon is a small isometric cage (the shape being edited) plus the one
mark that says what the tool does. Self-contained on purpose: it only needs
Qt, so the extension ships its own icons and needs nothing from ``views.icons``
(``tool_icon`` below renders them the same way the host does).
"""
from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import (QBrush, QColor, QIcon, QPainter, QPainterPath, QPen,
                           QPixmap, QPolygonF)

_ACCENT = (243, 115, 41)          # IngeTrazo orange (same as views.icons)

# The isometric cube every icon is built on (48 x 48 canvas, 8 px margin).
_TOP = ((24, 12), (36, 19), (24, 26), (12, 19))
_LEFT = ((12, 19), (24, 26), (24, 40), (12, 33))
_RIGHT = ((24, 26), (36, 19), (36, 33), (24, 40))


# ---- helpers ------------------------------------------------------------------------
def _acc(alpha: int = 255) -> QColor:
    return QColor(_ACCENT[0], _ACCENT[1], _ACCENT[2], alpha)


def _pts(points) -> QPolygonF:
    return QPolygonF([QPointF(x, y) for x, y in points])


def _pen(color, width: float = 3.0, style=Qt.SolidLine) -> QPen:
    pen = QPen(color, width, style)
    pen.setCapStyle(Qt.RoundCap)
    pen.setJoinStyle(Qt.RoundJoin)
    return pen


def _outline(p, points, ink, width: float = 3.0, style=Qt.SolidLine) -> None:
    p.save()
    p.setPen(_pen(ink, width, style))
    p.setBrush(Qt.NoBrush)
    p.drawPolygon(_pts(points))
    p.restore()


def _tint(p, points, alpha: int = 140) -> None:
    """A face filled with the accent (no outline)."""
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(_acc(alpha)))
    p.drawPolygon(_pts(points))
    p.restore()


def _seg(p, a, b, color, width: float = 3.0, style=Qt.SolidLine) -> None:
    p.save()
    p.setPen(_pen(color, width, style))
    p.drawLine(QPointF(a[0], a[1]), QPointF(b[0], b[1]))
    p.restore()


def _node(p, x: float, y: float, r: float = 3.2) -> None:
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(_acc()))
    p.drawEllipse(QPointF(x, y), r, r)
    p.restore()


def _arrow(p, a, b, color, width: float = 2.6, head: float = 6.0) -> None:
    """A line from ``a`` to ``b`` with a filled head at ``b``."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    ux, uy = dx / n, dy / n
    base = (b[0] - ux * head, b[1] - uy * head)
    _seg(p, a, base, color, width)
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(color))
    p.drawPolygon(_pts([b, (base[0] - uy * head * 0.7, base[1] + ux * head * 0.7),
                        (base[0] + uy * head * 0.7, base[1] - ux * head * 0.7)]))
    p.restore()


def _cube(p, ink, width: float = 3.0, style=Qt.SolidLine) -> None:
    """The cage: the cube's silhouette and its three inner edges."""
    _outline(p, ((24, 12), (36, 19), (36, 33), (24, 40), (12, 33), (12, 19)),
             ink, width, style)
    for a, b in (((12, 19), (24, 26)), ((36, 19), (24, 26)), ((24, 26), (24, 40))):
        _seg(p, a, b, ink, width, style)


# ---- the icons ----------------------------------------------------------------------
def _create(p, ink):
    """Create: the smooth shape (solid) inside its dashed cage."""
    _cube(p, ink, 1.8, Qt.DashLine)
    path = QPainterPath()
    path.moveTo(24, 14)
    path.cubicTo(36, 14, 38, 24, 36, 31)
    path.cubicTo(34, 38, 28, 40, 24, 40)
    path.cubicTo(18, 40, 12, 38, 12, 30)
    path.cubicTo(12, 20, 16, 14, 24, 14)
    p.save()
    p.setPen(_pen(ink, 3.0))
    p.setBrush(QBrush(_acc(70)))
    p.drawPath(path)
    p.restore()
    for x, y in ((24, 12), (36, 33), (12, 33)):
        _node(p, x, y)


def _edit(p, ink):
    """Edit cage: the cage with one corner picked and dragged."""
    _cube(p, ink)
    _node(p, 36, 19, 4.0)
    _arrow(p, (36, 19), (42, 10), _acc(), 2.4, 5.0)


def _crease(p, ink):
    """Crease: one edge drawn heavy — the edge that stays sharp."""
    _cube(p, ink, 2.2)
    _seg(p, (24, 26), (24, 40), _acc(), 5.0)
    _node(p, 24, 26, 3.4)
    _node(p, 24, 40, 3.4)


def _grow_face(p, ink):
    """Grow F: the top face lifted off the cage, arrow up."""
    _outline(p, _LEFT, ink)
    _outline(p, _RIGHT, ink)
    top = tuple((x, y - 7) for x, y in _TOP)
    _tint(p, top)
    _outline(p, top, ink)
    _arrow(p, (24, 12), (24, 3), ink, 2.6, 5.0)


def _grow_edge(p, ink):
    """Grow E: an open sheet with one border edge pulled out into a new strip."""
    sheet = ((8, 24), (22, 17), (36, 24), (22, 31))
    _outline(p, sheet, ink)
    strip = ((22, 31), (36, 24), (42, 31), (28, 38))
    _tint(p, strip)
    _outline(p, strip, ink, 2.2)
    _seg(p, (22, 31), (36, 24), _acc(), 4.0)


def _stretch(p, ink):
    """Stretch: the cage scaled along one axis — ghost cage and the longer one."""
    ghost = ((24, 22), (34, 27), (34, 36), (24, 41), (14, 36), (14, 27))
    _outline(p, ghost, ink, 1.6, Qt.DashLine)
    tall = ((24, 9), (34, 14), (34, 36), (24, 41), (14, 36), (14, 14))
    _outline(p, tall, ink, 3.0)
    _seg(p, (14, 14), (24, 19), ink)
    _seg(p, (34, 14), (24, 19), ink)
    _seg(p, (24, 19), (24, 41), ink)
    _arrow(p, (24, 14), (24, 4), _acc(), 2.4, 5.0)


def _inset_face(p, ink):
    """Offset F: a smaller copy of the top face, inside it."""
    _outline(p, _LEFT, ink)
    _outline(p, _RIGHT, ink)
    _outline(p, _TOP, ink)
    inner = ((24, 16), (31, 19.5), (24, 23), (17, 19.5))
    _tint(p, inner, 170)
    _outline(p, inner, _acc(), 2.4)


def _offset_edge(p, ink):
    """Offset E: a loop of edges run round the cage, half way up."""
    _cube(p, ink, 2.4)
    loop = ((12, 26), (24, 33), (36, 26), (24, 19))
    _outline(p, loop, _acc(), 3.4)
    for x, y in loop:
        _node(p, x, y, 2.6)


def _squeeze(p, ink):
    """Squeeze: a vase pinched in at the waist by a ring."""
    for x0, x1 in ((12, 12), (36, 36)):
        path = QPainterPath()
        path.moveTo(x0, 10)
        path.quadTo(24 + (24 - x0) * 0.2, 24, x1, 38)
        p.save()
        p.setPen(_pen(ink, 3.0))
        p.setBrush(Qt.NoBrush)
        p.drawPath(path)
        p.restore()
    _seg(p, (12, 10), (36, 10), ink)
    _seg(p, (12, 38), (36, 38), ink)
    _seg(p, (17, 24), (31, 24), _acc(), 4.0)
    _arrow(p, (6, 24), (14, 24), _acc(), 2.2, 4.5)
    _arrow(p, (42, 24), (34, 24), _acc(), 2.2, 4.5)


def _divide(p, ink):
    """Divide: the top face cut into four by two lines through its midpoints."""
    _cube(p, ink, 2.6)
    _seg(p, (30, 15.5), (18, 22.5), _acc(), 3.2)
    _seg(p, (18, 15.5), (30, 22.5), _acc(), 3.2)
    _node(p, 24, 19, 3.0)


def _delete_face(p, ink):
    """Delete F: the top face is gone — a cross where it used to be."""
    _outline(p, _LEFT, ink)
    _outline(p, _RIGHT, ink)
    _seg(p, (19, 13), (29, 25), _acc(), 3.6)
    _seg(p, (29, 13), (19, 25), _acc(), 3.6)


def _close(p, ink):
    """Close: an open cage whose empty top is filled in."""
    _outline(p, _LEFT, ink)
    _outline(p, _RIGHT, ink)
    _tint(p, _TOP, 150)
    _outline(p, _TOP, ink, 2.2, Qt.DashLine)


def _bridge(p, ink):
    """Bridge: two separate openings joined by a band."""
    for x in (8, 30):
        _outline(p, ((x, 18), (x + 10, 18), (x + 10, 34), (x, 34)), ink)
    tube = QPainterPath()
    tube.moveTo(18, 18)
    tube.quadTo(24, 9, 30, 18)
    tube.lineTo(30, 34)
    tube.quadTo(24, 25, 18, 34)
    tube.closeSubpath()
    p.save()
    p.setPen(_pen(_acc(), 3.0))
    p.setBrush(QBrush(_acc(90)))
    p.drawPath(tube)
    p.restore()


def _shell(p, ink):
    """Shell: a box whose top is hollowed out — the wall shows as a ring."""
    _outline(p, _LEFT, ink)
    _outline(p, _RIGHT, ink)
    _outline(p, _TOP, ink)
    cavity = ((17, 20), (24, 24), (31, 20), (31, 28), (24, 32), (17, 28))
    p.save()
    p.setPen(_pen(_acc(), 2.4))
    p.setBrush(QBrush(_acc(90)))
    p.drawPolygon(_pts(cavity))
    p.drawPolygon(_pts(((24, 16), (31, 20), (24, 24), (17, 20))))
    p.restore()


def _revolve(p, ink):
    """Revolve: a profile beside a dashed axis, with an arc swept round it."""
    _seg(p, (14, 8), (14, 40), ink, 2.4, Qt.DashLine)
    _outline(p, ((22, 14), (30, 14), (30, 34), (22, 34)), ink, 2.8)
    _tint(p, ((22, 14), (30, 14), (30, 34), (22, 34)), 150)
    p.save()
    p.setPen(_pen(_acc(), 3.0))
    p.setBrush(Qt.NoBrush)
    path = QPainterPath()
    path.moveTo(30, 14)
    path.quadTo(40, 8, 40, 24)
    p.drawPath(path)
    p.restore()
    _arrow(p, (40, 20), (40, 28), _acc(), 2.6, 6.0)


def _bevel(p, ink):
    """Bevel: a cube whose front-top edge is replaced by a flat strip."""
    _outline(p, _LEFT, ink, 2.6)
    _outline(p, _RIGHT, ink, 2.6)
    _outline(p, _TOP, ink, 2.6)
    strip = ((12, 19), (24, 26), (24, 31), (12, 24))
    _tint(p, strip, 190)
    _seg(p, (12, 19), (24, 26), _acc(), 3.4)
    _seg(p, (12, 24), (24, 31), _acc(), 3.4)


def _loft(p, ink):
    """Loft: three section outlines joined by a smooth surface."""
    for y, w in ((36, 11), (24, 6), (12, 9)):
        _outline(p, ((24 - w, y), (24 + w, y)) + ((24 + w - 2, y + 4), (24 - w + 2, y + 4)), ink, 2.4)
    body = QPainterPath()
    body.moveTo(13, 38)
    body.quadTo(20, 28, 18, 26)
    body.quadTo(14, 18, 15, 14)
    body.lineTo(33, 14)
    body.quadTo(34, 18, 30, 26)
    body.quadTo(28, 28, 35, 38)
    body.closeSubpath()
    p.save()
    p.setPen(_pen(_acc(), 2.4))
    p.setBrush(QBrush(_acc(80)))
    p.drawPath(body)
    p.restore()


def _sweep(p, ink):
    """Sweep: a small profile and the path it travels along."""
    _outline(p, ((8, 30), (16, 30), (16, 38), (8, 38)), ink, 2.6)
    path = QPainterPath()
    path.moveTo(12, 34)
    path.quadTo(14, 10, 30, 14)
    path.quadTo(42, 18, 38, 10)
    p.save()
    p.setPen(_pen(_acc(), 3.2))
    p.setBrush(Qt.NoBrush)
    p.drawPath(path)
    p.restore()
    _outline(p, ((34, 5), (42, 5), (42, 13), (34, 13)), ink, 2.2, Qt.DashLine)


def _slice(p, ink):
    """Slice: a cube cut through by a plane."""
    _cube(p, ink, 2.4)
    cut = ((8, 26), (24, 33), (40, 26), (24, 19))
    p.save()
    p.setPen(_pen(_acc(), 2.6))
    p.setBrush(QBrush(_acc(110)))
    p.drawPolygon(_pts(cut))
    p.restore()


def _merge(p, ink):
    """Merge: two points drawn together into one."""
    _node(p, 10, 24, 3.6)
    _node(p, 38, 24, 3.6)
    _arrow(p, (15, 24), (21, 24), ink, 2.6, 5.0)
    _arrow(p, (33, 24), (27, 24), ink, 2.6, 5.0)
    p.save()
    p.setPen(Qt.NoPen)
    p.setBrush(QBrush(_acc()))
    p.drawEllipse(QPointF(24, 24), 5.2, 5.2)
    p.restore()


def _dissolve(p, ink):
    """Dissolve: two faces whose shared edge is dashed away."""
    _outline(p, ((6, 14), (22, 14), (22, 34), (6, 34)), ink, 2.6)
    _outline(p, ((22, 14), (42, 14), (42, 34), (22, 34)), ink, 2.6)
    _seg(p, (22, 12), (22, 36), _acc(), 3.4, Qt.DashLine)
    _tint(p, ((6, 14), (42, 14), (42, 34), (6, 34)), 60)


def _slide(p, ink):
    """Slide: an edge loop across a cube with a double arrow along the surface."""
    _cube(p, ink, 2.4)
    _seg(p, (18, 22.5), (30, 29.5), _acc(), 3.4)
    _arrow(p, (24, 31), (33, 36), _acc(), 2.4, 5.0)
    _arrow(p, (24, 31), (15, 26), _acc(), 2.4, 5.0)


def _loops(p, ink):
    """Loops: a cube with several parallel loops cut across it."""
    _cube(p, ink, 2.4)
    for dx in (-5, 0, 5):
        _seg(p, (24 + dx - 3, 17 + 1.5 * (-dx) / 5), (24 + dx + 3, 24 + 1.5 * (-dx) / 5), _acc(), 2.6)
    _node(p, 24, 20, 2.2)


def _delete_loop(p, ink):
    """Delete loop: a loop across a cube crossed out."""
    _cube(p, ink, 2.4)
    _seg(p, (18, 22.5), (30, 29.5), _acc(), 3.0)
    _seg(p, (19, 30), (29, 40), QColor(200, 50, 50), 3.2)
    _seg(p, (29, 30), (19, 40), QColor(200, 50, 50), 3.2)


# ---- guides of the handles, and the palette's extra buttons ----------------------------
def _guide_upto(p, ink):
    """Up to: an arrow that stops against a wall."""
    _seg(p, (38, 8), (38, 40), ink, 3.2)
    _arrow(p, (8, 24), (34, 24), _acc(), 3.0, 8.0)
    _node(p, 8, 24, 3.6)


def _guide_anchor(p, ink):
    """Place the handle: the handle's three arms on a picked point."""
    _seg(p, (10, 40), (38, 12), ink, 1.8, Qt.DashLine)
    _arrow(p, (20, 30), (20, 8), QColor(55, 105, 230), 2.6, 6.0)
    _arrow(p, (20, 30), (42, 30), QColor(228, 62, 62), 2.6, 6.0)
    _arrow(p, (20, 30), (10, 40), QColor(60, 175, 70), 2.6, 5.0)
    _node(p, 20, 30, 4.4)


def _guide_orient(p, ink):
    """Orient the handle: its arms turned onto an edge."""
    _seg(p, (6, 40), (42, 10), ink, 3.0)
    _arrow(p, (16, 32), (34, 17), QColor(228, 62, 62), 2.6, 6.0)
    _arrow(p, (16, 32), (6, 18), QColor(55, 105, 230), 2.6, 6.0)
    _node(p, 16, 32, 3.6)


def _guide_reset(p, ink):
    """Back to the world axes: a curved arrow round the three arms."""
    _arrow(p, (24, 28), (24, 10), QColor(55, 105, 230), 2.4, 5.0)
    _arrow(p, (24, 28), (40, 28), QColor(228, 62, 62), 2.4, 5.0)
    p.save()
    p.setPen(_pen(ink, 2.6))
    p.drawArc(6, 10, 36, 36, 200 * 16, 150 * 16)
    p.restore()
    _arrow(p, (9, 33), (8, 26), ink, 2.4, 5.0)


def _pull(p, ink):
    """Pull: a face pushed out along its normal (yellow arrow)."""
    _cube(p, ink, 2.4)
    _tint(p, _TOP, 170)
    _arrow(p, (24, 19), (24, 2), QColor(235, 190, 30), 3.2, 7.0)


def _cage_toggle(p, ink):
    """Show / hide the cage: a dashed box round a smooth blob."""
    p.save()
    p.setPen(_pen(ink, 2.6))
    p.drawEllipse(QPointF(24, 26), 11, 10)
    p.restore()
    _outline(p, ((8, 10), (40, 10), (40, 42), (8, 42)), _acc(), 2.4, Qt.DashLine)


def _finish(p, ink):
    """Finish: the smooth piece with a tick."""
    p.save()
    p.setPen(_pen(ink, 2.6))
    p.drawEllipse(QPointF(20, 26), 13, 12)
    p.restore()
    _seg(p, (26, 30), (32, 37), QColor(40, 160, 70), 4.0)
    _seg(p, (32, 37), (44, 18), QColor(40, 160, 70), 4.0)


def _sketch_toggle(p, ink):
    """Sketch: a pencil over a curve."""
    p.save()
    p.setPen(_pen(_acc(), 2.6))
    path = QPainterPath(QPointF(6, 38))
    path.cubicTo(QPointF(16, 18), QPointF(28, 46), QPointF(40, 28))
    p.drawPath(path)
    p.restore()
    _seg(p, (20, 30), (38, 10), ink, 5.0)
    _seg(p, (17, 34), (20, 30), ink, 2.0)


def _more(p, ink):
    """More: three dots."""
    for x in (12, 24, 36):
        p.save()
        p.setPen(Qt.NoPen)
        p.setBrush(QBrush(ink))
        p.drawEllipse(QPointF(x, 24), 3.8, 3.8)
        p.restore()



# ---- selection filter and shape ---------------------------------------------------------
def _pick_pieces(p, ink):
    """Pieces: a whole box."""
    _cube(p, ink, 2.4)


def _pick_points(p, ink):
    """Points: the corners of a quad."""
    _outline(p, ((10, 12), (38, 10), (40, 38), (8, 36)), ink, 1.6, Qt.DashLine)
    for x, y in ((10, 12), (38, 10), (40, 38), (8, 36)):
        _node(p, x, y, 4.6)


def _pick_edges(p, ink):
    """Edges: one side of a quad, highlighted."""
    _outline(p, ((10, 12), (38, 10), (40, 38), (8, 36)), ink, 1.6, Qt.DashLine)
    _seg(p, (8, 36), (40, 38), _acc(), 5.0)


def _pick_faces(p, ink):
    """Faces: a filled quad."""
    p.save()
    p.setPen(_pen(ink, 2.4))
    p.setBrush(QBrush(QColor(_acc().red(), _acc().green(), _acc().blue(), 150)))
    p.drawPolygon(QPolygonF([QPointF(10, 12), QPointF(38, 10), QPointF(40, 38), QPointF(8, 36)]))
    p.restore()


def _pick_curves(p, ink):
    """Sketch curves: two curves."""
    p.save()
    p.setPen(_pen(_acc(), 2.8))
    for dy in (0, 14):
        path = QPainterPath(QPointF(6, 18 + dy))
        path.cubicTo(QPointF(16, 6 + dy), QPointF(30, 30 + dy), QPointF(42, 14 + dy))
        p.drawPath(path)
    p.restore()


def _shape_rect(p, ink):
    _outline(p, ((7, 10), (41, 10), (41, 38), (7, 38)), ink, 2.4, Qt.DashLine)
    _node(p, 41, 38, 3.4)


def _shape_lasso(p, ink):
    p.save()
    p.setPen(_pen(ink, 2.4, Qt.DashLine))
    path = QPainterPath(QPointF(24, 8))
    path.cubicTo(QPointF(46, 8), QPointF(44, 34), QPointF(24, 34))
    path.cubicTo(QPointF(6, 34), QPointF(2, 10), QPointF(24, 8))
    p.drawPath(path)
    p.restore()
    _seg(p, (20, 34), (16, 44), ink, 2.2)


def _shape_brush(p, ink):
    p.save()
    p.setPen(_pen(QColor(_acc().red(), _acc().green(), _acc().blue(), 170), 9.0))
    path = QPainterPath(QPointF(8, 34))
    path.cubicTo(QPointF(16, 14), QPointF(30, 40), QPointF(40, 14))
    p.drawPath(path)
    p.restore()
    p.save()
    p.setPen(_pen(ink, 1.6))
    p.drawEllipse(QPointF(40, 14), 6, 6)
    p.restore()


def _pick_through(p, ink):
    """Two sheets, the back one seen through the front one: select through the piece."""
    p.save()
    p.setPen(_pen(ink, 2.0, Qt.DashLine))
    p.setBrush(Qt.NoBrush)
    p.drawRect(QRectF(18, 6, 24, 24))
    p.setPen(_pen(ink, 2.2))
    p.setBrush(QColor(_acc().red(), _acc().green(), _acc().blue(), 90))
    p.drawRect(QRectF(6, 18, 24, 24))
    p.restore()


def _blob(p, cx, cy, r, ink, fill=None, width=2.4, style=Qt.SolidLine):
    p.save()
    p.setPen(_pen(ink, width, style))
    p.setBrush(QBrush(fill) if fill is not None else Qt.NoBrush)
    p.drawEllipse(QPointF(cx, cy), r, r)
    p.restore()


def _cut_plane(p, ink):
    """Cut by a plane: a cube split in two, the top half lifted, the cut face orange."""
    lift = -7
    top = [(x, y + lift) for x, y in _TOP]
    mid = ((12, 26), (24, 33), (36, 26), (24, 19))          # the cut, seen from above
    midl = [(x, y + lift) for x, y in mid]
    _tint(p, mid, 170)
    _outline(p, mid, ink, 2.0)
    # bottom half
    for a, b in (((12, 26), (12, 33)), ((24, 33), (24, 40)), ((36, 26), (36, 33)),
                 ((12, 33), (24, 40)), ((24, 40), (36, 33))):
        _seg(p, a, b, ink, 2.4)
    # top half (lifted)
    _outline(p, top, ink, 2.4)
    for a, b in ((top[3], midl[0]), (top[2], midl[1]), (top[1], midl[2])):
        _seg(p, a, b, ink, 2.4)
    _seg(p, midl[0], midl[1], ink, 2.4)
    _seg(p, midl[1], midl[2], ink, 2.4)
    _seg(p, (4, 23), (44, 23), _acc(), 1.6, Qt.DashLine)


def _bool_union(p, ink):
    """Union: two overlapping bodies, both kept (one outline)."""
    path = QPainterPath()
    path.addEllipse(QPointF(18, 26), 12, 12)
    other = QPainterPath()
    other.addEllipse(QPointF(31, 22), 11, 11)
    u = path.united(other)
    p.save()
    p.setPen(_pen(ink, 2.6))
    p.setBrush(QBrush(_acc(150)))
    p.drawPath(u)
    p.restore()


def _bool_subtract(p, ink):
    """Subtraction: the first body with a bite where the second one was (dashed)."""
    a = QPainterPath()
    a.addEllipse(QPointF(18, 26), 13, 13)
    b = QPainterPath()
    b.addEllipse(QPointF(32, 20), 10, 10)
    p.save()
    p.setPen(_pen(ink, 2.6))
    p.setBrush(QBrush(_acc(150)))
    p.drawPath(a.subtracted(b))
    p.restore()
    _blob(p, 32, 20, 10, ink, None, 1.6, Qt.DashLine)


def _bool_intersect(p, ink):
    """Intersection: only the common part of the two bodies is kept."""
    a = QPainterPath()
    a.addEllipse(QPointF(19, 26), 12, 12)
    b = QPainterPath()
    b.addEllipse(QPointF(30, 22), 12, 12)
    _blob(p, 19, 26, 12, ink, None, 1.6, Qt.DashLine)
    _blob(p, 30, 22, 12, ink, None, 1.6, Qt.DashLine)
    p.save()
    p.setPen(_pen(ink, 2.6))
    p.setBrush(QBrush(_acc(170)))
    p.drawPath(a.intersected(b))
    p.restore()


def _bool_split(p, ink):
    """Cut with a piece: a body split in two by a wavy surface, the halves apart."""
    up = QPainterPath()
    up.addEllipse(QPointF(24, 24), 15, 15)
    cut = QPainterPath(QPointF(4, 26))
    cut.cubicTo(QPointF(16, 14), QPointF(30, 36), QPointF(44, 22))
    cut.lineTo(44, 2)
    cut.lineTo(4, 2)
    cut.closeSubpath()
    top = up.intersected(cut)
    bottom = up.subtracted(cut)
    p.save()
    p.setPen(_pen(ink, 2.4))
    p.setBrush(QBrush(_acc(150)))
    p.translate(-2, -3)
    p.drawPath(top)
    p.translate(4, 6)
    p.setBrush(Qt.NoBrush)
    p.drawPath(bottom)
    p.restore()
    p.save()
    p.setPen(_pen(_acc(), 1.8, Qt.DashLine))
    wave = QPainterPath(QPointF(2, 27))
    wave.cubicTo(QPointF(16, 15), QPointF(30, 37), QPointF(46, 23))
    p.drawPath(wave)
    p.restore()


def _knife(p, ink):
    """Knife: a curve laid across a body, its new edge drawn on the surface."""
    _blob(p, 24, 26, 16, ink, None, 2.4)
    p.save()
    p.setPen(_pen(_acc(), 3.0))
    path = QPainterPath(QPointF(9, 30))
    path.cubicTo(QPointF(16, 16), QPointF(28, 38), QPointF(39, 22))
    p.drawPath(path)
    p.restore()
    p.save()
    p.setPen(_pen(ink, 2.2))
    p.drawLine(QPointF(36, 6), QPointF(44, 14))      # the blade
    p.drawLine(QPointF(36, 6), QPointF(30, 16))
    p.drawLine(QPointF(30, 16), QPointF(44, 14))
    p.restore()


#: ``tool_icon`` key -> draw function(painter, ink).
SUBD_ICONS = {
    "subd_create": _create,
    "subd_edit": _edit,
    "subd_crease": _crease,
    "subd_grow_face": _grow_face,
    "subd_grow_edge": _grow_edge,
    "subd_stretch": _stretch,
    "subd_inset_face": _inset_face,
    "subd_offset_edge": _offset_edge,
    "subd_squeeze": _squeeze,
    "subd_divide": _divide,
    "subd_delete_face": _delete_face,
    "subd_close": _close,
    "subd_bridge": _bridge,
    "subd_shell": _shell,
    "subd_revolve": _revolve,
    "subd_bevel": _bevel,
    "subd_loft": _loft,
    "subd_sweep": _sweep,
    "subd_slice": _slice,
    "subd_merge": _merge,
    "subd_dissolve": _dissolve,
    "subd_slide": _slide,
    "subd_loops": _loops,
    "subd_delete_loop": _delete_loop,
    "guide_upto": _guide_upto,
    "guide_anchor": _guide_anchor,
    "guide_orient": _guide_orient,
    "guide_reset": _guide_reset,
    "subd_pull": _pull,
    "subd_cage": _cage_toggle,
    "subd_finish": _finish,
    "subd_sketch": _sketch_toggle,
    "subd_more": _more,
    "pick_pieces": _pick_pieces,
    "pick_points": _pick_points,
    "pick_edges": _pick_edges,
    "pick_faces": _pick_faces,
    "pick_curves": _pick_curves,
    "shape_rect": _shape_rect,
    "shape_lasso": _shape_lasso,
    "shape_brush": _shape_brush,
    "pick_through": _pick_through,
    "bool_cut_plane": _cut_plane,
    "bool_union": _bool_union,
    "bool_subtract": _bool_subtract,
    "bool_intersect": _bool_intersect,
    "bool_split": _bool_split,
    "bool_knife": _knife,
}


# ---- rendering -----------------------------------------------------------------------
_PX = 48          # render size (QIcon scales down; big = crisp on HiDPI)


def _ink() -> QColor:
    """The theme's text colour, so the icons read on light and dark themes."""
    from PySide6.QtWidgets import QApplication
    app = QApplication.instance()
    if app is not None:
        c = app.palette().windowText().color()
        return QColor(c.red(), c.green(), c.blue())
    return QColor(40, 44, 52)


def tool_icon(key: str) -> QIcon:
    """The :class:`QIcon` of a SubD tool (null if ``key`` is unknown)."""
    draw = SUBD_ICONS.get(key)
    if draw is None:
        return QIcon()
    pm = QPixmap(_PX, _PX)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    ink = _ink()
    p.setPen(_pen(ink, 3.0))
    draw(p, ink)
    p.end()
    return QIcon(pm)
