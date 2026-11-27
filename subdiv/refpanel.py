"""The "Reference images" block of the SubD panel: add a photo or a plan, say
which view it is (profile, plan, front, rear), give its real width, place it and
set its opacity. Everything is saved in the document (see refimg.py)."""
from __future__ import annotations

import json
import os

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QDoubleSpinBox, QFileDialog, QHBoxLayout, QLabel,
    QListWidget, QPushButton, QSlider, QVBoxLayout, QWidget,
)

from . import refimg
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
        self.u = self._spin(T("Left edge"), signed=True)
        self.v = self._spin(T("Bottom edge"), signed=True)
        self.depth = self._spin(T("Plane offset"), signed=True)
        self.depth.setToolTip(T("Moves the picture's plane along its normal."))
        for label, w in ((T("View"), self.view), (T("Width"), self.width),
                         (T("Left edge"), self.u), (T("Bottom edge"), self.v),
                         (T("Plane offset"), self.depth)):
            r = QHBoxLayout()
            r.addWidget(QLabel(label))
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
        self.center_btn = QPushButton(T("Center on the symmetry axis"))
        self.center_btn.setToolTip(T("Puts the picture's middle on the origin, sideways (and lengthways for a plan)."))
        self.center_btn.clicked.connect(self.center)
        lay.addWidget(self.center_btn)
        self._fields = (self.view, self.width, self.u, self.v, self.depth, self.opacity,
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
        for s in (self.width, self.u, self.v, self.depth):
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
        try:
            data = self.app.document_data(default={}) or {}
        except Exception:                                    # noqa: BLE001
            data = {}
        refs = data.get("refs", []) if isinstance(data, dict) else []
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
            self.app.set_document_data({"refs": self.refs})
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

    # ---- boxes <-> picture ----------------------------------------------------------
    def _show(self, ref) -> None:
        self._busy = True
        try:
            if ref is not None:
                sc = self._scale()
                self.view.setCurrentIndex(max(0, self.view.findData(ref.get("view", "side"))))
                self.width.setValue(float(ref["width"]) / sc)
                self.u.setValue(float(ref.get("u", 0.0)) / sc)
                self.v.setValue(float(ref.get("v", 0.0)) / sc)
                self.depth.setValue(float(ref.get("depth", 0.0)) / sc)
                self.opacity.setValue(int(round(100 * float(ref.get("opacity", 0.5)))))
                self.flip.setChecked(bool(ref.get("flip")))
                self.visible.setChecked(bool(ref.get("visible", True)))
                self.locked.setChecked(bool(ref.get("locked")))
        finally:
            self._busy = False

    def _edited(self, *_a) -> None:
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
            ref["width"] = max(1e-6, self.width.value() * sc)
            ref["u"] = self.u.value() * sc
            ref["v"] = self.v.value() * sc
            ref["depth"] = self.depth.value() * sc
            ref["opacity"] = self.opacity.value() / 100.0
            ref["flip"] = self.flip.isChecked()
        self._enable()
        self._later()

    def center(self) -> None:
        ref = self._current()
        if ref is None or ref.get("locked"):
            return
        wd = float(ref["width"])
        ref["u"] = -wd / 2.0
        if ref.get("view") == "top":            # a plan is centred both ways
            ref["v"] = -wd * float(ref["h"]) / max(1.0, float(ref["w"])) / 2.0
        self._show(ref)
        self.app.viewport.update()
        self._later()

    # ---- drawing ---------------------------------------------------------------------
    def draw(self, viewport, painter) -> None:
        cur = self._current()
        for r in self.refs:
            refimg.draw_reference(self.app, painter, r,
                                  selected=(r is cur and not r.get("locked")))
