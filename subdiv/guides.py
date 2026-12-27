# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""Guides of the move handles: a small column of buttons in the corner of the view.

They show only while the handles do (something selected on a SubD piece, or
sketch curves chosen: then they act on the curves' handle):

* **Up to** — click an arrow of the handle (optional), then a target: a
  point, an edge or a face of anything in the model. The selection travels
  until its handle reaches the target (along the arrow when one was clicked).
* **Place the handle** — click a point, edge or face: the handles sit there
  (the rotation turns about it).
* **Orient the handle** — click an edge (the red arrow follows it) or a face
  (the blue arrow along its normal).
* **World axes** — the handle back in the middle of the selection, on X Y Z.

Esc or a right-click leaves a guide that waits for a click.
"""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QEvent, QPointF, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QPen
from PySide6.QtWidgets import QFrame, QToolButton, QVBoxLayout

from .lang import T

GUIDES = (
    ("upto", "guide_upto", "Up to",
     "Click an arrow of the handle (optional), then a point, an edge or a face: the "
     "selection travels until its handle reaches it. The distance stays in the value box."),
    ("anchor", "guide_anchor", "Place the handle",
     "Click a point, an edge or a face: the handles sit there, and turning goes round it."),
    ("orient", "guide_orient", "Orient the handle",
     "Click an edge: the red arrow follows it. Click a face: the blue arrow goes along "
     "its normal."),
    ("reset", "guide_reset", "World axes",
     "The handle back in the middle of the selection, along X, Y and Z."),
)


def frame_from(kind: str, direction) -> dict | None:
    """Handle axes from what was clicked: an edge gives X along it, a face Z along its
    normal. The other two complete a right-handed frame, as close to the world's as
    possible. None for a point (nothing to orient on)."""
    if direction is None:
        return None
    d = np.asarray(direction, dtype=float)
    n = float(np.linalg.norm(d))
    if n < 1e-12:
        return None
    d = d / n
    world = (np.array([0.0, 0.0, 1.0]), np.array([0.0, 1.0, 0.0]), np.array([1.0, 0.0, 0.0]))
    if kind == "Face":
        z = d
        ref = world[2] if abs(z @ world[2]) < 0.9 else world[1]
        x = ref - z * float(ref @ z)
        x /= np.linalg.norm(x)
        y = np.cross(z, x)
    else:
        x = d
        z = world[0] - x * float(world[0] @ x)              # Z as upright as it can be
        if np.linalg.norm(z) < 1e-6:                        # a vertical edge: Y instead
            z = world[1] - x * float(world[1] @ x)
        z /= np.linalg.norm(z)
        y = np.cross(z, x)
    return {"x": tuple(map(float, x)), "y": tuple(map(float, y)), "z": tuple(map(float, z))}


class Guides(QFrame):
    """The column of guide buttons, a child of the viewport."""

    def __init__(self, panel) -> None:
        vp = panel.app.viewport
        super().__init__(vp)
        self.panel = panel
        self.armed = None                 # "upto" | "anchor" | "orient" | None
        self.upto_dir = None              # the arrow clicked first, for Up to
        self.hover = None                 # (point, kind, direction) under the cursor
        self._cands = None
        self.setObjectName("subdGuides")
        self.setStyleSheet("#subdGuides { background: rgba(250, 250, 250, 210);"
                           " border: 1px solid rgba(0, 0, 0, 60); border-radius: 4px; }")
        lay = QVBoxLayout(self)
        lay.setContentsMargins(3, 3, 3, 3)
        lay.setSpacing(2)
        from .icons import tool_icon
        self.buttons = {}
        for key, icon, label, tip in GUIDES:
            b = QToolButton(self)
            b.setIcon(tool_icon(icon))
            b.setIconSize(QSize(24, 24))
            b.setFixedSize(32, 32)
            b.setAutoRaise(True)
            b.setCheckable(key != "reset")
            b.setToolTip(f"<b>{T(label)}</b><br>{T(tip)}")
            b.clicked.connect(lambda _c=False, k=key: self.pick(k))
            lay.addWidget(b)
            self.buttons[key] = b
        self.adjustSize()
        self.move(10, 10)
        self.hide()

    # ---- state ------------------------------------------------------------------------
    def pick(self, key: str) -> None:
        pn = self.panel
        if key == "reset":
            pn.set_anchor(None)
            pn.set_orient(None)
            self.disarm()
            pn._say(T("Handle back on the world axes"))
            return
        if self.armed == key:
            self.disarm()
            return
        self.armed = key
        self.upto_dir = None
        self._cands = None
        for k, b in self.buttons.items():
            b.setChecked(k == key)
        pn._say({
            "upto": T("Click an arrow of the handle to go along it, or the target directly "
                      "(Esc cancels)"),
            "anchor": T("Click where the handle goes: a point, an edge or a face (Esc cancels)"),
            "orient": T("Click an edge or a face to turn the handle onto it (Esc cancels)"),
        }[key])
        pn.app.viewport.setFocus()
        pn.app.viewport.update()

    def disarm(self) -> None:
        self.armed = None
        self.upto_dir = None
        self.hover = None
        for b in self.buttons.values():
            b.setChecked(False)
        self.panel.app.viewport.update()

    def refresh(self, shown: bool) -> None:
        """Show the column while the handles show (called when the view is drawn)."""
        if not shown and self.armed is not None:
            shown = True                                    # keep it while a guide waits
        if shown:
            self._place()
        if shown != self.isVisible():
            self.setVisible(shown)
            if shown:
                self.raise_()

    def _place(self) -> None:
        """Top left of the view, below any floating palette that covers that corner."""
        from PySide6.QtCore import QPoint, QRect
        vp = self.panel.app.viewport
        y = 10
        me = QRect(10, y, self.width(), self.height())
        for r in getattr(self.panel, "ribbons", ()) or ():
            try:
                if not r.isVisible():
                    continue
                tl = vp.mapFromGlobal(r.mapToGlobal(QPoint(0, 0)))
                box = QRect(tl, r.size())
            except Exception:                                    # noqa: BLE001
                continue
            if box.left() <= me.right() + 4 and box.right() >= me.left() - 4 \
                    and box.top() <= me.bottom() + 4:
                y = max(y, box.bottom() + 8)
                me.moveTop(y)
        y = min(y, max(10, vp.height() - self.height() - 10))
        if self.pos().y() != y or self.pos().x() != 10:
            self.move(10, y)

    # ---- picking ----------------------------------------------------------------------
    def _snap(self, px: float, py: float):
        mv = getattr(self.panel, "move_panel", None)
        if mv is None:
            return None
        if self._cands is None:
            skip = ()
            if self.armed == "upto":                 # the curves that travel are no target
                info = self.panel._curve_set()
                if info is not None:
                    skip = {c["id"] for c in info[0]}
            self._cands = mv._candidates(only_active=False,
                                         keep_selection=self.armed != "upto",
                                         skip_curves=skip)
        return mv.snap_in(self._cands, px, py)

    def handle(self, ev, t) -> bool:
        """Mouse and keys while a guide waits for its click. True = used."""
        if self.armed is None:
            return False
        pn = self.panel
        vp = pn.app.viewport
        if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and ev.key() == Qt.Key_Escape:
            if t == QEvent.KeyPress:
                self.disarm()
                pn._say(T("Cancelled"))
            ev.accept()
            return True
        if t == QEvent.MouseButtonPress and ev.button() == Qt.RightButton:
            self.disarm()
            return True
        if t == QEvent.MouseMove and not ev.buttons():
            p = ev.position()
            self.hover = self._snap(p.x(), p.y())
            vp.update()
            return True
        if t == QEvent.MouseButtonRelease:
            return True
        if t != QEvent.MouseButtonPress or ev.button() != Qt.LeftButton:
            return False
        p = ev.position()
        if self.armed == "upto" and self.upto_dir is None:
            axis = pn.arrow_under(p)
            if axis is not None:
                self.upto_dir = tuple(pn.frame()[axis])
                pn._say(T("Along {axis}: now click the target", axis=axis.upper()))
                vp.update()
                return True
        hit = self._snap(p.x(), p.y())
        if hit is None:
            pn._say(T("Nothing to snap to here"))
            return True
        point, kind, direction = hit
        key = self.armed
        if key == "anchor":
            pn.set_anchor(point)
            pn._say(T("Handle placed: {what}", what=T(kind).lower()))
        elif key == "orient":
            fr = frame_from(kind, direction)
            if fr is None:
                pn._say(T("Click an edge or a face to orient the handle"))
                return True
            pn.set_orient(fr)
            pn._say(T("Handle turned onto: {what}", what=T(kind).lower()))
        elif key == "upto":
            pn.move_handle_to(point, self.upto_dir)
        self.disarm()
        return True

    def draw(self, painter) -> None:
        if self.armed is None:
            return
        app = self.panel.app
        if self.upto_dir is not None:
            c = self.panel.guide_centre()           # the piece's handle or the curves'
            if c is not None:
                c = np.array(c)
                d = np.array(self.upto_dir)
                ends = np.array([c - d * 1e3, c + d * 1e3])
                xs, ys, _f = app.world_to_pixels(ends)
                painter.setPen(QPen(QColor(235, 170, 20), 1.4, Qt.DashLine))
                painter.drawLine(QPointF(xs[0], ys[0]), QPointF(xs[1], ys[1]))
        if self.hover is None:
            return
        pt, kind, _d = self.hover
        xs, ys, front = app.world_to_pixels(np.array([pt], dtype=float))
        if not front[0]:
            return
        painter.setPen(QPen(QColor(255, 120, 0), 2))
        painter.setBrush(QBrush(QColor(255, 120, 0, 110)))
        painter.drawEllipse(QPointF(xs[0], ys[0]), 7, 7)
        painter.setPen(QColor(255, 120, 0))
        painter.drawText(QPointF(xs[0] + 10, ys[0] - 10), T(kind))
