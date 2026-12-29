"""The import / export dialogs: bring an OBJ, PLY or OFF file in as a SubD cage, with its unit,
up axis, turn, mirror and placement; write the cage or its smooth surface back out."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDialog, QDialogButtonBox, QDoubleSpinBox,
                               QFileDialog, QFormLayout, QHBoxLayout, QLabel, QVBoxLayout)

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
        self.unit = self._combo(_UNIT_NAMES, str(st.value("subdiv/imp_unit", "auto")))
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
        from PySide6.QtWidgets import QLineEdit
        from . import valuetag
        self.weld = QLineEdit(_small_length(1e-5, getattr(getattr(panel.app, 'viewport', None), 'scene', None)))   # in the document's unit
        self.weld.setToolTip(T("Points closer than this are joined into one."))
        self.crease = QCheckBox(T("Crease edges over"))
        self.crease.setToolTip(T("Off (the default): every edge rounds, as in the modeller the "
                                 "cage comes from. On: edges where two faces meet at more than "
                                 "this angle stay sharp (useful for a boxy CAD mesh)."))
        self.crease.setChecked(st.value("subdiv/imp_crease", False, type=bool))
        self.crease_angle = QDoubleSpinBox()
        self.crease_angle.setRange(1.0, 180.0)
        self.crease_angle.setDecimals(0)
        self.crease_angle.setSuffix("°")
        self.crease_angle.setValue(float(st.value("subdiv/imp_crease_angle", 30.0)))
        self.crease_angle.setEnabled(self.crease.isChecked())
        self.crease.toggled.connect(self.crease_angle.setEnabled)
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
        form.addRow(self.crease, self.crease_angle)
        # the smoothing to build with: Auto, or a level chosen here (a light level imports
        # and edits faster on a large cage)
        lrow = QHBoxLayout()
        self.level = QComboBox()
        self.level.addItem(T("Auto"), "auto")
        self.level.addItem(T("0 (the cage itself, fastest)"), 0)
        for k in (1, 2, 3, 4):
            self.level.addItem(str(k), k)
        self.level.setToolTip(T("Subdivision steps the surface is built with. Auto keeps it light; "
                                "each step multiplies the triangles by 4."))
        i = self.level.findData(st.value("subdiv/imp_level", "auto"))
        if i < 0:
            try:
                i = self.level.findData(int(st.value("subdiv/imp_level", "auto")))
            except (TypeError, ValueError):
                i = 0
        self.level.setCurrentIndex(max(0, i))
        self.level_info = QLabel()
        lrow.addWidget(self.level)
        lrow.addWidget(self.level_info, 1)
        form.addRow(T("Smoothing level"), lrow)
        self.show_cage = QCheckBox(T("Show the cage after import"))
        self.show_cage.setChecked(st.value("subdiv/imp_show_cage", True, type=bool))
        form.addRow(self.show_cage)
        self.level.currentIndexChanged.connect(self._level_info)
        self._level_info()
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

    def weld_metres(self) -> float:
        """The join distance typed (document unit, or a unit typed with it), in metres."""
        from . import valuetag
        v = valuetag.parse("length", self.weld.text())
        return max(0.0, v) if v is not None else 1e-5

    def level_value(self):
        """None for Auto, else the level chosen."""
        k = self.level.currentData()
        return None if k == "auto" else int(k)

    def _level_info(self, *_a) -> None:
        nq = sum(len(f) for f in getattr(self.mesh, "faces", ()))
        k = self.level_value()
        if k is None:
            self.level_info.setText(T("light, adapted to the size"))
            return
        if k == 0:
            tris = sum(max(len(f) - 2, 0) for f in getattr(self.mesh, "faces", ()))
        else:
            tris = 2 * nq * 4 ** (k - 1)
        text = T("≈ {n} triangles", n=f"{tris:,}".replace(",", " "))
        if tris > 200000:
            text = "<span style='color:#c05000'><b>" + text + "</b> — " + T("slow") + "</span>"
        self.level_info.setText(text)

    def crease_value(self) -> float:
        """The crease angle to apply, 0 = none."""
        return float(self.crease_angle.value()) if self.crease.isChecked() else 0.0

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
        from .valuetag import format_length
        text = T("Size after import: {x} × {y} × {z}", x=format_length(float(size[0])),
                 y=format_length(float(size[1])), z=format_length(float(size[2]))) + guess
        big = float(size.max()) if len(w) else 0.0
        if self.unit.currentData() == "auto" and (big > 2.5 or 0.0 < big < 0.02):
            # a file says nothing of its unit: a hand read as 6.6 m, or a house as 2 cm
            text = ("<span style='color:#c05000'><b>" + T("Check the unit") + "</b> — " + text
                    + "</span>")
        self.size.setText(text)

    def done(self, code) -> None:
        if code == QDialog.Accepted:
            st = _settings()
            st.setValue("subdiv/imp_up", self.up.currentData())
            st.setValue("subdiv/imp_place", self.place.currentData())
            st.setValue("subdiv/imp_unit", self.unit.currentData())
            st.setValue("subdiv/imp_crease", self.crease.isChecked())
            st.setValue("subdiv/imp_crease_angle", self.crease_angle.value())
            st.setValue("subdiv/imp_level", str(self.level.currentData()))
            st.setValue("subdiv/imp_show_cage", self.show_cage.isChecked())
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
                 flip=dlg.flip.isChecked(), weld=dlg.weld_metres(),
                 crease=dlg.crease_value(), level=dlg.level_value(),
                 show_cage=dlg.show_cage.isChecked())


def _small_length(metres: float, scene=None) -> str:
    """A tiny distance in the document's unit, with the digits it needs (0.01 mm, 0.0004")."""
    try:
        from core import units
        key = units.model_units_of(scene)["length"] if scene is not None else "mm"
        key = {"ft": "in", "ft-in": "in", "in-frac": "in", "ft-in-frac": "in"}.get(key, key)
        n = units.length_number(metres, key)
        text = f"{n:.8f}".rstrip("0").rstrip(".") if n < 1 else f"{n:.4g}"
        return text + units.length_suffix(key)
    except Exception:                                    # noqa: BLE001
        return f"{metres * 1000.0:.4g} mm"


def build(panel, mesh, options, split=False, flip=False, weld=1e-5, crease=0.0,
          level="keep", show_cage=None) -> int:
    """Add the file's cage(s). ``crease``: an angle in degrees above which edges are made
    sharp, 0 (the default) for none — a file from a modeller is already a cage."""
    from .group import IMPORT_MAX_FACES as MAX_CAGE_FACES
    world = meshio.place(mesh.verts, **options)
    if options.get("mirror_x"):
        flip = not flip                         # a mirror turns the faces inside out
    try:
        cages = meshio.to_cages(mesh, world, split=split, flip=flip, weld=weld)
    except ValueError as exc:
        panel._say(str(exc))
        return 0
    angle = float(crease or 0.0)
    made = 0
    if level is None:                           # Auto
        panel.auto.setChecked(True)
    elif level != "keep":
        panel.auto.setChecked(False)
        panel.levels.setValue(int(level))
    if show_cage is not None:
        panel.show_cage.setChecked(bool(show_cage))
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
