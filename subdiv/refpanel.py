"""The "Reference images" block of the SubD panel: add a photo or a plan, say
which view it is (profile, plan, front, rear), give its real width, place it and
set its opacity. Everything is saved in the document (see refimg.py)."""
from __future__ import annotations

import json
import os

import numpy as np
from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QPolygonF, QVector3D
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel,
    QListWidget, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from . import host as _host
from . import docstore, refimg
from .lang import T

_VIEW_NAMES = (("side", "Side (profile)"), ("top", "Top (plan)"),
               ("front", "Front"), ("back", "Rear"))
_GUESS = (("lat", "side"), ("side", "side"), ("profil", "side"), ("dessus", "top"),
          ("top", "top"), ("plan", "top"), ("arri", "back"), ("rear", "back"),
          ("back", "back"), ("trasera", "back"), ("face", "front"), ("front", "front"),
          ("frente", "front"))


def guess_view(filename: str) -> str:
    low = os.path.basename(filename).lower()
    for key, view in _GUESS:
        if key in low:
            return view
    return "side"


class RefPanel(QWidget):
    def __init__(self, panel) -> None:
        super().__init__()
        self.panel = panel
        self.app = panel.app
        self.refs: list = []
        self._busy = False
        self._d = None                    # a picture being dragged with the mouse
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.setInterval(450)
        self._timer.timeout.connect(self._commit)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        hint = QLabel(T("Photos or plans placed on a view plane, to model over. Give each "
                        "one its view and its real width."))
        hint.setWordWrap(True)
        lay.addWidget(hint)
        self.list = QListWidget()
        self.list.setMaximumHeight(84)
        self.list.currentRowChanged.connect(self._select)
        lay.addWidget(self.list)
        row = QHBoxLayout()
        self.add_btn = QPushButton(T("Add image…"))
        self.add_btn.clicked.connect(self.add_dialog)
        self.rem_btn = QPushButton(T("Remove"))
        self.rem_btn.clicked.connect(self.remove)
        row.addWidget(self.add_btn)
        row.addWidget(self.rem_btn)
        lay.addLayout(row)
        self.view = QComboBox()
        for key, label in _VIEW_NAMES:
            self.view.addItem(T(label), key)
        self.view.currentIndexChanged.connect(self._edited)
        self.width = self._spin(T("Width"))
        self.height = self._spin(T("Height"))
        self.keep = QCheckBox(T("Keep proportions"))
        self.keep.setChecked(True)
        self.keep.toggled.connect(self._edited)
        self.width.valueChanged.disconnect()
        self.height.valueChanged.disconnect()
        self.width.valueChanged.connect(lambda *_: self._edited(src="w"))
        self.height.valueChanged.connect(lambda *_: self._edited(src="h"))
        self.u = self._spin(T("Left edge"), signed=True)
        self.v = self._spin(T("Bottom edge"), signed=True)
        self.depth = self._spin(T("Plane offset"), signed=True)
        self.depth.setToolTip(T("Moves the picture's plane along its normal."))
        self.w_label = QLabel(T("Width"))
        self.h_label = QLabel(T("Height"))
        for label, w in ((QLabel(T("View")), self.view), (self.w_label, self.width),
                         (self.h_label, self.height), (None, self.keep),
                         (QLabel(T("Left edge")), self.u), (QLabel(T("Bottom edge")), self.v),
                         (QLabel(T("Plane offset")), self.depth)):
            r = QHBoxLayout()
            if label is not None:
                r.addWidget(label)
            r.addWidget(w, 1)
            lay.addLayout(r)
        self.opacity = QSlider(Qt.Horizontal)
        self.opacity.setRange(5, 100)
        self.opacity.setValue(50)
        self.opacity.valueChanged.connect(self._edited)
        r = QHBoxLayout()
        r.addWidget(QLabel(T("Opacity")))
        r.addWidget(self.opacity, 1)
        lay.addLayout(r)
        flags = QHBoxLayout()
        self.flip = QCheckBox(T("Flip"))
        self.visible = QCheckBox(T("Visible"))
        self.visible.setChecked(True)
        self.locked = QCheckBox(T("Lock"))
        for c in (self.flip, self.visible, self.locked):
            c.toggled.connect(self._edited)
            flags.addWidget(c)
        lay.addLayout(flags)
        place = QHBoxLayout()
        self.place_btns = []
        for which in ("low", "mid", "high"):
            b = QPushButton()
            b.clicked.connect(lambda _c=False, w=which: self.place(w))
            place.addWidget(b)
            self.place_btns.append((which, b))
        lay.addLayout(place)
        self.snap = QCheckBox(T("Snap to the other pictures"))
        self.snap.setChecked(True)
        self.snap.setToolTip(T("While you drag a picture, its edges and middle line up with those "
                               "of the other pictures and with the origin."))
        lay.addWidget(self.snap)
        self.behind = QCheckBox(T("Pictures behind the SubD bodies"))
        self.behind.setChecked(True)
        self.behind.setToolTip(T("The SubD bodies are drawn in full over the pictures, whatever "
                                 "the picture's opacity."))
        self.behind.toggled.connect(lambda *_: self.app.viewport.update())
        lay.addWidget(self.behind)
        self._guides = []
        self.center_btn = QPushButton(T("Center on the symmetry axis"))
        self.center_btn.setToolTip(T("Puts the picture's middle on the origin, sideways (and lengthways for a plan)."))
        self.center_btn.clicked.connect(self.center)
        lay.addWidget(self.center_btn)
        self._fields = (*(b for _w, b in self.place_btns), self.view, self.width, self.height, self.keep, self.u, self.v, self.depth, self.opacity,
                        self.flip, self.center_btn)
        self.units_changed()
        self._enable()

    # ---- helpers -------------------------------------------------------------------
    def _spin(self, _label, signed=False):
        s = QDoubleSpinBox()
        s.setRange(-100000.0 if signed else 0.001, 100000.0)
        s.setKeyboardTracking(False)
        s.valueChanged.connect(self._edited)
        return s

    def _scale(self) -> float:
        return float(getattr(self.panel, "_scale", 1.0)) or 1.0

    def units_changed(self) -> None:
        """Boxes follow the document's unit (the pictures are stored in metres)."""
        from . import panel as _p
        suffix = _p._SUFFIX.get(getattr(self.panel, "_unit", "m"), " m")
        dec = self.panel._decimals()
        keep = self._current()
        self._busy = True
        for s in (self.width, self.height, self.u, self.v, self.depth):
            s.setSuffix(suffix)
            s.setDecimals(dec)
        self._busy = False
        self._show(keep)

    def _enable(self) -> None:
        has = self._current() is not None
        locked = has and self._current().get("locked", False)
        for w in self._fields:
            w.setEnabled(has and not locked)
        for w in (self.visible, self.locked, self.rem_btn):
            w.setEnabled(has)

    def _current(self):
        i = self.list.currentRow()
        return self.refs[i] if 0 <= i < len(self.refs) else None

    # ---- document ------------------------------------------------------------------
    def load(self) -> None:
        """Read the pictures from the document (called on every document change)."""
        if self._timer.isActive() or self._d is not None:
            return                    # an edit of ours is not saved yet: it must not be undone
        refs = docstore.read(self.app).get("refs", [])
        if json.dumps(refs, sort_keys=True) == json.dumps(self.refs, sort_keys=True):
            return
        row = self.list.currentRow()
        self.refs = refs
        self._busy = True
        self.list.clear()
        for r in refs:
            self.list.addItem(r.get("name", "?"))
        if refs:
            self.list.setCurrentRow(min(max(row, 0), len(refs) - 1))
        self._busy = False
        self._show(self._current())
        self._enable()
        self.app.viewport.update()

    def _commit(self) -> None:
        try:
            docstore.write_key(self.app, "refs", self.refs)
        except Exception:                                    # noqa: BLE001
            pass

    def _later(self) -> None:
        self.app.viewport.update()
        self._timer.start()

    # ---- list ----------------------------------------------------------------------
    def add_dialog(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(
            self, T("Add image…"), "", "Images (*.png *.jpg *.jpeg *.bmp *.webp)")
        for f in files:
            self.add_file(f)

    def add_file(self, path, view=None, width=None) -> dict | None:
        try:
            png, w, h = refimg.encode_image(path)
        except Exception:                                    # noqa: BLE001
            self.panel.status.setText(T("Could not read the image."))
            return None
        view = view or guess_view(path)
        name = os.path.splitext(os.path.basename(path))[0]
        sc = 4.0 if width is None else float(width)
        ref = refimg.new_reference(name, view, png, w, h, sc)
        ref["u"] = -sc / 2.0
        self.refs = list(self.refs) + [ref]
        self.list.addItem(name)
        self.list.setCurrentRow(len(self.refs) - 1)
        self._commit()
        self.app.viewport.update()
        return ref

    def remove(self) -> None:
        i = self.list.currentRow()
        if not (0 <= i < len(self.refs)):
            return
        self.refs = self.refs[:i] + self.refs[i + 1:]
        self._busy = True
        self.list.takeItem(i)
        self._busy = False
        self._select(self.list.currentRow())
        self._commit()
        self.app.viewport.update()

    def _select(self, _row) -> None:
        if self._busy:
            return
        self._show(self._current())
        self._enable()
        self.app.viewport.update()

    def _name_sizes(self, view) -> None:
        """Say which dimension each box is: a plan has a length and a width, a profile a
        length and a height, a front or rear view a width and a height."""
        a, b = {"top": ("Length", "Width"), "side": ("Length", "Height")}.get(view, ("Width", "Height"))
        self.w_label.setText(T(a))
        self.h_label.setText(T(b))
        names = {"side": ("-Y side", "Middle", "+Y side"), "top": ("Bottom", "Middle", "Top"),
                 "front": ("-X end", "Middle", "+X end"),
                 "back": ("-X end", "Middle", "+X end")}.get(view, ("-Y side", "Middle", "+Y side"))
        for (which, btn), text in zip(self.place_btns, names):
            btn.setText(T(text))
            btn.setToolTip(T("Puts this picture's plane at the {where} of the other pictures' box.",
                             where={"low": T("low end"), "mid": T("middle"),
                                    "high": T("high end")}[which]))

    # ---- boxes <-> picture ----------------------------------------------------------
    def _show(self, ref) -> None:
        self._busy = True
        try:
            if ref is not None:
                sc = self._scale()
                self.view.setCurrentIndex(max(0, self.view.findData(ref.get("view", "side"))))
                self._name_sizes(ref.get("view", "side"))
                self.width.setValue(float(ref["width"]) / sc)
                self.height.setValue(refimg.height_of(ref) / sc)
                self.keep.setChecked(bool(ref.get("keep", True)))
                self.u.setValue(float(ref.get("u", 0.0)) / sc)
                self.v.setValue(float(ref.get("v", 0.0)) / sc)
                self.depth.setValue(float(ref.get("depth", 0.0)) / sc)
                self.opacity.setValue(int(round(100 * float(ref.get("opacity", 0.5)))))
                self.flip.setChecked(bool(ref.get("flip")))
                self.visible.setChecked(bool(ref.get("visible", True)))
                self.locked.setChecked(bool(ref.get("locked")))
        finally:
            self._busy = False

    def _edited(self, *_a, src=None) -> None:
        if self._busy:
            return
        ref = self._current()
        if ref is None:
            return
        sc = self._scale()
        was_locked = bool(ref.get("locked"))
        ref["locked"] = self.locked.isChecked()
        ref["visible"] = self.visible.isChecked()
        if not was_locked:
            ref["view"] = self.view.currentData()
            ref["keep"] = self.keep.isChecked()
            aspect = float(ref["h"]) / max(1.0, float(ref["w"]))
            wd, ht = self.width.value() * sc, self.height.value() * sc
            if ref["keep"]:
                if src == "h":
                    wd = ht / aspect
                else:
                    ht = wd * aspect
            ref["width"] = max(1e-6, wd)
            ref["height"] = max(1e-6, ht)
            self._name_sizes(self.view.currentData())
            if ref["keep"] and src in ("w", "h", None):
                self._busy = True
                self.width.setValue(ref["width"] / sc)
                self.height.setValue(ref["height"] / sc)
                self._busy = False
            ref["u"] = self.u.value() * sc
            ref["v"] = self.v.value() * sc
            ref["depth"] = self.depth.value() * sc
            ref["opacity"] = self.opacity.value() / 100.0
            ref["flip"] = self.flip.isChecked()
        self._enable()
        self._later()

    def place(self, which) -> None:
        """Move the picture's plane to the low end, middle or high end of the box the other
        pictures make, along the picture's normal."""
        ref = self._current()
        if ref is None or ref.get("locked"):
            return
        v = refimg.place_value(ref, [r for r in self.refs if r is not ref], which)
        if v is None:
            self.panel.status.setText(T("No other picture gives a box to place it in."))
            return
        ref["depth"] = v
        self._show(ref)
        self._later()

    def center(self) -> None:
        ref = self._current()
        if ref is None or ref.get("locked"):
            return
        wd = float(ref["width"])
        ref["u"] = -wd / 2.0
        if ref.get("view") == "top":            # a plan is centred both ways
            ref["v"] = -refimg.height_of(ref) / 2.0
        self._show(ref)
        self.app.viewport.update()
        self._later()

    # ---- drawing ---------------------------------------------------------------------
    def draw(self, viewport, painter) -> None:
        cur = self._current()
        hole = None
        if self.behind.isChecked() and any(r.get("visible", True) for r in self.refs):
            try:
                bodies = self._outlines()
                hole = refimg.body_mask(self.app, bodies, viewport.width(), viewport.height(),
                                         getattr(self.app.scene, "version", None))
            except Exception:                                   # noqa: BLE001
                hole = None
        if hole is not None:                  # all pictures in one layer, cut once
            from PySide6.QtGui import QImage, QPainter
            layer = QImage(hole.width(), hole.height(), QImage.Format_ARGB32_Premultiplied)
            layer.fill(0)
            lp = QPainter(layer)
            for r in self.refs:
                refimg.draw_reference(self.app, lp, r, selected=False, hole=None)
            lp.setOpacity(1.0)
            lp.resetTransform()
            lp.setCompositionMode(QPainter.CompositionMode_DestinationOut)
            lp.drawImage(0, 0, hole)
            lp.end()
            painter.save()
            painter.resetTransform()
            painter.drawImage(0, 0, layer)
            painter.restore()
            if cur is not None and not cur.get("locked") and cur.get("visible", True):
                from PySide6.QtGui import QColor, QPen
                px, py, front = self.app.world_to_pixels(refimg.corners(cur))
                if bool(np.all(front)):
                    painter.save()
                    painter.setPen(QPen(QColor(232, 112, 42), 1.5))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawPolygon(QPolygonF([QPointF(float(x), float(y))
                                                   for x, y in zip(px, py)]))
                    painter.restore()
        else:
            for r in self.refs:
                refimg.draw_reference(self.app, painter, r,
                                      selected=(r is cur and not r.get("locked")), hole=None)
        if self._guides and cur is not None and self._d is not None:
            self._draw_guides(painter, cur)

    _OUTLINES: dict = {}

    def _outlines(self) -> list:
        """What hides the pictures: each shown SubD body as its surface smoothed once
        (light to draw at every move of the camera, the whole piece even when it is cut
        into tiles or worked in a zone)."""
        from .panel import _state
        from . import ops as subdiv_ops
        out, keep = [], {}
        for g in self.app.scene.groups:
            st = _state(g)
            if st is None or getattr(g, "hidden", False):
                continue
            cage = st[0]
            key = (g.uid, len(cage.verts), len(cage.faces),
                   hash(tuple(cage.verts)), hash(tuple(map(tuple, cage.faces))))
            hit = self._OUTLINES.get(g.uid)
            if hit is None or hit[0] != key:
                sk = subdiv_ops.build_skin(cage, 1 if len(cage.faces) <= 20000 else 0)
                hit = (key, np.asarray(sk.verts, dtype=float),
                       [list(map(int, t)) for t in sk.tris])
            keep[g.uid] = hit
            out.append(hit)
        type(self)._OUTLINES = keep
        return out

    def _draw_guides(self, painter, ref) -> None:
        """Dashed lines where the dragged picture has snapped (through its whole plane)."""
        import numpy as np
        from PySide6.QtGui import QColor, QPen
        c = refimg.corners(ref)
        ah, av = refimg.axes_of(ref)
        painter.save()
        pen = QPen(QColor(232, 112, 42), 1.5, Qt.DashLine)
        painter.setPen(pen)
        for axis, coord in self._guides:
            other = av if axis == ah else ah
            lo, hi = float(c[:, other].min()), float(c[:, other].max())
            pad = 0.25 * (hi - lo)
            a, b = c[0].copy(), c[0].copy()
            a[axis] = b[axis] = coord
            a[other], b[other] = lo - pad, hi + pad
            px, py, front = self.app.world_to_pixels(np.array([a, b]))
            if bool(np.all(front)):
                painter.drawLine(float(px[0]), float(py[0]), float(px[1]), float(py[1]))
        painter.restore()

    # ---- moving a picture with the mouse -----------------------------------------------
    @property
    def dragging(self) -> bool:
        return self._d is not None

    def _normal(self, ref):
        return {"top": (0.0, 0.0, 1.0), "front": (1.0, 0.0, 0.0),
                "back": (1.0, 0.0, 0.0)}.get(ref.get("view"), (0.0, 1.0, 0.0))

    def _plane_hit(self, ref, x, y):
        vp = self.app.viewport
        o, ray = _host.pixel_ray(vp, x, y)
        if o is None:
            return None
        c = refimg.corners(ref)[0]
        hit = _host.ray_plane(vp, o, ray, QVector3D(*[float(v) for v in c]),
                            QVector3D(*self._normal(ref)))
        return None if hit is None else (hit.x(), hit.y(), hit.z())

    def drag_start(self, ev) -> bool:
        """Press on the selected picture with the Select tool: grab it. The cage's own
        handles are asked first (the panel does), so only an empty spot grabs the picture."""
        import numpy as np
        ref = self._current()
        if ref is None or ref.get("locked") or not ref.get("visible", True):
            return False
        vp = self.app.viewport
        if getattr(getattr(vp, "active_tool", None), "name", "") != "Select":
            return False
        if ev.modifiers() & (Qt.AltModifier | Qt.ControlModifier | Qt.ShiftModifier):
            return False
        pos = ev.position()
        px, py, front = self.app.world_to_pixels(refimg.corners(ref))
        if not bool(np.all(front)):
            return False
        poly = QPolygonF([QPointF(float(a), float(b)) for a, b in zip(px, py)])
        if not poly.containsPoint(QPointF(pos.x(), pos.y()), Qt.OddEvenFill):
            return False
        hit = self._plane_hit(ref, pos.x(), pos.y())
        if hit is None:
            return False
        self._d = {"ref": ref, "hit": hit, "u": float(ref.get("u", 0.0)),
                   "v": float(ref.get("v", 0.0)), "moved": False, "press": (pos.x(), pos.y())}
        return True

    def drag_move(self, ev) -> bool:
        d = self._d
        if d is None:
            return False
        if not (ev.buttons() & Qt.LeftButton):
            self._d = None
            return False
        pos = ev.position()
        if not d["moved"] and abs(pos.x() - d["press"][0]) + abs(pos.y() - d["press"][1]) < 3.0:
            return True
        ref = d["ref"]
        hit = self._plane_hit(ref, pos.x(), pos.y())
        if hit is None:
            return True
        dx, dy, dz = (hit[i] - d["hit"][i] for i in range(3))
        view = ref.get("view")
        du, dv = {"top": (dx, dy), "front": (dy, dz), "back": (-dy, dz)}.get(view, (dx, dz))
        ref["u"] = d["u"] + du
        ref["v"] = d["v"] + dv
        self._guides = []
        if self.snap.isChecked():
            ref_px = self._metres_per_pixel(ref)
            others = [r for r in self.refs if r is not ref]
            sh, sv, self._guides = refimg.snap_offset(ref, others, 9.0 * ref_px)
            if view == "back":
                sh = -sh
            ref["u"] += sh
            ref["v"] += sv
        d["moved"] = True
        self._show(ref)
        self.app.viewport.update()
        return True

    def _metres_per_pixel(self, ref) -> float:
        """About how many metres one screen pixel covers on the picture."""
        import numpy as np
        c = refimg.corners(ref)
        px, py, front = self.app.world_to_pixels(c[:2])
        pix = float(np.hypot(px[1] - px[0], py[1] - py[0]))
        return float(np.linalg.norm(c[1] - c[0])) / pix if pix > 1e-6 else 0.0

    def drag_end(self) -> bool:
        self._guides = []
        self.app.viewport.update()
        d, self._d = self._d, None
        if d is not None and d["moved"]:
            self._commit()
        return True
