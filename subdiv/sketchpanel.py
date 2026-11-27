"""The "Sketch" block of the SubD panel: draw polylines, rectangles, circles, arcs, ellipses,
polygons and control-point curves on a working plane (top, side or front), always as straight
segments; edit them (points, offset, mirror, fillet, cuts, weld...) and turn them into SubD
cages (fill, extrude).

Click to add points; points snap to the other curves' points and to the origin; Shift keeps
a segment horizontal or vertical; Enter, a double click or a right click ends a polyline;
Esc cancels. Everything is saved in the document (see sketch.py and docstore.py)."""
from __future__ import annotations

import math

import numpy as np
from PySide6.QtCore import QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QVector3D
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel, QListWidget,
    QPushButton, QSpinBox, QToolButton, QVBoxLayout, QWidget,
)

from . import docstore, sketch
from .lang import T

ORANGE = QColor(232, 112, 42)
BLUE = QColor(30, 90, 160)

TOOLS = (
    ("poly", "Polyline", "Click the points; Enter, double click or right click ends it; "
                          "click the first point to close."),
    ("spline", "Control-point curve", "Click the control points of a smooth curve (cut into "
                                      "straight segments); Enter or right click ends it; "
                                      "click the first point to close."),
    ("rect", "Rectangle", "Click two opposite corners."),
    ("ellipse", "Ellipse", "Click two opposite corners of its box."),
    ("polygon", "Regular polygon", "Click the centre, then a corner."),
    ("circle", "Circle", "Click the centre, then a point on the circle."),
    ("circle3", "Circle, 3 points", "Click three points on the circle."),
    ("arc3", "Arc, 3 points", "Click the start, a point on the arc, then the end."),
    ("edit", "Move points", "Drag a point to move it, drag a selected curve to move it whole; "
                            "click a curve to select it; Delete removes the selected curve."),
)
STEPS = {"poly": None, "spline": None, "rect": 2, "ellipse": 2, "polygon": 2, "circle": 2,
         "circle3": 3, "arc3": 3}
NAMES = {"poly": "Polyline", "spline": "Control-point curve", "rect": "Rectangle",
         "ellipse": "Ellipse", "polygon": "Regular polygon", "circle": "Circle",
         "circle3": "Circle", "arc3": "Arc"}
PER_SPAN = 8


def _icon(key) -> QIcon:
    pm = QPixmap(26, 26)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor(60, 60, 60), 1.6))
    p.setBrush(Qt.NoBrush)
    pts = []
    if key == "poly":
        pts = [QPointF(4, 20), QPointF(10, 7), QPointF(17, 16), QPointF(22, 5)]
        for a, b in zip(pts, pts[1:]):
            p.drawLine(a, b)
    elif key == "spline":
        pts = [QPointF(3, 19), QPointF(10, 6), QPointF(17, 18), QPointF(23, 7)]
        from PySide6.QtGui import QPainterPath
        path = QPainterPath(pts[0])
        path.cubicTo(QPointF(6, 8), QPointF(8, 4), pts[1])
        path.cubicTo(QPointF(13, 9), QPointF(14, 20), pts[2])
        path.cubicTo(QPointF(20, 17), QPointF(21, 10), pts[3])
        p.drawPath(path)
    elif key == "rect":
        p.drawRect(5, 7, 16, 12)
        pts = [QPointF(5, 7), QPointF(21, 19)]
    elif key == "ellipse":
        p.drawEllipse(QPointF(13, 13), 10, 6)
        pts = [QPointF(13, 13)]
    elif key == "polygon":
        c = [QPointF(13 + 9 * math.cos(math.radians(90 + 60 * k)),
                     13 - 9 * math.sin(math.radians(90 + 60 * k))) for k in range(6)]
        p.drawPolygon(c)
        pts = [c[0]]
    elif key == "circle":
        p.drawEllipse(QPointF(13, 13), 8, 8)
        pts = [QPointF(13, 13)]
    elif key == "circle3":
        p.drawEllipse(QPointF(13, 13), 8, 8)
        pts = [QPointF(13, 5), QPointF(21, 13), QPointF(7, 19)]
    elif key == "arc3":
        p.drawArc(4, 8, 18, 18, 20 * 16, 140 * 16)
        pts = [QPointF(5, 18), QPointF(13, 8), QPointF(21, 18)]
    else:                                                  # edit: an arrow
        p.drawLine(5, 5, 14, 22)
        p.drawLine(14, 22, 16, 14)
        p.drawLine(16, 14, 22, 12)
        p.drawLine(22, 12, 5, 5)
    p.setPen(Qt.NoPen)
    p.setBrush(ORANGE)
    for q in pts:
        p.drawEllipse(q, 2.2, 2.2)
    p.end()
    return QIcon(pm)


class SketchPanel(QWidget):
    def __init__(self, panel) -> None:
        super().__init__()
        self.panel = panel
        self.app = panel.app
        self.curves: list = []
        self.tool = None
        self.pts: list = []
        self.cursor = None
        self.snapped = False
        self.sel = None
        self.sel_pt = None
        self._drag = None
        self._lens: list = []             # (spin, default in metres) shown in document units
        self._last_scale = self._scale()
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Plane")))
        self.view = QComboBox()
        for key, label in (("top", "Top (XY)"), ("side", "Side (XZ)"), ("front", "Front (YZ)")):
            self.view.addItem(T(label), key)
        self.view.currentIndexChanged.connect(lambda *_: self._plane_changed())
        row.addWidget(self.view, 1)
        self.offset = self._len_spin(0.0)
        self.offset.setToolTip(T("Distance of the working plane from the origin."))
        self.offset.valueChanged.connect(lambda *_: self.app.viewport.update())
        row.addWidget(self.offset, 1)
        lay.addLayout(row)
        grid = QGridLayout()
        grid.setSpacing(2)
        self.btns = {}
        for i, (key, label, hint) in enumerate(TOOLS):
            b = QToolButton()
            b.setCheckable(True)
            b.setIcon(_icon(key))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(34, 34)
            b.setAutoRaise(True)
            b.setToolTip(f"{T(label)} — {T(hint)}")
            b.clicked.connect(lambda _c=False, k=key: self.choose(k))
            grid.addWidget(b, i // 5, i % 5)
            self.btns[key] = b
        lay.addLayout(grid)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        lay.addWidget(self.hint)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Segments in a circle")))
        self.seg = QSpinBox()
        self.seg.setRange(8, 360)
        self.seg.setValue(24)
        self.seg.setToolTip(T("A circle is cut into this many straight segments."))
        row.addWidget(self.seg)
        row.addWidget(QLabel(T("Polygon sides")))
        self.sides = QSpinBox()
        self.sides.setRange(3, 64)
        self.sides.setValue(6)
        row.addWidget(self.sides)
        lay.addLayout(row)

        # ---- the curves ----
        self.list = QListWidget()
        self.list.setMaximumHeight(96)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setToolTip(T("Ctrl-click or Shift-click several curves to loft or sweep them."))
        self.list.currentRowChanged.connect(self._list_pick)
        lay.addWidget(self.list)
        self.info = QLabel()
        lay.addWidget(self.info)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Points")))
        self.npts = QSpinBox()
        self.npts.setRange(2, 2000)
        self.npts.setKeyboardTracking(False)
        self.npts.setToolTip(T("Number of points of the selected curve: they are spread evenly "
                               "along it."))
        self.npts.valueChanged.connect(self._points_changed)
        row.addWidget(self.npts)
        self.del_btn = QPushButton(T("Delete curve"))
        self.del_btn.clicked.connect(self.delete_selected)
        row.addWidget(self.del_btn)
        lay.addLayout(row)

        # ---- operations on the selected curve ----
        g = QGridLayout()
        g.setSpacing(3)
        self.off_d = self._len_spin(0.05, signed=True)
        g.addWidget(self._btn("Offset", self.op_offset,
                              "Parallel copy of the selected curve at this distance "
                              "(outward for a closed shape; negative: inward)."), 0, 0)
        g.addWidget(self.off_d, 0, 1)
        self.mir_axis = QComboBox()
        for k, lab in enumerate(("X = 0", "Y = 0", "Z = 0")):
            self.mir_axis.addItem(lab, k)
        self.mir_axis.setCurrentIndex(1)
        g.addWidget(self._btn("Mirror", self.op_mirror,
                              "Copy of the selected curve reflected through this plane."), 1, 0)
        g.addWidget(self.mir_axis, 1, 1)
        self.fil_r = self._len_spin(0.05)
        g.addWidget(self._btn("Fillet", self.op_fillet,
                              "Round the selected point (Move points tool), or every sharp "
                              "corner of the selected curve, with this radius."), 2, 0)
        g.addWidget(self.fil_r, 2, 1)
        g.addWidget(self._btn("Chamfer", self.op_chamfer,
                              "Cut the selected point, or every sharp corner, at this "
                              "distance."), 3, 0)
        g.addWidget(self._btn("Cut at point", self.op_cut_point,
                              "Cut the selected curve in two at the selected point."), 3, 1)
        self.cut_axis = QComboBox()
        for k, lab in enumerate(("X =", "Y =", "Z =")):
            self.cut_axis.addItem(lab, k)
        self.cut_val = self._len_spin(0.0, signed=True)
        g.addWidget(self._btn("Cut at plane", self.op_cut_plane,
                              "Cut the selected curve where it crosses this plane."), 4, 0)
        h = QHBoxLayout()
        h.addWidget(self.cut_axis)
        h.addWidget(self.cut_val)
        g.addLayout(h, 4, 1)
        g.addWidget(self._btn("Cut at crossings", self.op_cut_cross,
                              "Cut the selected curve and the curves it crosses, on the same "
                              "plane, at the crossing points."), 5, 0, 1, 2)
        self.weld_tol = self._len_spin(0.002)
        g.addWidget(self._btn("Weld", self.op_weld,
                              "Join the selected curve to the curves whose ends are within "
                              "this distance of its own."), 6, 0)
        g.addWidget(self.weld_tol, 6, 1)
        g.addWidget(self._btn("Project onto the plane", self.op_project,
                              "Copy of the selected curve flattened onto the working plane "
                              "chosen above."), 7, 0, 1, 2)
        lay.addLayout(g)

        # ---- to SubD ----
        lay.addWidget(QLabel(T("Make a SubD from the selected curve(s)")))
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Distance")))
        self.ext_d = self._len_spin(0.5, signed=True)
        row.addWidget(self.ext_d)
        row.addWidget(QLabel(T("Segments")))
        self.ext_n = QSpinBox()
        self.ext_n.setRange(1, 64)
        self.ext_n.setValue(1)
        row.addWidget(self.ext_n)
        lay.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Direction")))
        self.ext_dir = QComboBox()
        for lab, k in (("Plane normal", -1), ("X axis", 0), ("Y axis", 1), ("Z axis", 2)):
            self.ext_dir.addItem(T(lab), k)
        row.addWidget(self.ext_dir, 1)
        self.both = QCheckBox(T("Both sides"))
        row.addWidget(self.both)
        lay.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("Size at the end (%)")))
        self.taper = QSpinBox()
        self.taper.setRange(1, 500)
        self.taper.setValue(100)
        self.taper.setToolTip(T("100 keeps the shape; less narrows it towards the far end."))
        row.addWidget(self.taper)
        self.caps = QCheckBox(T("Close the ends"))
        self.caps.setChecked(True)
        row.addWidget(self.caps)
        lay.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(self._btn("Fill", self.make_fill,
                                "A flat SubD face inside the closed selected curve."))
        row.addWidget(self._btn("Extrude", self.make_extrude,
                                "Extrude the selected curve by this distance: a closed block, "
                                "or an open band without the ends."))
        lay.addLayout(row)
        row = QHBoxLayout()
        row.addWidget(self._btn("Loft", self.make_loft,
                                "A smooth surface through the selected curves, in order along "
                                "the direction they are spread in (use Segments between them)."))
        row.addWidget(self._btn("Sweep", self.make_sweep,
                                "Carry the selected closed curve (profile) along the other "
                                "selected curve (path)."))
        lay.addLayout(row)
        row = QHBoxLayout()
        self.rev_axis = QComboBox()
        for k, lab in enumerate(("Around X", "Around Y", "Around Z")):
            self.rev_axis.addItem(T(lab), k)
        self.rev_axis.setCurrentIndex(2)
        row.addWidget(self.rev_axis)
        self.rev_angle = QSpinBox()
        self.rev_angle.setRange(1, 360)
        self.rev_angle.setValue(360)
        self.rev_angle.setSuffix(" °")
        row.addWidget(self.rev_angle)
        self.rev_n = QSpinBox()
        self.rev_n.setRange(3, 96)
        self.rev_n.setValue(12)
        self.rev_n.setToolTip(T("Segments around the axis."))
        row.addWidget(self.rev_n)
        lay.addLayout(row)
        lay.addWidget(self._btn("Revolve", self.make_revolve,
                                "Turn the selected curve around a world axis through the "
                                "origin (a wheel, a rim, a body of revolution)."))
        self.units_changed()
        self._sync_ui()

    # ---- small helpers -------------------------------------------------------------
    def _btn(self, text, fn, tip) -> QPushButton:
        b = QPushButton(T(text))
        b.setToolTip(T(tip))
        b.clicked.connect(lambda _c=False: self._run(fn))
        return b

    def _run(self, fn) -> None:
        try:
            fn()
        except Exception as e:                                  # noqa: BLE001
            self.panel.status.setText(T("Could not apply: {err}", err=str(e)))

    def _len_spin(self, default_m, signed=False) -> QDoubleSpinBox:
        s = QDoubleSpinBox()
        s.setRange(-100000.0 if signed or default_m == 0.0 else 0.0, 100000.0)
        s.setKeyboardTracking(False)
        s.setValue(default_m / self._scale())
        self._lens.append(s)
        return s

    @property
    def active(self) -> bool:
        return self.tool is not None

    def _scale(self) -> float:
        return float(getattr(self.panel, "_scale", 1.0)) or 1.0

    def _metres(self, spin) -> float:
        return spin.value() * self._scale()

    def units_changed(self) -> None:
        from . import panel as _p
        sc = self._scale()
        old = self._last_scale
        self._last_scale = sc
        suffix = _p._SUFFIX.get(getattr(self.panel, "_unit", "m"), " m")
        dec = self.panel._decimals()
        for s in self._lens:
            keep = s.value() * old
            s.blockSignals(True)
            s.setSuffix(suffix)
            s.setDecimals(dec)
            s.setValue(keep / sc)
            s.blockSignals(False)
        self._sync_ui()

    def _plane(self):
        return self.view.currentData() or "top", self._metres(self.offset)

    def _plane_changed(self) -> None:
        self.pts = []
        self.cursor = None
        self.app.viewport.update()

    def choose(self, key) -> None:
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
        if self.sel is not None and self._sel() is None:
            self.sel = self.sel_pt = None
        self._fill_list()
        self.app.viewport.update()

    def _sel(self):
        return next((c for c in self.curves if c["id"] == self.sel), None)

    def _fill_list(self) -> None:
        self.list.blockSignals(True)
        self.list.clear()
        for c in self.curves:
            self.list.addItem(c.get("name", "?"))
        self.list.blockSignals(False)
        row = next((i for i, c in enumerate(self.curves) if c.get("id") == self.sel), -1)
        self.list.blockSignals(True)
        self.list.setCurrentRow(row)
        self.list.blockSignals(False)
        self._sync_ui()

    def _sync_ui(self) -> None:
        c = self._sel()
        self.npts.blockSignals(True)
        if c is None:
            self.info.setText("")
        else:
            self.npts.setValue(len(c["pts"]))
            L = sketch.length_of(c["pts"], c.get("closed", False)) / self._scale()
            from . import panel as _p
            self.info.setText(f'{len(c["pts"])} {T("points")} — {L:.{self.panel._decimals()}f}'
                              f'{_p._SUFFIX.get(getattr(self.panel, "_unit", "m"), " m")}')
        self.npts.blockSignals(False)

    def _save(self) -> None:
        docstore.write_key(self.app, "curves", self.curves)

    def _select(self, cid, pt=None) -> None:
        self.sel, self.sel_pt = cid, pt
        self._fill_list()
        self.app.viewport.update()

    def _list_pick(self, row) -> None:
        if 0 <= row < len(self.curves):
            self.sel, self.sel_pt = self.curves[row]["id"], None
            self._sync_ui()
            self.app.viewport.update()

    def delete_selected(self) -> None:
        if self.sel is None:
            return
        self.curves = [c for c in self.curves if c["id"] != self.sel]
        self.sel = self.sel_pt = None
        self._fill_list()
        self._save()
        self.app.viewport.update()

    def _replace(self, old_id, news) -> None:
        """Swap curve ``old_id`` for the curves ``news`` (dicts) and save."""
        out = []
        for c in self.curves:
            if c["id"] == old_id:
                out += news
            else:
                out.append(c)
        self.curves = out
        self.sel_pt = None
        if news:
            self.sel = news[0]["id"]
        self._fill_list()
        self._save()
        self.app.viewport.update()

    def _new(self, base, pts, closed=None, name=None, kind="poly", **extra) -> dict:
        ids = [int(c["id"]) for c in self.curves] + [int(getattr(self, "_tmp_id", 0))]
        nid = 1 + max(ids)
        self._tmp_id = nid
        c = sketch.new_curve(nid, kind, base["view"], base["offset"], pts,
                             base.get("closed", False) if closed is None else closed,
                             name=name or f'{base.get("name", "")}')
        c.update(extra)
        return c

    # ---- the selected curve: points, operations --------------------------------------
    def _need(self):
        c = self._sel()
        if c is None:
            self.panel.status.setText(T("Select a curve first."))
        return c

    def _points_changed(self, n) -> None:
        c = self._sel()
        if c is None:
            return
        closed = c.get("closed", False)
        n = max(3 if closed else 2, int(n))
        pts = sketch.resample(c["pts"], n, closed)
        new = self._new(c, pts, closed, c.get("name"))
        new["id"] = c["id"]
        new["kind"] = "poly"
        self._tmp_id = max(self._tmp_id, c["id"])
        self._replace(c["id"], [new])
        self.sel = c["id"]
        self._sync_ui()

    def op_offset(self) -> None:
        c = self._need()
        if c is None:
            return
        uv = sketch.to_plane(c["view"], c["pts"])
        res = sketch.offset2d(uv, self._metres(self.off_d), c.get("closed", False))
        pts = sketch.to_world(c["view"], c["offset"], res)
        self._replace_keep(c, [self._new(c, pts, name=f'{T("Offset")} {c["name"]}')])

    def _replace_keep(self, c, news) -> None:
        """Add ``news`` after curve ``c`` (which stays) and select the first one."""
        i = self.curves.index(c)
        self.curves = self.curves[:i + 1] + news + self.curves[i + 1:]
        self.sel, self.sel_pt = news[0]["id"], None
        self._fill_list()
        self._save()
        self.app.viewport.update()

    def op_mirror(self) -> None:
        c = self._need()
        if c is None:
            return
        axis = int(self.mir_axis.currentData())
        pts = sketch.mirror_pts(c["pts"], axis)
        new = self._new(c, pts, name=f'{T("Mirror")} {c["name"]}')
        if axis == sketch.plane_axes(c["view"])[2]:
            new["offset"] = -c["offset"]
        if c.get("ctrl"):
            new["ctrl"] = sketch.mirror_pts(c["ctrl"], axis).tolist()
            new["kind"] = "spline"
        self._replace_keep(c, [new])

    def _corners(self, c, r, chamfer) -> None:
        closed = c.get("closed", False)
        uv = sketch.to_plane(c["view"], c["pts"])
        idx = [self.sel_pt] if self.sel_pt is not None else sketch.sharp_corners(uv, closed)
        if not idx:
            self.panel.status.setText(T("No corner to round: pick a point first."))
            return
        res = sketch.round_corners(uv, idx, r, 6, chamfer, closed)
        pts = sketch.to_world(c["view"], c["offset"], res)
        new = self._new(c, pts, name=c["name"])
        new["id"] = c["id"]
        self._replace(c["id"], [new])
        self.sel = c["id"]
        self._sync_ui()

    def op_fillet(self) -> None:
        c = self._need()
        if c is not None:
            self._corners(c, self._metres(self.fil_r), False)

    def op_chamfer(self) -> None:
        c = self._need()
        if c is not None:
            self._corners(c, self._metres(self.fil_r), True)

    def _pieces(self, c, arrays, suffix="") -> list:
        out = []
        for k, a in enumerate(arrays):
            out.append(self._new(c, a, closed=False, name=f'{c["name"]} {chr(97 + k % 26)}'))
        return out

    def op_cut_point(self) -> None:
        c = self._need()
        if c is None:
            return
        if self.sel_pt is None:
            self.panel.status.setText(T("Pick a point first (Move points tool)."))
            return
        parts = sketch.cut_at_vertices(c["pts"], c.get("closed", False), [self.sel_pt])
        if len(parts) < 2 and not c.get("closed"):
            return
        self._replace(c["id"], self._pieces(c, parts))

    def op_cut_plane(self) -> None:
        c = self._need()
        if c is None:
            return
        parts = sketch.cut_at_plane(c["pts"], c.get("closed", False),
                                    int(self.cut_axis.currentData()), self._metres(self.cut_val))
        if len(parts) < 2:
            self.panel.status.setText(T("The curve does not cross that plane."))
            return
        self._replace(c["id"], self._pieces(c, parts))

    def op_cut_cross(self) -> None:
        c = self._need()
        if c is None:
            return
        A = np.array(c["pts"])
        ha_all = []
        cuts = {}
        for o in self.curves:
            if o["id"] == c["id"] or o["view"] != c["view"] or abs(o["offset"] - c["offset"]) > 1e-6:
                continue
            ha, hb = sketch.crossings(A, c.get("closed", False), o["pts"], o.get("closed", False),
                                      c["view"])
            if ha:
                ha_all += ha
                cuts[o["id"]] = (o, hb)
        if not ha_all:
            self.panel.status.setText(T("No crossing found on this plane."))
            return
        news_a = self._pieces(c, sketch.split_at_hits(A, c.get("closed", False), ha_all))
        out = []
        for cu in self.curves:
            if cu["id"] == c["id"]:
                out += news_a
            elif cu["id"] in cuts:
                o, hb = cuts[cu["id"]]
                self._tmp_id = max(self._tmp_id, max(int(x["id"]) for x in out + news_a + self.curves))
                out += [self._new(o, p, closed=False, name=f'{o["name"]} {chr(97 + k % 26)}')
                        for k, p in enumerate(sketch.split_at_hits(o["pts"], o.get("closed", False), hb))]
                for x in out[-3:]:
                    pass
            else:
                out.append(cu)
        ids = set()
        for x in out:                                   # make every id unique
            while x["id"] in ids:
                x["id"] += 1000
            ids.add(x["id"])
        self.curves = out
        self.sel = news_a[0]["id"]
        self.sel_pt = None
        self._fill_list()
        self._save()
        self.app.viewport.update()

    def op_weld(self) -> None:
        c = self._need()
        if c is None:
            return
        res = sketch.weld_chain(self.curves, c["id"], self._metres(self.weld_tol))
        if res is None:
            self.panel.status.setText(T("Nothing to weld within that distance."))
            return
        pts, closed, used = res
        new = self._new(c, pts, closed=closed, name=c["name"])
        out = []
        placed = False
        for cu in self.curves:
            if cu["id"] in used:
                if not placed:
                    out.append(new)
                    placed = True
            else:
                out.append(cu)
        self.curves = out
        self.sel, self.sel_pt = new["id"], None
        self._fill_list()
        self._save()
        self.app.viewport.update()

    def op_project(self) -> None:
        c = self._need()
        if c is None:
            return
        view, off = self._plane()
        pts = sketch.project_pts(c["pts"], view, off)
        new = self._new(c, pts, name=f'{T("Projection")} {c["name"]}')
        new["view"], new["offset"] = view, off
        self._replace_keep(c, [new])

    # ---- to SubD ----------------------------------------------------------------------
    def _chosen(self) -> list:
        """The curves picked in the list (list order); the current one when none."""
        rows = sorted(self.list.row(i) for i in self.list.selectedItems())
        cs = [self.curves[r] for r in rows if 0 <= r < len(self.curves)]
        if not cs:
            c = self._sel()
            cs = [c] if c is not None else []
        return cs

    def _send(self, cage) -> None:
        pn = self.panel
        pn.pending = None
        pn._commit(None, cage, int(pn.levels.value()), pn.lines.currentData())
        pn._clear_sel()
        pn._say(T("SubD made from the curve — click a point, edge or face of the cage"))
        pn._sync()

    def _make(self, distance) -> None:
        cs = self._chosen()
        if not cs:
            self.panel.status.setText(T("Select a curve first."))
            return
        from .edit import Cage
        verts, faces, base = [], [], 0
        k = self.ext_dir.currentData()
        direction = None if k is None or k < 0 else np.eye(3)[int(k)]
        for c in cs:
            v, f = sketch.cage_from_curve(c["pts"], c.get("closed", False), c["view"], distance,
                                          int(self.ext_n.value()), self.caps.isChecked(),
                                          direction, self.both.isChecked(),
                                          self.taper.value() / 100.0)
            verts += v
            faces += [tuple(i + base for i in fc) for fc in f]
            base += len(v)
        if not faces:
            self.panel.status.setText(T("A flat face needs a closed curve."))
            return
        self._send(Cage(verts, faces))

    def make_fill(self) -> None:
        self._make(0.0)

    def make_extrude(self) -> None:
        d = self._metres(self.ext_d)
        if abs(d) < 1e-9:
            self.panel.status.setText(T("Give a distance for the extrusion."))
            return
        self._make(d)

    def make_loft(self) -> None:
        cs = self._chosen()
        if len(cs) < 2:
            self.panel.status.setText(T("Select at least two curves (Ctrl-click in the list)."))
            return
        from .edit import Cage
        from . import modeling
        order = sketch.loft_order([c["pts"] for c in cs])
        cs = [cs[i] for i in order]
        seg = int(self.ext_n.value())
        if all(c.get("closed") for c in cs):
            cage, ids = Cage(), []
            for c in cs:
                ids.append([cage._new_vert(tuple(p)) for p in c["pts"]])
            modeling.loft(cage, ids, seg, self.caps.isChecked())
            cage.prune()
        elif not any(c.get("closed") for c in cs):
            rings = sketch.open_strip_rings([c["pts"] for c in cs], seg)
            cage = Cage(*sketch.faces_from_rings(rings, False, False, False))
        else:
            self.panel.status.setText(T("Loft needs curves that are all closed or all open."))
            return
        self._send(cage)

    def make_sweep(self) -> None:
        cs = self._chosen()
        if len(cs) != 2:
            self.panel.status.setText(T("Select two curves: a closed profile and a path."))
            return
        prof = next((c for c in cs if c.get("closed")), None)
        if prof is None:
            self.panel.status.setText(T("One of the two curves must be closed (the profile)."))
            return
        path = cs[1] if cs[0] is prof else cs[0]
        from .edit import Cage
        from . import modeling
        cage = Cage()
        pid = [cage._new_vert(tuple(p)) for p in prof["pts"]]
        qid = [cage._new_vert(tuple(p)) for p in path["pts"]]
        modeling.sweep(cage, pid, qid, bool(path.get("closed")), self.caps.isChecked())
        cage.prune()
        self._send(cage)

    def make_revolve(self) -> None:
        c = self._need()
        if c is None:
            return
        from .edit import Cage
        rings, full = sketch.revolve_rings(c["pts"], int(self.rev_axis.currentData()),
                                           float(self.rev_angle.value()), int(self.rev_n.value()))
        verts, faces = sketch.faces_from_rings(rings, bool(c.get("closed")), full,
                                               self.caps.isChecked() and not full)
        self._send(Cage(verts, faces))

    # ---- geometry under the mouse ----------------------------------------------------
    def _plane_hit(self, x, y, view, off):
        vp = self.app.viewport
        o, ray = vp._pixel_to_ray(x, y)
        if o is None:
            return None
        inn = sketch.plane_axes(view)[2]
        comp = (ray.x(), ray.y(), ray.z())[inn]
        if abs(comp) < 0.05 * max(ray.length(), 1e-12):          # looking along the plane
            return None
        p = vp._ray_plane(o, ray, QVector3D(*[float(c) for c in sketch.plane_origin(view, off)]),
                          QVector3D(*[float(c) for c in sketch.plane_normal(view)]))
        if p is None:
            return None
        return np.array([p.x(), p.y(), p.z()])

    def _hit_uv(self, x, y):
        view, off = self._plane()
        w = self._plane_hit(x, y, view, off)
        if w is None:
            return None
        return tuple(sketch.to_plane(view, [w])[0])

    def _candidates(self, skip=None):
        view, off = self._plane()
        pts = [sketch.to_world(view, off, [(0.0, 0.0)])[0]]
        for c in self.curves:
            for j, p in enumerate(c["pts"]):
                if skip is not None and skip == (c["id"], j):
                    continue
                pts.append(np.array(p))
        if self.pts:
            pts += list(sketch.to_world(view, off, self.pts))
        return np.array(pts)

    def _point_at(self, ev, shift=False):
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
    def _select_tool(self) -> bool:
        vp = self.app.viewport
        return getattr(getattr(vp, "active_tool", None), "name", "") == "Select"

    def _usable(self) -> bool:
        return self.tool is not None and self._select_tool()

    @property
    def dragging(self) -> bool:
        return self._drag is not None

    def press(self, ev, dbl=False) -> bool:
        if not self._usable() or ev.button() != Qt.LeftButton:
            return False
        if ev.modifiers() & (Qt.AltModifier | Qt.ControlModifier):
            return False
        if self.tool == "edit":
            return self._press_edit(ev, False)
        uv, snapped = self._point_at(ev, bool(ev.modifiers() & Qt.ShiftModifier))
        if uv is None:
            return True
        if self.tool in ("poly", "spline"):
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

    def passive_press(self, ev) -> bool:
        """The SubD move works on the sketch curves too: a press on one of their points,
        or on the selected curve, drags it, when no cage handle is under the mouse."""
        if not self.curves or self.tool is not None or ev.button() != Qt.LeftButton:
            return False
        if ev.modifiers() or not self._select_tool():
            return False
        return self._press_edit(ev, True)

    def move(self, ev) -> bool:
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
            self._sync_ui()
        return True

    def key(self, ev, press) -> bool:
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
        if k in (Qt.Key_Return, Qt.Key_Enter) and self.tool in ("poly", "spline") and self.pts:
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
        if self.tool in ("poly", "spline") and self.pts:
            self.finish()
            return True
        return False

    # ---- making curves -----------------------------------------------------------------
    def _add(self, kind, uv, closed, **extra) -> None:
        view, off = self._plane()
        cid = sketch.next_id(self.curves)
        c = sketch.new_curve(cid, kind, view, off, sketch.to_world(view, off, uv), closed,
                             name=f"{T(NAMES[kind])} {cid}")
        c.update(extra)
        self.curves = list(self.curves) + [c]
        self.sel, self.sel_pt = cid, None
        self._fill_list()
        self._save()

    def finish(self, closed=False) -> None:
        if len(self.pts) >= 2:
            if self.tool == "spline" and len(self.pts) >= 3:
                view, off = self._plane()
                ctrl = sketch.to_world(view, off, self.pts)
                pts = sketch.spline_pts(ctrl, PER_SPAN, closed)
                cid = sketch.next_id(self.curves)
                c = sketch.new_curve(cid, "spline", view, off, pts, closed,
                                     name=f'{T(NAMES["spline"])} {cid}')
                c["ctrl"] = [[float(x) for x in p] for p in ctrl]
                self.curves = list(self.curves) + [c]
                self.sel, self.sel_pt = cid, None
                self._fill_list()
                self._save()
            else:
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
        elif t == "ellipse":
            if abs(p[0][0] - p[1][0]) < 1e-9 or abs(p[0][1] - p[1][1]) < 1e-9:
                return
            self._add("poly", sketch.ellipse_pts(p[0], p[1], self.seg.value()), True)
        elif t == "polygon":
            if math.hypot(p[1][0] - p[0][0], p[1][1] - p[0][1]) < 1e-9:
                return
            self._add("poly", sketch.polygon_pts(p[0], p[1], self.sides.value()), True)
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
    @staticmethod
    def _edit_pts(c):
        return c["ctrl"] if c.get("ctrl") else c["pts"]

    def _press_edit(self, ev, passive) -> bool:
        pos = ev.position()
        best = None
        for c in self.curves:
            P = np.array(self._edit_pts(c))
            px, py, fr = self.app.world_to_pixels(P)
            d = np.hypot(np.asarray(px) - pos.x(), np.asarray(py) - pos.y())
            d = np.where(np.asarray(fr), d, np.inf)
            i = int(np.argmin(d))
            if d[i] <= 10.0 and (best is None or d[i] < best[0]):
                best = (d[i], c, i)
        if best is not None:
            _d, c, i = best
            self._select(c["id"], i)
            self._start_drag(ev, c, i)
            return True
        for c in self.curves:
            if passive and c["id"] != self.sel:
                continue
            for a, b in sketch.segments(c):
                px, py, fr = self.app.world_to_pixels(np.array([a, b]))
                if not bool(np.all(fr)):
                    continue
                ax, ay, bx, by = float(px[0]), float(py[0]), float(px[1]), float(py[1])
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((pos.x() - ax) * dx + (pos.y() - ay) * dy) / L2))
                if math.hypot(pos.x() - (ax + t * dx), pos.y() - (ay + t * dy)) <= 7.0:
                    if c["id"] != self.sel:
                        self._select(c["id"])
                    self._start_drag(ev, c, None)
                    return True
        if self.sel is not None and not passive:
            self._select(None)
        return False

    def _start_drag(self, ev, c, i) -> None:
        pos = ev.position()
        w = self._plane_hit(pos.x(), pos.y(), c["view"], c["offset"])
        self._drag = {"id": c["id"], "i": i, "moved": False, "grab": w,
                      "orig": [list(p) for p in c["pts"]],
                      "octrl": [list(p) for p in c["ctrl"]] if c.get("ctrl") else None}

    def _drag_move(self, ev) -> bool:
        d = self._drag
        c = next((c for c in self.curves if c["id"] == d["id"]), None)
        if c is None:
            self._drag = None
            return False
        pos = ev.position()
        vp = self.app.viewport
        view, off = c["view"], c["offset"]
        w = self._plane_hit(pos.x(), pos.y(), view, off)
        if w is None:
            return True
        if d["i"] is None:                                      # the whole curve
            if d["grab"] is None:
                return True
            delta = w - d["grab"]
            if ev.modifiers() & Qt.ShiftModifier:               # keep to one direction
                iu, iv, _ = sketch.plane_axes(view)
                if abs(delta[iu]) >= abs(delta[iv]):
                    delta[iv] = 0.0
                else:
                    delta[iu] = 0.0
            c["pts"] = [[float(x) for x in np.array(p) + delta] for p in d["orig"]]
            if d["octrl"] is not None:
                c["ctrl"] = [[float(x) for x in np.array(p) + delta] for p in d["octrl"]]
        else:
            cand = self._candidates(skip=(c["id"], d["i"]))
            snap = sketch.snap_point(None, cand, self.app.world_to_pixels, (pos.x(), pos.y()))
            if snap is not None:
                w = np.array(snap, dtype=float)
            w[sketch.plane_axes(view)[2]] = off
            if c.get("ctrl"):
                c["ctrl"][d["i"]] = [float(x) for x in w]
                c["pts"] = [[float(x) for x in p] for p in
                            sketch.spline_pts(np.array(c["ctrl"]), PER_SPAN, c.get("closed", False))]
            else:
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
        total = sum(len(c["pts"]) for c in self.curves)
        for c in self.curves:
            self._draw_curve(painter, c, c["id"] == self.sel, total < 600)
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

    def _draw_curve(self, painter, c, selected, dots) -> None:
        pts = np.array(c["pts"])
        if len(pts) < 2:
            return
        full = np.vstack([pts, pts[:1]]) if c.get("closed") and len(pts) > 2 else pts
        px, py, fr = self.app.world_to_pixels(full)
        painter.setPen(QPen(ORANGE if selected else BLUE, 2.2 if selected else 1.6))
        for i in range(len(full) - 1):
            if fr[i] and fr[i + 1]:
                painter.drawLine(float(px[i]), float(py[i]), float(px[i + 1]), float(py[i + 1]))
        show = selected or self.tool == "edit" or (dots and c.get("ctrl"))
        if show or dots:
            P = np.array(self._edit_pts(c)) if (show and c.get("ctrl")) else pts
            painter.setPen(Qt.NoPen)
            painter.setBrush(ORANGE if selected else BLUE)
            px, py, fr = self.app.world_to_pixels(P)
            r = 3.2 if show else 2.0
            for k, (x, y, f) in enumerate(zip(px, py, fr)):
                if f:
                    big = selected and self.sel_pt == k
                    painter.setBrush(QColor(200, 30, 30) if big else (ORANGE if selected else BLUE))
                    painter.drawEllipse(QPointF(float(x), float(y)), 5.0 if big else r, 5.0 if big else r)

    def _draw_progress(self, painter) -> None:
        view, off = self._plane()
        pts = list(self.pts)
        if self.cursor is not None:
            pts = pts + [self.cursor]
        t = self.tool
        shape = None
        if t == "poly":
            shape = np.array(pts)
        elif t == "spline" and len(pts) >= 3:
            shape = sketch.spline_pts(np.array(pts), PER_SPAN, False)
        elif t == "rect" and len(pts) >= 2:
            r = sketch.rect_pts(pts[0], pts[1])
            shape = np.vstack([r, r[:1]])
        elif t == "ellipse" and len(pts) >= 2:
            s = sketch.ellipse_pts(pts[0], pts[1], self.seg.value())
            shape = np.vstack([s, s[:1]])
        elif t == "polygon" and len(pts) >= 2:
            s = sketch.polygon_pts(pts[0], pts[1], self.sides.value())
            shape = np.vstack([s, s[:1]])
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
