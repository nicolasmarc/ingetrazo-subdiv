"""The "Sketch" block of the SubD panel: draw polylines, rectangles, circles and arcs on a
working plane (top, side or front), as straight segments, to extrude or loft later.

Click to add points; points snap to the other curves' points and to the origin; Shift keeps
a segment horizontal or vertical; Enter, a double click or a right click ends a polyline;
Esc cancels. Everything is saved in the document (see sketch.py and docstore.py)."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QVector3D
from PySide6.QtWidgets import (
    QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel, QListWidget, QPushButton, QSpinBox,
    QToolButton, QVBoxLayout, QWidget,
)

from . import docstore, sketch
from .lang import T

ORANGE = QColor(232, 112, 42)

# key, label, hint for the steps
TOOLS = (
    ("poly", "Polyline", "Click the points; Enter, double click or right click ends it; "
                          "click the first point to close."),
    ("rect", "Rectangle", "Click two opposite corners."),
    ("circle", "Circle", "Click the centre, then a point on the circle."),
    ("circle3", "Circle, 3 points", "Click three points on the circle."),
    ("arc3", "Arc, 3 points", "Click the start, a point on the arc, then the end."),
    ("edit", "Move points", "Drag a point to move it; click a curve to select it; "
                            "Delete removes the selected curve."),
)
STEPS = {"poly": None, "rect": 2, "circle": 2, "circle3": 3, "arc3": 3}


def _icon(key) -> QIcon:
    pm = QPixmap(26, 26)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(60, 60, 60), 1.6))
    p.setBrush(Qt.NoBrush)
    dot = QColor(232, 112, 42)
    if key == "poly":
        pts = [QPointF(4, 20), QPointF(10, 7), QPointF(17, 16), QPointF(22, 5)]
        for a, b in zip(pts, pts[1:]):
            p.drawLine(a, b)
    elif key == "rect":
        p.drawRect(5, 7, 16, 12)
        pts = [QPointF(5, 7), QPointF(21, 19)]
    elif key == "circle":
        p.drawEllipse(QPointF(13, 13), 8, 8)
        pts = [QPointF(13, 13)]
    elif key == "circle3":
        p.drawEllipse(QPointF(13, 13), 8, 8)
        pts = [QPointF(13, 5), QPointF(21, 13), QPointF(7, 19)]
    elif key == "arc3":
        p.drawArc(4, 8, 18, 18, 20 * 16, 140 * 16)
        pts = [QPointF(5, 18), QPointF(13, 8), QPointF(21, 18)]
    else:                                                  # edit: an arrow with a point
        p.drawLine(5, 5, 14, 22)
        p.drawLine(14, 22, 16, 14)
        p.drawLine(16, 14, 22, 12)
        p.drawLine(22, 12, 5, 5)
        pts = []
    if key != "poly":
        pass
    p.setPen(Qt.NoPen)
    p.setBrush(dot)
    for q in (pts if key != "poly" else [QPointF(4, 20), QPointF(10, 7), QPointF(17, 16), QPointF(22, 5)]):
        p.drawEllipse(q, 2.2, 2.2)
    p.end()
    return QIcon(pm)


class SketchPanel(QWidget):
    def __init__(self, panel) -> None:
        super().__init__()
        self.panel = panel
        self.app = panel.app
        self.curves: list = []
        self.tool = None                  # the sketch tool in use (None: not sketching)
        self.pts: list = []               # (u, v) points clicked so far for the shape in progress
        self.cursor = None                # (u, v) under the mouse, snapped
        self.snapped = False
        self.sel = None                   # id of the selected curve
        self._drag = None                 # {"id", "i", "start"} while a point is dragged
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Plane")))
        self.view = QComboBox()
        for key, label in (("top", "Top (XY)"), ("side", "Side (XZ)"), ("front", "Front (YZ)")):
            self.view.addItem(T(label), key)
        self.view.currentIndexChanged.connect(lambda *_: self._plane_changed())
        row.addWidget(self.view, 1)
        self.offset = QDoubleSpinBox()
        self.offset.setRange(-100000.0, 100000.0)
        self.offset.setKeyboardTracking(False)
        self.offset.setToolTip(T("Distance of the working plane from the origin."))
        self.offset.valueChanged.connect(lambda *_: self.app.viewport.update())
        row.addWidget(self.offset, 1)
        lay.addLayout(row)
        grid = QHBoxLayout()
        self.btns = {}
        for key, label, hint in TOOLS:
            b = QToolButton()
            b.setCheckable(True)
            b.setIcon(_icon(key))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(34, 34)
            b.setAutoRaise(True)
            b.setToolTip(f"{T(label)} — {T(hint)}")
            b.clicked.connect(lambda _c=False, k=key: self.choose(k))
            grid.addWidget(b)
            self.btns[key] = b
        grid.addStretch(1)
        lay.addLayout(grid)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        lay.addWidget(self.hint)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Segments in a circle")))
        self.seg = QSpinBox()
        self.seg.setRange(8, 360)
        self.seg.setValue(48)
        self.seg.setToolTip(T("A circle is cut into this many straight segments."))
        row.addWidget(self.seg)
        lay.addLayout(row)
        self.list = QListWidget()
        self.list.setMaximumHeight(84)
        self.list.currentRowChanged.connect(self._list_pick)
        lay.addWidget(self.list)
        self.del_btn = QPushButton(T("Delete curve"))
        self.del_btn.clicked.connect(self.delete_selected)
        lay.addWidget(self.del_btn)
        self.units_changed()

    # ---- state ---------------------------------------------------------------------
    @property
    def active(self) -> bool:
        return self.tool is not None

    def _scale(self) -> float:
        return float(getattr(self.panel, "_scale", 1.0)) or 1.0

    def units_changed(self) -> None:
        from . import panel as _p
        sc = self._scale()
        keep = self.offset.value() * getattr(self, "_last_scale", sc)
        self._last_scale = sc
        self.offset.blockSignals(True)
        self.offset.setSuffix(_p._SUFFIX.get(getattr(self.panel, "_unit", "m"), " m"))
        self.offset.setDecimals(self.panel._decimals())
        self.offset.setValue(keep / sc)
        self.offset.blockSignals(False)

    def _plane(self):
        return self.view.currentData() or "top", self.offset.value() * self._scale()

    def _plane_changed(self) -> None:
        self.pts = []
        self.cursor = None
        self.app.viewport.update()

    def choose(self, key) -> None:
        """Start (or stop, if it is already the tool) a sketch tool."""
        if self.tool == key:
            key = None
        self.tool = key
        self.pts = []
        self.cursor = None
        self._drag = None
        for k, b in self.btns.items():
            b.setChecked(k == key)
        text = {k: h for k, _l, h in TOOLS}.get(key)
        self.hint.setText(T(text) if text else "")
        self.app.viewport.update()

    # ---- document ------------------------------------------------------------------
    def load(self) -> None:
        curves = docstore.read(self.app).get("curves", [])
        if curves == self.curves:
            return
        self.curves = curves
        self._fill_list()
        self.app.viewport.update()

    def _fill_list(self) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.curves:
            self.list.addItem(c.get("name", "?"))
        self.list.blockSignals(False)
        for i, c in enumerate(self.curves):
            if c.get("id") == self.sel:
                self.list.setCurrentRow(i)

    def _save(self) -> None:
        docstore.write_key(self.app, "curves", self.curves)

    def _list_pick(self, row) -> None:
        if 0 <= row < len(self.curves):
            self.sel = self.curves[row]["id"]
            self.app.viewport.update()

    def delete_selected(self) -> None:
        if self.sel is None:
            return
        self.curves = [c for c in self.curves if c["id"] != self.sel]
        self.sel = None
        self._fill_list()
        self._save()
        self.app.viewport.update()

    # ---- geometry under the mouse ----------------------------------------------------
    def _hit_uv(self, x, y):
        """The (u, v) on the working plane under the pixel, or None."""
        vp = self.app.viewport
        view, off = self._plane()
        o, ray = vp._pixel_to_ray(x, y)
        if o is None:
            return None
        n = sketch.plane_normal(view)
        p = vp._ray_plane(o, ray, QVector3D(*[float(c) for c in sketch.plane_origin(view, off)]),
                          QVector3D(*[float(c) for c in n]))
        if p is None:
            return None
        return tuple(sketch.to_plane(view, [(p.x(), p.y(), p.z())])[0])

    def _candidates(self):
        view, off = self._plane()
        pts = [sketch.to_world(view, off, [(0.0, 0.0)])[0]]
        for c in self.curves:
            pts += [np.array(p) for p in c["pts"]]
        if self.pts:
            pts += list(sketch.to_world(view, off, self.pts))
        return np.array(pts)

    def _point_at(self, ev, shift=False):
        """The (u, v) for a mouse event: snapped to a candidate point, or free (with Shift
        held, kept horizontal or vertical from the last point)."""
        pos = ev.position()
        uv = self._hit_uv(pos.x(), pos.y())
        if uv is None:
            return None, False
        view, off = self._plane()
        snap = sketch.snap_point(None, self._candidates(), self.app.world_to_pixels,
                                 (pos.x(), pos.y()))
        if snap is not None:
            return tuple(sketch.to_plane(view, [snap])[0]), True
        if shift and self.pts:
            uv = sketch.ortho(self.pts[-1], uv)
        return uv, False

    # ---- mouse and keys (called by the panel's event filter) --------------------------
    def _usable(self) -> bool:
        vp = self.app.viewport
        return self.tool is not None and \
            getattr(getattr(vp, "active_tool", None), "name", "") == "Select"

    def press(self, ev, dbl=False) -> bool:
        if not self._usable() or ev.button() != Qt.LeftButton:
            return False
        if ev.modifiers() & (Qt.AltModifier | Qt.ControlModifier):
            return False
        if self.tool == "edit":
            return self._press_edit(ev)
        uv, snapped = self._point_at(ev, bool(ev.modifiers() & Qt.ShiftModifier))
        if uv is None:
            return True
        if self.tool == "poly":
            if dbl:
                self.finish()
                return True
            if len(self.pts) >= 3 and math.hypot(uv[0] - self.pts[0][0], uv[1] - self.pts[0][1]) < 1e-9:
                self.finish(closed=True)
                return True
            if self.pts and uv == self.pts[-1]:
                return True
            self.pts.append(uv)
        else:
            self.pts.append(uv)
            if len(self.pts) >= STEPS[self.tool]:
                self._make_shape()
        self.cursor = uv
        self.app.viewport.update()
        return True

    def move(self, ev) -> bool:
        if self.tool is None:
            return False
        if self._drag is not None:
            if not (ev.buttons() & Qt.LeftButton):
                self._drag = None
                return False
            return self._drag_move(ev)
        if self._usable() and not ev.buttons():
            self.cursor, self.snapped = self._point_at(ev, bool(ev.modifiers() & Qt.ShiftModifier))
            self.app.viewport.update()
        return False

    def release(self, ev) -> bool:
        if self._drag is None:
            return False
        d, self._drag = self._drag, None
        if d.get("moved"):
            self._save()
        return True

    def key(self, ev, press) -> bool:
        """Esc, Enter and Delete. Returns True when the key was used."""
        k = ev.key()
        if k == Qt.Key_Escape:
            if press:
                if self.pts:
                    self.pts = []
                else:
                    self.choose(None)
                self.app.viewport.update()
            ev.accept()
            return True
        if k in (Qt.Key_Return, Qt.Key_Enter) and self.tool == "poly" and self.pts:
            if press:
                self.finish()
            ev.accept()
            return True
        if k in (Qt.Key_Delete, Qt.Key_Backspace) and self.sel is not None and self.tool == "edit":
            if press:
                self.delete_selected()
            ev.accept()
            return True
        return False

    def context(self, ev) -> bool:
        """Right click while a polyline is in progress ends it."""
        if self.tool == "poly" and self.pts:
            self.finish()
            return True
        return False

    # ---- making curves -----------------------------------------------------------------
    def _add(self, kind, uv, closed) -> None:
        view, off = self._plane()
        cid = sketch.next_id(self.curves)
        names = {"poly": "Polyline", "rect": "Rectangle", "circle": "Circle",
                 "circle3": "Circle", "arc3": "Arc"}
        c = sketch.new_curve(cid, kind, view, off, sketch.to_world(view, off, uv), closed,
                             name=f"{T(names[kind])} {cid}")
        self.curves = list(self.curves) + [c]
        self.sel = cid
        self._fill_list()
        self._save()

    def finish(self, closed=False) -> None:
        if len(self.pts) >= 2:
            self._add("poly", np.array(self.pts), closed)
        self.pts = []
        self.app.viewport.update()

    def _make_shape(self) -> None:
        p, t = self.pts, self.tool
        self.pts = []
        if t == "rect":
            if abs(p[0][0] - p[1][0]) < 1e-9 or abs(p[0][1] - p[1][1]) < 1e-9:
                return
            self._add("rect", sketch.rect_pts(p[0], p[1]), True)
        elif t == "circle":
            r = math.hypot(p[1][0] - p[0][0], p[1][1] - p[0][1])
            if r < 1e-9:
                return
            self._add("circle", sketch.circle_pts(p[0], r, self.seg.value()), True)
        elif t == "circle3":
            hit = sketch.circle_from_3(*p)
            if hit is None:
                self.panel.status.setText(T("The three points line up: no circle."))
                return
            self._add("circle3", sketch.circle_pts(hit[0], hit[1], self.seg.value()), True)
        elif t == "arc3":
            pts = sketch.arc_pts(*p)
            if pts is None:
                self.panel.status.setText(T("The three points line up: no arc."))
                return
            self._add("arc3", pts, False)

    # ---- editing -----------------------------------------------------------------------
    def _press_edit(self, ev) -> bool:
        pos = ev.position()
        best = None
        for c in self.curves:
            px, py, fr = self.app.world_to_pixels(np.array(c["pts"]))
            d = np.hypot(np.asarray(px) - pos.x(), np.asarray(py) - pos.y())
            d = np.where(np.asarray(fr), d, np.inf)
            i = int(np.argmin(d))
            if d[i] <= 10.0 and (best is None or d[i] < best[0]):
                best = (d[i], c, i)
        if best is not None:
            _d, c, i = best
            self.sel = c["id"]
            self._fill_list()
            view, off = c["view"], c["offset"]
            self._drag = {"id": c["id"], "i": i, "moved": False}
            self.app.viewport.update()
            return True
        # a click near a segment selects the curve
        for c in self.curves:
            for a, b in sketch.segments(c):
                px, py, fr = self.app.world_to_pixels(np.array([a, b]))
                if not bool(np.all(fr)):
                    continue
                ax, ay, bx, by = float(px[0]), float(py[0]), float(px[1]), float(py[1])
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((pos.x() - ax) * dx + (pos.y() - ay) * dy) / L2))
                if math.hypot(pos.x() - (ax + t * dx), pos.y() - (ay + t * dy)) <= 7.0:
                    self.sel = c["id"]
                    self._fill_list()
                    self.app.viewport.update()
                    return True
        if self.sel is not None:
            self.sel = None
            self._fill_list()
            self.app.viewport.update()
        return False

    def _drag_move(self, ev) -> bool:
        d = self._drag
        c = next((c for c in self.curves if c["id"] == d["id"]), None)
        if c is None:
            self._drag = None
            return False
        pos = ev.position()
        vp = self.app.viewport
        view, off = c["view"], c["offset"]
        o, ray = vp._pixel_to_ray(pos.x(), pos.y())
        if o is None:
            return True
        p = vp._ray_plane(o, ray, QVector3D(*[float(x) for x in sketch.plane_origin(view, off)]),
                          QVector3D(*[float(x) for x in sketch.plane_normal(view)]))
        if p is None:
            return True
        w = np.array([p.x(), p.y(), p.z()])
        cand = [np.array(q) for cc in self.curves for j, q in enumerate(cc["pts"])
                if not (cc["id"] == d["id"] and j == d["i"])]
        snap = sketch.snap_point(None, np.array(cand), self.app.world_to_pixels,
                                 (pos.x(), pos.y())) if cand else None
        if snap is not None:
            w = np.array(snap, dtype=float)
        iu, iv, inn = sketch.plane_axes(view)
        w[inn] = off
        c["pts"][d["i"]] = [float(x) for x in w]
        d["moved"] = True
        vp.update()
        return True

    # ---- drawing -------------------------------------------------------------------------
    def draw(self, viewport, painter) -> None:
        if not self.curves and not self.pts:
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        for c in self.curves:
            self._draw_curve(painter, c, c["id"] == self.sel)
        if self.pts and self.tool is not None:
            self._draw_progress(painter)
        if self.tool is not None and self.cursor is not None and self.snapped:
            view, off = self._plane()
            px, py, fr = self.app.world_to_pixels(sketch.to_world(view, off, [self.cursor]))
            if bool(np.all(fr)):
                painter.setPen(QPen(ORANGE, 1.5))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(float(px[0]) - 5, float(py[0]) - 5, 10, 10)
        painter.restore()

    def _draw_curve(self, painter, c, selected) -> None:
        pts = np.array(c["pts"])
        if len(pts) < 2:
            return
        full = np.vstack([pts, pts[:1]]) if c.get("closed") and len(pts) > 2 else pts
        px, py, fr = self.app.world_to_pixels(full)
        painter.setPen(QPen(ORANGE if selected else QColor(30, 90, 160), 2.2 if selected else 1.6))
        for i in range(len(full) - 1):
            if fr[i] and fr[i + 1]:
                painter.drawLine(float(px[i]), float(py[i]), float(px[i + 1]), float(py[i + 1]))
        if selected or self.tool == "edit":
            painter.setPen(Qt.NoPen)
            painter.setBrush(ORANGE if selected else QColor(30, 90, 160))
            px, py, fr = self.app.world_to_pixels(pts)
            for x, y, f in zip(px, py, fr):
                if f:
                    painter.drawEllipse(QPointF(float(x), float(y)), 3.2, 3.2)

    def _draw_progress(self, painter) -> None:
        view, off = self._plane()
        pts = list(self.pts)
        if self.cursor is not None:
            pts = pts + [self.cursor]
        t = self.tool
        shape = None
        if t == "poly":
            shape = np.array(pts)
        elif t == "rect" and len(pts) >= 2:
            shape = np.vstack([sketch.rect_pts(pts[0], pts[1]), sketch.rect_pts(pts[0], pts[1])[:1]])
        elif t == "circle" and len(pts) >= 2:
            r = math.hypot(pts[1][0] - pts[0][0], pts[1][1] - pts[0][1])
            if r > 1e-9:
                s = sketch.circle_pts(pts[0], r, self.seg.value())
                shape = np.vstack([s, s[:1]])
        elif t == "circle3" and len(pts) >= 3:
            hit = sketch.circle_from_3(*pts[:3])
            if hit is not None:
                s = sketch.circle_pts(hit[0], hit[1], self.seg.value())
                shape = np.vstack([s, s[:1]])
        elif t == "arc3" and len(pts) >= 3:
            shape = sketch.arc_pts(*pts[:3])
        if shape is None and len(pts) >= 2:
            shape = np.array(pts)
        painter.setPen(QPen(ORANGE, 1.6, Qt.DashLine))
        if shape is not None and len(shape) >= 2:
            px, py, fr = self.app.world_to_pixels(sketch.to_world(view, off, shape))
            for i in range(len(shape) - 1):
                if fr[i] and fr[i + 1]:
                    painter.drawLine(float(px[i]), float(py[i]), float(px[i + 1]), float(py[i + 1]))
        painter.setPen(Qt.NoPen)
        painter.setBrush(ORANGE)
        px, py, fr = self.app.world_to_pixels(sketch.to_world(view, off, self.pts))
        for x, y, f in zip(px, py, fr):
            if f:
                painter.drawEllipse(QPointF(float(x), float(y)), 3.5, 3.5)
