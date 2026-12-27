"""The "Sketch" block of the SubD panel: draw polylines, rectangles, circles, arcs, ellipses,
polygons and control-point curves on a working plane (top, side or front), always as straight
segments; edit them (points, offset, mirror, fillet, cuts, weld...) and turn them into SubD
cages (fill, extrude).

Click to add points; points snap to the other curves' points and to the origin; Shift keeps
a segment horizontal or vertical; Enter, a double click or a right click ends a polyline;
Esc cancels. Everything is saved in the document (see sketch.py and docstore.py)."""
from __future__ import annotations

import json
import math

import numpy as np
from PySide6.QtCore import QEvent, QPointF, QSize, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPen, QPixmap, QVector3D
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QComboBox, QDialog, QDoubleSpinBox, QGridLayout, QHBoxLayout, QLabel, QListWidget,
    QPushButton, QSpinBox, QToolButton, QVBoxLayout, QWidget,
)

from . import host as _host
from . import docstore, refimg, sketch, sketchvalues, valuetag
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
    ("point", "Point", "Click to drop a point: on a face, an edge or a point of a piece or of "
                       "the model, on a sketch line, or on the working plane. Move until "
                       "snaps to it."),
    ("edit", "Move points", "Drag a point to move it, drag a selected curve to move it whole; "
                            "click a curve to select it. Delete: the clicked point (in red), else the "
                            "selected curve."),
)
STEPS = {"poly": None, "spline": None, "point": 1, "rect": 2, "ellipse": 2, "polygon": 2, "circle": 2,
         "circle3": 3, "arc3": 3}
NAMES = {"poly": "Polyline", "spline": "Control-point curve", "point": "Point",
         "rect": "Rectangle",
         "ellipse": "Ellipse", "polygon": "Regular polygon", "circle": "Circle",
         "circle3": "Circle", "arc3": "Arc"}
PER_SPAN = 8


def _icon(key) -> QIcon:
    pm = QPixmap(52, 52)               # drawn on a 26 grid, a little smaller than the box, like
    pm.fill(Qt.transparent)            # the SubD icons, and twice as sharp
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(3.9, 3.9)
    p.scale(1.7, 1.7)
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
    elif key == "point":
        p.drawLine(QPointF(13, 6), QPointF(13, 20))
        p.drawLine(QPointF(6, 13), QPointF(20, 13))
        p.setBrush(QColor(60, 60, 60))
        p.drawEllipse(QPointF(13, 13), 2.6, 2.6)
        p.setBrush(Qt.NoBrush)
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


def _op_icon(key) -> QIcon:
    from PySide6.QtGui import QPainterPath
    pm = QPixmap(52, 52)               # drawn on a 26 grid, a little smaller than the box, like
    pm.fill(Qt.transparent)            # the SubD icons, and twice as sharp
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.translate(3.9, 3.9)
    p.scale(1.7, 1.7)
    dark = QPen(QColor(60, 60, 60), 1.6)
    p.setPen(dark)
    p.setBrush(Qt.NoBrush)
    dots = []
    if key == "offset":
        p.drawPolyline([QPointF(3, 20), QPointF(3, 8), QPointF(15, 8)])
        p.drawPolyline([QPointF(8, 20), QPointF(8, 13), QPointF(15, 13)])
        p.drawPolyline([QPointF(13, 20), QPointF(13, 18), QPointF(15, 18)])
        p.setPen(QPen(ORANGE, 1.6))
        p.drawPolyline([QPointF(3, 4), QPointF(22, 4), QPointF(22, 20)])
    elif key == "mirror":
        p.setPen(QPen(ORANGE, 1.4, Qt.DashLine))
        p.drawLine(13, 2, 13, 24)
        p.setPen(dark)
        p.drawPolygon([QPointF(3, 6), QPointF(11, 13), QPointF(3, 20)])
        p.drawPolygon([QPointF(23, 6), QPointF(15, 13), QPointF(23, 20)])
    elif key == "fillet":
        path = QPainterPath(QPointF(4, 22))
        path.lineTo(4, 12)
        path.quadTo(4, 4, 12, 4)
        path.lineTo(22, 4)
        p.drawPath(path)
        dots = [QPointF(4, 22), QPointF(22, 4)]
    elif key == "chamfer":
        p.drawPolyline([QPointF(4, 22), QPointF(4, 11), QPointF(11, 4), QPointF(22, 4)])
        dots = [QPointF(4, 11), QPointF(11, 4)]
    elif key == "cut_point":
        p.drawLine(3, 13, 23, 13)
        p.setPen(QPen(ORANGE, 1.8))
        p.drawLine(9, 5, 17, 21)
        dots = [QPointF(13, 13)]
    elif key == "cut_plane":
        p.drawPolyline([QPointF(3, 20), QPointF(10, 8), QPointF(23, 14)])
        p.setPen(QPen(ORANGE, 1.4, Qt.DashLine))
        p.drawLine(15, 2, 15, 24)
    elif key == "cut_cross":
        p.drawLine(3, 21, 23, 5)
        p.drawLine(3, 5, 23, 21)
        dots = [QPointF(13, 13)]
    elif key == "weld":
        p.drawLine(3, 18, 12, 13)
        p.drawLine(14, 13, 23, 8)
        dots = [QPointF(12, 13), QPointF(14, 13)]
        p.setPen(QPen(ORANGE, 1.6))
        p.drawEllipse(QPointF(13, 13), 5.5, 5.5)
    elif key == "reduce":
        path = QPainterPath(QPointF(3, 19))
        path.cubicTo(QPointF(9, 2), QPointF(17, 24), QPointF(23, 7))
        p.drawPath(path)
        dots = [QPointF(3, 19), QPointF(13, 13), QPointF(23, 7)]
    elif key == "project":
        p.drawPolygon([QPointF(5, 3), QPointF(21, 3), QPointF(21, 9), QPointF(5, 9)])
        p.setPen(QPen(ORANGE, 1.6))
        p.drawLine(13, 10, 13, 18)
        p.drawLine(10, 15, 13, 18)
        p.drawLine(16, 15, 13, 18)
        p.setPen(dark)
        p.drawLine(3, 22, 23, 22)
    elif key == "fill":
        p.setBrush(QColor(232, 112, 42, 90))
        p.drawEllipse(QPointF(13, 13), 9, 9)
    elif key == "extrude":
        p.drawRect(3, 10, 13, 13)
        p.drawPolyline([QPointF(3, 10), QPointF(9, 3), QPointF(22, 3), QPointF(22, 16), QPointF(16, 23)])
        p.drawLine(16, 10, 22, 3)
        p.setPen(QPen(ORANGE, 1.6))
        p.drawRect(3, 10, 13, 13)
    elif key == "loft":
        p.drawEllipse(QPointF(13, 5), 8, 3)
        p.drawEllipse(QPointF(13, 21), 5, 2.5)
        p.drawLine(5, 5, 8, 21)
        p.drawLine(21, 5, 18, 21)
        p.setPen(QPen(ORANGE, 1.4))
        p.drawEllipse(QPointF(13, 13), 6.5, 2.8)
    elif key == "sweep":
        path = QPainterPath(QPointF(4, 22))
        path.cubicTo(QPointF(4, 8), QPointF(14, 20), QPointF(22, 6))
        p.drawPath(path)
        p.setPen(QPen(ORANGE, 1.6))
        p.drawEllipse(QPointF(17, 11), 5, 2.5)
    elif key == "revolve":
        p.setPen(QPen(ORANGE, 1.4, Qt.DashLine))
        p.drawLine(6, 2, 6, 24)
        p.setPen(dark)
        p.drawPolyline([QPointF(8, 4), QPointF(14, 9), QPointF(14, 18), QPointF(8, 22)])
        p.drawArc(2, 4, 24, 18, -60 * 16, 120 * 16)
    elif key == "block":
        p.drawPolygon([QPointF(3, 17), QPointF(3, 9), QPointF(9, 4), QPointF(21, 4),
                       QPointF(23, 12), QPointF(20, 21), QPointF(8, 21)])
        p.setPen(QPen(ORANGE, 1.4, Qt.DashLine))
        p.drawLine(3, 13, 23, 13)
        p.drawLine(13, 4, 13, 21)
    elif key == "import":
        p.drawPolyline([QPointF(4, 22), QPointF(4, 18), QPointF(22, 18), QPointF(22, 22)])
        p.setPen(QPen(ORANGE, 1.8))
        p.drawLine(13, 3, 13, 14)
        p.drawPolyline([QPointF(8, 10), QPointF(13, 15), QPointF(18, 10)])
    elif key == "delete":
        p.setPen(QPen(QColor(190, 40, 40), 2.2))
        p.drawLine(6, 6, 20, 20)
        p.drawLine(20, 6, 6, 20)
    p.setPen(Qt.NoPen)
    p.setBrush(ORANGE)
    for q in dots:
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
        lay.setSpacing(3)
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
        pb = QToolButton()
        pb.setText("🖼")
        pb.setAutoRaise(True)
        pb.setToolTip(T("Use the plane of the picture selected in Reference images."))
        pb.clicked.connect(lambda _c=False: self.plane_of_picture())
        row.addWidget(pb)
        lay.addLayout(row)
        self.preview = None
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
            self.btns[key] = b
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        lay.addWidget(self.hint)
        # the count that matters for the tool in hand, shown right here (it also lives in Values)
        self.inline_row = QWidget()
        ih = QHBoxLayout(self.inline_row)
        ih.setContentsMargins(0, 0, 0, 0)
        self.inline_label = QLabel()
        self.inline = QSpinBox()
        self.inline.setRange(3, 360)
        self._inline_target = None
        self.inline.valueChanged.connect(self._inline_changed)
        ih.addWidget(self.inline_label)
        ih.addWidget(self.inline)
        ih.addStretch(1)
        self.inline_row.setVisible(False)
        lay.addWidget(self.inline_row)

        # ---- the curves ----
        self.list = QListWidget()
        self.list.setMaximumHeight(70)
        self.list.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.list.setToolTip(T("Ctrl-click or Shift-click several curves to loft or sweep them."))
        self.list.currentRowChanged.connect(self._list_pick)
        self.list.itemSelectionChanged.connect(self._list_sel_changed)
        self.picked = []                 # ids of the curves chosen together (extrude, loft...)
        lay.addWidget(self.list)
        self.info = QLabel()
        lay.addWidget(self.info)

        # ---- the values (folded): they are also asked at the cursor ----
        self.values_toggle = QToolButton()
        self.values_toggle.setText(T("Values"))
        self.values_toggle.setCheckable(True)
        self.values_toggle.setArrowType(Qt.RightArrow)
        self.values_toggle.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        self.values_toggle.setAutoRaise(True)
        self.values_toggle.toggled.connect(self._fold_values)
        lay.addWidget(self.values_toggle)
        self.values_box = QWidget()
        g = QGridLayout(self.values_box)
        g.setContentsMargins(0, 0, 0, 0)
        g.setSpacing(3)
        self.npts = QSpinBox()
        self.npts.setRange(2, 2000)
        self.npts.setKeyboardTracking(False)
        self.npts.setToolTip(T("Number of points of the selected curve, spread evenly along it "
                               "(a control-point curve keeps its smooth shape)."))
        self.npts.valueChanged.connect(self._points_changed)
        self.off_d = self._len_spin(0.05, signed=True)
        self.fil_r = self._len_spin(0.05)
        self.weld_tol = self._len_spin(0.002)
        self.reduce_n = QDoubleSpinBox()
        self.reduce_n.setRange(3, 500)
        self.reduce_n.setDecimals(0)
        self.reduce_n.setValue(8)
        self.cut_val = self._len_spin(0.0, signed=True)
        self.ext_d = self._len_spin(0.5, signed=True)
        self.keep_sym = QCheckBox(T("Keep the symmetry"))
        self.keep_sym.setChecked(True)
        self.keep_sym.setToolTip(T("Mirror: the copy stays the mirror of its curve, both ways, "
                                   "until you lift it (right-click on the curve)."))
        self.mir_axis = QComboBox()
        for k, lab in enumerate(("X = 0", "Y = 0", "Z = 0")):
            self.mir_axis.addItem(lab, k)
        self.mir_axis.setCurrentIndex(1)
        self.cut_axis = QComboBox()
        for k, lab in enumerate(("X =", "Y =", "Z =")):
            self.cut_axis.addItem(lab, k)
        self.seg = QSpinBox()
        self.seg.setRange(3, 360)
        self.seg.setValue(8)
        self.seg.setToolTip(T("Circles, ellipses and arcs are smooth curves with this many "
                              "control points for a full turn (light to make SubD from)."))
        self.sides = QSpinBox()
        self.sides.setRange(3, 64)
        self.sides.setValue(6)
        self.ext_n = QSpinBox()
        self.ext_n.setRange(1, 64)
        self.ext_n.setValue(1)
        self.ext_dir = QComboBox()
        for lab, k in (("Plane normal", -1), ("X axis", 0), ("Y axis", 1), ("Z axis", 2)):
            self.ext_dir.addItem(T(lab), k)
        self.both = QCheckBox(T("Both sides"))
        self.taper = QSpinBox()
        self.taper.setRange(1, 500)
        self.taper.setValue(100)
        self.taper.setToolTip(T("100 keeps the shape; less narrows it towards the far end."))
        self.caps = QCheckBox(T("Close the ends"))
        self.caps.setChecked(False)          # a curve pulled gives a surface; Fill then pull: a volume
        self.rev_axis = QComboBox()
        for k, lab in enumerate(("Around X", "Around Y", "Around Z")):
            self.rev_axis.addItem(T(lab), k)
        self.rev_axis.setCurrentIndex(2)
        self.rev_angle = QSpinBox()
        self.rev_angle.setRange(1, 360)
        self.rev_angle.setValue(360)
        self.rev_angle.setSuffix(" °")
        self.rev_n = QSpinBox()
        self.rev_n.setRange(3, 96)
        self.rev_n.setValue(12)
        self.rev_n.setToolTip(T("Segments around the axis."))
        self.div = [QSpinBox() for _ in range(3)]
        for w, v, lab in zip(self.div, (12, 6, 5), "XYZ"):
            w.setRange(1, 64)
            w.setValue(v)
            w.setPrefix(lab + " ")
            w.setToolTip(T("Block from silhouettes: number of quads along this axis."))
        cells = [
            ("Points", self.npts), ("Offset", self.off_d), ("Fillet", self.fil_r),
            ("Weld", self.weld_tol), ("Mirror", self.mir_axis), ("", self.keep_sym),
            ("Cut at plane", self.cut_axis),
            ("", self.cut_val), ("Control points in a circle", self.seg), ("Polygon sides", self.sides),
            ("Distance", self.ext_d), ("Segments", self.ext_n), ("Direction", self.ext_dir),
            ("Size at the end (%)", self.taper), ("", self.both), ("", self.caps),
            ("Revolve", self.rev_axis), ("", self.rev_angle), ("", self.rev_n),
            ("Block", self.div[0]), ("", self.div[1]), ("", self.div[2]),
        ]
        for i, (lab, w) in enumerate(cells):
            r, c = divmod(i, 2)
            cell = QWidget()
            h = QHBoxLayout(cell)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(3)
            if lab:
                h.addWidget(QLabel(T(lab)))
            h.addWidget(w, 1)
            g.addWidget(cell, r, c)
        self.values_box.setVisible(False)
        lay.addWidget(self.values_box)

        # ---- the operations, as icons ----
        self.ops = {}
        for key, label, tip, fn, ask in self._op_table():
            self.ops[key] = (label, tip, fn, ask)
        # the icons of the operations go to the floating sketch palette (see panel._make_ribbons)
        self.edit_buttons = self._icon_buttons(("offset", "mirror", "fillet", "chamfer", "cut_point",
                                                "cut_plane", "cut_cross", "weld", "reduce", "project",
                                                "import"))     # Delete: the Del key
        self.make_buttons = self._icon_buttons(("fill", "loft", "sweep", "revolve", "block"))
        self.units_changed()
        self._sync_ui()

    # ---- the operations table, the icon rows and the values asked at the cursor ----------
    def _op_table(self):
        return (
            ("offset", "Offset", "Parallel copy of the selected curve at this distance "
             "(outward for a closed shape; negative: inward).", self.op_offset,
             ("Distance", "off_d")),
            ("mirror", "Mirror", "Copy of the selected curve reflected across a line: click a "
             "sketch line in the view, or press X, Y or Z for the plane X = 0, Y = 0 or Z = 0.",
             self.op_mirror, None),
            ("fillet", "Fillet", "Round the selected point (Move points tool), or every sharp "
             "corner of the selected curve.", self.op_fillet, ("Radius", "fil_r")),
            ("chamfer", "Chamfer", "Cut the selected point, or every sharp corner.",
             self.op_chamfer, ("Distance", "fil_r")),
            ("cut_point", "Cut at point", "Cut a curve in two where you click it (near its "
             "middle: the middle; Enter: the middle). The new point gets X, Y, Z arrows.",
             self.op_cut_point, None),
            ("cut_plane", "Cut at plane", "Cut the selected curve where it crosses a plane "
             "(axis and position: see Values).", self.op_cut_plane, ("Position", "cut_val")),
            ("cut_cross", "Cut at crossings", "Cut the selected curve and the curves it "
             "crosses, on the same plane, at the crossing points.", self.op_cut_cross, None),
            ("weld", "Weld", "Join the selected curve to the curves whose ends are within "
             "this distance of its own. With several curves chosen: those are joined end to "
             "end (small gaps closed).", self.op_weld, ("Distance", "weld_tol")),
            ("reduce", "Fewer control points", "The chosen curves become smooth curves through "
             "that many control points, evenly spread (a curve taken from a piece is light to "
             "edit then). Live preview while you type.", self.op_reduce, ("Control points",
                                                                           "reduce_n")),
            ("project", "Project onto the plane", "Copy of the selected curve flattened onto "
             "the working plane chosen above.", self.op_project, None),
            ("import", "Import sketches", "Add the sketch curves saved in another IngeTrazo "
             "document (.igz). The curves stay editable; nothing else is imported.",
             self.import_curves, None),
            ("delete", "Delete curve", "Delete the selected curve.", self.delete_selected, None),
            ("fill", "Fill", "A flat SubD face inside the closed selected curve.",
             self.make_fill, None),
            ("extrude", "Extrude", "Extrude the selected curve by this distance: a closed "
             "block, or an open band without the ends.", self.make_extrude,
             ("Distance", "ext_d")),
            ("loft", "Loft", "A smooth surface through the selected curves, in order along "
             "the direction they are spread in (use Segments between them).",
             self.make_loft, None),
            ("sweep", "Sweep", "Carry the selected closed curve (profile) along the other "
             "selected curve (path).", self.make_sweep, None),
            ("block", "Block from silhouettes", "A closed, regular SubD block from the "
             "selected closed curves drawn on the Top, Side and Front planes (at least two "
             "views): the extruded silhouettes are intersected and a quad grid is shrunk on to "
             "the result. Set the divisions in Values.", self.make_block, None),
            ("revolve", "Revolve", "Turn the selected curve around an axis: click a sketch line "
             "in the view, or press X, Y or Z for a world axis through the origin (a wheel, a "
             "rim, a body of revolution). Angle and segments: see Values.", self.make_revolve,
             None),
        )

    def _icon_buttons(self, keys) -> list:
        out = []
        for key in keys:
            label, tip, _fn, _ask = self.ops[key]
            b = QToolButton()
            b.setIcon(_op_icon(key))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(34, 34)
            b.setAutoRaise(True)
            b.setToolTip(f"{T(label)} — {T(tip)}")
            b.clicked.connect(lambda _c=False, k=key: self.icon_trigger(k))
            out.append(b)
        return out

    def _fold_values(self, shown) -> None:
        self.values_box.setVisible(shown)
        self.values_toggle.setArrowType(Qt.DownArrow if shown else Qt.RightArrow)

    def _ask(self, title, spin, key=None) -> bool:
        """A small box to type a length. Drag it by its title, the result is previewed live
        in the view while you type (dotted), Enter validates, Esc leaves."""
        from PySide6.QtGui import QCursor
        from PySide6.QtWidgets import QDialog
        box = _AskBox(self.app.viewport.window(), T(title))
        sb = QDoubleSpinBox()
        sb.setRange(spin.minimum(), spin.maximum())
        sb.setDecimals(spin.decimals())
        sb.setSuffix(spin.suffix())
        sb.setValue(spin.value())
        sb.setKeyboardTracking(True)
        box.body.addWidget(sb)
        old = spin.value()

        def live(*_a):
            spin.setValue(sb.value())
            self._set_preview(key)
        sb.valueChanged.connect(live)
        sb.editingFinished.connect(box.accept)
        box.move(QCursor.pos())
        live()
        sb.setFocus()
        sb.selectAll()
        ok = bool(box.exec())
        self.preview = None
        if ok:
            spin.setValue(sb.value())
        else:
            spin.setValue(old)
        self.app.viewport.update()
        return ok

    # ---- live preview of an operation (dotted in the view) -------------------------------
    def _set_preview(self, key) -> None:
        try:
            self.preview = self._preview_for(key) if key else None
        except Exception:                                      # noqa: BLE001
            self.preview = None
        self.app.viewport.update()

    def _preview_for(self, key):
        """A list of (world points, closed) polylines showing what the operation would add."""
        if key == "reduce":
            out = []
            for c in self._reduce_targets():
                r = self._reduced(c, int(self.reduce_n.value()))
                if r is not None:
                    out.append((np.asarray(r[1], float), bool(c.get("closed"))))
            return out
        if key in ("extrude", "fill"):
            cs = self._chosen()
            k = self.ext_dir.currentData()
            direction = None if k is None or k < 0 else np.eye(3)[int(k)]
            out, edges = [], set()
            for c in cs:
                v, f = sketch.cage_from_curve(c["pts"], c.get("closed", False), c["view"],
                                              self._metres(self.ext_d), int(self.ext_n.value()),
                                              self.caps.isChecked(), direction,
                                              self.both.isChecked(), self.taper.value() / 100.0)
                for fc in f:
                    for i in range(len(fc)):
                        a, b = fc[i], fc[(i + 1) % len(fc)]
                        if (min(a, b), max(a, b)) not in edges and len(edges) < 6000:
                            edges.add((min(a, b), max(a, b)))
                            out.append((np.array([v[a], v[b]], float), False))
            return out
        c = self._sel()
        if c is None:
            return None
        closed = c.get("closed", False)
        if key == "offset":
            uv = sketch.to_plane(c["view"], c["pts"])
            res = sketch.offset2d(uv, self._metres(self.off_d), closed)
            return [(np.array(sketch.to_world(c["view"], c["offset"], res)), closed)]
        if key in ("fillet", "chamfer"):
            uv = sketch.to_plane(c["view"], c["pts"])
            idx = [self.sel_pt] if self.sel_pt is not None else sketch.sharp_corners(uv, closed)
            if not idx:
                return None
            res = sketch.round_corners(uv, idx, self._metres(self.fil_r), 6,
                                       key == "chamfer", closed)
            return [(np.array(sketch.to_world(c["view"], c["offset"], res)), closed)]
        if key == "cut_plane":
            parts = sketch.cut_at_plane(c["pts"], closed, int(self.cut_axis.currentData()),
                                        self._metres(self.cut_val))
            return [(np.array(p), False) for p in parts] if len(parts) > 1 else None
        if key == "weld":
            res = sketch.weld_chain(self.curves, c["id"], self._metres(self.weld_tol))
            return [(np.array(res[0]), res[1])] if res is not None else None
        return None

    def _draw_preview(self, painter) -> None:
        pen = QPen(ORANGE, 1.8, Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(Qt.NoBrush)
        for pts, closed in self.preview or []:
            full = np.vstack([pts, pts[:1]]) if closed and len(pts) > 2 else pts
            if len(full) < 2:
                continue
            px, py, fr = self.app.world_to_pixels(full)
            for i in range(len(full) - 1):
                if fr[i] and fr[i + 1]:
                    painter.drawLine(float(px[i]), float(py[i]), float(px[i + 1]), float(py[i + 1]))

    AXIS_OPS = ("mirror", "revolve")
    _axis_pick = None          # {"key": ..., "hover": (a, b) or None}: waiting for an axis

    # the curves each tool works on, clicked in the view: (fewest, most, first, closed)
    CURVE_PICK = {
        "offset": (1, 1, None, False), "mirror": (1, 1, None, False),
        "fillet": (1, 1, None, False), "chamfer": (1, 1, None, False),
        "cut_plane": (1, 1, None, False), "cut_cross": (1, 1, None, False),
        "weld": (1, 99, None, False), "reduce": (1, 99, None, False),
        "project": (1, 1, None, False), "fill": (1, 99, None, False),
        "extrude": (1, 99, None, False), "loft": (2, 99, None, False),
        "sweep": (2, 2, "profile", True), "block": (2, 99, None, False),
        "revolve": (1, 1, None, False),
    }

    def order_picked(self, ids) -> None:
        """The curves chosen, in the order they were clicked (a loft goes that way)."""
        self.picked = list(ids)
        self._click_order = list(ids)

    def icon_trigger(self, key) -> None:
        """An icon: the curves are clicked in the view, highlighted, then it runs. A point
        chosen for Fillet / Chamfer is used at once."""
        pn = self.panel
        m = getattr(pn, "_bool_mode", None)
        if m is not None and m.get("op") == "sketch" and m.get("key") == key:
            pn.sketch_pick_done()                  # the same icon again: build
            return
        if key in self.CURVE_PICK and self.curves and not self.active and not (
                key in ("fillet", "chamfer") and self.sel_pt is not None):
            pn.start_curve_pick(key, self.CURVE_PICK[key])
            return
        self.trigger(key)

    def trigger(self, key, pick=True, curves=True) -> None:
        """Run an operation (icon or right-click menu), asking for its value first.
        Mirror and Revolve first ask for their axis in the view."""
        if key in self.AXIS_OPS and pick:
            self.start_axis_pick(key)
            return
        if key == "cut_point" and pick:
            self.start_cut_pick()
            return
        label, _tip, fn, ask = self.ops[key]
        if ask is not None:
            title, name = ask
            if not self._ask(title, getattr(self, name), key):
                return
        self._run(fn)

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

    @property
    def picking_axis(self) -> bool:
        return self._axis_pick is not None or self._cut_pick is not None

    _cut_pick = None          # Cut at point: {"hover": (curve id, seg, t, world, middle)}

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

    _skin_off = None          # drawing on a SubD surface: the plane through the first click
    _lay = False              # the shape being drawn goes on the SubD surface
    wpts: list = []           # Line / Spline: the clicked points in the world, and how each
    wkinds: list = []         # was found: "snap" (a point or edge), "skin", "plane"
    cursor_w = None
    cursor_kind = None
    _fcache = None

    def _plane(self):
        view = self.view.currentData() or "top"
        if self._skin_off is not None:
            return view, float(self._skin_off)
        return view, self._metres(self.offset)

    # ---- drawing on the SubD surfaces --------------------------------------------------
    def _skins(self):
        from .panel import _state
        out = []
        for g in self.app.scene.groups:
            if _state(g) is None or getattr(g, "hidden", False):
                continue
            try:
                out.append(self.panel._skin_of(g))
            except Exception:                                    # noqa: BLE001
                pass
        return out

    def _front_t(self, skins, o, d):
        from . import ops as subdiv_ops
        best = None
        for sk in skins:
            try:
                t = subdiv_ops.skin_ray_t(sk, (o, d))
            except Exception:                                    # noqa: BLE001
                t = None
            if t is not None and (best is None or t < best):
                best = t
        return best

    def _skin_at_pixel(self, x, y, skins=None):
        """The SubD surface point under the view pixel (the front one), or None."""
        from . import host as _host
        o, d = _host.pixel_ray(self.app.viewport, x, y)
        if o is None or d is None:
            return None
        o = np.array([o.x(), o.y(), o.z()], dtype=float)
        d = np.array([d.x(), d.y(), d.z()], dtype=float)
        d = d / (np.linalg.norm(d) or 1.0)
        t = self._front_t(self._skins() if skins is None else skins, o, d)
        return None if t is None else o + t * d

    def _features(self):
        """Points and segments the sketch tools catch: on the SubD pieces the smooth
        surface's points over the cage points, the curves of the cage edges on it (open
        borders included) and their middles; the model's points and edges; the sketch."""
        from .panel import _state
        key = [getattr(self.app.scene, "version", 0), len(self.curves),
               sum(len(c["pts"]) for c in self.curves), len(self.pts)]
        groups = []
        for g in self.app.scene.groups:
            st = _state(g)
            if st is None or getattr(g, "hidden", False):
                continue
            groups.append(g)
            key.append((g.uid, len(st[0].verts), hash(tuple(st[0].verts[:50]))))
        key = tuple(key)
        if self._fcache is not None and self._fcache[0] == key:
            return self._fcache[1]
        P, A, B = [], [], []
        for g in groups:
            try:
                sk = self.panel._skin_of(g)
            except Exception:                                    # noqa: BLE001
                continue
            nc = len(_state(g)[0].verts)
            V = sk.verts
            P.append(V[:nc])
            chains = list(sk.curves.values())
            mids = [V[ch[len(ch) // 2]] for ch in chains if len(ch) >= 3]
            if mids:
                P.append(np.array(mids))
            for ch in chains[:20000]:
                ch = np.asarray(ch, dtype=np.int64)
                if len(ch) >= 2:
                    A.append(V[ch[:-1]])
                    B.append(V[ch[1:]])
        mv = getattr(self.panel, "move_panel", None)
        if mv is not None:
            try:
                mP, mA, mB, _tr = mv._candidates(only_active=False, keep_selection=True,
                                                 cages=False)
                P.append(mP)
                A.append(mA)
                B.append(mB)
            except Exception:                                    # noqa: BLE001
                pass
        try:
            P.append(np.asarray(self._candidates(), dtype=float).reshape(-1, 3))
        except Exception:                                        # noqa: BLE001
            pass
        if self.wpts:
            P.append(np.asarray(self.wpts, dtype=float).reshape(-1, 3))
        cat = lambda L: (np.vstack([x for x in L if len(x)]) if any(len(x) for x in L)
                         else np.zeros((0, 3)))
        out = (cat(P), cat(A), cat(B), np.zeros((0, 3, 3)))
        self._fcache = (key, out)
        return out

    def _pick_w(self, x, y):
        """What the cursor is on: (world point, kind) with kind "snap" (a point, a middle
        or an edge of a piece, of the model or of the sketch), "skin" (the smooth surface
        of a SubD piece) or None (nothing: the working plane is used)."""
        mv = getattr(self.panel, "move_panel", None)
        if mv is not None:
            try:
                hit = mv.snap_in(self._features(), x, y)
            except Exception:                                    # noqa: BLE001
                hit = None
            if hit is not None:
                return np.asarray(hit[0], dtype=float), "snap"
        w = self._skin_at_pixel(x, y)
        if w is not None:
            return w, "skin"
        return None, None

    def _skin_view(self):
        """How the camera sees now, to lay points on the surface as they look on screen:
        {"eye": point} for a perspective view, {"dir": direction} for a parallel one."""
        from . import host as _host
        vp = self.app.viewport
        w, h = max(vp.width(), 2), max(vp.height(), 2)
        o1, d1 = _host.pixel_ray(vp, w * 0.25, h * 0.5)
        o2, d2 = _host.pixel_ray(vp, w * 0.75, h * 0.5)
        o0, d0 = _host.pixel_ray(vp, w * 0.5, h * 0.5)
        if None in (o1, d1, o2, d2, o0, d0):
            return None
        v = lambda q: np.array([q.x(), q.y(), q.z()], dtype=float)
        a, b = v(d1), v(d2)
        a, b = a / (np.linalg.norm(a) or 1), b / (np.linalg.norm(b) or 1)
        dc = v(d0)
        dc = dc / (np.linalg.norm(dc) or 1)
        if float(a @ b) > 1 - 1e-9:                                # parallel rays
            return {"dir": dc.tolist()}
        # perspective: the eye is where the two rays (almost) meet
        p1, p2 = v(o1), v(o2)
        w0 = p1 - p2
        bb = float(a @ b)
        den = 1 - bb * bb
        s = (bb * float(b @ w0) - float(a @ w0)) / den
        return {"eye": (p1 + s * a).tolist(), "dir": dc.tolist()}

    def _onto_skin(self, P, how, skins):
        """Each point of P laid on the front SubD surface along the sight line ``how``
        (see _skin_view): an array, NaN rows where the line misses every surface."""
        P = np.asarray(P, dtype=float).reshape(-1, 3)
        out = np.full_like(P, np.nan)
        eye = how.get("eye")
        far = 1.0e4
        for i, p in enumerate(P):
            if eye is not None:
                o = np.asarray(eye, float)
                d = p - o
                n = np.linalg.norm(d)
                if n < 1e-12:
                    continue
                d = d / n
            else:
                d = np.asarray(how["dir"], float)
                o = p - d * far
            t = self._front_t(skins, o, d)
            if t is not None:
                out[i] = o + t * d
        return out

    def _dense(self, W, closed, px_step=8.0, cap=1500):
        """The points W with more in between (about every ``px_step`` pixels on screen),
        so a line laid on a curved surface follows it."""
        W = np.asarray(W, dtype=float).reshape(-1, 3)
        if len(W) < 2:
            return W
        loop = np.vstack([W, W[:1]]) if closed else W
        xs, ys, _f = self.app.world_to_pixels(loop)
        segs = np.hypot(np.diff(np.asarray(xs, float)), np.diff(np.asarray(ys, float)))
        ns = np.clip(np.ceil(segs / px_step), 1, None).astype(int)
        if ns.sum() > cap:
            ns = np.clip(np.ceil(ns * cap / ns.sum()), 1, None).astype(int)
        out = []
        for i, n in enumerate(ns):
            a, b = loop[i], loop[i + 1]
            for k in range(n):
                out.append(a + (b - a) * (k / n))
        if not closed:
            out.append(loop[-1])
        return np.array(out)

    def _lay_on_skin(self, c, how=None) -> bool:
        """Lay the curve ``c`` (a dict, changed in place) on the SubD surface: its points
        (the control points too for a spline) go where they are seen on it. False when
        most of it misses the surfaces (then ``c`` is left as it was)."""
        skins = self._skins()
        if not skins:
            return False
        how = how or (c.get("skin") or {}).get("how") or self._skin_view()
        if how is None:
            return False
        closed = bool(c.get("closed"))
        if c.get("ctrl"):
            K = self._onto_skin(c["ctrl"], how, skins)
            if np.isnan(K).any(axis=1).sum() * 2 > len(K):
                return False
            K = np.where(np.isnan(K), np.asarray(c["ctrl"], float), K)
            P = sketch.spline_pts(K, PER_SPAN, closed)
            Q = self._onto_skin(self._dense(P, closed, 6.0), how, skins)
        else:
            K = None
            Q = self._onto_skin(self._dense(c["pts"], closed), how, skins)
        ok = ~np.isnan(Q).any(axis=1)
        if ok.sum() < 2 or ok.sum() * 2 < len(Q):
            return False
        Q = Q[ok]
        if K is not None:
            c["ctrl"] = [[float(x) for x in p] for p in K]
        c["pts"] = [[float(x) for x in p] for p in Q]
        c["skin"] = {"how": {k: list(map(float, v)) for k, v in how.items()}}
        return True

    def _plane_changed(self) -> None:
        self.pts = []
        self.cursor = None
        self.app.viewport.update()

    def choose(self, key) -> None:
        self._last = None
        self._vfield, self._typed = 0, {}
        if self.tool == key:
            key = None
        self.tool = key
        self.pts = []
        self._skin_off = None
        self.cursor = None
        self._drag = None
        for k, b in self.btns.items():
            b.setChecked(k == key)
        text = {k: h for k, _l, h in TOOLS}.get(key)
        self.hint.setText(T(text) if text else "")
        target = {"polygon": (self.sides, "Number of sides"),
                  "circle": (self.seg, "Control points in a circle"),
                  "ellipse": (self.seg, "Control points in a circle")}.get(key)
        self._inline_target = None
        if target is not None:
            spin, label = target
            self.inline.blockSignals(True)
            self.inline.setRange(spin.minimum(), spin.maximum())
            self.inline.setValue(spin.value())
            self.inline.blockSignals(False)
            self.inline_label.setText(T(label))
            self._inline_target = spin
        self.inline_row.setVisible(target is not None)
        self.app.viewport.update()

    def _inline_changed(self, v) -> None:
        if self._inline_target is not None:
            self._inline_target.setValue(int(v))          # the preview follows at once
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
            self.list.addItem(c.get("name", "?") + ("  ⇋" if self._has_sym(c) else ""))
        self.list.blockSignals(False)
        row = next((i for i, c in enumerate(self.curves) if c.get("id") == self.sel), -1)
        self.list.blockSignals(True)
        self.list.setCurrentRow(row)
        ids = [c.get("id") for c in self.curves]
        self.picked = [i for i in self.picked if i in ids]
        for k, cid in enumerate(ids):
            self.list.item(k).setSelected(cid in self.picked or (cid == self.sel and not self.picked))
        self.list.blockSignals(False)
        self._sync_ui()

    def _list_sel_changed(self) -> None:
        rows = sorted(self.list.row(i) for i in self.list.selectedItems())
        self.picked = [self.curves[r]["id"] for r in rows if 0 <= r < len(self.curves)]
        self.app.viewport.update()

    def set_picked(self, ids, mode="replace") -> None:
        """Choose several curves at once (a selection box, Ctrl / Shift + click)."""
        from . import marquee
        base = list(self.picked) or ([self.sel] if self.sel is not None else [])
        self.picked = marquee.combine(base, list(ids), mode)
        self.sel = self.picked[-1] if self.picked else None
        self.sel_pt = None
        self._fill_list()
        n = len(self.picked)
        if n:
            self.panel._say(T("{n} curves chosen (Shift adds, Ctrl removes)", n=n))
        self.app.viewport.update()

    def shown_curves(self) -> list:
        return [c for c in self.curves if not c.get("hidden")]

    def hide_other_curves(self) -> None:
        """Hide every sketch curve but the chosen ones (Show all curves brings them back)."""
        keep = {c["id"] for c in self._chosen()}
        if not keep:
            self.panel._say(T("Select a curve first."))
            return
        for c in self.curves:
            if c["id"] in keep:
                c.pop("hidden", None)
            else:
                c["hidden"] = True
        self._fcache = None
        self._save()
        self.panel._say(T("Other curves hidden (Show all curves brings them back)"))
        self.app.viewport.update()

    def hide_chosen_curves(self) -> None:
        ids = {c["id"] for c in self._chosen()}
        for c in self.curves:
            if c["id"] in ids:
                c["hidden"] = True
        self.picked, self.sel, self.sel_pt = [], None, None
        self._fcache = None
        self._fill_list()
        self._save()
        self.app.viewport.update()

    def show_all_curves(self) -> None:
        for c in self.curves:
            c.pop("hidden", None)
        self._fcache = None
        self._save()
        self.panel._say(T("All sketch curves shown"))
        self.app.viewport.update()

    def chain_of(self, cid, tol: float = 1e-7) -> list:
        """The ids of the curves joined to curve ``cid`` end to end (as after a cut, or
        drawn from point to point), in the order they are reached."""
        ends = {}
        for c in self.curves:
            P = c.get("pts") or []
            if len(P) >= 2 and not c.get("closed"):
                ends[c["id"]] = (np.asarray(P[0], float), np.asarray(P[-1], float))
        if cid not in ends:
            return [cid]
        out, todo = [cid], [cid]
        while todo:
            a = todo.pop()
            for b, (p, q) in ends.items():
                if b in out:
                    continue
                if any(np.linalg.norm(x - y) <= tol for x in ends[a] for y in (p, q)):
                    out.append(b)
                    todo.append(b)
        return out

    def dbl_chain(self, ev) -> bool:
        """Double-click on a sketch curve: it and every curve joined to it end to end
        (Shift: added to the chosen curves)."""
        if not self._select_tool():
            return False
        pos = ev.position()
        hit = self._hit_curve(pos.x(), pos.y())
        if hit is None:
            return False
        ids = self.chain_of(hit[0]["id"])
        self._drag = None
        self.set_picked(ids, "add" if ev.modifiers() & Qt.ShiftModifier else "replace")
        self.panel._say(T("{n} joined curves chosen (Shift+double-click adds)", n=len(ids)))
        return True

    def toggle_pick(self, cid) -> None:
        base = list(self.picked) or ([self.sel] if self.sel is not None else [])
        self.set_picked([cid], "remove" if cid in base else "add")

    def _sync_ui(self) -> None:
        c = self._sel()
        self.npts.blockSignals(True)
        if c is None:
            self.info.setText("")
        else:
            k = self._count(c)
            self.npts.setValue(k)
            L = sketch.length_of(c["pts"], c.get("closed", False)) / self._scale()
            from . import panel as _p
            what = T("control points") if c.get("ctrl") else T("points")
            self.info.setText(f'{k} {what} — {L:.{self.panel._decimals()}f}'
                              f'{_p._SUFFIX.get(getattr(self.panel, "_unit", "m"), " m")}')
        self.npts.blockSignals(False)

    def _save(self) -> None:
        try:
            self.sync_mirrors()
        except Exception:                                        # noqa: BLE001
            pass
        docstore.write_key(self.app, "curves", self.curves)
        try:
            self.follow_links()
        except Exception:                                        # noqa: BLE001
            import logging
            logging.getLogger(__name__).exception("SubD: following the curves")

    def _select(self, cid, pt=None) -> None:
        self.sel, self.sel_pt = cid, pt
        self.picked = [cid] if cid is not None else []
        self._fill_list()
        self.app.viewport.update()

    def _list_pick(self, row) -> None:
        if 0 <= row < len(self.curves):
            self.sel, self.sel_pt = self.curves[row]["id"], None
            self._sync_ui()
            self.app.viewport.update()

    def import_curves(self) -> None:
        """Add the sketch curves of another .igz to this document."""
        from pathlib import Path
        from PySide6.QtWidgets import QFileDialog
        path, _f = QFileDialog.getOpenFileName(self, T("Import sketches"), "",
                                               "IngeTrazo (*.igz)")
        if path:
            self.import_curves_from(Path(path))

    def import_curves_from(self, path) -> int:
        """Read ``path`` and add its curves; returns how many were added."""
        import json
        try:
            raw = path.read_bytes()
            if raw[:2] == b"PK":
                from formats import igz
                data, archive = igz._read_document(path)
                if archive is not None:
                    archive.close()
            else:
                data = json.loads(raw.decode("utf-8"))
            scene = data.get("scene", data)
            found = (scene.get("plugin_data") or {}).get(self.app.key, {}).get("curves", [])
        except Exception:                                       # noqa: BLE001
            found = []
        if not found:
            self.panel.status.setText(T("No sketch curves in {name}.", name=path.name))
            return 0
        added = []
        for c in found:
            c = dict(c)
            c["pts"] = [list(p) for p in c["pts"]]
            c["id"] = 1 + max([int(x["id"]) for x in self.curves + added] + [0])
            added.append(c)
        self.curves = self.curves + added
        self.sel = added[-1]["id"]
        self._fill_list()
        self._save()
        self.panel.status.setText(T("{n} sketch curves imported.", n=len(added)))
        self.app.viewport.update()
        return len(added)

    def delete_point(self) -> bool:
        """Delete the clicked point of the curve (the red one) and keep the curve. A curve
        left too short to be one (one point of a line, two of a closed outline) goes whole:
        returns False so the curve is deleted."""
        if self.sel_pt is None or self.sel is None or len(set(self.picked) - {self.sel}):
            return False
        c = self._sel()
        if c is None:
            return False
        P = [list(p) for p in self._edit_pts(c)]
        k = int(self.sel_pt)
        closed = bool(c.get("closed"))
        if not 0 <= k < len(P) or len(P) - 1 < (3 if closed else 2):
            return False
        del P[k]
        if c.get("ctrl"):
            c["ctrl"] = [[float(x) for x in p] for p in P]
            c["pts"] = [[float(x) for x in p] for p in
                        sketch.spline_pts(np.array(c["ctrl"]), PER_SPAN, closed)]
        else:
            c["pts"] = [[float(x) for x in p] for p in P]
        self.sel_pt = None
        self.panel._say(T("Point deleted ({n} left)", n=len(P)))
        self._fill_list()
        self._save()
        self.app.viewport.update()
        return True

    def delete_selected(self) -> None:
        """Delete the clicked point (the curve stays), else the chosen curves (all of
        them when several are chosen)."""
        if self.delete_point():
            return
        gone = set(self.picked or []) | ({self.sel} if self.sel is not None else set())
        if not gone:
            return
        self.curves = [c for c in self.curves if c["id"] not in gone]
        self.sel = self.sel_pt = None
        self.picked = []
        self.panel._say(T("{n} curve(s) deleted", n=len(gone)))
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

    @staticmethod
    def _count(c) -> int:
        """The points the user sees: the control points of a smooth curve."""
        return len(c["ctrl"]) if c.get("ctrl") else len(c["pts"])

    def _points_changed(self, n) -> None:
        c = self._sel()
        if c is None or int(n) == self._count(c):
            return
        closed = c.get("closed", False)
        n = max(3 if closed else 2, int(n))
        if c.get("ctrl"):
            # a smooth curve stays smooth: as many control points as asked, spread
            # evenly along it (the same as Fewer control points)
            r = self._reduced(c, n)
            if r is None:
                return
            c["ctrl"] = [[float(x) for x in q] for q in r[0]]
            c["pts"] = [[float(x) for x in q] for q in r[1]]
            c.pop("skin", None)
            self.sel_pt = None
            self._fill_list()
            self._save()
            self.panel._say(T("{n} curves now have {k} control points", n=1, k=n))
            self.app.viewport.update()
            self._sync_ui()
            return
        pts = sketch.resample(c["pts"], n, closed)
        new = self._new(c, pts, closed, c.get("name"))
        new["id"] = c["id"]
        new["kind"] = "poly"
        if c.get("sym"):                          # its kept mirror stays
            new["sym"] = c["sym"]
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

    def op_mirror(self, axis=None) -> None:
        c = self._need()
        if c is None:
            return
        if axis is not None and axis[0] == "line":
            a, b = axis[1], axis[2]
            n_sk = np.asarray(sketch.plane_normal(c["view"]), float)
            n = np.cross(b - a, n_sk)
            if np.linalg.norm(n) < 1e-9:               # the line across the sketch plane
                self.panel.status.setText(T("That line crosses the sketch plane: pick a line "
                                            "lying in it"))
                return
            pts = sketch.mirror_about(c["pts"], a, n)
            new = self._new(c, pts, name=f'{T("Mirror")} {c["name"]}')
            inn = sketch.plane_axes(c["view"])[2]
            new["offset"] = float(np.asarray(pts, float)[0][inn])
            if c.get("ctrl"):
                new["ctrl"] = sketch.mirror_about(c["ctrl"], a, n).tolist()
                new["kind"] = "spline"
            self._tie_mirror(c, new, a, n)
            self._replace_keep(c, [new])
            return
        if axis is not None:
            self.mir_axis.setCurrentIndex(int(axis[1]))
        axis = int(self.mir_axis.currentData())
        pts = sketch.mirror_pts(c["pts"], axis)
        new = self._new(c, pts, name=f'{T("Mirror")} {c["name"]}')
        if axis == sketch.plane_axes(c["view"])[2]:
            new["offset"] = -c["offset"]
        if c.get("ctrl"):
            new["ctrl"] = sketch.mirror_pts(c["ctrl"], axis).tolist()
            new["kind"] = "spline"
        self._tie_mirror(c, new, np.zeros(3), np.eye(3)[axis])
        self._replace_keep(c, [new])

    # ---- symmetry kept between a curve and its mirror ----------------------------------
    @staticmethod
    def _sig(c):
        P = np.round(np.asarray(c.get("ctrl") or c["pts"], float), 9)
        return hash((P.tobytes(), bool(c.get("closed"))))

    def _tie_mirror(self, src, new, point, normal) -> None:
        """The mirror copy stays the mirror of ``src`` (both ways) until the tie is
        lifted: ``new["sym"]`` = the source id, the mirror plane and both shapes' marks."""
        if not self.keep_sym.isChecked():
            return
        new["sym"] = {"of": src["id"], "point": [float(x) for x in point],
                      "normal": [float(x) for x in normal],
                      "a": self._sig(src), "b": self._sig(new)}

    def _tie_of(self, cid):
        """``(partner id, tie)`` of a curve kept in symmetry, or None."""
        for c in self.curves:
            if c["id"] == cid and c.get("sym"):
                return c["sym"].get("of"), c["sym"]
        for c in self.curves:
            if (c.get("sym") or {}).get("of") == cid:
                return c["id"], c["sym"]
        return None

    def mirror_copies(self, pairs) -> int:
        """Copies of curves kept in symmetry keep it: ``pairs`` = (original id, copy dict,
        already in ``self.curves``). A copy made with its mirror's copy is tied to it; a
        copy made alone gets a mirror of its own. Returns how many mirrors were made."""
        made = {o: c for o, c in pairs}
        for _o, c in pairs:
            c.pop("sym", None)                    # a copy is never tied to the originals
        n = 0
        for o, c in pairs:
            info = self._tie_of(o)
            if info is None:
                continue
            other, tie = info
            P0, nrm = tie["point"], tie["normal"]
            if other in made:
                mine = next(x for x in self.curves if x["id"] == o)
                if mine.get("sym"):               # this one is the mirror side: tie to the copy
                    src = made[other]
                    c["sym"] = {"of": src["id"], "point": list(P0), "normal": list(nrm),
                                "a": self._sig(src), "b": self._sig(c)}
                continue
            m = json.loads(json.dumps(c))
            m["id"] = sketch.next_id(self.curves)
            m["name"] = f'{T("Mirror")} {c.get("name", "")}'.strip()
            m.pop("hidden", None)
            self._mirror_into(c, m, {"point": P0, "normal": nrm})
            m["sym"] = {"of": c["id"], "point": list(P0), "normal": list(nrm),
                        "a": self._sig(c), "b": self._sig(m)}
            self.curves.append(m)
            n += 1
        return n

    def _mirror_into(self, frm, to, tie) -> None:
        P0, n = np.asarray(tie["point"], float), np.asarray(tie["normal"], float)
        to["pts"] = sketch.mirror_about(frm["pts"], P0, n).tolist()
        if frm.get("ctrl"):
            to["ctrl"] = sketch.mirror_about(frm["ctrl"], P0, n).tolist()
            to["kind"] = "spline"
        else:
            to.pop("ctrl", None)
        to["closed"] = bool(frm.get("closed"))
        inn = sketch.plane_axes(to["view"])[2]
        if len(to["pts"]):
            to["offset"] = float(np.asarray(to["pts"], float)[0][inn])

    def sync_mirrors(self) -> bool:
        """Copy the change of one side of each kept symmetry onto the other side.
        Returns True when something was copied."""
        byid = {c["id"]: c for c in self.curves}
        done = False
        for c in self.curves:
            tie = c.get("sym")
            if not tie:
                continue
            src = byid.get(tie.get("of"))
            if src is None:                      # its source is gone: the tie with it
                c.pop("sym", None)
                continue
            a, b = self._sig(src), self._sig(c)
            if a != tie.get("a"):                # the source changed: the copy follows
                self._mirror_into(src, c, tie)
                done = True
            elif b != tie.get("b"):              # the copy changed: the source follows
                self._mirror_into(c, src, tie)
                done = True
            tie["a"], tie["b"] = self._sig(src), self._sig(c)
        return done

    def lift_symmetry(self) -> None:
        """Lift the kept symmetry of the chosen curves (and of their mirrors)."""
        ids = {c["id"] for c in self._chosen()} or ({self.sel} if self.sel else set())
        n = 0
        tied = set(ids)
        for c in self.curves:
            tie = c.get("sym")
            if tie and (c["id"] in ids or tie.get("of") in ids):
                tied |= {c["id"], tie.get("of")}
        self.split_pieces(tied)                   # their mirror pieces go free too
        for c in self.curves:
            tie = c.get("sym")
            if tie and (c["id"] in ids or tie.get("of") in ids):
                c.pop("sym", None)
                n += 1
        if n:
            self._save()
            self._fill_list()
        self.panel._say(T("Symmetry lifted ({n})", n=n) if n else T("No kept symmetry on these curves"))
        self.app.viewport.update()

    def split_pieces(self, curve_ids=None, groups=None) -> int:
        """Lift the kept mirror between pieces: those made from ``curve_ids``, or the
        pieces ``groups``. Each one then follows its own curves (the mirror piece gets a
        link to the mirror curves). Call it while the curves are still tied."""
        from . import group as subdiv_group
        from .panel import _state
        K = subdiv_group.KEY
        scene = self.app.scene.groups
        todo = []
        for g in scene:
            e = (getattr(g, "ext", None) or {}).get(K) or {}
            if not e.get("mirror"):
                continue
            if groups is not None and g not in groups:
                continue
            if curve_ids is not None:
                link = e.get("link") or {}
                if not set(link.get("ids", ())) & set(curve_ids):
                    continue
            todo.append(g)
        n = 0
        for g in todo:
            e = g.ext[K]
            tie = e.pop("mirror", None)
            twin = next((x for x in scene if tie and x.uid == tie.get("uid")), None)
            if twin is None:
                continue
            te = (twin.ext or {}).get(K) or {}
            te.pop("mirror", None)
            n += 1
            link = e.get("link")
            if not link or te.get("link") or _state(twin) is None:
                continue
            mates = []
            for i in link["ids"]:
                info = self._tie_of(i)
                mates.append(info[0] if info else None)
            cs = [next((c for c in self.curves if c["id"] == i), None) for i in mates]
            if any(c is None for c in cs):
                continue
            try:
                built = self._build(link["op"], cs[:1] if link["op"] == "revolve" else cs,
                                    link["p"])
            except Exception:                                    # noqa: BLE001
                continue
            if isinstance(built, str):
                continue
            want = subdiv_group.mirror_cage(
                type(built)(link["gen"], link["faces"]), tie["point"], tie["normal"])
            perm = self._match(np.asarray(want.verts, float), np.asarray(built.verts, float))
            if perm is None:
                continue
            nl = {"op": link["op"], "ids": [c["id"] for c in cs], "p": link["p"],
                  "perm": perm}
            te["link"] = self._link_of(self._permute(built, perm), nl)
        return n

    @staticmethod
    def _keep_winding(new, old):
        """``new`` with each face turned the way the same face of ``old`` is: a piece made
        again from its curves keeps the side it shows (a flip is kept, a former mirror
        piece stays outside out)."""
        way = {frozenset(f): tuple(f) for f in old.faces}
        c = new.copy()
        c.faces = [way.get(frozenset(f), tuple(f)) for f in new.faces]
        return c

    @staticmethod
    def _match(want, got):
        """For each point of ``want`` the index of the same point in ``got``, or None."""
        if len(want) != len(got):
            return None
        size = float(np.ptp(np.vstack([want, got]), axis=0).max()) or 1.0
        perm = []
        for q in want:
            d = np.linalg.norm(got - q, axis=1)
            j = int(np.argmin(d))
            if d[j] > 1e-6 * size + 1e-9:
                return None
            perm.append(j)
        return perm if len(set(perm)) == len(perm) else None

    @staticmethod
    def _permute(cage, perm):
        """``cage`` with its points in the order ``perm`` (new point i = old point perm[i])."""
        from .edit import Cage
        inv = {j: i for i, j in enumerate(perm)}
        return Cage([cage.verts[j] for j in perm],
                    [tuple(inv[v] for v in f) for f in cage.faces],
                    {(min(inv[a], inv[b]), max(inv[a], inv[b])): s
                     for (a, b), s in cage.creases.items()},
                    None, None, {inv[v]: s for v, s in (cage.vcreases or {}).items()})

    def _has_sym(self, c) -> bool:
        if c.get("sym"):
            return True
        return any((o.get("sym") or {}).get("of") == c["id"] for o in self.curves)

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
        tol = max(self._metres(self.weld_tol), 1e-7)
        pool = self.curves
        chosen = [x for x in self._chosen() if not x.get("closed")]
        if len(chosen) > 1:                  # several curves chosen: join those, their
            pool = chosen                    # ends a little apart (2 % of their size) too
            P = np.vstack([np.asarray(x["pts"], float).reshape(-1, 3) for x in chosen])
            tol = max(tol, 0.02 * float(np.linalg.norm(P.max(axis=0) - P.min(axis=0))))
            if c.get("closed") or c not in chosen:
                c = chosen[0]
        if c.get("closed"):
            self.panel.status.setText(T("A closed curve has no end to weld."))
            return
        res = sketch.weld_chain(pool, c["id"], tol)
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
        self.picked = [new["id"]]
        self._fill_list()
        self._save()
        self.panel._say(T("{n} curves welded into one", n=len(used)) +
                        (" — " + T("closed") if closed else ""))
        self.app.viewport.update()

    def _reduce_targets(self) -> list:
        cs = self._chosen()
        if not cs and self._sel() is not None:
            cs = [self._sel()]
        return [c for c in cs if len(c.get("pts") or ()) >= 3]

    @staticmethod
    def _reduced(c, n):
        """(control points, curve points) of ``c`` through ``n`` evenly spread points."""
        closed = bool(c.get("closed"))
        n = max(3 if closed else 2, int(n))
        src = c["pts"]
        if len(src) < 3:
            return None
        ctrl = sketch.resample(src, n, closed)
        pts = sketch.spline_pts(ctrl, PER_SPAN, closed) if len(ctrl) >= 3 else ctrl
        return ctrl, pts

    def op_reduce(self) -> None:
        """Fewer control points on the chosen curves: smooth curves through that many
        evenly spread points of each."""
        cs = self._reduce_targets()
        if not cs:
            self.panel.status.setText(T("Select a curve first."))
            return
        n = int(self.reduce_n.value())
        ids = {c["id"] for c in cs}
        out = []
        for c in self.curves:
            if c["id"] in ids:
                r = self._reduced(c, n)
                if r is not None:
                    c = dict(c)
                    c["ctrl"] = [[float(x) for x in q] for q in r[0]]
                    c["pts"] = [[float(x) for x in q] for q in r[1]]
                    c["kind"] = "spline"
                    c.pop("skin", None)              # a free curve now: its points move freely
            out.append(c)
        self.curves = out
        self.sel_pt = None
        self._fill_list()
        self._save()
        self.panel._say(T("{n} curves now have {k} control points", n=len(ids), k=n))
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
        """The curves chosen together (in the list's order); the current one when none."""
        by = {c["id"]: c for c in self.curves}
        cs = [by[i] for i in dict.fromkeys(self.picked) if i in by]   # in the clicked order
        if not cs:
            c = self._sel()
            cs = [c] if c is not None else []
        return cs

    @staticmethod
    def _outward(cage):
        """Faces turned to point out of the piece. A closed cage by its volume; an open one
        (a tube without caps) by whether its faces look away from its middle on average.
        A flat strip, with no inside, stays as it is."""
        if isinstance(cage, str) or not getattr(cage, "faces", None):
            return cage
        try:
            V = np.asarray(cage.verts, float)
            vol = float(cage.signed_volume())
            once = {}                                    # open borders, as the faces run
            for f in cage.faces:
                for k in range(len(f)):
                    e = (f[k], f[(k + 1) % len(f)])
                    if (e[1], e[0]) in once:
                        del once[(e[1], e[0])]
                    else:
                        once[e] = True
            if once:                                     # close each hole with a fan
                nxt = {a: b for a, b in once}
                seen = set()
                for start in list(nxt):
                    if start in seen:
                        continue
                    loop, v = [], start
                    while v in nxt and v not in seen:
                        seen.add(v)
                        loop.append(v)
                        v = nxt[v]
                    c = V[loop].mean(axis=0)
                    for i in range(len(loop)):
                        a2, b2 = V[loop[i]], V[loop[(i + 1) % len(loop)]]
                        vol += float(np.dot(c, np.cross(b2, a2))) / 6.0
            size = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
            flip = vol < -1e-6 * size ** 3
            if flip:
                cage.faces = [tuple(reversed(f)) for f in cage.faces]
        except Exception:                                        # noqa: BLE001
            pass
        return cage

    def _send(self, cage, recipe=None) -> None:
        if isinstance(cage, str):
            self.panel.status.setText(cage)
            return
        cage = self._outward(cage)
        pn = self.panel
        pn.pending = None
        pn._commit(None, cage, int(pn.levels.value()), pn.lines.currentData())
        g = pn.active_group()
        if recipe is not None and g is not None:            # it follows its curves
            from . import group as subdiv_group
            from .panel import _state
            g.ext[subdiv_group.KEY]["link"] = self._link_of(_state(g)[0], recipe)
            self._mirror_piece(g, recipe)
        pn._clear_sel()
        pn._say(T("SubD made from the curve — click a point, edge or face of the cage"))
        pn._sync()

    def _make(self, distance) -> None:
        cs = self._chosen()
        if not cs:
            self.panel.status.setText(T("Select a curve first."))
            return
        k = self.ext_dir.currentData()
        p = {"distance": float(distance), "n": int(self.ext_n.value()),
             "caps": bool(self.caps.isChecked()), "dir": None if k is None else int(k),
             "both": bool(self.both.isChecked()), "taper": float(self.taper.value())}
        cage = self._build_make(cs, p)
        if isinstance(cage, str):
            self.panel.status.setText(cage)
            return
        self._send(cage, {"op": "make", "ids": [c["id"] for c in cs], "p": p})

    def _build_make(self, cs, p):
        """The cage of Fill / Extrude / the yellow arrow on curves, or a message."""
        from .edit import Cage
        distance = p["distance"]
        verts, faces, base = [], [], 0
        corners = {}
        k = p["dir"]
        direction = None if k is None or k < 0 else np.eye(3)[int(k)]
        for c in cs:
            smooth = bool(c.get("ctrl"))
            src = c["pts"]
            if smooth:
                # a curve through control points: the cage has one point per control point
                # (not one per drawn segment), placed so the smoothed surface passes through
                # them: light to edit, and the surface follows the curve on screen
                src = np.asarray(c["ctrl"], dtype=float)
                if distance != 0:
                    src = sketch.through_points(src, [], c.get("closed", False))
            way = direction
            if way is None and distance != 0:
                way = self._tilted_normal(c)      # a curve turned out of its sketch plane
            v = f = None
            if direction is None and distance != 0 and c.get("skin"):
                v, f = self._skin_strip(np.asarray(src, float), bool(c.get("closed")), p,
                                        c["id"])
            if v is None:
                v, f = sketch.cage_from_curve(src, c.get("closed", False), c["view"],
                                              distance, int(p["n"]), p["caps"], way,
                                              p["both"], p["taper"] / 100.0)
            if distance == 0 and f:
                # A flat fill follows its outline: the sketch's corners are corners of
                # the surface (a hexagon stays a hexagon, not a disc inside it).
                n = len(v) - 1
                pts0 = np.array(v[:n])
                outline = np.asarray(c["ctrl"] if smooth else c["pts"], dtype=float)
                src = sketch._clean(outline, True)
                same = len(src) == n and np.allclose(src, pts0)
                order = list(range(n)) if same else list(range(n))[::-1]
                cps = [] if smooth else [order[i] if not same else i
                                         for i in sketch.corner_points(outline, True)]
                for i in cps:
                    corners[base + i] = 10.0
                ring = sketch.through_points(pts0, cps, True)
                v = [tuple(map(float, q)) for q in ring] + list(v[n:])
            if distance != 0 and not c.get("closed", False) and f:
                # an open strip: its four corners stay corners, so the smoothed edge
                # reaches the ends of the curve instead of rounding them off
                seg = max(1, int(p["n"]))
                n = len(v) // (seg + 1)
                for i in (0, n - 1, seg * n, seg * n + n - 1):
                    corners[base + i] = 10.0
            verts += v
            faces += [tuple(i + base for i in fc) for fc in f]
            base += len(v)
        if not faces:
            return T("A flat face needs a closed curve.")
        return Cage(verts, faces, vcreases=corners)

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
        p = {"n": int(self.ext_n.value()), "caps": bool(self.caps.isChecked())}
        cage = self._build_loft(cs, p)
        if isinstance(cage, str):
            self.panel.status.setText(cage)
            return
        self._send(cage, {"op": "loft", "ids": [c["id"] for c in cs], "p": p})

    @staticmethod
    def _tilted_normal(c):
        """The normal of the plane a curve lies in when it is no longer flat in its
        sketch plane (turned in 3D), on the side of that plane's normal; else None."""
        P = np.asarray(c.get("ctrl") or c["pts"], float).reshape(-1, 3)
        if len(P) < 3:
            return None
        inn = sketch.plane_axes(c["view"])[2]
        size = float(np.ptp(P, axis=0).max()) or 1.0
        if float(np.ptp(P[:, inn])) <= 1e-6 * size:
            return None
        _u, sv, vt = np.linalg.svd(P - P.mean(axis=0))
        if sv[-1] > 0.05 * sv[0]:                # not flat at all: the sketch plane's normal
            return None
        n = vt[-1]
        return n if n[inn] >= 0 else -n

    @staticmethod
    def _cage_src(c):
        """The points a piece made from ``c`` is built on: one per control point for a
        control-point curve (placed so the smoothed surface passes through them), else
        the curve's own points."""
        if c.get("ctrl"):
            return sketch.through_points(np.asarray(c["ctrl"], float), [],
                                         bool(c.get("closed", False)))
        return np.asarray(c["pts"], float)

    def _build_loft(self, cs, p):
        from .edit import Cage
        from . import modeling
        src = [self._cage_src(c) for c in cs]
        order = sketch.loft_order(src)
        cs = [cs[i] for i in order]
        src = [src[i] for i in order]
        seg = int(p["n"])
        if all(c.get("closed") for c in cs):
            cage, ids = Cage(), []
            for P in src:
                ids.append([cage._new_vert(tuple(map(float, q))) for q in P])
            modeling.loft(cage, ids, seg, p["caps"])
            cage.prune()
            return cage
        if not any(c.get("closed") for c in cs):
            rings = sketch.open_strip_rings(src, seg)
            v, f = sketch.faces_from_rings(rings, False, False, False)
            n = len(rings[0])                      # the strip's corners stay corners
            last = (len(rings) - 1) * n
            return Cage(v, f, vcreases={i: 10.0 for i in (0, n - 1, last, last + n - 1)})
        return T("Loft needs curves that are all closed or all open.")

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
        p = {"caps": bool(self.caps.isChecked())}
        self._send(self._build_sweep([prof, path], p),
                   {"op": "sweep", "ids": [prof["id"], path["id"]], "p": p})

    def _build_sweep(self, cs, p):
        from .edit import Cage
        from . import modeling
        prof, path = cs
        cage = Cage()
        pid = [cage._new_vert(tuple(map(float, q))) for q in self._cage_src(prof)]
        qid = [cage._new_vert(tuple(map(float, q))) for q in self._cage_src(path)]
        modeling.sweep(cage, pid, qid, bool(path.get("closed")), p["caps"])
        cage.prune()
        return cage

    def make_block(self) -> None:
        cs = [c for c in self._chosen() if c.get("closed")]
        p = {"div": [int(w.value()) for w in self.div]}
        cage = self._build_block(cs, p)
        if isinstance(cage, str):
            self.panel.status.setText(cage)
            return
        self._send(cage, {"op": "block", "ids": [c["id"] for c in cs], "p": p})

    def _build_block(self, cs, p):
        from .edit import Cage
        sil: dict = {}
        for c in cs:
            view = sketch.view_of_points(c["pts"], c["view"])
            sil.setdefault(view, []).append(sketch.to_plane(view, c["pts"]))
        if len(sil) < 2:
            return T("Select closed curves on at least two of the Top, Side and Front planes "
                     "(Ctrl-click in the list).")
        verts, faces = sketch.block_from_silhouettes(sil, list(p["div"]))
        return Cage(verts, faces)

    def make_revolve(self, axis=None) -> None:
        c = self._need()
        if c is None:
            return
        if axis is None or axis[0] == "world":
            if axis is not None:
                self.rev_axis.setCurrentIndex(int(axis[1]))
            ax = ["world", int(self.rev_axis.currentData())]
        elif len(axis) >= 5:                       # a sketch line: follows it if it moves
            ax = ["curve", axis[3], int(axis[4])]
        else:
            ax = ["line", [float(x) for x in axis[1]], [float(x) for x in axis[2]]]
        p = {"axis": ax, "angle": float(self.rev_angle.value()), "n": int(self.rev_n.value()),
             "caps": bool(self.caps.isChecked())}
        cage = self._build_revolve([c], p)
        if isinstance(cage, str):
            self.panel.status.setText(cage)
            return
        ids = [c["id"]] + ([ax[1]] if ax[0] == "curve" and ax[1] != c["id"] else [])
        self._send(cage, {"op": "revolve", "ids": ids, "p": p})

    def _build_revolve(self, cs, p):
        from .edit import Cage
        c = cs[0]
        ax = p["axis"]
        if ax[0] == "world":
            rings, full = sketch.revolve_rings(self._cage_src(c), int(ax[1]), p["angle"], p["n"])
        else:
            if ax[0] == "curve":
                line = next((x for x in self.curves if x["id"] == ax[1]), None)
                segs = list(sketch.segments(line)) if line is not None else []
                if not segs:
                    return T("The axis line is gone")
                a, b = segs[max(0, min(int(ax[2]), len(segs) - 1))]
            else:
                a, b = ax[1], ax[2]
            a, b = np.asarray(a, float), np.asarray(b, float)
            rings, full = sketch.revolve_rings_about(self._cage_src(c), a, b - a, p["angle"],
                                                     p["n"])
        verts, faces = sketch.faces_from_rings(rings, bool(c.get("closed")), full,
                                               p["caps"] and not full)
        return Cage(verts, faces)

    # ---- the pieces made from curves follow them ---------------------------------------
    def _build(self, op, cs, p):
        return self._outward({"make": self._build_make, "loft": self._build_loft,
                              "sweep": self._build_sweep, "block": self._build_block,
                              "revolve": self._build_revolve}[op](cs, p))

    def _link_plan(self):
        """For each SubD piece made from curves that changed: ``(group, cage, link, curves)``
        with the cage it should have now, or ``(group, None, message, None)`` when it can no
        longer follow (its faces changed)."""
        from .panel import _state
        from . import group as subdiv_group
        by_id = {c["id"]: c for c in self.curves}
        out = []
        for g in list(self.app.scene.groups):
            link = ((getattr(g, "ext", None) or {}).get(subdiv_group.KEY) or {}).get("link")
            st = _state(g) if link else None
            if st is None:
                continue
            cs = [by_id.get(i) for i in link["ids"]]
            if any(c is None for c in cs):
                continue
            now = {str(c["id"]): c["pts"] for c in cs}
            if all(len(now[k]) == len(v) and np.allclose(np.asarray(now[k], float),
                                                         np.asarray(v, float))
                   for k, v in link["src"].items() if k in now):
                continue                                         # not this piece's curves
            try:
                built = self._build(link["op"], cs[:1] if link["op"] == "revolve" else cs,
                                    link["p"])
            except Exception:                                    # noqa: BLE001
                continue
            if isinstance(built, str):
                continue
            if link.get("perm") is not None:              # a former mirror piece
                if len(link["perm"]) != len(built.verts):
                    out.append((g, None, T("{name} no longer follows its curve: its faces "
                                           "were changed", name=g.name), None))
                    continue
                built = self._permute(built, link["perm"])
            cage = st[0]
            gen = np.asarray(link["gen"], float)
            mine = {frozenset(f) for f in cage.faces}
            made = {frozenset(f) for f in link["faces"]}
            new_made = {frozenset(f) for f in built.faces}
            if (mine == made and len(cage.verts) == len(gen)
                    and np.allclose(np.asarray(cage.verts, float), gen, atol=1e-9)):
                made_again = self._keep_winding(built, cage)
                out.append((g, made_again, self._link_of(built, link), cs))   # made again
            elif (new_made == made and len(built.verts) == len(gen)
                  and (mine == made or self._kept_shape(cage, link["faces"], len(gen)))):
                res = cage.copy()                                # keep the piece's own edits
                delta = self._spread(cage, np.asarray(built.verts, float) - gen)
                for i, dv in enumerate(delta):
                    q = res.verts[i]
                    res.verts[i] = (q[0] + dv[0], q[1] + dv[1], q[2] + dv[2])
                out.append((g, res, self._link_of(built, link), cs))
            else:
                out.append((g, None, T("{name} no longer follows its curve: its faces were "
                                       "changed", name=g.name), None))
        return out

    @staticmethod
    def _edges(faces):
        return {(min(f[i], f[(i + 1) % len(f)]), max(f[i], f[(i + 1) % len(f)]))
                for f in faces for i in range(len(f))}

    @classmethod
    def _kept_shape(cls, cage, made_faces, n) -> bool:
        """Faces were added since the piece was made (an extrusion, a loop...): it still
        follows its curves when its first ``n`` points are still the ones it was made with
        (new points come after them) and most of the edges it was made with are there."""
        if len(cage.verts) < n:
            return False
        made = cls._edges(made_faces)
        if not made:
            return False
        have = cls._edges(cage.faces)
        return len(made & have) >= 0.5 * len(made)

    @classmethod
    def _spread(cls, cage, delta):
        """The move of each point of ``cage``: the made points move as their curve did, a
        point added since moves with the made points it hangs from (nearest along edges)."""
        n = len(delta)
        total = len(cage.verts)
        if total == n:
            return delta
        out = np.zeros((total, 3))
        out[:n] = delta
        nb = [[] for _ in range(total)]
        for a, b in cls._edges(cage.faces):
            nb[a].append(b)
            nb[b].append(a)
        done = np.zeros(total, bool)
        done[:n] = True
        front = list(range(n))
        while front:
            nxt = {j for i in front for j in nb[i] if not done[j]}
            for j in nxt:
                src = [k for k in nb[j] if done[k]]
                out[j] = np.mean(out[src], axis=0)
            for j in nxt:
                done[j] = True
            front = list(nxt)
        return out

    def link_ghosts(self) -> None:
        """While a curve is dragged: the pieces made from it, as they will be, drawn light."""
        ghosts = []
        for _g, cage, _l, _c in self._link_plan():
            if cage is None:
                continue
            try:
                verts, faces = cage.smooth(1 if len(cage.faces) > 150 else 2)
            except Exception:                                    # noqa: BLE001
                continue
            ghosts.append((verts, {(min(f[i], f[(i + 1) % len(f)]),
                                    max(f[i], f[(i + 1) % len(f)]))
                                   for f in faces for i in range(len(f))}))
        self._ghosts = ghosts

    def follow_links(self) -> None:
        """A sketch curve changed: the SubD pieces made from it are made again from the
        curve as it is now, in the same undo step as the curve. Edits made on the piece
        since are kept (each point keeps its own move) as long as its cage still has the
        faces it was made with; a piece whose faces changed no longer follows."""
        from .panel import _state, Group, Mesh, _ReplaceGroups
        from PySide6.QtGui import QVector3D
        from . import group as subdiv_group
        from . import host as _host
        self._ghosts = []
        pn = self.panel
        vp = self.app.viewport
        olds, news = [], []
        for g, cage, link, cs in self._link_plan():
            if cage is None:
                g.ext[subdiv_group.KEY].pop("link", None)
                pn._say(link)
                continue
            _c, levels, lines = _state(g)
            new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                           name=g.name, lines=lines)
            subdiv_group.carry_over(g, new)
            new.ext[subdiv_group.KEY]["link"] = link     # what the curves make now
            olds.append(g)
            news.append(new)
        for new in list(news):                    # a kept mirror piece follows it
            tie = new.ext[subdiv_group.KEY].get("mirror")
            other = next((x for x in self.app.scene.groups
                          if tie and x.uid == tie.get("uid")), None)
            if other is None or other in olds or _state(other) is None:
                continue
            _c, levels, lines = _state(other)
            m = subdiv_group.mirror_cage(_state(new)[0], tie["point"], tie["normal"])
            twin = subdiv_group.build_group(m, levels, Group, Mesh, QVector3D,
                                            name=other.name, lines=lines)
            subdiv_group.carry_over(other, twin)
            olds.append(other)
            news.append(twin)
        if not news:
            return
        stack = getattr(vp.history, "undo_stack", [])
        top = stack[-1] if stack else None
        if top is not None and _host.can_amend() and _host.amend_last(top, _ReplaceGroups(olds, news)):
            pass                                  # one Undo takes the curve and the pieces
        else:
            vp.history.execute(_ReplaceGroups(olds, news))
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        vp.update()

    def _sym_plane(self, ids):
        """The mirror plane shared by the curves ``ids`` when every one of them is tied
        to a mirror curve that is not itself among them, else None."""
        plane = None
        for i in ids:
            c = next((x for x in self.curves if x["id"] == i), None)
            if c is None:
                return None
            tie = c.get("sym")
            if tie:
                other = tie.get("of")
            else:
                o = next((x for x in self.curves if (x.get("sym") or {}).get("of") == i), None)
                tie, other = (o.get("sym") if o else None), (o["id"] if o else None)
            if not tie or other in ids:
                return None
            here = (tuple(map(float, tie["point"])), tuple(map(float, tie["normal"])))
            if plane is None:
                plane = here
            elif not (np.allclose(plane[0], here[0]) and np.allclose(plane[1], here[1])):
                return None
        return plane

    def _mirror_piece(self, g, recipe) -> None:
        """A piece made from curves kept in symmetry gets its mirror piece at once, in the
        same undo step. The two stay mirrors: an edit of one is made on the other."""
        from . import group as subdiv_group
        from . import host as _host
        from .panel import _state, _Swap, Group, Mesh
        from PySide6.QtGui import QVector3D
        plane = self._sym_plane(recipe.get("ids") or [])
        st = _state(g)
        if plane is None or st is None:
            return
        cage, levels, lines = st
        m = subdiv_group.mirror_cage(cage, plane[0], plane[1])
        new = subdiv_group.build_group(m, levels, Group, Mesh, QVector3D,
                                       name=(g.name or "SubD") + " ⇋", lines=lines)
        tie = {"point": list(plane[0]), "normal": list(plane[1])}
        g.ext[subdiv_group.KEY]["mirror"] = dict(tie, uid=new.uid)
        new.ext[subdiv_group.KEY]["mirror"] = dict(tie, uid=g.uid)
        vp = self.app.viewport
        stack = getattr(vp.history, "undo_stack", [])
        top = stack[-1] if stack else None
        cmd = _Swap(None, new)
        if not (top is not None and _host.can_amend() and _host.amend_last(top, cmd)):
            vp.history.execute(cmd)

    def _link_of(self, cage, link) -> dict:
        """What a piece made from curves remembers: how it was made, the curves as they
        were, and the cage it was given then (its points and faces)."""
        extra = {"perm": list(link["perm"])} if link.get("perm") is not None else {}
        return {**extra, "op": link["op"], "ids": list(link["ids"]), "p": link["p"],
                "src": {str(c["id"]): [list(map(float, q)) for q in c["pts"]]
                        for c in self.curves if c["id"] in link["ids"]},
                "gen": [list(map(float, q)) for q in cage.verts],
                "faces": [list(f) for f in cage.faces]}

    # ---- geometry under the mouse ----------------------------------------------------
    def _plane_hit(self, x, y, view, off):
        vp = self.app.viewport
        o, ray = _host.pixel_ray(vp, x, y)
        if o is None:
            return None
        inn = sketch.plane_axes(view)[2]
        comp = (ray.x(), ray.y(), ray.z())[inn]
        if abs(comp) < 0.05 * max(ray.length(), 1e-12):          # looking along the plane
            return None
        p = _host.ray_plane(vp, o, ray, QVector3D(*[float(c) for c in sketch.plane_origin(view, off)]),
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
        for c in self.shown_curves():
            for j, p in enumerate(c["pts"]):
                if skip is not None and skip == (c["id"], j):
                    continue
                pts.append(np.array(p))
        if self.pts:
            pts += list(sketch.to_world(view, off, self.pts))
        pts += self._picture_points()
        return np.array(pts)

    def _picture_points(self) -> list:
        """Corners, edge middles and centre of every visible reference picture."""
        rp = getattr(self.panel, "ref_panel", None)
        out = []
        for r in (rp.refs if rp is not None else []):
            if not r.get("visible", True):
                continue
            try:
                c = refimg.corners(r)
            except Exception:                                   # noqa: BLE001
                continue
            out += [p for p in c]
            out += [(c[i] + c[(i + 1) % 4]) / 2 for i in range(4)]
            out.append(c.mean(axis=0))
        return out

    def plane_of_picture(self) -> None:
        """Work on the plane of the picture selected in Reference images."""
        rp = getattr(self.panel, "ref_panel", None)
        r = rp._current() if rp is not None else None
        if r is None:
            self.panel.status.setText(T("Select a reference picture first."))
            return
        view = {"top": "top", "side": "side", "front": "front", "back": "front"}.get(r.get("view"), "side")
        self.view.setCurrentIndex(max(0, self.view.findData(view)))
        self.offset.setValue(float(r.get("depth", 0.0)) / self._scale())
        self.app.viewport.update()

    def _point_at(self, ev, shift=False):
        pos = ev.position()
        view, off = self._plane()
        w, kind = self._pick_w(pos.x(), pos.y())
        if kind == "snap":
            self.cursor_w, self.cursor_kind = w, "snap"
            return tuple(sketch.to_plane(view, [w])[0]), True
        uv = self._hit_uv(pos.x(), pos.y())
        if kind == "skin" and self.tool in ("poly", "spline"):
            self.cursor_w, self.cursor_kind = w, "skin"
            return (tuple(sketch.to_plane(view, [w])[0]) if uv is None else uv), False
        if uv is None:
            self.cursor_w, self.cursor_kind = None, None
            return None, False
        if shift and self.pts:
            uv = sketch.ortho(self.pts[-1], uv)
        self.cursor_w = np.asarray(sketch.to_world(view, off, [uv])[0], dtype=float)
        self.cursor_kind = "plane"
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
        if ev.modifiers() & Qt.AltModifier:
            return False
        if self.tool == "edit":
            return self._press_edit(ev, False)
        if ev.modifiers() & Qt.ControlModifier:
            return False
        if self.tool == "point":
            self._drop_point(ev)
            return True
        if not self.pts:                         # first click on a SubD piece: draw on it
            self._skin_off, self._lay = None, False
            self.wpts, self.wkinds = [], []
            self._fcache = None
            pos = ev.position()
            hit, kind = self._pick_w(pos.x(), pos.y())
            if hit is not None:                  # the plane goes through what was caught
                view = self.view.currentData() or "top"
                self._skin_off = float(hit[sketch.plane_axes(view)[2]])
                if kind == "skin":
                    self._lay = True
                    if self.tool not in ("poly", "spline"):
                        self.panel._say(T("Drawing on the SubD surface"))
        uv, snapped = self._point_at(ev, bool(ev.modifiers() & Qt.ShiftModifier))
        if uv is None:
            return True
        self._last = None
        if self.tool in ("poly", "spline"):
            if dbl:
                self.finish()
                return True
            w = self.cursor_w
            if (len(self.pts) >= 3 and w is not None and len(self.wpts) == len(self.pts)
                    and np.linalg.norm(np.asarray(w) - np.asarray(self.wpts[0])) < 1e-9):
                self.finish(closed=True)
                return True
            if len(self.pts) >= 3 and math.hypot(uv[0] - self.pts[0][0], uv[1] - self.pts[0][1]) < 1e-9:
                self.finish(closed=True)
                return True
            if self.pts and uv == self.pts[-1] and (w is None or not self.wpts or np.linalg.norm(
                    np.asarray(w) - np.asarray(self.wpts[-1])) < 1e-9):
                return True
            self.pts.append(uv)
            if w is not None and len(self.wpts) == len(self.pts) - 1:
                self.wpts.append([float(x) for x in w])
                self.wkinds.append(self.cursor_kind or "plane")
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
        if (ev.modifiers() & ~Qt.ControlModifier) or not self._select_tool():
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

    # ---- typed values (lengths, sizes, sides) -----------------------------------------
    _last = None              # the shape just made, which a typed value can still change
    _editing = False

    def _wants_typing(self, ev) -> bool:
        if self.tool in (None, "edit") or self._editing:
            return False
        if ev.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return False
        text = ev.text()
        return bool(text) and text in valuetag.START_CHARS

    def _cursor_pixel(self):
        view, off = self._plane()
        uv = self.cursor if self.cursor is not None else (self.pts[-1] if self.pts else None)
        if uv is None and self._last is not None:
            uv = self._last["p1"]
        if uv is None:
            return None
        px, py, fr = self.app.world_to_pixels(sketch.to_world(view, off, [uv]))
        return (float(px[0]), float(py[0])) if bool(np.all(fr)) else None

    _vfield = 0               # the field of the blue box that typing goes to (Tab: next)
    _typed: dict = {}

    def _fields(self):
        return sketchvalues.FIELDS.get(self.tool, ())

    def open_value(self, first=None) -> None:
        """A field beside the cursor for the value Tab is on (a length, or a number of
        points / sides): Tab keeps it and goes to the next, Enter applies them all."""
        vp = self.app.viewport
        at = self._cursor_pixel() or (vp.width() / 2.0, vp.height() / 2.0)
        self._editing = True
        names = self._fields()
        name = names[self._vfield % len(names)] if names else "len"

        def keep(res) -> None:
            if res is None:
                return
            typed = dict(self._typed)
            if "count" in res:
                typed["n"] = int(res["count"])
            elif "sizes" in res:
                sz = res["sizes"]
                if len(sz) > 1 and "w" in names:           # 600;400 still works
                    typed["w"], typed["h"] = sz[0], sz[1]
                elif name != "n":
                    typed[name] = sz[0]
            self._typed = typed

        def done(res):
            self._editing = False
            keep(res)
            if res is not None:
                self._apply_fields()
            vp.setFocus()
            vp.update()

        def tab(res, back):
            self._editing = False
            keep(res)
            if names:
                self._vfield = (self._vfield + (-1 if back else 1)) % len(names)
            vp.update()
            from PySide6.QtCore import QTimer
            QTimer.singleShot(0, lambda: self.open_value(None))

        ed = valuetag.make_editor(vp, "length", 0.0, first, done,
                                  parser=lambda t: sketchvalues.read_field(name, t),
                                  on_tab=tab if len(names) > 1 else None)
        ed.setToolTip(T("Type the value; Tab goes to the next one (size, points, sides), "
                        "Enter applies, Esc cancels"))
        ed.move(int(at[0] + 18), int(at[1] + 14))
        ed.show()
        ed.setFocus()
        if first is not None:
            ed.end(False)

    def _measured(self):
        """The sizes the shape has now (from the clicks and the cursor, or the shape just
        made): {"w", "h", "r", "len"} as far as they make sense."""
        if self.pts:
            p0 = self.pts[-1] if self.tool in ("poly", "spline") else self.pts[0]
            p1 = self.cursor
        elif self._last is not None and self._last["tool"] == self.tool:
            p0, p1 = self._last["p0"], self._last["p1"]
        else:
            return {}
        if p1 is None:
            return {}
        return {"w": abs(p1[0] - p0[0]), "h": abs(p1[1] - p0[1]),
                "r": math.dist(p0, p1), "len": math.dist(p0, p1)}

    def _apply_fields(self) -> None:
        """Apply what was typed in the fields: the count first, then the sizes."""
        typed, self._typed, self._vfield = dict(self._typed), {}, 0
        if "n" in typed:
            self.apply_typed({"count": typed["n"]})
        names = [n for n in self._fields() if n != "n" and n in typed]
        if not names:
            return
        m = self._measured()
        if "w" in self._fields():
            w = typed.get("w", m.get("w") or typed.get("h"))
            h = typed.get("h", m.get("h") or typed.get("w"))
            self.apply_typed({"sizes": [w, h]})
        else:
            self.apply_typed({"sizes": [typed[names[0]]]})

    def apply_typed(self, res) -> None:
        t = self.tool
        say = self.panel.status.setText
        if "count" in res:
            n = int(res["count"])
            spin = self.sides if t == "polygon" else self.seg
            spin.setValue(max(spin.minimum(), min(spin.maximum(), n)))
            if self._last is not None and not self.pts:
                self._remake_last()
            say(T("{n} sides", n=spin.value()) if t == "polygon"
                else T("{n} segments", n=spin.value()))
            return
        sizes = res["sizes"]
        if self.pts:
            start = self.pts[-1] if t in ("poly", "spline") else self.pts[0]
            toward = self.cursor if self.cursor is not None else start
            if t in ("poly", "spline"):
                p = sketchvalues.point_at(start, toward, sizes[0])
                if self.wpts and len(self.wpts) == len(self.pts):
                    a = np.asarray(self.wpts[-1], dtype=float)
                    b = (np.asarray(self.cursor_w, dtype=float) if self.cursor_w is not None
                         else np.asarray(sketch.to_world(*self._plane(), [p])[0], dtype=float))
                    d = b - a
                    n = float(np.linalg.norm(d))
                    if n > 1e-12:
                        self.wpts.append((a + d / n * float(sizes[0])).tolist())
                        self.wkinds.append("plane")
                self.pts.append(p)
                self.cursor = p
            elif t in sketchvalues.TWO_SIZES:
                w = sizes[0]
                h = sizes[1] if len(sizes) > 1 else sizes[0]
                self.pts.append(sketchvalues.corner_at(start, toward, w, h))
                self._make_shape()
            elif t in ("polygon", "circle"):
                self.pts.append(sketchvalues.point_at(start, toward, sizes[0]))
                self._make_shape()
            else:
                say(T("This tool takes clicks only"))
            self.app.viewport.update()
            return
        if self._last is not None and self._last["tool"] == t:
            last = self._last
            p0, p1 = last["p0"], last["p1"]
            if t in sketchvalues.TWO_SIZES:
                w = sizes[0]
                h = sizes[1] if len(sizes) > 1 else sizes[0]
                last["p1"] = sketchvalues.corner_at(p0, p1, w, h)
            else:
                last["p1"] = sketchvalues.point_at(p0, p1, sizes[0])
            self._remake_last()
            return
        say(T("Click the first point, then type the value"))

    def _remake_last(self) -> None:
        """Rebuild the shape just made with its new size or number of sides."""
        last = self._last
        c = next((x for x in self.curves if x["id"] == last["id"]), None)
        if c is None:
            self._last = None
            return
        p0, p1, t = last["p0"], last["p1"], last["tool"]
        if t == "rect":
            uv = sketch.rect_pts(p0, p1)
        elif t == "ellipse":
            uv = sketch.ellipse_pts(p0, p1, self.seg.value())
        elif t == "polygon":
            uv = sketch.polygon_pts(p0, p1, self.sides.value())
        else:
            uv = sketch.circle_pts(p0, math.dist(p0, p1), self.seg.value())
        view, off = c["view"], float(c.get("offset", 0.0))
        new = dict(c)
        new["pts"] = [[float(x) for x in q] for q in sketch.to_world(view, off, np.array(uv))]
        if c.get("skin"):
            new.pop("skin", None)
            self._lay_on_skin(new, c["skin"].get("how"))
        self.curves = [new if x["id"] == c["id"] else x for x in self.curves]
        self._save()
        self._sync_ui()
        self.app.viewport.update()

    def key(self, ev, press) -> bool:
        k = ev.key()
        if (k in (Qt.Key_Tab, Qt.Key_Backtab) and len(self._fields()) > 1
                and not self._editing and self.tool not in (None, "edit")):
            if press:                            # Tab: the next value of the blue box
                back = k == Qt.Key_Backtab or bool(ev.modifiers() & Qt.ShiftModifier)
                self._vfield = (self._vfield + (-1 if back else 1)) % len(self._fields())
                self.app.viewport.update()
            ev.accept()
            return True
        if (k in (Qt.Key_Plus, Qt.Key_Minus, Qt.Key_Equal)
                and self.tool in sketchvalues.COUNTED and not self._editing):
            if press:                            # + / -: one point (side) more or less
                spin = self.sides if self.tool == "polygon" else self.seg
                step = -1 if k == Qt.Key_Minus else 1
                spin.setValue(max(spin.minimum(), min(spin.maximum(), spin.value() + step)))
                if self._last is not None and not self.pts:
                    self._remake_last()
                self.panel.status.setText(
                    T("{n} sides", n=spin.value()) if self.tool == "polygon"
                    else T("{n} points — + / - to change", n=spin.value()))
                self.app.viewport.update()
            ev.accept()
            return True
        if self._wants_typing(ev):
            if press:
                self.open_value(ev.text())
            ev.accept()
            return True
        k = ev.key()
        if k == Qt.Key_Escape:
            if press:
                if self.pts:
                    self.pts = []
                    self.wpts, self.wkinds = [], []
                    self._skin_off = None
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
        if k in (Qt.Key_Delete, Qt.Key_Backspace) and (self.sel is not None or self.picked) \
                and self.tool in ("edit", None):
            if press:
                self.delete_selected()
            ev.accept()
            return True
        return False

    def context(self, ev) -> bool:
        if self.tool in ("poly", "spline") and self.pts:
            self.finish()
            return True
        if not self.pts:
            return self.context_curve(ev)
        return False

    # ---- making curves -----------------------------------------------------------------
    def _add_smooth(self, kind, ctrl_uv, closed) -> None:
        """A circle, an ellipse or an arc: a smooth curve through its control points (few
        points, so pieces made from it stay light and round)."""
        self._add(kind, ctrl_uv, closed, _smooth=True)

    def _add(self, kind, uv, closed, _smooth=False, **extra) -> None:
        view, off = self._plane()
        cid = sketch.next_id(self.curves)
        c = sketch.new_curve(cid, kind, view, off, sketch.to_world(view, off, uv), closed,
                             name=f"{T(NAMES[kind])} {cid}")
        c.update(extra)
        if _smooth:
            K = np.asarray(c["pts"], float)
            c["ctrl"] = [[float(x) for x in q] for q in K]
            c["pts"] = [[float(x) for x in q] for q in sketch.spline_pts(K, PER_SPAN, closed)]
            c["kind"] = "spline"
        self._skin_finish(c)
        self._append_drawn(c)
        self.sel, self.sel_pt = cid, None
        self._fill_list()
        self._save()

    def _drop_point(self, ev) -> None:
        """The Point tool: a point on what lies under the cursor (a face, an edge or a point
        of a piece or of the model, a sketch line), else on the working plane."""
        pos = ev.position()
        world, what = None, None
        mv = getattr(self.panel, "move_panel", None)
        hit = None
        if mv is not None:
            try:
                hit = mv.snap_in(mv._candidates(only_active=False, keep_selection=True,
                                                cages=False), pos.x(), pos.y())
            except Exception:                                    # noqa: BLE001
                hit = None
        if hit is not None and hit[1] != "Face":              # a point, an edge: exact
            world, what = np.asarray(hit[0], dtype=float), hit[1]
        else:
            from . import host as _host
            from . import ops as subdiv_ops
            from .panel import _state
            o, d = _host.pixel_ray(self.app.viewport, pos.x(), pos.y())
            best = None
            if o is not None and d is not None:
                o = np.array([o.x(), o.y(), o.z()], dtype=float)
                d = np.array([d.x(), d.y(), d.z()], dtype=float)
                d = d / (np.linalg.norm(d) or 1.0)
                for g in self.app.scene.groups:                  # the smooth SubD surfaces
                    if _state(g) is None or getattr(g, "hidden", False):
                        continue
                    try:
                        t = subdiv_ops.skin_ray_t(self.panel._skin_of(g), (o, d))
                    except Exception:                            # noqa: BLE001
                        t = None
                    if t is not None and (best is None or t < best):
                        best = t
            if best is not None and (hit is None or
                                     best <= float(np.linalg.norm(np.asarray(hit[0]) - o)) + 1e-9):
                world, what = o + best * d, "SubD surface"
            elif hit is not None:
                world, what = np.asarray(hit[0], dtype=float), hit[1]
        view, off = self._plane()
        if world is None:
            uv = self._hit_uv(pos.x(), pos.y())
            if uv is None:
                return
            world = np.asarray(sketch.to_world(view, off, [uv])[0], dtype=float)
        cid = sketch.next_id(self.curves)
        c = sketch.new_curve(cid, "point", view, off, np.array([world]), False,
                             name=f'{T("Point")} {cid}')
        self.curves = list(self.curves) + [c]
        self.sel, self.sel_pt = cid, None
        self._fill_list()
        self._save()
        self.panel._say(T("Point dropped on: {what}", what=T(what or "the working plane")))
        self.app.viewport.update()

    def _world_line(self, W, kinds, closed, how, skins):
        """The points of a Line through the clicked points W: a stretch that starts or ends
        on the SubD surface (not on a caught point or edge) is laid on it; between caught
        points, and off the pieces, it runs straight. Returns (points, laid on skin)."""
        W = [np.asarray(p, dtype=float) for p in W]
        ks = list(kinds)
        if closed:
            W, ks = W + [W[0]], ks + [ks[0]]
        out, laid = [W[0]], False
        for i in range(len(W) - 1):
            a, b = W[i], W[i + 1]
            if skins and how is not None and "skin" in (ks[i], ks[i + 1]):
                D = self._dense(np.array([a, b]), False)
                mid = D[1:-1]
                if len(mid):
                    Q = self._onto_skin(mid, how, skins)
                    ok = ~np.isnan(Q).any(axis=1)
                    if ok.sum() * 2 >= len(Q):
                        out += [q for q in Q[ok]]
                        laid = True
                    else:
                        out += list(mid)
            out.append(b)
        if closed:
            out = out[:-1]
        return np.array(out), laid

    def _finish_world(self, closed) -> bool:
        """Line / Spline through the points as they were caught in the world."""
        if len(self.wpts) != len(self.pts) or len(self.wpts) < 2:
            return False
        if all(k == "plane" for k in self.wkinds):
            return False                         # all on the working plane: as before
        view, off = self._plane()
        W = np.asarray(self.wpts, dtype=float)
        skins = self._skins() if "skin" in self.wkinds else []
        how = self._skin_view() if skins else None
        cid = sketch.next_id(self.curves)
        if self.tool == "spline" and len(W) >= 3:
            pts = sketch.spline_pts(W, PER_SPAN, closed)
            c = sketch.new_curve(cid, "spline", view, off, pts, closed,
                                 name=f'{T(NAMES["spline"])} {cid}')
            c["ctrl"] = [[float(x) for x in p] for p in W]
            if skins and how is not None and self.wkinds.count("skin") * 2 >= len(W):
                self._lay_on_skin(c, how)
        else:
            pts, laid = self._world_line(W, self.wkinds, closed, how, skins)
            c = sketch.new_curve(cid, "poly", view, off, pts, closed,
                                 name=f'{T(NAMES["poly"])} {cid}')
            if laid:
                c["skin"] = {"how": {k: list(map(float, v)) for k, v in how.items()}}
        self._append_drawn(c)
        self.sel, self.sel_pt = cid, None
        self._fill_list()
        self._save()
        return True

    def finish(self, closed=False) -> None:
        if len(self.pts) >= 2 and self._finish_world(closed):
            pass
        elif len(self.pts) >= 2:
            if self.tool == "spline" and len(self.pts) >= 3:
                view, off = self._plane()
                ctrl = sketch.to_world(view, off, self.pts)
                pts = sketch.spline_pts(ctrl, PER_SPAN, closed)
                cid = sketch.next_id(self.curves)
                c = sketch.new_curve(cid, "spline", view, off, pts, closed,
                                     name=f'{T(NAMES["spline"])} {cid}')
                c["ctrl"] = [[float(x) for x in p] for p in ctrl]
                self._skin_finish(c)
                self._append_drawn(c)
                self.sel, self.sel_pt = cid, None
                self._fill_list()
                self._save()
            else:
                self._add("poly", np.array(self.pts), closed)
        self.pts = []
        self.wpts, self.wkinds = [], []
        self._skin_off, self._lay = None, False
        self.app.viewport.update()

    def _append_drawn(self, c) -> None:
        """A curve just drawn goes into the sketch; drawn on a SubD piece whose symmetry is
        on, its mirror on the other side comes with it (kept in symmetry)."""
        self.curves = list(self.curves) + [c]
        if not c.get("skin") or not self.keep_sym.isChecked():
            return
        sym = self._skin_sym()
        if sym is None:
            return
        P0 = np.asarray(sym["point"], float)
        n = np.asarray(sym["normal"], float)
        n = n / (np.linalg.norm(n) or 1.0)
        P = np.asarray(c["pts"], float)
        d = (P - P0) @ n
        size = float(np.ptp(P, axis=0).max()) or 1.0
        if np.all(np.abs(d) <= 1e-3 * size):
            return                                    # it lies on the plane: its own mirror
        m = json.loads(json.dumps(c))
        m["id"] = sketch.next_id(self.curves)
        m["name"] = f'{T("Mirror")} {c["name"]}'
        self._mirror_into(c, m, {"point": P0, "normal": n})
        m["skin"] = dict(c["skin"])
        self._tie_mirror(c, m, P0, n)
        self.curves.append(m)

    def _skin_sym(self):
        """The symmetry plane of the SubD piece being drawn on (the active one), when on."""
        from .panel import _state
        g = self.panel.active_group()
        st = _state(g) if g is not None else None
        sym = st[0].sym if st is not None else None
        return sym if sym and sym.get("on") else None

    def skin_normals(self, P, skip=()):
        """The outward normal of the SubD surface nearest each point of ``P`` (rows of
        NaN where there is no surface). ``skip``: curve ids; the pieces made from them
        are not the surface (a fin made from the curve is not what it stands on)."""
        from .panel import _state
        from . import group as subdiv_group
        skins = []
        for g in self.app.scene.groups:
            if _state(g) is None or getattr(g, "hidden", False):
                continue
            link = ((g.ext or {}).get(subdiv_group.KEY) or {}).get("link") or {}
            if set(link.get("ids", ())) & set(skip):
                continue
            try:
                skins.append(self.panel._skin_of(g))
            except Exception:                                    # noqa: BLE001
                pass
        P = np.asarray(P, float).reshape(-1, 3)
        out = np.full_like(P, np.nan)
        best = np.full(len(P), np.inf)
        for sk in skins:
            V = np.asarray(sk.verts, float)
            F = np.asarray(sk.tris, int)
            if not len(V) or not len(F):
                continue
            fn = np.cross(V[F[:, 1]] - V[F[:, 0]], V[F[:, 2]] - V[F[:, 0]])
            vn = np.zeros_like(V)
            for k in range(3):
                np.add.at(vn, F[:, k], fn)
            vn /= np.maximum(np.linalg.norm(vn, axis=1, keepdims=True), 1e-12)
            for i0 in range(0, len(P), 256):
                Q = P[i0:i0 + 256]
                d2 = ((Q[:, None, :] - V[None, :, :]) ** 2).sum(-1)
                j = np.argmin(d2, axis=1)
                dj = d2[np.arange(len(Q)), j]
                take = dj < best[i0:i0 + 256]
                best[i0:i0 + 256][take] = dj[take]
                out[i0:i0 + 256][take] = vn[j[take]]
        return out

    def skin_curve_normal(self, cs):
        """The mean outward surface normal under curves drawn on a SubD piece, or None."""
        if not cs or not all(c.get("skin") for c in cs):
            return None
        key = (tuple(self._sig(c) for c in cs), getattr(self.app.scene, "version", 0))
        hit = getattr(self, "_skin_n_cache", None)
        if hit is not None and hit[0] == key:
            return hit[1]
        N = self.skin_normals(np.vstack([np.asarray(c["pts"], float) for c in cs]),
                              skip=[c["id"] for c in cs])
        N = N[~np.isnan(N).any(axis=1)]
        if not len(N):
            return None
        m = N.mean(axis=0)
        L = np.linalg.norm(m)
        out = m / L if L > 1e-6 else None
        self._skin_n_cache = (key, out)
        return out

    def _skin_strip(self, P, closed, p, cid=None):
        """A curve drawn on a SubD piece, pulled straight out of the surface: each point
        moves along the surface normal under it (a fin, a rim standing on the body).
        ``(verts, faces)`` or ``(None, None)`` when the surface is not found."""
        N = self.skin_normals(P, skip=() if cid is None else (cid,))
        if np.isnan(N).any():
            return None, None
        seg = max(1, int(p["n"]))
        dist = float(p["distance"])
        start = -dist if p.get("both") else 0.0
        span = dist * (2.0 if p.get("both") else 1.0)
        rings = [P + N * (start + span * (k / seg)) for k in range(seg + 1)]
        return sketch.faces_from_rings(rings, closed, False, False)

    def _skin_finish(self, c) -> None:
        if self._skin_off is None or not self._lay:
            return
        if not self._lay_on_skin(c):
            self.panel._say(T("Most of it is off the SubD surface: drawn on its plane"))

    def _make_shape(self) -> None:
        self._typed = {}
        p, t = self.pts, self.tool
        self.pts = []
        try:
            self._make_shape_now(p, t)
        finally:
            self._skin_off, self._lay = None, False

    def _make_shape_now(self, p, t) -> None:
        self._last = None
        if t in ("rect", "ellipse", "polygon", "circle") and len(p) >= 2:
            self._last = {"tool": t, "p0": tuple(p[0]), "p1": tuple(p[1]),
                          "id": sketch.next_id(self.curves)}
        if t == "rect":
            if abs(p[0][0] - p[1][0]) < 1e-9 or abs(p[0][1] - p[1][1]) < 1e-9:
                return
            self._add("rect", sketch.rect_pts(p[0], p[1]), True)
        elif t == "ellipse":
            if abs(p[0][0] - p[1][0]) < 1e-9 or abs(p[0][1] - p[1][1]) < 1e-9:
                return
            self._add_smooth("ellipse", sketch.ellipse_pts(p[0], p[1], self.seg.value()), True)
        elif t == "polygon":
            if math.hypot(p[1][0] - p[0][0], p[1][1] - p[0][1]) < 1e-9:
                return
            self._add("poly", sketch.polygon_pts(p[0], p[1], self.sides.value()), True)
        elif t == "circle":
            r = math.hypot(p[1][0] - p[0][0], p[1][1] - p[0][1])
            if r < 1e-9:
                return
            self._add_smooth("circle", sketch.circle_pts(p[0], r, self.seg.value()), True)
        elif t == "circle3":
            hit = sketch.circle_from_3(*p)
            if hit is None:
                self.panel.status.setText(T("The three points line up: no circle."))
                return
            self._add_smooth("circle3", sketch.circle_pts(hit[0], hit[1], self.seg.value()), True)
        elif t == "arc3":
            pts = sketch.arc_pts(*p)
            if pts is None:
                self.panel.status.setText(T("The three points line up: no arc."))
                return
            P = np.asarray(pts, float)
            turn = float(np.sum(np.linalg.norm(np.diff(P, axis=0), axis=1)))
            c0, r0 = sketch.circle_from_3(*p) or (None, None)
            frac = (turn / (2 * math.pi * r0)) if r0 else 0.25
            k = max(3, int(round(self.seg.value() * frac)) + 1)
            self._add_smooth("arc3", sketch.resample(P, k, False), False)

    # ---- editing -----------------------------------------------------------------------
    @staticmethod
    def _edit_pts(c):
        return c["ctrl"] if c.get("ctrl") else c["pts"]

    def _press_edit(self, ev, passive) -> bool:
        pos = ev.position()
        k_ax = self._arrow_under(pos.x(), pos.y())
        if k_ax is not None:                          # an arrow of the chosen point
            c = self._sel()
            self._start_drag(ev, c, self.sel_pt)
            self._drag["axis"] = k_ax
            self._drag["start"] = [float(x) for x in self._edit_pts(c)[self.sel_pt]]
            self.panel._say(T("Moving the point along {v0}", v0="XYZ"[k_ax]))
            return True
        if ev.modifiers() & Qt.ControlModifier:             # Ctrl-click: add / remove a curve
            hit = self._hit_curve(pos.x(), pos.y())
            if hit is None:
                return False
            self.toggle_pick(hit[0]["id"])
            return True
        best = None
        for c in self.shown_curves():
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
        for c in self.shown_curves():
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
                      "octrl": [list(p) for p in c["ctrl"]] if c.get("ctrl") else None,
                      "glued": self._glued(c, i)}

    def _glued(self, c, i) -> list:
        """The ends of other curves lying on point ``i`` of ``c`` (an end of an open curve,
        as after a cut): they follow it when it is dragged."""
        if i is None:
            return []
        E = self._edit_pts(c)
        if not 0 <= i < len(E):
            return []
        p = np.asarray(E[i], dtype=float)
        out = []
        for o in self.curves:
            if o["id"] == c["id"] or o.get("closed"):
                continue
            Eo = self._edit_pts(o)
            if not Eo:
                continue
            for j in {0, len(Eo) - 1}:
                if np.linalg.norm(np.asarray(Eo[j], dtype=float) - p) < 1e-7:
                    out.append((o["id"], j))
        return out

    def _set_point(self, c, j, w) -> None:
        if c.get("ctrl"):
            c["ctrl"][j] = [float(x) for x in w]
            c["pts"] = [[float(x) for x in q] for q in
                        sketch.spline_pts(np.array(c["ctrl"]), PER_SPAN, c.get("closed", False))]
        else:
            c["pts"][j] = [float(x) for x in w]

    def _drag_move(self, ev) -> bool:
        d = self._drag
        c = next((c for c in self.curves if c["id"] == d["id"]), None)
        if c is None:
            self._drag = None
            return False
        pos = ev.position()
        vp = self.app.viewport
        view, off = c["view"], c["offset"]
        if d.get("axis") is not None:                           # along one world axis
            from . import host as _host
            o, dr = _host.pixel_ray(vp, pos.x(), pos.y())
            if o is None or dr is None:
                return True
            o = np.array([o.x(), o.y(), o.z()], dtype=float)
            dr = np.array([dr.x(), dr.y(), dr.z()], dtype=float)
            dr = dr / (np.linalg.norm(dr) or 1.0)
            p0 = np.asarray(d["start"], dtype=float)
            e = np.eye(3)[int(d["axis"])]
            w0 = p0 - o                                         # closest point of the axis
            b = float(e @ dr)                                   # line to the mouse ray
            den = 1.0 - b * b
            if den < 1e-9:
                return True
            tt = (b * float(dr @ w0) - float(e @ w0)) / den
            if ev.modifiers() & Qt.ControlModifier:
                tt = round(tt / 0.01) * 0.01
            w = p0 + e * tt
            d["value"] = tt
            self._set_point(c, d["i"], w)
            for gid, j in d.get("glued") or []:
                g = next((x for x in self.curves if x["id"] == gid), None)
                if g is not None:
                    self._set_point(g, j, w)
            d["moved"] = True
            try:
                self.sync_mirrors()
                self.link_ghosts()
            except Exception:                                    # noqa: BLE001
                self._ghosts = []
            vp.update()
            return True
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
            if ev.modifiers() & Qt.ShiftModifier:               # Shift: along one axis only
                start = np.array((d["octrl"] or d["orig"])[d["i"]], dtype=float)
                iu, iv, _ = sketch.plane_axes(view)
                delta = w - start
                if abs(delta[iu]) >= abs(delta[iv]):
                    delta[iv] = 0.0
                else:
                    delta[iu] = 0.0
                w = start + delta
            else:
                cand = self._candidates(skip=(c["id"], d["i"]))
                snap = sketch.snap_point(None, cand, self.app.world_to_pixels, (pos.x(), pos.y()))
                if snap is not None:
                    w = np.array(snap, dtype=float)
            w[sketch.plane_axes(view)[2]] = off
            if c.get("skin"):                        # a curve on a SubD surface stays on it
                hit = self._skin_at_pixel(pos.x(), pos.y())
                if hit is None:
                    return True
                w = hit
                if c.get("ctrl"):
                    c["ctrl"][d["i"]] = [float(x) for x in w]
                    self._lay_on_skin(c)
                else:
                    c["pts"][d["i"]] = [float(x) for x in w]
            elif c.get("ctrl"):
                c["ctrl"][d["i"]] = [float(x) for x in w]
                c["pts"] = [[float(x) for x in p] for p in
                            sketch.spline_pts(np.array(c["ctrl"]), PER_SPAN, c.get("closed", False))]
            else:
                c["pts"][d["i"]] = [float(x) for x in w]
            for gid, j in d.get("glued") or []:      # ends welded on it follow
                g = next((x for x in self.curves if x["id"] == gid), None)
                if g is not None:
                    self._set_point(g, j, np.asarray(self._edit_pts(c)[d["i"]], dtype=float))
        d["moved"] = True
        try:
            self.sync_mirrors()                      # its kept mirror, live
        except Exception:                                        # noqa: BLE001
            pass
        try:
            self.link_ghosts()                       # the pieces made from it, live
        except Exception:                                        # noqa: BLE001
            self._ghosts = []
        vp.update()
        return True

    # ---- right click --------------------------------------------------------------------
    def _hit_curve(self, x, y):
        """(curve, vertex index or None, segment index, t) of the curve under the pixel."""
        best = None
        for c in self.shown_curves():
            P = np.array(c["pts"])
            px, py, fr = self.app.world_to_pixels(P)
            d = np.where(np.asarray(fr), np.hypot(np.asarray(px) - x, np.asarray(py) - y), np.inf)
            i = int(np.argmin(d))
            if d[i] <= 10.0 and (best is None or d[i] < best[0]):
                best = (d[i], c, i, max(0, i - 1) if not c.get("closed") and i == len(P) - 1 else i, 0.0)
        if best is not None:
            return best[1], best[2], best[3], best[4]
        for c in self.shown_curves():
            n = len(c["pts"])
            for k, (a, b) in enumerate(sketch.segments(c)):
                px, py, fr = self.app.world_to_pixels(np.array([a, b]))
                if not bool(np.all(fr)):
                    continue
                ax, ay, bx, by = float(px[0]), float(py[0]), float(px[1]), float(py[1])
                dx, dy = bx - ax, by - ay
                L2 = dx * dx + dy * dy
                t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / L2))
                if math.hypot(x - (ax + t * dx), y - (ay + t * dy)) <= 7.0:
                    return c, None, k, t
        return None

    def context_curve(self, ev) -> bool:
        """Right click on a sketch curve: its menu (the model's own menu is left alone
        everywhere else)."""
        if not self.curves or not self._select_tool():
            return False
        pos = ev.pos()
        hit = self._hit_curve(float(pos.x()), float(pos.y()))
        if hit is None:
            return False
        c, vtx, seg, t = hit
        if not self.list.item(self.curves.index(c)).isSelected():
            self.list.clearSelection()
        self.sel = c["id"]
        self.sel_pt = vtx
        self._cut_at = (c["id"], vtx, seg, t)
        self._fill_list()
        row = self.curves.index(c)
        self.list.item(row).setSelected(True)
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self.app.viewport)
        self.fill_menu(menu)
        self.app.viewport.update()
        menu.exec(ev.globalPos())
        return True

    def _act(self, menu, key, text=None):
        label, tip, _fn, ask = self.ops[key]
        a = menu.addAction(_op_icon(key), T(text or label) + ("…" if ask else ""))
        a.setToolTip(T(tip))
        from PySide6.QtCore import QTimer
        a.triggered.connect(lambda _c=False, k=key: QTimer.singleShot(0, lambda: self.trigger(k)))
        return a

    def _sub(self, menu, key, title, items, combo):
        """A submenu whose entries set ``combo`` to an item, then run operation ``key``."""
        from PySide6.QtCore import QTimer
        sm = menu.addMenu(_op_icon(key), T(title))
        for i, lab in enumerate(items):
            act = sm.addAction(lab)
            act.triggered.connect(lambda _c=False, i=i: (combo.setCurrentIndex(i),
                                                         QTimer.singleShot(0, lambda: self.trigger(key, False))))
        if key in self.AXIS_OPS:
            act = sm.addAction(T("Pick a sketch line as the axis…"))
            act.triggered.connect(lambda _c=False: QTimer.singleShot(0, lambda: self.trigger(key)))

    # ---- choosing the axis of Mirror / Revolve in the view ----------------------------
    def start_axis_pick(self, key) -> None:
        if not self._chosen():
            self.panel.status.setText(T("Select a curve first."))
            return
        self._axis_pick = {"key": key, "hover": None}
        msg = (T("Mirror: click a sketch line (the mirror runs along it), or press X, Y or Z "
                 "for the plane X = 0, Y = 0 or Z = 0 — Esc cancels") if key == "mirror" else
               T("Revolve: click a sketch line (the axis), or press X, Y or Z for a world "
                 "axis through the origin — Esc cancels"))
        self.panel._say(msg)
        self.app.viewport.update()

    def _segment_at(self, x, y):
        """World ends of the curve segment under the pixel: (a, b, curve) or None."""
        hit = self._hit_curve(x, y)
        if hit is None:
            return None
        c, _i, k, _t = hit
        segs = list(sketch.segments(c))
        if not segs:
            return None
        k = max(0, min(k, len(segs) - 1))
        a, b = segs[k]
        return np.asarray(a, float), np.asarray(b, float), c, k

    # ---- Cut at point: where, in the view ----------------------------------------------
    def start_cut_pick(self) -> None:
        self._axis_pick = None
        self._cut_pick = {"hover": None}
        self.panel._say(T("Cut: click the curve where to cut it (it snaps to its middle "
                          "near it) — Enter: the middle of the chosen curve — Esc cancels"))
        self.app.viewport.update()

    @staticmethod
    def _middle_hit(c):
        """(segment, t, world point) halfway along the curve."""
        segs = list(sketch.segments(c))
        if not segs:
            return None
        L = np.array([float(np.linalg.norm(np.asarray(b, float) - np.asarray(a, float)))
                      for a, b in segs])
        half = L.sum() / 2.0
        acc = 0.0
        for k, (a, b) in enumerate(segs):
            if acc + L[k] >= half - 1e-12:
                t = 0.0 if L[k] < 1e-15 else (half - acc) / L[k]
                a, b = np.asarray(a, float), np.asarray(b, float)
                return k, float(t), a + (b - a) * t
            acc += L[k]
        return None

    def _cut_target(self, x, y):
        hit = self._hit_curve(x, y)
        if hit is None:
            return None
        c, vtx, seg, t = hit
        mid = self._middle_hit(c)
        if mid is not None:                               # near the middle: the middle
            px, py, fr = self.app.world_to_pixels(np.array([mid[2]]))
            if bool(fr[0]) and math.hypot(float(px[0]) - x, float(py[0]) - y) <= 14.0:
                return c["id"], mid[0], mid[1], mid[2], True
        P = np.asarray(c["pts"], float)
        if vtx is not None:
            return c["id"], None, vtx, P[vtx], False
        segs = list(sketch.segments(c))
        a, b = np.asarray(segs[seg][0], float), np.asarray(segs[seg][1], float)
        return c["id"], seg, t, a + (b - a) * t, False

    def _cut_do(self, cid, seg, t) -> None:
        c = next((x for x in self.curves if x["id"] == cid), None)
        if c is None:
            return
        closed = c.get("closed", False)
        if seg is None:                                    # at a point of the curve
            parts = sketch.cut_at_vertices(c["pts"], closed, [int(t)])
        else:
            parts = sketch.split_at_hits(c["pts"], closed, [(int(seg), float(t))])
        if len(parts) < 2 and not closed:
            self.panel._say(T("Nothing to cut there (an end of the curve)"))
            return
        news = self._pieces(c, parts)
        self._replace(c["id"], news)
        first = next((x for x in self.curves if x["id"] == news[0]["id"]), None)
        if first is not None and not first.get("closed"):   # the new point, ready to move
            self._select(first["id"], len(self._edit_pts(first)) - 1)
        self.panel._say(T("Cut: drag the new point, or its arrows to move it along X, Y or Z"))

    def _cut_pick_event(self, ev, t) -> bool:
        cp = self._cut_pick
        if t == QEvent.MouseMove:
            pos = ev.position()
            cp["hover"] = self._cut_target(pos.x(), pos.y())
            self.app.viewport.update()
            return False
        if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
            pos = ev.position()
            tg = self._cut_target(pos.x(), pos.y())
            if tg is None:
                self.panel._say(T("No sketch curve there: click on a curve"))
                return True
            self._cut_pick = None
            self._run(lambda: self._cut_do(tg[0], tg[1], tg[2]))
            return True
        if t == QEvent.MouseButtonRelease:
            return True
        if t in (QEvent.ShortcutOverride, QEvent.KeyPress):
            k = ev.key()
            if k == Qt.Key_Escape:
                if t == QEvent.KeyPress:
                    self._cut_pick = None
                    self.panel._say(T("Cancelled"))
                    self.app.viewport.update()
                ev.accept()
                return True
            if k in (Qt.Key_Return, Qt.Key_Enter):
                if t == QEvent.KeyPress:
                    c = self._sel() or (self._chosen() or [None])[0]
                    mid = self._middle_hit(c) if c is not None else None
                    if mid is None:
                        self.panel._say(T("Select a curve first."))
                    else:
                        self._cut_pick = None
                        self._run(lambda: self._cut_do(c["id"], mid[0], mid[1]))
                ev.accept()
                return True
        return False

    def _draw_cut_pick(self, painter) -> None:
        cp = self._cut_pick
        if cp is None or cp.get("hover") is None:
            return
        _cid, _s, _t, w, middle = cp["hover"]
        px, py, fr = self.app.world_to_pixels(np.array([w], dtype=float))
        if not bool(fr[0]):
            return
        from PySide6.QtCore import QPointF
        x, y = float(px[0]), float(py[0])
        painter.setPen(QPen(QColor(40, 40, 40), 1.2))
        painter.setBrush(QColor(255, 200, 0))
        painter.drawEllipse(QPointF(x, y), 6.0, 6.0)
        if middle:
            painter.setPen(QPen(QColor(40, 40, 40)))
            painter.drawText(QPointF(x + 10, y - 8), T("Middle"))

    # ---- arrows on the chosen point: move it along X, Y or Z ---------------------------
    ARROW_PX = 55.0

    def _point_arrows(self):
        """(point world, {axis: (tip pixel, unit pixel dir)}, origin pixel) for the chosen
        point of the chosen curve, or None."""
        if self.sel is None or self.sel_pt is None or self.tool not in (None, "edit"):
            return None
        c = self._sel()
        if c is None:
            return None
        E = self._edit_pts(c)
        if not 0 <= self.sel_pt < len(E):
            return None
        p = np.asarray(E[self.sel_pt], dtype=float)
        px, py, fr = self.app.world_to_pixels(p.reshape(1, 3))
        if not bool(fr[0]):
            return None
        o = (float(px[0]), float(py[0]))
        tips = {}
        for k in range(3):
            q = p.copy()
            q[k] += 1e-3 * max(1e-3, float(np.linalg.norm(p)) + 1.0)
            qx, qy, qf = self.app.world_to_pixels(q.reshape(1, 3))
            dx, dy = float(qx[0]) - o[0], float(qy[0]) - o[1]
            n = math.hypot(dx, dy)
            if not bool(qf[0]) or n < 1e-9:
                continue
            tips[k] = ((o[0] + dx / n * self.ARROW_PX, o[1] + dy / n * self.ARROW_PX), (dx / n, dy / n))
        return p, tips, o

    def _arrow_under(self, x, y):
        pa = self._point_arrows()
        if pa is None:
            return None
        _p, tips, o = pa
        best = None
        for k, (tip, u) in tips.items():
            vx, vy = x - o[0], y - o[1]
            s = vx * u[0] + vy * u[1]
            if 12.0 <= s <= self.ARROW_PX + 8.0:
                d = abs(vx * u[1] - vy * u[0])
                if d <= 7.0 and (best is None or d < best[0]):
                    best = (d, k)
        return None if best is None else best[1]

    def _draw_point_arrows(self, painter) -> None:
        pa = self._point_arrows()
        if pa is None:
            return
        from PySide6.QtCore import QPointF
        from PySide6.QtGui import QPolygonF
        _p, tips, o = pa
        cols = (QColor(220, 40, 40), QColor(40, 170, 60), QColor(40, 90, 230))
        hot = getattr(self, "_drag", None)
        for k, ((tx, ty), u) in tips.items():
            if hot is not None and hot.get("axis") is not None and hot["axis"] != k:
                continue
            painter.setPen(QPen(cols[k], 2.4))
            painter.drawLine(QPointF(o[0] + u[0] * 10, o[1] + u[1] * 10), QPointF(tx, ty))
            nx, ny = -u[1], u[0]
            painter.setPen(Qt.NoPen)
            painter.setBrush(cols[k])
            painter.drawPolygon(QPolygonF([QPointF(tx + u[0] * 10, ty + u[1] * 10),
                                           QPointF(tx + nx * 5, ty + ny * 5),
                                           QPointF(tx - nx * 5, ty - ny * 5)]))

    def axis_pick_event(self, ev, t) -> bool:
        """Mouse and keys while an axis is being chosen."""
        if self._cut_pick is not None:
            return self._cut_pick_event(ev, t)
        ap = self._axis_pick
        if ap is None:
            return False
        if t == QEvent.MouseMove:
            pos = ev.position()
            seg = self._segment_at(pos.x(), pos.y())
            ap["hover"] = None if seg is None else (seg[0], seg[1])
            self.app.viewport.update()
            return False
        if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
            pos = ev.position()
            seg = self._segment_at(pos.x(), pos.y())
            if seg is None:
                self.panel._say(T("No sketch line there: click a line, or press X, Y or Z"))
                return True
            a, b, c_ax = seg[0], seg[1], seg[2]
            if np.linalg.norm(b - a) < 1e-12:
                return True
            self._axis_pick = None
            k_ax = seg[3] if len(seg) > 3 else 0
            self._run(lambda: self._axis_done(ap["key"], ("line", a, b, c_ax["id"], k_ax)))
            return True
        if t == QEvent.MouseButtonRelease:
            return True
        if t in (QEvent.ShortcutOverride, QEvent.KeyPress):
            k = ev.key()
            if k == Qt.Key_Escape:
                if t == QEvent.KeyPress:
                    self._axis_pick = None
                    self.panel._say(T("Cancelled"))
                    self.app.viewport.update()
                ev.accept()
                return True
            if k in (Qt.Key_X, Qt.Key_Y, Qt.Key_Z) and not ev.modifiers():
                if t == QEvent.KeyPress:
                    i = {Qt.Key_X: 0, Qt.Key_Y: 1, Qt.Key_Z: 2}[k]
                    self._axis_pick = None
                    self._run(lambda: self._axis_done(ap["key"], ("world", i)))
                ev.accept()
                return True
        return False

    def _axis_done(self, key, axis) -> None:
        self.app.viewport.update()
        if key == "mirror":
            self.op_mirror(axis)
        else:
            self.make_revolve(axis)

    def _draw_axis_pick(self, painter) -> None:
        ap = self._axis_pick
        if ap is None or ap.get("hover") is None:
            return
        a, b = ap["hover"]
        px, py, fr = self.app.world_to_pixels(np.array([a, b]))
        if not bool(np.all(fr)):
            return
        from PySide6.QtCore import QPointF
        painter.setPen(QPen(QColor(255, 200, 0), 4.0))
        painter.drawLine(QPointF(float(px[0]), float(py[0])), QPointF(float(px[1]), float(py[1])))

    def fill_menu(self, menu) -> None:
        """The curve operations, as a right-click menu."""
        from PySide6.QtCore import QTimer
        self._act(menu, "offset")
        self._sub(menu, "mirror", "Mirror", ("X = 0", "Y = 0", "Z = 0"), self.mir_axis)
        self._act(menu, "fillet")
        self._act(menu, "chamfer")
        menu.addSeparator()
        a = menu.addAction(_op_icon("cut_point"), T("Cut here"))
        a.triggered.connect(lambda _c=False: QTimer.singleShot(0, lambda: self._run(self.op_cut_here)))
        self._sub(menu, "cut_plane", "Cut at plane", ("X =", "Y =", "Z ="), self.cut_axis)
        self._act(menu, "cut_cross")
        self._act(menu, "weld")
        self._act(menu, "project")
        a = menu.addAction(T("Number of points…"))
        a.triggered.connect(lambda _c=False: QTimer.singleShot(0, self._ask_points))
        self._act(menu, "reduce")
        menu.addSeparator()
        self._act(menu, "fill")
        self._act(menu, "loft")
        self._act(menu, "sweep")
        self._sub(menu, "revolve", "Revolve", ("Around X", "Around Y", "Around Z"), self.rev_axis)
        menu.addSeparator()
        c0 = self._sel()
        if c0 is not None and self._has_sym(c0):
            menu.addAction(T("Lift the symmetry"),
                           lambda: QTimer.singleShot(0, self.lift_symmetry))
        menu.addAction(T("Hide the other curves"),
                       lambda: QTimer.singleShot(0, self.hide_other_curves))
        menu.addAction(T("Hide these curves"),
                       lambda: QTimer.singleShot(0, self.hide_chosen_curves))
        if any(c.get("hidden") for c in self.curves):
            menu.addAction(T("Show all curves"), lambda: QTimer.singleShot(0, self.show_all_curves))
        menu.addSeparator()
        self._act(menu, "delete")

    def add_to_menu(self, menu) -> None:
        """The host's right-click menu: a Sketch submenu (tools to draw, and the curve
        operations when a curve is selected)."""
        from PySide6.QtCore import QTimer
        sm = menu.addMenu(T("Sketch"))
        for key, label, _hint in TOOLS:
            a = sm.addAction(_icon(key), T(label))
            a.setCheckable(True)
            a.setChecked(self.tool == key)
            a.triggered.connect(lambda _c=False, k=key: QTimer.singleShot(0, lambda: self.choose(k)))
        if self._sel() is not None:
            sm.addSeparator()
            self.fill_menu(sm)
        menu.addSeparator()

    def _ask_points(self) -> None:
        from PySide6.QtWidgets import QInputDialog
        c = self._sel()
        if c is None:
            return
        n, ok = QInputDialog.getInt(self.app.viewport, T("Points"), T("Points"),
                                    self._count(c), 2, 2000)
        if ok:
            self.npts.setValue(n)

    def op_cut_here(self) -> None:
        c = self._need()
        cut = getattr(self, "_cut_at", None)
        if c is None or cut is None or cut[0] != c["id"]:
            self.panel.status.setText(T("Right-click the curve where it must be cut."))
            return
        _cid, vtx, seg, t = cut
        closed = c.get("closed", False)
        if vtx is not None:
            parts = sketch.cut_at_vertices(c["pts"], closed, [vtx])
        else:
            parts = sketch.split_at_hits(c["pts"], closed, [(seg, t)])
        if len(parts) < 2 and not closed:
            return
        self._replace(c["id"], self._pieces(c, parts))

    # ---- drawing -------------------------------------------------------------------------
    def draw(self, viewport, painter) -> None:
        if not self.curves and not self.pts and not (self.tool is not None and self.snapped):
            self._draw_readout(painter)
            return
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing)
        if self.preview:
            self._draw_preview(painter)
        for ghost in (getattr(self, "_ghosts", None) or []):
            if self._drag is None and not getattr(self.panel, "_drag", None):
                self._ghosts = []
                break
            self.panel._draw_ghost(painter, ghost)
        total = sum(len(c["pts"]) for c in self.curves)
        for c in self.shown_curves():
            self._draw_curve(painter, c, c["id"] == self.sel or c["id"] in self.picked, total < 600)
        if self.pts and self.tool is not None:
            self._draw_progress(painter)
        if self.tool is not None and self.cursor is not None and self.snapped:
            view, off = self._plane()
            at = ([self.cursor_w] if self.cursor_w is not None and self.cursor_kind == "snap"
                  else sketch.to_world(view, off, [self.cursor]))
            px, py, fr = self.app.world_to_pixels(np.asarray(at, dtype=float))
            if bool(np.all(fr)):
                painter.setPen(QPen(ORANGE, 1.5))
                painter.setBrush(Qt.NoBrush)
                painter.drawRect(float(px[0]) - 5, float(py[0]) - 5, 10, 10)
        self._draw_axis_pick(painter)
        self._draw_cut_pick(painter)
        self._draw_point_arrows(painter)
        self._draw_readout(painter)
        painter.restore()

    def _draw_readout(self, painter) -> None:
        """The measure beside the cursor while drawing; after a shape, its size stays
        in a blue box that a typed value changes."""
        if self.tool in (None, "edit") or self._editing:
            return
        count = (self.sides.value() if self.tool == "polygon" else
                 self.seg.value() if self.tool in ("circle", "ellipse", "circle3") else None)
        if self.pts:
            text = sketchvalues.measure_text(self.tool, self.pts, self.cursor, count, T)
            editable = False
        elif self._last is not None and self._last["tool"] == self.tool:
            last = self._last
            text = sketchvalues.measure_text(self.tool, [last["p0"]], last["p1"], count, T)
            editable = True
        else:
            text = sketchvalues.measure_text(self.tool, [], None, count, T)
            editable = False
        at = self._cursor_pixel()
        if at is None:
            return
        names = self._fields()
        if len(names) > 1:                     # one box per value, the one Tab is on in blue
            if self.pts:
                parts = sketchvalues.field_parts(self.tool, self.pts, self.cursor, count,
                                                 self._typed, T)
            elif self._last is not None and self._last["tool"] == self.tool:
                parts = sketchvalues.field_parts(self.tool, [self._last["p0"]],
                                                 self._last["p1"], count, self._typed, T)
            else:
                parts = sketchvalues.field_parts(self.tool, [], None, count, self._typed, T)
            x = at[0] + 18.0
            for i, part in enumerate(parts):
                if not part:
                    continue
                on = i == self._vfield % len(names)
                self.panel._draw_tag_box(painter, part, x, at[1] + 14.0, on)
                x += self.panel._tag_rect(None, part, 0, 0).width() + 3.0
            return
        if not text:
            return
        self.panel._draw_tag_box(painter, text, at[0] + 18.0, at[1] + 14.0, editable)

    def _draw_curve(self, painter, c, selected, dots) -> None:
        pts = np.array(c["pts"])
        if len(pts) == 1:                                  # a point: a small cross
            px, py, fr = self.app.world_to_pixels(pts)
            if fr[0]:
                x, y = float(px[0]), float(py[0])
                painter.setPen(QPen(ORANGE if selected else BLUE, 2.0))
                painter.drawLine(QPointF(x - 6, y), QPointF(x + 6, y))
                painter.drawLine(QPointF(x, y - 6), QPointF(x, y + 6))
                painter.setPen(Qt.NoPen)
                painter.setBrush(ORANGE if selected else BLUE)
                painter.drawEllipse(QPointF(x, y), 2.5, 2.5)
            return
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

    def _draw_progress_world(self, painter) -> bool:
        if self.tool not in ("poly", "spline") or len(self.wpts) != len(self.pts) or not self.wpts:
            return False
        W = list(self.wpts)
        ks = list(self.wkinds)
        if self.cursor_w is not None:
            W.append(list(self.cursor_w))
            ks.append(self.cursor_kind or "plane")
        if all(k == "plane" for k in ks):
            return False
        skins = self._skins() if "skin" in ks else []
        how = self._skin_view() if skins else None
        try:
            if self.tool == "spline" and len(W) >= 3:
                P = sketch.spline_pts(np.asarray(W, float), PER_SPAN, False)
                if skins and how is not None and ks.count("skin") * 2 >= len(W):
                    Q = self._onto_skin(self._dense(P, False, 12.0, 80), how, skins)
                    P = Q[~np.isnan(Q).any(axis=1)] if (~np.isnan(Q).any(axis=1)).sum() >= 2 else P
            else:
                P, _laid = self._world_line(W, ks, False, how, skins)
        except Exception:                                        # noqa: BLE001
            P = np.asarray(W, float)
        painter.setPen(QPen(ORANGE, 2.0))
        px, py, fr = self.app.world_to_pixels(np.asarray(P, float))
        for i in range(len(P) - 1):
            if fr[i] and fr[i + 1]:
                painter.drawLine(float(px[i]), float(py[i]), float(px[i + 1]), float(py[i + 1]))
        painter.setPen(Qt.NoPen)
        painter.setBrush(ORANGE)
        px, py, fr = self.app.world_to_pixels(np.asarray(self.wpts, float))
        for x, y, f in zip(px, py, fr):
            if f:
                painter.drawEllipse(QPointF(float(x), float(y)), 3.5, 3.5)
        return True

    def _draw_progress(self, painter) -> None:
        if self._draw_progress_world(painter):
            return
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
        if shape is not None and len(shape) >= 2 and self._skin_off is not None:
            try:                                 # on a SubD surface: show it laid on it
                skins = self._skins()
                how = self._skin_view()
                W = self._dense(sketch.to_world(view, off, shape), False, 10.0, 80)
                Q = self._onto_skin(W, how, skins) if (skins and how) else None
            except Exception:                                    # noqa: BLE001
                Q = None
            if Q is not None:
                painter.setPen(QPen(ORANGE, 2.0))
                px, py, fr = self.app.world_to_pixels(np.nan_to_num(Q))
                ok = ~np.isnan(Q).any(axis=1)
                for i in range(len(Q) - 1):
                    if ok[i] and ok[i + 1] and fr[i] and fr[i + 1]:
                        painter.drawLine(float(px[i]), float(py[i]), float(px[i + 1]), float(py[i + 1]))
                shape = None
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


class _AskBox(QDialog):
    """The small value box of the sketch operations: a title strip to drag it anywhere."""

    def __init__(self, parent, title) -> None:
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint)
        self.setStyleSheet("_AskBox { border: 1px solid #888; background: palette(window); }")
        self._origin = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(6, 4, 6, 4)
        self.grip = QLabel("⋮⋮  " + title)
        self.grip.setCursor(Qt.SizeAllCursor)
        self.grip.setToolTip(T("Drag to move the palette"))
        self.grip.installEventFilter(self)
        lay.addWidget(self.grip)
        self.body = lay

    def eventFilter(self, obj, ev):                             # noqa: N802
        from PySide6.QtCore import QEvent
        if obj is self.grip:
            t = ev.type()
            if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                self._origin = ev.globalPosition().toPoint() - self.pos()
                return True
            if t == QEvent.MouseMove and self._origin is not None:
                self.move(ev.globalPosition().toPoint() - self._origin)
                return True
            if t == QEvent.MouseButtonRelease:
                self._origin = None
                return True
        return super().eventFilter(obj, ev)
