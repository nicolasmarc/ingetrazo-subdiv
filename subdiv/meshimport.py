"""The import / export dialogs: bring an OBJ, PLY or OFF file in as a SubD cage, with its unit,
up axis, turn, mirror and placement; write the cage or its smooth surface back out."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QFileDialog, QFormLayout, QLabel, QVBoxLayout)

from . import meshio
from .lang import T

_UNIT_NAMES = (("auto", "Auto (from the size)"), ("m", "Metres"), ("cm", "Centimetres"),
               ("mm", "Millimetres"), ("in", "Inches"), ("ft", "Feet"))
_UP_NAMES = (("z", "Z is up (IngeTrazo)"), ("y", "Y is up (many modellers)"), ("x", "X is up"))
_PLACE_NAMES = (("ground", "On the ground, centred"), ("centre", "Middle on the origin"),
                ("keep", "As in the file"))


def _settings():
    from PySide6.QtCore import QSettings
    return QSettings()


class ImportDialog(QDialog):
    def __init__(self, panel, mesh, parent=None) -> None:
        super().__init__(parent)
        self.panel = panel
        self.mesh = mesh
        self.setWindowTitle(T("Import a mesh as a SubD cage"))
        st = _settings()
        lay = QVBoxLayout(self)
        self.info = QLabel()
        self.info.setWordWrap(True)
        lay.addWidget(self.info)
        form = QFormLayout()
        lay.addLayout(form)
        self.unit = self._combo(_UNIT_NAMES, "auto")
        self.up = self._combo(_UP_NAMES, str(st.value("subdiv/imp_up", "z")))
        self.turn = QDoubleSpinBox()
        self.turn.setRange(-360.0, 360.0)
        self.turn.setSingleStep(90.0)
        self.turn.setDecimals(1)
        self.turn.setSuffix("°")
        self.scale = QDoubleSpinBox()
        self.scale.setRange(0.001, 100000.0)
        self.scale.setDecimals(3)
        self.scale.setValue(100.0)
        self.scale.setSuffix(" %")
        self.length = QDoubleSpinBox()
        self.length.setRange(0.0001, 1e9)
        self.length.setDecimals(max(2, panel._decimals()))
        self.length.setToolTip(T("Type the length you want along X: the scale follows."))
        self.place = self._combo(_PLACE_NAMES, str(st.value("subdiv/imp_place", "ground")))
        self.mirror = QCheckBox(T("Mirror left-right (X)"))
        self.flip = QCheckBox(T("Flip the faces"))
        self.split = QCheckBox(T("One SubD group per object of the file"))
        self.split.setEnabled(len(mesh.parts) > 1)
        self.weld = QDoubleSpinBox()
        self.weld.setRange(0.0, 1000.0)
        self.weld.setDecimals(3)
        self.weld.setValue(0.01)
        self.weld.setSuffix(" mm")
        self.weld.setToolTip(T("Points closer than this are joined into one."))
        form.addRow(T("Unit of the file"), self.unit)
        form.addRow(T("Up axis"), self.up)
        form.addRow(T("Turn about Z"), self.turn)
        form.addRow(T("Scale"), self.scale)
        form.addRow(T("Length along X"), self.length)
        form.addRow(T("Placement"), self.place)
        form.addRow(self.mirror)
        form.addRow(self.flip)
        form.addRow(self.split)
        form.addRow(T("Join points within"), self.weld)
        self.size = QLabel()
        lay.addWidget(self.size)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(T("Import"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)
        for w in (self.unit, self.up, self.place):
            w.currentIndexChanged.connect(self._update)
        for w in (self.turn, self.scale):
            w.valueChanged.connect(self._update)
        self.mirror.toggled.connect(self._update)
        self.length.valueChanged.connect(self._length_edited)
        self._busy = False
        self._update()

    @staticmethod
    def _combo(names, current):
        c = QComboBox()
        for key, label in names:
            c.addItem(T(label), key)
        i = c.findData(current)
        c.setCurrentIndex(max(0, i))
        return c

    def unit_key(self) -> str:
        k = self.unit.currentData()
        return meshio.guess_unit(self.mesh.verts) if k == "auto" else k

    def options(self) -> dict:
        return dict(unit=self.unit_key(), up=self.up.currentData(), turn=self.turn.value(),
                    scale=self.scale.value() / 100.0, mirror_x=self.mirror.isChecked(),
                    placement=self.place.currentData())

    def _length_edited(self, value) -> None:
        if self._busy:
            return
        o = self.options()
        o["scale"] = 1.0
        base = float(np.ptp(meshio.place(self.mesh.verts, **o)[:, 0]))
        sc = getattr(self.panel, "_scale", 1.0) or 1.0
        if base > 1e-12:
            self.scale.setValue(float(value) * sc / base * 100.0)      # runs _update

    def _update(self, *_a) -> None:
        o = self.options()
        w = meshio.place(self.mesh.verts, **o)
        size = np.ptp(w, axis=0) if len(w) else np.zeros(3)
        p = self.panel
        sc = getattr(p, "_scale", 1.0) or 1.0
        from .panel import _SUFFIX
        u = _SUFFIX.get(getattr(p, "_unit", "m"), " m")
        d = p._decimals()
        self._busy = True
        self.length.setValue(float(size[0]) / sc)
        self.length.setSuffix(u)
        self._busy = False
        self.info.setText(T("{name}: {faces} faces, {points} points", name=self.mesh.name,
                            faces=len(self.mesh.faces), points=len(self.mesh.verts)))
        guess = (" — " + T("unit guessed: {u}", u=o["unit"])) if self.unit.currentData() == "auto" else ""
        self.size.setText(T("Size after import: {x} × {y} × {z}", x=f"{size[0] / sc:.{d}f}",
                            y=f"{size[1] / sc:.{d}f}", z=f"{size[2] / sc:.{d}f}") + u + guess)

    def done(self, code) -> None:
        if code == QDialog.Accepted:
            st = _settings()
            st.setValue("subdiv/imp_up", self.up.currentData())
            st.setValue("subdiv/imp_place", self.place.currentData())
        super().done(code)


def import_mesh(panel, path=None) -> int:
    """Ask for a file and the options, then add the cage(s). Returns how many were made."""
    if path is None:
        path, _f = QFileDialog.getOpenFileName(
            panel, T("Import a mesh as a SubD cage"), "",
            "Mesh (*.obj *.ply *.off);;Wavefront OBJ (*.obj);;PLY (*.ply);;OFF (*.off)")
        if not path:
            return 0
    try:
        mesh = meshio.read(path)
    except Exception as exc:                                       # noqa: BLE001
        panel._say(T("Could not read the file: {err}", err=str(exc)))
        return 0
    dlg = ImportDialog(panel, mesh, panel)
    if dlg.exec() != QDialog.Accepted:
        return 0
    return build(panel, mesh, dlg.options(), split=dlg.split.isChecked(),
                 flip=dlg.flip.isChecked(), weld=dlg.weld.value() * 0.001)


def build(panel, mesh, options, split=False, flip=False, weld=1e-5) -> int:
    from .group import MAX_CAGE_FACES
    world = meshio.place(mesh.verts, **options)
    if options.get("mirror_x"):
        flip = not flip                         # a mirror turns the faces inside out
    try:
        cages = meshio.to_cages(mesh, world, split=split, flip=flip, weld=weld)
    except ValueError as exc:
        panel._say(str(exc))
        return 0
    angle = float(panel.angle.value())
    made = 0
    for name, cage in cages:
        if len(cage.faces) > MAX_CAGE_FACES:
            panel._say(T("That mesh has {v0} faces: a cage should be coarse (under {max_faces}). "
                         "Simplify it first.", v0=len(cage.faces), max_faces=MAX_CAGE_FACES))
            continue
        if angle > 0:
            cage.crease_by_angle(angle, 4.0)
        panel.pending = None
        panel._commit(None, cage, int(panel.levels.value()), panel.lines.currentData())
        grp = panel.active_group()
        if grp is not None:
            grp.name = name
        made += 1
    panel._clear_sel()
    if made:
        panel._say(T("Imported {n} SubD group(s) from the file", n=made))
        panel._sync()
    return made


# ---- export -------------------------------------------------------------------------------
class ExportDialog(QDialog):
    def __init__(self, panel, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle(T("Export the SubD piece"))
        lay = QVBoxLayout(self)
        form = QFormLayout()
        lay.addLayout(form)
        self.what = ImportDialog._combo((("cage", "The cage (quads)"),
                                         ("surface", "The smooth surface")), "cage")
        self.fmt = ImportDialog._combo((("obj", "OBJ"), ("ply", "PLY")), "obj")
        self.unit = ImportDialog._combo(_UNIT_NAMES[1:], "m")
        self.up = ImportDialog._combo(_UP_NAMES[:2], "z")
        self.levels = QDoubleSpinBox()
        self.levels.setDecimals(0)
        self.levels.setRange(1, 4)
        self.levels.setValue(2)
        form.addRow(T("Write"), self.what)
        form.addRow(T("Smoothing levels"), self.levels)
        form.addRow(T("Format"), self.fmt)
        form.addRow(T("Unit"), self.unit)
        form.addRow(T("Up axis"), self.up)
        bb = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        bb.button(QDialogButtonBox.Ok).setText(T("Export"))
        bb.accepted.connect(self.accept)
        bb.rejected.connect(self.reject)
        lay.addWidget(bb)


def export_cage(panel, path=None, options=None) -> bool:
    from .panel import _state
    g = panel.active_group()
    if g is None:
        panel._say(T("No SubD group to export"))
        return False
    cage = _state(g)[0]
    if options is None:
        dlg = ExportDialog(panel, panel)
        if dlg.exec() != QDialog.Accepted:
            return False
        options = dict(what=dlg.what.currentData(), fmt=dlg.fmt.currentData(),
                       unit=dlg.unit.currentData(), up=dlg.up.currentData(),
                       levels=int(dlg.levels.value()))
    if path is None:
        ext = options["fmt"]
        path, _f = QFileDialog.getSaveFileName(panel, T("Export the SubD piece"),
                                               f"{g.name}.{ext}", f"{ext.upper()} (*.{ext})")
        if not path:
            return False
    if options["what"] == "surface":
        verts, faces = cage.smooth(int(options["levels"]))
    else:
        verts, faces = cage.verts, cage.faces
    pts = np.array(verts, dtype=float) @ meshio.up_matrix(options["up"])     # world -> file axes
    writer = meshio.write_ply if options["fmt"] == "ply" else meshio.write_obj
    if options["up"] != "z" and not _is_rotation(meshio.up_matrix(options["up"])):
        faces = [tuple(reversed(f)) for f in faces]
    writer(path, pts, faces, unit=options["unit"], name=g.name)
    panel._say(T("Exported {n} faces to {name}", n=len(faces), name=str(path).replace("\\", "/").rsplit("/", 1)[-1]))
    return True


def _is_rotation(m) -> bool:
    return float(np.linalg.det(m)) > 0.0
