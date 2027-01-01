# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""SubD — subdivision modelling, as an IngeTrazo extension.

Model a smooth surface from a coarse control cage. The cage is a small mesh
you push, pinch, crease and divide; the smooth Catmull-Clark skin is rebuilt
from it after every step and lives in an ordinary group, so it saves, exports
and orbits like any other geometry. The cage travels with the group
(``group.ext["subdiv"]``) and is saved in the .igz.

The fourteen tools (see ``ops.py``):
  Create, Edit cage, Crease, Grow F, Grow E, Stretch, Offset F, Offset E,
  Squeeze, Divide, Delete F, Close, Bridge, Shell.

How to use: open the SubD tab, press Apply on "Create" for a box cage, click
a point, edge or face of the cage in the view (with the Select tool) and pick
a tool, set its value, press Apply. Or just DRAG the selected point, edge or
face with the mouse to move it freely (the axis choice constrains the drag;
Esc cancels). Every step is one undo step.

Symmetry: tick "Symmetry", set the plane (the centre of the piece along X, Y
or Z, or the plane of the selected face) and every edit on one side is
repeated on the other. To join two SubD pieces, choose the other one under
"Join with", press Join, delete a face on each piece and Bridge the two
openings. The cage follows the group when it is moved, rotated or scaled.

Groups made with other tools can be converted too: pick one under "Convert
group" and press "Convert to SubD". Its faces become the control cage (keep
it coarse), and edges sharper than the chosen angle are creased so a box
stays boxy.

The geometry and the tool logic live in the other modules of this package
(pure Python, tested without a window); this file is only the interface.
"""
from __future__ import annotations

import logging
import json
import math
import time

import numpy as np
from PySide6.QtCore import QEvent, QObject, QPoint, QPointF, QRectF, QSettings, QSize, Qt, QTimer
from PySide6.QtGui import QBrush, QColor, QPainter, QPen, QPolygonF, QVector3D
from PySide6.QtWidgets import (
    QButtonGroup, QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QMenu,
    QApplication, QHBoxLayout, QLabel, QPushButton, QScrollArea, QSpinBox, QToolButton,
    QVBoxLayout, QWidget,
)

from core import units
from . import host as _host
from . import group as subdiv_group
from . import ops as subdiv_ops
from .lang import T
from core.group import Group
from core.history import Command
from core.mesh import Mesh

from .edit import Cage, ekey
from . import modeling
from . import docstore
from . import valuetag
from . import marquee
from . import sketch
from . import zone as subdiv_zone
from . import tiles as subdiv_tiles

ACCENT = QColor(243, 115, 41)
CAGE_LINE = QColor(243, 115, 41, 200)
CREASE_LINE = QColor(220, 40, 60, 230)
FINISH_BUDGET = 6000      # faces: what "Automatic" aims at when finishing a piece
AXIS_VEC = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
AXIS_COLOR = {"x": QColor(228, 62, 62), "y": QColor(60, 175, 70), "z": QColor(55, 105, 230)}
GHOST_LINE = QColor(243, 115, 41, 90)
PLANE_FILL = QColor(60, 140, 255, 38)
PLANE_LINE = QColor(60, 140, 255, 170)
_SUFFIX = {"m": " m", "cm": " cm", "mm": " mm", "in": " in", "ft": " ft",
           "ft-in": " in", "in-frac": " in", "ft-in-frac": " in"}
log = logging.getLogger(__name__)


class _StayOpenMenu(QMenu):
    """A menu whose ticks do not close it: several blocks can be ticked in one go."""

    def mouseReleaseEvent(self, ev):                    # noqa: N802
        a = self.actionAt(ev.position().toPoint()) if hasattr(ev, "position") else self.actionAt(ev.pos())
        if a is not None and a.isCheckable() and a.isEnabled():
            a.trigger()
            return
        super().mouseReleaseEvent(ev)


class _Sweep:
    """After a piece is replaced, rebuilt whole, joined, split or deleted, the tiles of
    its surface that no piece claims any more go too (and come back on undo)."""

    def do(self, scene) -> None:
        super().do(scene)
        self._swept = subdiv_group.sweep_tiles(scene.groups)

    def undo(self, scene) -> None:
        subdiv_group.unsweep(scene.groups, getattr(self, "_swept", None))
        self._swept = None
        super().undo(scene)


class _Swap(_Sweep, subdiv_group.SwapGroup, Command):
    """SwapGroup (do/undo) registered as an app Command."""


class _HoverAim(QObject):
    """The mouse on a boolean icon: show which pieces it will use."""

    def __init__(self, panel) -> None:
        super().__init__()
        self.panel = panel

    def eventFilter(self, obj, ev) -> bool:                       # noqa: N802
        t = ev.type()
        if t == QEvent.Enter:
            self.panel._aim_bool("icon")
        elif t in (QEvent.Leave, QEvent.Hide):
            self.panel._aim_bool(False)
        return False


class _SwapManyBase:
    """Replace several groups at once (moving or copying several pieces): one undo step.
    ``pairs``: ``(old, new)``; ``old`` None adds ``new``."""

    def __init__(self, pairs) -> None:
        self.pairs = list(pairs)

    def do(self, scene) -> None:
        for old, new in self.pairs:
            if old is None:
                scene.groups.append(new)
            elif new is None:                     # taken away (a boolean's tool piece)
                self._at = getattr(self, "_at", {})
                self._at[id(old)] = scene.groups.index(old)
                scene.groups.remove(old)
            else:
                scene.groups[scene.groups.index(old)] = new
        scene.version += 1

    def undo(self, scene) -> None:
        for old, new in reversed(self.pairs):
            if old is None:
                scene.groups.remove(new)
            elif new is None:
                at = getattr(self, "_at", {}).get(id(old), len(scene.groups))
                scene.groups.insert(min(at, len(scene.groups)), old)
            else:
                scene.groups[scene.groups.index(new)] = old
        scene.version += 1


class _SwapMany(_Sweep, _SwapManyBase, Command):
    """_SwapManyBase as an app Command."""


class _MoveInPlace(subdiv_group.MoveInPlace, Command):
    """Points of a SubD group moved, same faces: the surface's points move in place."""


class _SetHidden(Command):
    """Hide or show groups, undoably: ``changes`` is a list of ``(group, hidden)``."""

    def __init__(self, changes) -> None:
        self.changes = [(g, bool(h), bool(getattr(g, "hidden", False))) for g, h in changes]

    def _apply(self, scene, k) -> None:
        for row in self.changes:
            row[0].hidden = row[k]
        sel = getattr(scene, "selection", None)
        if sel is not None:
            for row in self.changes:
                if row[0].hidden:
                    sel.discard(row[0])
        scene.version += 1

    def do(self, scene) -> None:
        self._apply(scene, 1)

    def undo(self, scene) -> None:
        self._apply(scene, 2)


class _ReplaceGroups(_Sweep, subdiv_group.ReplaceGroups, Command):
    """Several groups swapped for others (work zone start, end, rest rebuilt)."""


class _SetExt(subdiv_group.SetExt, Command):
    """Change a group's stored settings (e.g. the symmetry plane), undoably."""


class _Split(_Sweep, subdiv_group.SplitGroup, Command):
    """Split one SubD group into its separate pieces, undoably."""


class _Join(_Sweep, subdiv_group.JoinGroups, Command):
    """Merge two SubD groups into one, undoably."""


# ---- the cage a group carries, followed along with the group ---------------------------
_STATE = subdiv_group.StateCache()
_SCENE = None


def _state(group):
    """``(cage, levels, lines)`` for a SubD group, or None. The cage is carried
    along when the group has been moved, rotated or scaled (re-checked when the
    scene's version changes)."""
    return _STATE.get(group, getattr(_SCENE, "version", None))


class SubdPanel(QWidget):
    def __init__(self, app) -> None:
        super().__init__()
        self.app = app
        self.active_uid = None
        self.sel = None              # ("v", i) | ("e", a, b) | ("f", i)
        self.extra = []              # more items picked with Shift (moved together)
        self._swallow = False        # the release that follows a Shift press
        self.pending = None          # Bridge between its two clicks
        self._bridge_first = None    # Bridge: the end picked by the first click
        self._auto_bridged = False
        self._crease_auto = None     # the sharpness we filled in ourselves (see _follow_levels)
        self._click = None           # the last plain click, for repeated-click cycling
        self._drag = None            # a freestyle drag in progress
        self._unit = None            # the document's unit the value box shows
        self._scale = 1.0            # metres per displayed unit
        self.tool = "grow_face"
        self._last_value = {}
        self._building = True

        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        row.addWidget(QLabel(T("SubD group")))
        self.groups = QComboBox()
        self.groups.currentIndexChanged.connect(self._on_group_chosen)
        row.addWidget(self.groups, 1)
        lay.addLayout(row)
        self._adv = []                                   # what the simple column hides
        self._adv_keys = []                              # their keys, in the same order
        top = QHBoxLayout()
        from PySide6.QtWidgets import QMenu
        self._more_menu = QMenu(self)
        self._more_menu.aboutToShow.connect(self._fill_more_menu)
        more = QToolButton()
        more.setText("⋯ " + T("More"))
        more.setToolButtonStyle(Qt.ToolButtonTextOnly)
        more.setPopupMode(QToolButton.InstantPopup)
        more.setMenu(self._more_menu)
        more.setToolTip(T("Join, convert, import, export, reference images, zebra stripes, "
                          "smoothing, finish..."))
        top.addWidget(more)
        top.addStretch(1)
        # what the column shows: each block ticked or not (Column ▾, also under More)
        self._col_show = self._load_column()
        self.full_box = QCheckBox()                       # internal: the tool settings are
        self.full_box.setVisible(False)                   # shown (palette icon = pick + Apply)
        self.full_box.setChecked("tool" in self._col_show)
        self._col_menu = _StayOpenMenu(self)
        self._col_menu.aboutToShow.connect(lambda: self._fill_column_menu(self._col_menu))
        colb = QToolButton()
        colb.setText(T("Column"))
        colb.setToolButtonStyle(Qt.ToolButtonTextOnly)
        colb.setPopupMode(QToolButton.InstantPopup)
        colb.setMenu(self._col_menu)
        colb.setToolTip(T("Choose what the column shows: tick the blocks you want "
                          "(for example only Sketch and Reference images)."))
        top.addWidget(colb)
        lay.addLayout(top)

        self.buttons = QButtonGroup(self)               # the icons live in a floating ribbon
        self.buttons.setExclusive(True)
        for spec in subdiv_ops.TOOL_SPECS:
            b = QToolButton()
            b.setCheckable(True)
            b.setIcon(_icon(spec.icon))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(34, 34)
            b.setToolButtonStyle(Qt.ToolButtonIconOnly)
            b.setToolTip(f"{T(spec.label)} — {self._tip(spec)}")
            b.setAutoRaise(True)
            b.clicked.connect(lambda _c=False, k=spec.key: self._tool_clicked(k))
            self.buttons.addButton(b)
            setattr(self, f"_btn_{spec.key}", b)
        self.palettes_box = QVBoxLayout()               # filled once the ribbons exist
        lay.addLayout(self.palettes_box)

        outer = lay
        self._tool_box = QWidget()                     # the tool's settings and Apply
        lay = QVBoxLayout(self._tool_box)
        lay.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._tool_box)
        self.hint = QLabel()
        self.hint.setWordWrap(True)
        self.hint.setTextFormat(Qt.RichText)
        lay.addWidget(self.hint)

        vrow = QHBoxLayout()
        self.value_label = QLabel()
        vrow.addWidget(self.value_label)
        self.value = QDoubleSpinBox()
        self.value.setDecimals(2)
        vrow.addWidget(self.value, 1)
        self.axis = QComboBox()
        for text, data in ((T("Auto"), "auto"), ("X", "x"), ("Y", "y"), ("Z", "z")):
            self.axis.addItem(text, data)
        self.axis.setToolTip(T("Direction for Edit, Stretch and Squeeze "
                             "(Auto: the face's normal / ring)"))
        vrow.addWidget(self.axis)
        self.axis.currentIndexChanged.connect(lambda *_: (self._refresh_auto_ghost(),
                                                          self.app.viewport.update()))
        self.value.valueChanged.connect(lambda *_: (self._refresh_auto_ghost(),
                                                    self.app.viewport.update()))
        self.side = QComboBox()
        for text, data in ((T("Outside"), "outside"), (T("Inside"), "inside"), (T("Centred"), "center")):
            self.side.addItem(text, data)
        self.side.setToolTip(T("Where the wall grows from the current surface"))
        vrow.addWidget(self.side)
        self.cut = QComboBox()
        for text, data in ((T("Whole loop"), "loop"), (T("Only this face"), "face")):
            self.cut.addItem(text, data)
        self.cut.setToolTip(T("Divide a face or an edge. Whole loop: the cut runs on round the "
                            "piece through the quads beyond (clean quads). Only this face: "
                            "just the face (or the faces touching the edge) is cut; the "
                            "neighbours get an extra point."))
        vrow.addWidget(self.cut)
        self.ends = QComboBox()
        for text, data in ((T("Closed ends"), "closed"), (T("Open ends"), "open")):
            self.ends.addItem(text, data)
        self.ends.setToolTip(T("Loft and Sweep: close the two ends with a face, or leave "
                             "the surface open."))
        vrow.addWidget(self.ends)
        self.twist = QDoubleSpinBox()
        self.twist.setDecimals(0)
        self.twist.setRange(-360.0, 360.0)
        self.twist.setSingleStep(15.0)
        self.twist.setSuffix(" °")
        self.twist.setPrefix(T("Twist") + " ")
        self.twist.setToolTip(T("Loft: turn each section against the one before, in steps of "
                              "one point of the section (a 4-point section turns by 90°)."))
        self.twist.valueChanged.connect(lambda *_: self._refresh_auto_ghost())
        self.ends.currentIndexChanged.connect(lambda *_: self._refresh_auto_ghost())
        vrow.addWidget(self.twist)
        self.br_rings = QSpinBox()
        self.br_rings.setRange(1, 24)
        self.br_rings.setPrefix(T("Rings") + " ")
        self.br_rings.setToolTip(T("Bridge / Drill: rows of quads along the tube."))
        self.br_size = QSpinBox()
        self.br_size.setRange(5, 100)
        self.br_size.setValue(100)
        self.br_size.setSuffix(" %")
        self.br_size.setPrefix(T("Tube") + " ")
        self.br_size.setToolTip(T("Bridge / Drill: size of the tube against the faces "
                                  "(less than 100 leaves a flat collar around it)."))
        self.br_curve = QCheckBox(T("Curved"))
        self.br_curve.setToolTip(T("Bridge / Drill: the tube leaves each face along its "
                                   "direction and curves to meet the other."))
        for w in (self.br_rings, self.br_size, self.br_curve):
            vrow.addWidget(w)
        self.br_rings.valueChanged.connect(lambda *_: self._sync())
        self.br_size.valueChanged.connect(lambda *_: self._sync())
        self.br_curve.toggled.connect(lambda *_: self._sync())
        self.extr_sep = QCheckBox(T("Separating edge (Ctrl)"))
        self.extr_sep.setToolTip(T("Several faces selected: without it they are pulled along "
                                   "their normals (no new edge, the faces around follow); with "
                                   "it, or with Ctrl held, they are extruded as one block and a "
                                   "separating loop of edges is made along their contour."))
        self.extr_sep.toggled.connect(lambda *_: self._live_refresh())
        vrow.addWidget(self.extr_sep)
        lay.addLayout(vrow)

        self.selection_label = QLabel()
        lay.addWidget(self.selection_label)
        self.apply_btn = QPushButton(T("Apply"))
        self.apply_btn.clicked.connect(self.apply)
        lay.addWidget(self.apply_btn)
        lay = outer
        self.status = QLabel()                     # right under Apply, so the answer is
        self.status.setWordWrap(True)              # always in view (no scrolling)
        lay.addWidget(self.status)
        self._view_box = QWidget()                 # skin picking, cage, symmetry, soft
        lay = QVBoxLayout(self._view_box)
        lay.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self._view_box)

        prow = QHBoxLayout()
        self.skin_pick = QCheckBox(T("Pick on the skin"))
        self.skin_pick.setChecked(True)
        self.skin_pick.setToolTip(
            T("Click the smooth surface itself: the point, edge or face of the cage "
              "that shapes the spot you click is selected, even with the cage hidden."))
        self.skin_pick.toggled.connect(lambda _on: self._skin_mode_changed())
        prow.addWidget(self.skin_pick)
        self.show_cage = QCheckBox(T("Show cage"))
        self.show_cage.setChecked(True)
        self.show_cage.toggled.connect(lambda _on: self.app.viewport.update())
        prow.addWidget(self.show_cage)
        lay.addLayout(prow)

        sym = QHBoxLayout()
        self.sym_box = QCheckBox(T("Symmetry"))
        self.sym_box.setToolTip(T("Repeat every edit on the other side of the plane."))
        self.sym_box.toggled.connect(self._sym_toggled)
        sym.addWidget(self.sym_box)
        self.sym_axis = QComboBox()
        for text, data in (("X", (1.0, 0.0, 0.0)), ("Y", (0.0, 1.0, 0.0)),
                           ("Z", (0.0, 0.0, 1.0))):
            self.sym_axis.addItem(text, data)
        self.sym_axis.setToolTip(T("Axis the plane is perpendicular to."))
        sym.addWidget(self.sym_axis)
        centre = QPushButton(T("Centre"))
        centre.setToolTip(T("Put the plane through the middle of the piece."))
        centre.clicked.connect(self._sym_centre)
        sym.addWidget(centre)
        face = QPushButton(T("From face"))
        face.setToolTip(T("Use the plane of the selected face."))
        face.clicked.connect(self._sym_from_face)
        sym.addWidget(face)
        lay.addLayout(sym)
        sym = QHBoxLayout()                       # a second row: the column stays narrow
        self.soft_box = QCheckBox(T("Soft"))
        self.soft_box.setToolTip(T("Soft selection: moving a point also drags the points "
                                 "around it, fading out at the radius."))
        sym.addWidget(self.soft_box)
        self.soft_radius = QDoubleSpinBox()
        self.soft_radius.setDecimals(2)
        self.soft_radius.setRange(0.01, 1000.0)
        self.soft_radius.setValue(0.5)
        self.soft_radius.setToolTip(T("Radius of the soft selection."))
        sym.addWidget(self.soft_radius, 1)
        lay.addLayout(sym)

        lay = outer
        main = lay
        lay = self._section(main, T("Join, split, convert"), key="join")
        join = QHBoxLayout()
        join.addWidget(QLabel(T("Join with")))
        self.join_with = QComboBox()
        self.join_with.setToolTip(T("Another SubD group to merge into this one, "
                                  "so Bridge can link their openings."))
        join.addWidget(self.join_with, 1)
        join_btn = QPushButton(T("Join"))
        join_btn.clicked.connect(self.join)
        join.addWidget(join_btn)
        split_btn = QPushButton(T("Split"))
        split_btn.setToolTip(T("Undo a Join: every separate piece of this group "
                             "becomes its own SubD group again."))
        split_btn.clicked.connect(self.split)
        join.addWidget(split_btn)
        lay.addLayout(join)

        conv = QHBoxLayout()
        conv.addWidget(QLabel(T("Convert group")))
        self.convertible = QComboBox()
        self.convertible.setToolTip(T("Groups not made by this plugin. Their faces become "
                                    "the cage, so use a coarse one (under 7000 faces; editing gets slow above a few hundred)."))
        conv.addWidget(self.convertible, 1)
        lay.addLayout(conv)
        conv2 = QHBoxLayout()
        conv2.addWidget(QLabel(T("Crease edges over")))
        self.angle = QDoubleSpinBox()
        self.angle.setRange(0.0, 180.0)
        self.angle.setDecimals(0)
        self.angle.setValue(30.0)
        self.angle.setSuffix("°")
        self.angle.setToolTip(T("Edges where two faces meet at more than this angle stay "
                              "sharp. 0 = no automatic creases (everything rounds)."))
        conv2.addWidget(self.angle)
        convert = QPushButton(T("Convert to SubD"))
        convert.setToolTip(T("Replace the chosen group by a SubD group built on its faces. "
                           "Ctrl+Z brings the original back."))
        convert.clicked.connect(self.convert)
        conv2.addWidget(convert, 1)
        lay.addLayout(conv2)
        self.sharp_create = QCheckBox(T("Create with sharp edges (angle above)"))
        self.sharp_create.setToolTip(
            T("Create then gives a crisp box instead of a rounded block: the edges of the "
            "new box stay sharp when the angle above is below 90 degrees (30 is fine). "
            "Stretch, Grow and Shell then work on a rectilinear piece."))
        lay.addWidget(self.sharp_create)
        fr = QHBoxLayout()
        imp = QPushButton(T("Import mesh…"))
        imp.setToolTip(T("Read an OBJ, PLY or OFF file straight into a SubD cage (polygons "
                         "are kept, quads stay quads), with unit, up axis, turn, mirror and "
                         "placement options."))
        imp.clicked.connect(lambda: self._mesh_import())
        exp = QPushButton(T("Export…"))
        exp.setToolTip(T("Write the active SubD piece as OBJ or PLY: its cage, or the smooth "
                         "surface."))
        exp.clicked.connect(lambda: self._mesh_export())
        fr.addWidget(imp, 1)
        fr.addWidget(exp, 1)
        lay.addLayout(fr)

        lay = self._section(main, T("Move by values"), key="move", opened=True)
        from .movepanel import MovePanel
        self.move_panel = MovePanel(self)
        lay.addWidget(self.move_panel)
        from .guides import Guides
        self.guides = Guides(self)

        lay = self._section(main, T("Sketch"), key="sketch")
        from .sketchpanel import SketchPanel
        self.sketch_panel = SketchPanel(self)
        lay.addWidget(self.sketch_panel)
        self._make_ribbons()

        lay = self._section(main, T("Reference images"), key="images")
        from .refpanel import RefPanel
        self.ref_panel = RefPanel(self)
        lay.addWidget(self.ref_panel)

        lay = self._section(main, T("Analysis"), key="analysis")
        from .zebra import Zebra
        self.zebra = Zebra(self)
        self.zebra_box = QCheckBox(T("Zebra stripes"))
        self.zebra_box.setToolTip(T("Black and white stripes mirrored on the piece: stripes "
                                    "that run on smoothly across a join show continuity; a "
                                    "kink or a jump shows a crease or a gap. Redrawn when the "
                                    "camera stops."))
        lay.addWidget(self.zebra_box)
        zr = QHBoxLayout()
        self.zebra_dir = QComboBox()
        for lab, k in (("Stripes across (Y)", "y"), ("Stripes along (X)", "x"),
                       ("Stripes up (Z)", "z")):
            self.zebra_dir.addItem(T(lab), k)
        zr.addWidget(self.zebra_dir, 1)
        self.zebra_n = QSpinBox()
        self.zebra_n.setRange(2, 80)
        self.zebra_n.setValue(12)
        self.zebra_n.setPrefix(T("Stripes") + " ")
        zr.addWidget(self.zebra_n)
        lay.addLayout(zr)
        self.zebra_sel = QCheckBox(T("Selected faces only"))
        self.zebra_sel.setToolTip(T("Stripes only on the faces selected in the cage (Shift+click "
                                    "adds faces); with no face selected, the whole piece."))
        self.zebra_sel.toggled.connect(lambda on: self.zebra.set(only_selected=on))
        lay.addWidget(self.zebra_sel)
        self.zebra_box.toggled.connect(lambda on: self.zebra.set(enabled=on))
        self.zebra_dir.currentIndexChanged.connect(
            lambda *_: self.zebra.set(axis=self.zebra_dir.currentData()))
        self.zebra_n.valueChanged.connect(lambda v: self.zebra.set(count=v))

        lay = self._section(main, T("Smoothing, finish, handles"), key="smoothing")
        self.menu_only = QCheckBox(T("Right-click: SubD tools only"))
        self.menu_only.setChecked(True)
        self.menu_only.setToolTip(T("Right-click on the SubD piece shows a menu of SubD tools "
                                    "only (smoothing 0 to 4, cage, copy, paste). Untick to get "
                                    "the model's usual menu with the SubD tools inside."))
        lay.addWidget(self.menu_only)
        self.fast_edit = QCheckBox(T("Light surface while editing"))
        self.fast_edit.setChecked(True)
        self.fast_edit.setToolTip(T("Each edit shows a lighter surface at once and finishes the "
                                    "full smoothing when you pause (about a second). Faster to "
                                    "model with; untick to always build the full surface."))
        lay.addWidget(self.fast_edit)
        self.live_box = QCheckBox(T("Right-click tools: adjust with the mouse"))
        self.live_box.setChecked(False)
        self.live_box.setToolTip(T("A tool chosen from the right-click menu follows the mouse: "
                                   "move to set the value and see the result, click to apply, "
                                   "Enter to type an exact value, Esc to cancel. Shift = finer, "
                                   "Ctrl = snap to steps. Untick to always get the value box."))
        lay.addWidget(self.live_box)
        look = QHBoxLayout()
        look.addWidget(QLabel(T("Smoothing")))
        self.levels = QSpinBox()
        self.levels.setRange(0, 4)
        self.levels.setValue(4)
        self.levels.setToolTip(T("Subdivision steps: 0 is the cage itself."))
        look.addWidget(self.levels)
        self.auto = QCheckBox(T("Auto"))
        self.auto.setChecked(True)
        self.auto.setToolTip(T("Smoothest level that keeps the surface under "
                             "about 25 000 triangles; uncheck to choose it yourself."))
        self.auto.toggled.connect(self._on_auto)
        look.addWidget(self.auto)
        self.lines = QComboBox()
        for text, data in ((T("Cage lines"), "cage"), (T("All edges"), "all"), (T("No lines"), "none")):
            self.lines.addItem(text, data)
        look.addWidget(self.lines, 1)
        lay.addLayout(look)
        upd = QPushButton(T("Update look"))
        upd.setToolTip(T("Rebuild the surface with this smoothing and these lines."))
        upd.clicked.connect(self.update_look)
        flip = QPushButton(T("Flip faces"))
        flip.setToolTip(T("Blue faces are seen from behind. Flip turns over the connected part that "
                        "holds the selected face; with nothing selected, the whole group."))
        flip.clicked.connect(self.flip)
        urow = QHBoxLayout()
        urow.addWidget(upd)
        urow.addWidget(flip)
        lay.addLayout(urow)
        frow = QHBoxLayout()
        frow.addWidget(QLabel(T("Finish detail")))
        self.finish_detail = QComboBox()
        self.finish_detail.addItem(T("Automatic (light)"), "auto")
        self.finish_detail.addItem(T("Same as the view"), None)
        self.finish_detail.addItem(T("Light (1)"), 1)
        self.finish_detail.addItem(T("Medium (2)"), 2)
        self.finish_detail.addItem(T("Fine (3)"), 3)
        self.finish_detail.setToolTip(
            T("How finely the curved parts are cut when the piece is finished."
            " Automatic keeps the result under about %d faces so ordinary tools "
            "stay fast (the smoothest level that fits). Each step up multiplies the "
            "triangles by four. Flat faces are always single polygons, whatever you "
            "choose.") % FINISH_BUDGET)
        frow.addWidget(self.finish_detail, 1)
        lay.addLayout(frow)
        fin = QPushButton(T("Finish"))
        fin.setToolTip(T("Finish (no longer SubD): keep the smooth surface as an ordinary "
                       "group; the cage stays stored in it (Convert brings it back). If the cage is closed and sound, the "
                       "result is a Solid Group (usable with Solid Tools) and its "
                       "volume is reported; if it is still open, you get the surface "
                       "and the reason. Undo brings the SubD group back."))
        fin.clicked.connect(self.finish)
        lay.addWidget(fin)
        hrow = QHBoxLayout()
        hrow.addWidget(QLabel(T("Handles")))
        self.handles = QComboBox()
        self.handles.addItem(T("Move + Rotate"), "both")
        self.handles.addItem(T("Move only"), "move")
        self.handles.addItem(T("Rotate only (protractor)"), "rotate")
        self.handles.addItem(T("Hidden"), "none")
        self.handles.setToolTip(
            T("Move: drag a coloured tip to slide the selection along that axis.\n"
            "Scale: drag a small square on an arrow to stretch along that axis, or the white "
            "square in the middle to scale every way, about the middle of the selection "
            "(Alt: about the anchor point; Ctrl: steps of 5 %); type a factor "
            "(1.5, 150%) or a size with its unit.\n"
            "Rotate: drag a coloured ring to turn the selection around that axis "
            "(hold Ctrl to snap to 15 degrees).\n"
            "Both are shown by default; pick one to keep the view clear."))
        self.handles.currentIndexChanged.connect(lambda _i: self.app.viewport.update())
        hrow.addWidget(self.handles, 1)
        lay.addLayout(hrow)
        prow2 = QHBoxLayout()
        for text, tip, mode in (
                ("Centre on origin", "Move the whole piece so that the middle of its bounding "
                 "box sits on the origin.", "centre"),
                ("Set on the ground", "Move the whole piece so that it is centred on the origin "
                 "sideways and lengthways, and rests on the ground plane (lowest point at Z = 0).",
                 "ground")):
            b = QPushButton(T(text))
            b.setToolTip(T(tip))
            b.clicked.connect(lambda _c=False, m=mode: self.to_origin(m))
            prow2.addWidget(b)
        lay.addLayout(prow2)
        self._skin = {}                      # uid -> (key, Skin): cache for picking on the skin

        main.addStretch(1)

        self._building = False
        self._apply_column()
        self.levels.setEnabled(not self.auto.isChecked())
        getattr(self, f"_btn_{self.tool}").setChecked(True)
        self._pick_tool(self.tool)
        self._built = True
        self.refresh()

    # ---- helpers ---------------------------------------------------------------------
    def _say(self, text: str) -> None:
        self.status.setText(text)
        flash = getattr(self.app.viewport, "flash_status", None)
        if callable(flash):
            flash(text, 3500)

    def _clear_sel(self) -> None:
        self.sel = None
        self.extra = []

    def _sels(self) -> list:
        """Everything selected: the Shift-picked items and the current one."""
        out = list(self.extra)
        if self.sel and self.sel not in out:
            out.append(self.sel)
        return out

    def _move_idx(self, cage):
        """The points the handles move: those of the selection, or, with nothing selected,
        the whole body. Returns ``(indices, whole)``."""
        sels = [x for x in self._sels() if subdiv_ops.valid(cage, x)]
        mp = getattr(self, "move_panel", None)
        forced = mp is not None and mp.whole.isChecked()
        if sels and not forced:
            return subdiv_ops.vertex_union(cage, sels), False
        return list(range(len(cage.verts))), True

    def selected_pieces(self) -> list:
        """The SubD pieces selected whole in the model (triple-click, a selection box)."""
        sel = getattr(self.app.viewport.scene, "selection", ()) or ()
        if not sel:
            return []
        return [g for g in self.app.scene.groups if g in sel and _state(g) is not None]

    def _multi(self) -> list:
        """Several pieces selected whole: the handles act on all of them."""
        if self._sels():
            return []
        pieces = self.selected_pieces()
        return pieces if len(pieces) >= 2 else []

    def _handle_idx(self, cage):
        """What the handles act on, or ``([], False)``: nothing selected in the cage and
        the piece not selected whole in the model leaves the view clean, no handles."""
        idx, whole = self._move_idx(cage)
        if not whole:
            return idx, whole
        mp = getattr(self, "move_panel", None)
        if mp is not None and mp.whole.isChecked():
            return idx, whole
        g = self.active_group()
        sel = getattr(self.app.viewport.scene, "selection", ()) or ()
        if g is not None and g in sel:
            return idx, whole
        return [], whole

    # ---- the handle's own place and orientation (guides in the view) -------------------
    _anchor = None                   # (key, point): where the handles sit, set with a guide
    _orient = None                   # (key, {axis: unit vector}): their axes, set with a guide

    def _hkey(self):
        return (self.active_uid, tuple(sorted(map(tuple, self._sels()))))

    @staticmethod
    def _curve_key(cs):
        """The key the guides keep their place / orientation under for sketch curves."""
        return ("curves", tuple(sorted(c["id"] for c in cs)))

    def _guide_key(self):
        """Whose handle the guides act on: the chosen sketch curves when their handle
        shows, else the selection on the piece."""
        info = self._curve_set()
        if info is not None:
            return self._curve_key(info[0])
        return self._hkey()

    def frame(self) -> dict:
        """The three handle axes: the world's, or those set with Orient."""
        o = self._orient
        if o is not None and o[0] == self._guide_key():
            return o[1]
        return AXIS_VEC

    def guide_centre(self):
        """Where the handle the guides act on sits (curves or piece), or None."""
        h = self._curve_handles()
        if h is not None:
            return tuple(float(x) for x in h["c"])
        g = self.active_group()
        if g is None:
            return None
        cage = _state(g)[0]
        idx, _w = self._handle_idx(cage)
        return self.handle_centre(cage, idx) if idx else None

    def handle_centre(self, cage, idx):
        """Where the handles sit: the point set with Place, or the middle of the selection."""
        a = self._anchor
        if a is not None and a[0] == self._hkey():
            return tuple(float(x) for x in a[1])
        multi = self._multi()
        if multi and self.active_group() in multi:            # the middle of all the pieces
            pts = [p for g in multi for p in _state(g)[0].verts]
            return tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
        pts = [cage.verts[i] for i in idx]
        return tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))

    def set_anchor(self, point) -> None:
        self._anchor = None if point is None else (self._guide_key(),
                                                   tuple(float(x) for x in point))
        self.app.viewport.update()

    def set_orient(self, frame) -> None:
        self._orient = None if frame is None else (self._guide_key(), frame)
        self.app.viewport.update()

    def active_group(self):
        for g in self.app.scene.groups:
            if g.uid == self.active_uid and _state(g) is not None:
                return g
        return None

    def _sync(self) -> None:
        spec = subdiv_ops.SPECS[self.tool]
        self.hint.setText(f"<b>{T(spec.label)}</b> — {self._tip(spec)}")
        has_value = bool(spec.value_label)
        self.value_label.setText(T(spec.value_label) if spec.value_label else "")
        self.value_label.setVisible(has_value)
        self.value.setVisible(has_value)
        self.axis.setVisible(spec.axis)
        self.side.setVisible(self.tool == "shell")
        self.cut.setVisible(self.tool == "divide")
        self.ends.setVisible(self.tool in ("loft", "sweep"))
        self.twist.setVisible(self.tool == "loft")
        for w in (self.br_rings, self.br_size, self.br_curve):
            w.setVisible(self.tool == "bridge")
        self.extr_sep.setVisible(self.tool == "grow_face")
        subdiv_ops._DRILL.update(rings=int(self.br_rings.value()),
                                 size=self.br_size.value() / 100.0,
                                 curved=self.br_curve.isChecked())
        if not self.full_box.isChecked():                # simple column: the tools ask in a box
            for w in (self.value_label, self.value, self.axis, self.side, self.cut, self.ends,
                      self.twist, self.br_rings, self.br_size, self.br_curve, self.extr_sep):
                w.setVisible(False)
        suffix = T("  (waiting for the second opening)") if self.pending else ""
        self.selection_label.setText(subdiv_ops.describe_many(self._sels()) + suffix
                                     + self._loose_note())
        self._refresh_auto_ghost()

    PREVIEW_TOOLS = ("loft", "sweep", "revolve")
    _auto_ghost = None

    def _refresh_auto_ghost(self) -> None:
        """Loft, Sweep and Revolve show what they would make as soon as what they need is
        selected, before Apply, so you see at once whether it works."""
        ghost = None
        if not getattr(self, "_built", False):                  # the panel is still being made
            return
        if self.tool in self.PREVIEW_TOOLS and self._box_dlg is None and self._live is None:
            try:
                _g, cg, _lv, _ln, _res = self._compute()
                verts, faces = cg.smooth(1 if len(cg.faces) > 150 else 2)
                ghost = (verts, {(min(f[i], f[(i + 1) % len(f)]), max(f[i], f[(i + 1) % len(f)]))
                                 for f in faces for i in range(len(f))})
            except Exception:                                    # noqa: BLE001
                ghost = None
        if ghost is not None or self._auto_ghost is not None:
            self._auto_ghost = ghost
            self.app.viewport.update()

    def editing_shown(self) -> bool:
        """Something of the SubD editing is on screen: picked items, handles, a sketch tool."""
        sk = getattr(self, "sketch_panel", None)
        if self._sels() or (sk is not None and (sk.active or sk.sel is not None or sk.picked)):
            return True
        g = self.active_group()
        sel = getattr(self.app.viewport.scene, "selection", None) or ()
        return g is not None and g in sel

    def leave_editing(self) -> bool:
        """Esc with nothing else to cancel: drop what SubD shows (picked faces, handles,
        a sketch tool) and give the plain Select arrow back."""
        if not self.editing_shown():
            return False
        sk = getattr(self, "sketch_panel", None)
        if sk is not None and sk.active:
            if getattr(sk, "pts", None) and hasattr(sk, "finish"):
                sk.finish()
            if sk.active:
                sk.choose(sk.tool)
        if sk is not None and (sk.sel is not None or sk.picked):   # the chosen curves too
            sk._select(None)
        self.pending = None
        self._tag = None
        self._clear_sel()
        vp = self.app.viewport
        try:
            vp.clear_extension_pick()
        except Exception:                                    # noqa: BLE001
            pass
        try:
            vp.scene.select([])
        except Exception:                                    # noqa: BLE001
            pass
        self._ready_to_pick()                                 # IngeTrazo's Select
        self.clear_hover()
        self._sync()
        vp.update()
        return True

    def cancel_tool(self) -> bool:
        """Esc: leave the tool and make nothing (back to Edit cage, nothing selected)."""
        busy = (self.tool != "edit" or self.pending is not None or self._auto_ghost is not None
                or self._bridge_first is not None)
        if not busy:
            return False
        self.pending = None
        self._bridge_first = None
        self._auto_ghost = None
        if self.tool != "edit":
            btn = getattr(self, "_btn_edit", None)
            if btn is not None:
                btn.setChecked(True)
            self._pick_tool("edit")
        self._clear_sel()
        vp = self.app.viewport
        vp.clear_extension_pick()
        try:
            vp.scene.select([])
        except Exception:                                        # noqa: BLE001
            pass
        self._tag = None                          # the value box of the last drag goes too
        self._say(T("Cancelled — nothing made"))
        vp.update()
        return True

    def _loose_note(self) -> str:
        """What plain drawing Loft / Sweep / Revolve will use (so you see it was seen)."""
        if self.tool not in ("loft", "sweep", "revolve"):
            return ""
        try:
            loops, segments = self._loose()
        except Exception:                                    # noqa: BLE001
            return ""
        if not loops and not segments:
            return ""
        return "  |  " + T("Drawing: {f} face(s), {l} line(s)", f=len(loops), l=len(segments))

    def _unit_name(self) -> str:
        """The unit the value box shows, in words (the help texts use it)."""
        word = {"m": "metres", "cm": "centimetres", "mm": "millimetres", "ft": "feet"}.get(
            self._unit, "inches" if self._unit in _SUFFIX else "metres")
        return T(word)

    def _tip(self, spec) -> str:
        """A tool's help text, in the panel's language and the document's unit."""
        return T(spec.tip, unit=self._unit_name()) if "{unit}" in spec.tip else T(spec.tip)
        self.apply_btn.setEnabled(True)
        self.app.viewport.update()

    # ---- tool choice -----------------------------------------------------------------
    def _decimals(self) -> int:
        try:
            return max(0, min(4, int(units.model_precision())))
        except Exception:                                    # noqa: BLE001
            return 2

    def _configure_value(self, metres: float | None = None) -> None:
        """Set the value box for the current tool, in the document's unit."""
        spec = subdiv_ops.SPECS[self.tool]
        if not spec.value_label:
            return
        sc = self._scale if spec.length else 1.0
        self.value.blockSignals(True)
        self.value.setDecimals(self._decimals() if spec.length
                               else (0 if spec.step >= 1 else 2))
        self.value.setRange(spec.lo / sc, spec.hi / sc)
        self.value.setSingleStep(spec.step / sc)
        self.value.setSuffix(_SUFFIX.get(self._unit, " m") if spec.length else "")
        self.value.setValue((spec.default if metres is None else metres) / sc)
        self.value.blockSignals(False)
        if self.tool == "crease" and metres is None:
            self._crease_auto = None
            self._follow_levels()

    def _follow_levels(self) -> None:
        """Crease starts at the smoothing level, so the edge stays crisp unless the
        user picks a smaller value (which is then left alone)."""
        if self.tool != "crease" or not hasattr(self, "levels"):
            return
        lv = float(self.levels.value())
        if self._crease_auto is None or float(self.value.value()) == self._crease_auto:
            self.value.blockSignals(True)
            self.value.setValue(lv)
            self.value.blockSignals(False)
            self._crease_auto = lv

    def _metres(self) -> float:
        """The value box, converted to metres (lengths) or as is (factors)."""
        spec = subdiv_ops.SPECS[self.tool]
        v = float(self.value.value())
        return v * self._scale if spec.length else v

    def _soft(self) -> float:
        """The soft-selection radius in metres (0 when the box is unticked)."""
        if not self.soft_box.isChecked():
            return 0.0
        return float(self.soft_radius.value()) * self._scale

    def _refresh_tips(self) -> None:
        """Tool tips follow the document's unit (the hint line is set by _sync)."""
        for b, spec in zip(self.buttons.buttons(), subdiv_ops.TOOL_SPECS):
            b.setToolTip(f"{T(spec.label)} — {self._tip(spec)}")

    def _units_refresh(self) -> None:
        """Follow the document's unit (mm, cm, in…): the model itself is metres."""
        try:
            unit, scale = units.model_unit(), float(units.bare_number_scale())
        except Exception:                                    # noqa: BLE001
            unit, scale = "m", 1.0
        if unit != self._unit or abs(scale - self._scale) > 1e-12:
            keep = self._metres() if self._unit is not None else None
            soft_m = float(self.soft_radius.value()) * self._scale if self._unit is not None else 0.5
            self._unit, self._scale = unit, scale
            if getattr(self, "move_panel", None) is not None:
                self.move_panel.units()
            self._configure_value(keep)
            self.soft_radius.blockSignals(True)          # the soft radius is a length too
            self.soft_radius.setDecimals(self._decimals())
            self.soft_radius.setRange(0.0001 / scale, 1000.0 / scale)
            self.soft_radius.setSingleStep(0.05 / scale)
            self.soft_radius.setSuffix(_SUFFIX.get(unit, " m"))
            self.soft_radius.setValue(soft_m / scale)
            self.soft_radius.blockSignals(False)
            if not self._building:              # the help text names the unit
                self._refresh_tips()
                self._sync()

    def _pick_tool(self, key: str) -> None:
        if key != self.tool:
            self.pending = None
            self._bridge_first = None
        self.tool = key
        if key == "slice" and self.axis.currentData() not in AXIS_VEC:
            self.axis.setCurrentIndex(self.axis.findData("z"))     # so the plane shows at once
        self._units_refresh()
        self._configure_value()
        self._sync()

    # ---- plain drawing (faces and lines outside any SubD group) as input --------------------
    @staticmethod
    def _xyz_of(v):
        return (float(v.x()), float(v.y()), float(v.z()))

    def _loose(self):
        """``(loops, segments)`` of the plain faces and lines selected in the model:
        each face as its corner points, each line as two points."""
        loops, segments = [], []
        for it in list(self.app.scene.selection):
            if hasattr(it, "mesh") or hasattr(it, "groups"):
                continue                                  # a group, not drawing
            try:
                if hasattr(it, "vertices"):
                    loops.append([self._xyz_of(v) for v in it.vertices])
                elif hasattr(it, "a") and hasattr(it, "b"):
                    segments.append((self._xyz_of(it.a), self._xyz_of(it.b)))
            except Exception:                                    # noqa: BLE001
                continue
        return loops, segments

    def _loose_for_tool(self):
        """For Loft and Sweep: the plain drawing to use, or None when the SubD
        selection is already enough (or there is no usable drawing)."""
        if self.tool not in ("loft", "sweep", "revolve"):
            return None
        sels = self._sels()
        if self.tool == "revolve":
            if sels and sels[0][0] == "f":
                return None
            loops, segments = self._loose()
            return (loops, segments) if (loops or segments) else None
        nf = sum(1 for x in sels if x and x[0] == "f")
        ne = sum(1 for x in sels if x and x[0] == "e")
        if self.tool == "loft" and nf >= 2:
            return None
        if self.tool == "sweep" and nf == 1 and ne >= 1:
            return None
        loops, segments = self._loose()
        if self.tool == "loft":
            return (loops, []) if nf + len(loops) >= 2 else None
        if (nf + len(loops)) >= 1 and (segments or ne):
            return loops, segments
        return None

    # ---- right-click menu ---------------------------------------------------------------
    # what the Move tool's handles already do (arrows and typed value, yellow Pull arrow,
    # Ctrl to extrude, scale squares) and Delete / Close the volume: no icon of their own
    HIDDEN_TOOLS = frozenset({"edit", "grow_face", "grow_edge", "delete_face", "close",
                              "stretch"})
    MENU_TOOLS = {
        "v": ("crease", "merge", "dissolve"),
        "e": ("crease", "offset_edge", "squeeze", "divide", "loops", "delete_loop",
              "bevel", "slide", "loft", "sweep", "bridge", "merge", "dissolve"),
        "f": ("inset_face", "divide", "shell", "revolve", "bridge", "merge"),
    }

    def context_event(self, ev) -> bool:
        """Right-click on the SubD piece: our own menu, with only the SubD tools (the
        model's usual menu stays for everything else, or when this is switched off)."""
        if time.monotonic() < self._no_menu_until:
            return True                   # the right-click that just validated an adjustment
        if not self.menu_only.isChecked():
            return False
        x, y = float(ev.pos().x()), float(ev.pos().y())
        before = self.active_uid
        if self.pick_item(None, x, y) is None:
            if self._activate_under(x, y):       # another SubD piece: it becomes the active one
                self._bool_other = before         # the one it can be combined with
                self.refresh()
            elif not self._on_subd(x, y):        # not on a SubD body at all: the model's menu
                return False
        if self.active_group() is None:
            return False
        from PySide6.QtWidgets import QMenu
        menu = QMenu(self.app.viewport)
        self.context_menu(menu, [], (x, y))
        if not menu.actions():
            return False
        menu.exec(ev.globalPos())
        return True

    def extract_curves(self) -> None:
        """The selected edges (or the outline of the selected faces) as sketch curves,
        lying on the smooth surface: one curve per chain of edges, closed for a loop."""
        g = self.active_group()
        if g is None:
            return
        cage, levels, _lines = _state(g)
        sels = self._sels()
        edges = {ekey(x[1], x[2]) for x in sels if x and x[0] == "e"}
        faces = [x[1] for x in sels if x and x[0] == "f"]
        if faces:                                   # faces: their outline
            fs = set(faces)
            ef = cage.edge_faces()
            for fi in fs:
                f = cage.faces[fi]
                for i in range(len(f)):
                    k = ekey(f[i], f[(i + 1) % len(f)])
                    if sum(1 for x in ef.get(k, ()) if x in fs) == 1:
                        edges.add(k)
        if not edges:
            self._say(T("Select edges (double-click: a loop) or faces first"))
            return
        made = self._curves_of_edges(cage, levels, edges)
        self._add_sketch_curves(made, T("{n} sketch curves taken from the piece (chosen)",
                                        n=len(made)))
        self._clear_sel()

    def _add_sketch_curves(self, made, message) -> None:
        """Put ready curves (dicts, any ids) in the sketch, chosen, with ids of their own."""
        if not made:
            return
        from . import sketch as _sketch
        sk = self.sketch_panel
        out, pairs = [], []
        for c in made:
            c = json.loads(json.dumps(c))
            old_id = c.get("id")
            c["id"] = _sketch.next_id(sk.curves + out)
            c.pop("hidden", None)
            out.append(c)
            if old_id is not None:
                pairs.append((old_id, c))
        sk.curves = list(sk.curves) + out
        sk.mirror_copies(pairs)                  # copies of symmetric curves stay so
        sk.picked = [c["id"] for c in out]
        sk.sel = out[-1]["id"]
        sk.sel_pt = None
        sk._fill_list()
        sk._save()
        self._say(message)
        self.app.viewport.update()

    def _curves_of_edges(self, cage, levels, edges) -> list:
        """Sketch curves (dicts) along cage edges on the smooth surface: one per chain."""
        lv = max(1, min(3, int(levels)))
        if len(cage.faces) * 4 ** lv > 400000:
            lv = max(1, lv - 1)
        skin = subdiv_ops.build_skin(cage, lv)
        chains = _edge_chains(edges)
        sk = self.sketch_panel
        from . import sketch as _sketch
        made = []
        for vs, closed in chains:
            pts = []
            for a, b in zip(vs, vs[1:]):
                ch = skin.curves.get(ekey(a, b))
                if not ch:
                    continue
                ch = list(ch) if ch[0] == a else list(reversed(ch))
                pts += ch if not pts else ch[1:]
            if closed and len(pts) > 2 and pts[0] == pts[-1]:
                pts = pts[:-1]
            if len(pts) < 2:
                continue
            cid = _sketch.next_id(sk.curves + made)
            W = [list(map(float, skin.verts[i])) for i in pts]
            view = _sketch.view_of_points(W, "top")           # the plane it is flattest across
            off = float(np.mean(np.asarray(W)[:, _sketch.plane_axes(view)[2]]))
            c = _sketch.new_curve(cid, "poly", view, off, W, closed,
                                  name=f'{T("SubD curve")} {cid}')
            c["skin"] = {"how": {"dir": [0.0, 0.0, -1.0]}}
            made.append(c)
        return made

    _curve_clip = None
    _last_copy = None

    def copy_curves(self) -> bool:
        """Ctrl+C: the selected SubD edges as curves, or the chosen sketch curves."""
        g = self.active_group()
        sels = self._sels()
        edges = {ekey(x[1], x[2]) for x in sels if x and x[0] == "e"}
        if g is not None and edges:
            cage, levels, _l = _state(g)
            made = self._curves_of_edges(cage, levels, edges)
            what = T("Copied {n} curves of the piece: Ctrl+V pastes them as sketch curves",
                     n=len(made))
        else:
            sk = self.sketch_panel
            made = [json.loads(json.dumps(c)) for c in sk._chosen()]
            what = T("Copied {n} sketch curves: Ctrl+V pastes a copy", n=len(made))
        if not made:
            return False
        self._curve_clip = made
        self._last_copy = "curves"
        self._clip_owner = True
        self._say(what)
        return True

    def paste_curves(self) -> bool:
        if not self._curve_clip:
            return False
        self._add_sketch_curves(self._curve_clip, T("Pasted {n} sketch curves (chosen)",
                                                   n=len(self._curve_clip)))
        self._clear_sel()
        return True

    def _on_subd(self, x, y) -> bool:
        """Is a SubD body (any of its parts: tiles, the rest of a work zone) under the
        pixel? Then the right-click gives the SubD menu even off the active piece's items."""
        sk = getattr(self, "sketch_panel", None)
        try:
            return sk is not None and sk._skin_at_pixel(x, y) is not None
        except Exception:                                        # noqa: BLE001
            return False

    def _set_levels(self, n) -> None:
        """Smoothing from the right-click menu: 0 to 4, or Auto."""
        if n is None:
            self.auto.setChecked(True)
        else:
            self.auto.setChecked(False)
            self.levels.setValue(int(n))
        self.update_look()

    def context_menu(self, menu, _selection, where=None) -> None:
        """Right-click on a point, edge or face of the active SubD piece (on the cage or
        on the skin): the tools that suit it. A tool that takes a value asks for it
        in a small box at the cursor, so the panel is not needed."""
        vp = self.app.viewport
        try:
            self.sketch_panel.add_to_menu(menu)
        except Exception:                                       # noqa: BLE001
            log.exception("sketch menu")
        where = where or getattr(vp, "_context_pixel", None)
        if where is None:
            return
        self._menu_pos = vp.mapToGlobal(QPoint(int(where[0]), int(where[1])))
        g = self.active_group()
        hit = self.pick_item(None, float(where[0]), float(where[1])) if g is not None else None
        if hit is not None and hit not in self._sels():
            self.on_select(hit)
            vp.update()
        sels = self._sels()
        keys = []
        if hit is not None or sels:
            kind = (hit or sels[0])[0]
            keys = list(self.MENU_TOOLS.get(kind, ()))
        loops, segments = self._loose()
        if (loops or segments) and "revolve" not in keys:
            keys.append("revolve")
        if len(loops) >= 2 and "loft" not in keys:
            keys.append("loft")
        if (loops or sels) and segments and "sweep" not in keys:
            keys.append("sweep")
        if not keys and not self._clip:
            return
        for key in keys:
            spec = subdiv_ops.SPECS[key]
            act = menu.addAction(_icon(spec.icon), T(spec.label) + ("…" if self._takes_input(key) else ""))
            act.setToolTip(self._tip(spec))
            act.triggered.connect(lambda _c=False, k=key: QTimer.singleShot(0, lambda: self._run_tool(k)))
        if g is not None:
            try:
                self._cut_menu(menu, g)
            except Exception:                                    # noqa: BLE001
                log.exception("cut menu")
        if g is not None:
            menu.addSeparator()
            menu.addAction(T("Select all faces"), self.select_all_faces)
        if g is not None and _state(g)[0].boundary_loops():
            menu.addAction(T("Close the volume"), self.close_volume)
        if g is not None and self._zone_info(g) is not None:
            menu.addAction(T("End the work zone"), self.end_zone)
        elif g is not None and sels:
            menu.addAction(T("Work on the selection"), self.start_zone)
        self._add_visibility(menu)
        if any(x and x[0] in "ef" for x in sels):
            menu.addAction(T("Extract the curves (sketch)"), self.extract_curves)
        if g is not None and ((g.ext or {}).get(subdiv_group.KEY) or {}).get("mirror"):
            menu.addAction(T("Lift the symmetry"), self.lift_piece_symmetry)
        if g is not None and _state(g) is not None:
            sym = _state(g)[0].sym
            if sym and sym.get("on") and subdiv_ops.unpaired(_state(g)[0], sym):
                menu.addAction(T("Make symmetric (keep this side)"),
                               lambda w=where: self.make_symmetric(w))
        if any(x and x[0] == "f" for x in sels):
            menu.addAction(T("Copy faces"), self.copy_faces)
        if self._clip:
            menu.addAction(T("Paste faces"), self.paste_faces)
        if g is not None:
            menu.addSeparator()
            a = menu.addAction(T("Symmetry"))
            a.setCheckable(True)
            a.setChecked(self.sym_box.isChecked())
            a.triggered.connect(lambda _c=False: self.sym_box.toggle())
            a = menu.addAction(T("Soft"))
            a.setCheckable(True)
            a.setChecked(self.soft_box.isChecked())
            a.triggered.connect(lambda _c=False: self.soft_box.toggle())
            sm = menu.addMenu(T("Smoothing"))
            cur = _state(g)[1]
            for n in range(5):
                a = sm.addAction(str(n))
                a.setCheckable(True)
                a.setChecked(not self.auto.isChecked() and cur == n)
                a.triggered.connect(lambda _c=False, k=n: QTimer.singleShot(0, lambda: self._set_levels(k)))
            a = sm.addAction(T("Auto"))
            a.setCheckable(True)
            a.setChecked(self.auto.isChecked())
            a.triggered.connect(lambda _c=False: QTimer.singleShot(0, lambda: self._set_levels(None)))
            act = menu.addAction(T("Hide cage") if self.show_cage.isChecked() else T("Show cage"))
            act.triggered.connect(lambda _c=False: self.show_cage.toggle())

    def _takes_input(self, key: str) -> bool:
        """Does the tool ask for a value or a choice (so the menu entry opens the box)?"""
        spec = subdiv_ops.SPECS[key]
        if spec.value_label or spec.axis:
            return True
        return key in ("shell", "divide", "loft", "sweep")

    def _run_tool(self, key: str) -> None:
        self._pick_tool(key)
        btn = getattr(self, f"_btn_{key}", None)
        if btn is not None:
            btn.setChecked(True)
        spec = subdiv_ops.SPECS[key]
        if self.live_box.isChecked() and key in self.LIVE_TOOLS and self._start_live(key):
            return
        if spec.value_label and key in self._last_value:      # the value last typed for it
            self.value.setValue(self._last_value[key])
        if spec.value_label or self._tool_combo() is not None:
            self._ask_value(spec, then=self.apply)
            return
        self.apply()

    def _tool_combo(self):
        """The panel's choice that goes with the current tool (wall side, cut style,
        ends, direction), or None."""
        if self.tool == "shell":
            return self.side
        if self.tool == "divide":
            return self.cut
        if self.tool in ("loft", "sweep"):
            return self.ends
        return self.axis if subdiv_ops.SPECS[self.tool].axis else None

    _box_dlg = None
    _box_pos = None

    def _ask_value(self, spec, then=None) -> None:
        """A small window with everything the tool asks for: its value and its choice
        (direction, wall side, cut style, ends), with a live preview. Drag it anywhere
        with the mouse; it stays open while you turn the view. Enter or Apply runs
        ``then``; Esc cancels and the panel keeps its values."""
        from PySide6.QtWidgets import QDialog
        if self._box_dlg is not None:
            self._box_dlg.close()
        label = T(subdiv_ops.SPECS[self.tool].label)

        class _Box(QDialog):
            def event(self, ev):                                  # noqa: N802
                if ev.type() == QEvent.ShortcutOverride and ev.key() in (
                        Qt.Key_Escape, Qt.Key_Return, Qt.Key_Enter):
                    ev.accept()                  # the model's own shortcuts must not take these
                    return True
                return super().event(ev)

            def keyPressEvent(self, ev):                          # noqa: N802
                if ev.key() in (Qt.Key_Return, Qt.Key_Enter):
                    self.accept()
                elif ev.key() == Qt.Key_Escape:
                    self.reject()
                else:
                    super().keyPressEvent(ev)

            def mousePressEvent(self, ev):                        # noqa: N802
                if ev.button() == Qt.LeftButton:
                    self._grab = ev.globalPosition().toPoint() - self.frameGeometry().topLeft()
                    handle = self.windowHandle()
                    try:                         # the system moves the window: smooth, no lag
                        if handle is not None and handle.startSystemMove():
                            self._grab = None
                    except Exception:                                # noqa: BLE001
                        pass

            def mouseMoveEvent(self, ev):                         # noqa: N802
                if ev.buttons() & Qt.LeftButton and getattr(self, "_grab", None) is not None:
                    self.move(ev.globalPosition().toPoint() - self._grab)

            def mouseReleaseEvent(self, ev):                      # noqa: N802
                self._grab = None

        dlg = _Box(self.app.viewport.window(), Qt.Tool | Qt.FramelessWindowHint)
        dlg.setAttribute(Qt.WA_DeleteOnClose)
        dlg.setCursor(Qt.SizeAllCursor)
        dlg.setStyleSheet("QDialog { border: 1px solid #888; }")
        col = QVBoxLayout(dlg)
        col.setContentsMargins(10, 8, 10, 8)
        grip = QLabel(f"<b>{label}</b>   ⠿⠿⠿")
        grip.setStyleSheet("background: #e4e4e4; padding: 4px 6px;")
        col.addWidget(grip)
        box = None
        if spec.value_label:
            row = QHBoxLayout()
            row.addWidget(QLabel(T(spec.value_label)))
            box = QDoubleSpinBox()
            box.setCursor(Qt.ArrowCursor)
            box.setDecimals(self.value.decimals())
            box.setRange(self.value.minimum(), self.value.maximum())
            box.setSingleStep(self.value.singleStep())
            box.setSuffix(self.value.suffix())
            box.setValue(self.value.value())
            box.setMinimumWidth(110)
            box.setKeyboardTracking(False)
            row.addWidget(box, 1)
            col.addLayout(row)
        src = self._tool_combo()
        combo = None
        if src is not None:
            combo = QComboBox()
            combo.setCursor(Qt.ArrowCursor)
            for i in range(src.count()):
                combo.addItem(src.itemText(i), src.itemData(i))
            combo.setCurrentIndex(src.currentIndex())
            col.addWidget(combo)
        twist = None
        if self.tool == "loft":
            row = QHBoxLayout()
            row.addWidget(QLabel(T("Twist")))
            twist = QDoubleSpinBox()
            twist.setCursor(Qt.ArrowCursor)
            twist.setDecimals(0)
            twist.setRange(-360.0, 360.0)
            twist.setSingleStep(15.0)
            twist.setSuffix(" °")
            twist.setValue(self.twist.value())
            twist.setKeyboardTracking(False)
            row.addWidget(twist, 1)
            col.addLayout(row)
        radius = None
        if self.tool == "edit" and self.soft_box.isChecked():
            row = QHBoxLayout()
            row.addWidget(QLabel(T("Soft")))
            radius = QDoubleSpinBox()
            radius.setCursor(Qt.ArrowCursor)
            radius.setDecimals(self.soft_radius.decimals())
            radius.setRange(self.soft_radius.minimum(), self.soft_radius.maximum())
            radius.setSuffix(self.soft_radius.suffix())
            radius.setValue(self.soft_radius.value())
            row.addWidget(radius, 1)
            col.addLayout(row)
        hint = QHBoxLayout()
        hint.addWidget(QLabel(T("Enter applies, Esc cancels")), 1)
        ok = QPushButton(T("Apply"))
        ok.setCursor(Qt.ArrowCursor)
        ok.clicked.connect(dlg.accept)
        hint.addWidget(ok)
        col.addLayout(hint)
        saved = (self.value.value(), src.currentIndex() if src is not None else None,
                 self.twist.value())

        def preview(*_a):
            """Show the result for what the window holds, while it is still open."""
            self.value.blockSignals(True)
            if box is not None:
                self.value.setValue(box.value())
            self.value.blockSignals(False)
            if twist is not None:
                self.twist.blockSignals(True)
                self.twist.setValue(twist.value())
                self.twist.blockSignals(False)
            if combo is not None:
                src.blockSignals(True)
                src.setCurrentIndex(combo.currentIndex())
                src.blockSignals(False)
            try:
                _g, cg, _lv, _ln, _res = self._compute()
                verts, faces = cg.smooth(1 if len(cg.faces) > 150 else 2)
                self._box_ghost = (verts, {(min(f[i], f[(i + 1) % len(f)]), max(f[i], f[(i + 1) % len(f)]))
                                           for f in faces for i in range(len(f))})
            except ValueError:
                self._box_ghost = None
            self.app.viewport.update()
        if box is not None:
            box.valueChanged.connect(preview)
        if combo is not None:
            combo.currentIndexChanged.connect(preview)
        if twist is not None:
            twist.valueChanged.connect(preview)

        def done(accepted: bool):
            self._box_pos = dlg.pos()
            self._box_dlg = None
            self._box_ghost = None
            self.app.viewport.update()
            if not accepted:
                self.value.blockSignals(True)
                self.value.setValue(saved[0])
                self.value.blockSignals(False)
                if src is not None and saved[1] is not None:
                    src.setCurrentIndex(saved[1])
                self.twist.setValue(saved[2])
                return
            if box is not None:
                box.interpretText()
                self.value.setValue(box.value())
                self._last_value[self.tool] = box.value()
            if combo is not None:
                src.setCurrentIndex(combo.currentIndex())
            if radius is not None:
                radius.interpretText()
                self.soft_radius.setValue(radius.value())
            if twist is not None:
                twist.interpretText()
                self.twist.setValue(twist.value())
            if then is not None:
                QTimer.singleShot(0, then)
        dlg.accepted.connect(lambda: done(True))
        dlg.rejected.connect(lambda: done(False))
        self._box_dlg = dlg
        for lab in dlg.findChildren(QLabel):            # grab the box by any text, not just the title
            lab.setAttribute(Qt.WA_TransparentForMouseEvents)
        dlg.move(self._box_pos or getattr(self, "_menu_pos", dlg.pos()) + QPoint(24, 24))
        dlg.show()
        dlg.raise_()
        dlg.activateWindow()
        first = box or combo
        QTimer.singleShot(0, lambda: (first.setFocus(), box.selectAll() if box else None))
        QTimer.singleShot(0, preview)

    # ---- live adjustment: move the mouse, see the result, click ------------------------
    LIVE_TOOLS = ("edit", "crease", "grow_face", "grow_edge", "stretch", "inset_face",
                  "offset_edge", "squeeze", "shell", "bevel", "slice", "slide", "merge")
    _live = None
    _no_menu_until = 0.0
    _box_ghost = None

    def _live_value(self, spec, v0: float, d_px: float, mods) -> float:
        """The value for a mouse travel of ``d_px`` pixels (right or up = more)."""
        if mods & Qt.ShiftModifier:
            d_px /= 5.0                                        # fine
        key = spec.key
        if spec.length:
            v = v0 + self._world_len(self._live["centre"], 1.0) * d_px
        elif key in ("stretch", "squeeze"):
            v = v0 * math.exp(d_px / 150.0)
        elif key == "crease":
            v = v0 + d_px / 25.0 * spec.step
        else:
            v = v0 + d_px / 6.0 * spec.step
        v = min(spec.hi, max(spec.lo, v))
        if mods & Qt.ControlModifier and spec.step > 0 and key != "grow_face":
            v = round(v / spec.step) * spec.step         # (Ctrl means "extrude" on Grow F)
        return v

    def _live_refresh(self) -> None:
        if self._live is not None:
            self._live_preview(self._live["v"])

    def _start_live(self, key: str) -> bool:
        spec = subdiv_ops.SPECS[key]
        g = self.active_group()
        sels = self._sels()
        if g is None or not sels:
            return False
        cage = _state(g)[0]
        idx = subdiv_ops.vertex_union(cage, [x for x in sels if subdiv_ops.valid(cage, x)])
        if not idx:
            return False
        pts = [cage.verts[i] for i in idx]
        centre = tuple(sum(p[k] for p in pts) / len(pts) for k in range(3))
        v0 = 0.0 if key == "slide" else self._last_value.get(key, spec.default)
        vp = self.app.viewport
        self._live = {"key": key, "spec": spec, "v0": v0, "v": v0, "centre": centre,
                      "start": None, "pos": None, "ghost": None, "err": None,
                      "track": vp.hasMouseTracking()}
        vp.setMouseTracking(True)
        self._live_preview(v0)
        self._say(T("Move the mouse to set the value. Click to apply, Enter for an exact value, Esc to cancel"))
        vp.update()
        return True

    def _live_preview(self, v: float) -> None:
        live = self._live
        spec = live["spec"]
        sc = self._scale if spec.length else 1.0
        self.value.blockSignals(True)
        self.value.setValue(v / sc)
        self.value.blockSignals(False)
        live["v"] = v
        try:
            _g, cage, _lv, _ln, _res = self._compute()
            live["preview"] = cage                       # (the zebra stripes follow it)
            verts, faces = cage.smooth(1 if len(cage.faces) > 150 else 2)
            live["ghost"] = (verts, {(min(f[i], f[(i + 1) % len(f)]), max(f[i], f[(i + 1) % len(f)]))
                                     for f in faces for i in range(len(f))})
            live["err"] = None
        except ValueError as exc:
            live["ghost"] = None
            live["err"] = str(exc)

    def live_move(self, ev) -> bool:
        live = self._live
        pos = ev.position()
        live["pos"] = (pos.x(), pos.y())
        if live["start"] is None:
            live["start"] = live["pos"]
        d = (pos.x() - live["start"][0]) - (pos.y() - live["start"][1])
        self._live_preview(self._live_value(live["spec"], live["v0"], d, ev.modifiers()))
        self.app.viewport.update()
        return True

    def _end_live(self) -> None:
        live, self._live = self._live, None
        if live is not None:
            self.app.viewport.setMouseTracking(live["track"])
        self.app.viewport.update()

    def live_confirm(self, right: bool = False) -> bool:
        if right:
            self._no_menu_until = time.monotonic() + 0.6
        live = self._live
        if live is None:
            return False
        if live["err"]:
            self._say(live["err"])
            self._end_live()
            return True
        key, v = live["key"], live["v"]
        self._end_live()
        sc = self._scale if live["spec"].length else 1.0
        self._last_value[key] = v
        self.value.setValue(v / sc)
        self._swallow = True
        self.apply()
        return True

    def live_cancel(self) -> bool:
        if self._live is None:
            return False
        self._end_live()
        self._configure_value()
        self._say(T("Cancelled"))
        return True

    def live_exact(self) -> bool:
        """Enter while adjusting: type the exact value in the small box."""
        live = self._live
        if live is None:
            return False
        spec = live["spec"]
        self._end_live()
        self._last_value[live["key"]] = live["v"]
        sc = self._scale if spec.length else 1.0
        self.value.setValue(live["v"] / sc)
        self._ask_value(spec, then=self.apply)
        return True

    def live_key(self, key) -> bool:
        """X, Y, Z while adjusting set the direction."""
        names = {Qt.Key_X: "x", Qt.Key_Y: "y", Qt.Key_Z: "z", Qt.Key_A: "auto"}
        live = self._live
        if key not in names or not live["spec"].axis or self._tool_combo() is not self.axis:
            return False
        i = self.axis.findData(names[key])
        if i >= 0:
            self.axis.setCurrentIndex(i)
            pos = live["pos"]
            if live["start"] is not None and pos is not None:
                d = (pos[0] - live["start"][0]) - (pos[1] - live["start"][1])
                self._live_preview(self._live_value(live["spec"], live["v0"], d, Qt.NoModifier))
            self.app.viewport.update()
        return True

    def _draw_live(self, painter) -> None:
        if self._box_ghost is not None:
            self._draw_ghost(painter, self._box_ghost)
        elif self._auto_ghost is not None and self._live is None:
            self._draw_ghost(painter, self._auto_ghost)
        live = self._live
        if live is None:
            return
        if live["ghost"] is not None:
            self._draw_ghost(painter, live["ghost"])
        if live["pos"] is None:
            return
        spec = live["spec"]
        sc = self._scale if spec.length else 1.0
        v = live["v"] / sc
        suffix = _SUFFIX.get(self._unit, " m") if spec.length else ""
        dec = self._decimals() if spec.length else (0 if spec.step >= 1 else 2)
        text = f"{T(subdiv_ops.SPECS[live['key']].label)}   {v:.{dec}f}{suffix}"
        if live["err"]:
            text = live["err"]
        x, y = live["pos"]
        fm = painter.fontMetrics()
        w = fm.horizontalAdvance(text) + 16
        painter.setPen(QPen(QColor(30, 30, 30), 1.0))
        painter.setBrush(QBrush(QColor(255, 255, 255, 235)))
        painter.drawRoundedRect(x + 18, y + 14, w, 24, 5, 5)
        painter.drawText(int(x + 18), int(y + 14), int(w), 24, int(Qt.AlignCenter), text)

    # ---- copy / paste of cage faces ------------------------------------------------------
    _clip = None                       # a Cage holding the copied faces
    _last_value: dict = {}             # per tool, the value last typed in the right-click box
    _clip_owner = False                # True while our copy is the latest one

    def _has_face_sel(self) -> bool:
        return self.active_group() is not None and any(
            x and x[0] == "f" for x in self._sels())

    def _has_clip_focus(self) -> bool:
        return bool(self._clip_owner)

    def select_all_faces(self) -> None:
        g = self.active_group()
        if g is None:
            return
        n = len(_state(g)[0].faces)
        if n:
            self.sel = ("f", 0)
            self.extra = [("f", i) for i in range(1, n)]
            self._say(T("All {n} faces selected: Option + drag a move handle copies the piece", n=n)
                      if _host.on_mac() else
                      T("All {n} faces selected: Ctrl + drag a move handle copies the piece", n=n))
            self.app.viewport.update()

    def copy_faces(self) -> bool:
        g = self.active_group()
        faces = sorted({x[1] for x in self._sels() if x and x[0] == "f"})
        if g is None or not faces:
            return False
        cage = _state(g)[0]
        faces = [f for f in faces if f < len(cage.faces)]
        self._clip = cage.extract(faces)
        self._clip_owner = True
        self._say(T("Copied {n} faces: Ctrl+V pastes them as a new SubD piece", n=len(faces)))
        return True

    def paste_faces(self) -> bool:
        if not self._clip or not self._clip.faces:
            self._say(T("Nothing to paste: select SubD faces and press Ctrl+C first"))
            return False
        cage = self._clip.copy()
        self.pending = None
        self._commit(None, cage, int(self.levels.value()), self.lines.currentData())
        n = len(cage.faces)
        self.sel = ("f", 0)
        self.extra = [("f", i) for i in range(1, n)]
        self._say(T("Pasted {n} faces as a new SubD piece: move it with the handles", n=n))
        self.app.viewport.update()
        return True

    # ---- document / selection --------------------------------------------------------
    def watch_viewports(self) -> None:
        """Listen to the mouse and keys of every view. IngeTrazo opens each project in
        a tab with a view of its own (and a layout may show several views): a view
        made after start-up must be watched too, else the handles, Pull, the guides,
        the value box and the sketch tools stay deaf in that tab. Overlays and
        pickables are shared by the host; the event filter is not."""
        app = self.app
        win = getattr(app, "window", None)
        views = []
        for name in ("all_viewports", "shown_viewports"):
            fn = getattr(win, name, None)
            if callable(fn):
                try:
                    views += list(fn())
                except Exception:                                    # noqa: BLE001
                    pass
        views.append(app.viewport)
        seen = getattr(self, "_watched", None)
        if seen is None:
            import weakref
            seen = self._watched = weakref.WeakSet()
        for vp in views:
            if vp is None or vp in seen:
                continue
            vp.installEventFilter(self._filter)
            vp.setMouseTracking(True)               # so the item under the cursor can light up
            seen.add(vp)
        gd = getattr(self, "guides", None)          # the guides live in the view in front
        if gd is not None and gd.parentWidget() is not app.viewport:
            gd.setParent(app.viewport)
            gd.armed = None
            gd.hide()

    def refresh(self) -> None:
        """Called on every document change (edit, undo, New, Open, another tab)."""
        if getattr(self, "_filter", None) is not None:
            self.watch_viewports()
        self._units_refresh()
        rp = getattr(self, "ref_panel", None)
        if rp is not None:
            rp.units_changed()
            rp.load()
        sk = getattr(self, "sketch_panel", None)
        if sk is not None:
            sk.units_changed()
            sk.load()
        found = [g for g in self.app.scene.groups if _state(g) is not None]
        self.groups.blockSignals(True)
        self.groups.clear()
        for g in found:
            self.groups.addItem(g.name, g.uid)
        if found and self.active_uid not in [g.uid for g in found]:
            self.active_uid = found[-1].uid
            self.pending = None
        idx = self.groups.findData(self.active_uid)
        if idx >= 0:
            self.groups.setCurrentIndex(idx)
        self.groups.blockSignals(False)
        self.join_with.blockSignals(True)
        keep_join = self.join_with.currentData()
        self.join_with.clear()
        for other in found:
            if other.uid != self.active_uid:
                self.join_with.addItem(other.name, other.uid)
        j = self.join_with.findData(keep_join)
        if j >= 0:
            self.join_with.setCurrentIndex(j)
        self.join_with.blockSignals(False)
        self.convertible.blockSignals(True)
        keep = self.convertible.currentData()
        self.convertible.clear()
        for other in self.app.scene.groups:
            if _state(other) is None:
                kept = subdiv_group.read_kept(other)
                if kept is not None:
                    self.convertible.addItem(
                        f"{other.name} — " + T("cage kept ({n} faces)", n=len(kept[0].faces)),
                        other.uid)
                    continue
                if subdiv_group.part_owner(other) is not None:
                    continue                    # the rest of a work zone, a tile: not a model
                n = self._face_count(other)
                if n:
                    self.convertible.addItem(f"{other.name} ({n})", other.uid)
        smesh = getattr(self.app.scene, "mesh", None)
        nloose = len(getattr(smesh, "faces", ()) or ()) if smesh is not None else 0
        if nloose:
            self.convertible.addItem(T("Loose faces of the model ({n})", n=nloose), "__loose__")
        j = self.convertible.findData(keep)
        if j >= 0:
            self.convertible.setCurrentIndex(j)
        self.convertible.blockSignals(False)
        g = self.active_group()
        if g is None:
            self._clear_sel()
        elif self.sel is not None and not subdiv_ops.valid(_state(g)[0], self.sel):
            self._clear_sel()
        else:
            self.extra = [x for x in self.extra if subdiv_ops.valid(_state(g)[0], x)]
        if g is not None:
            _cage, levels, lines = _state(g)
            self.sym_box.blockSignals(True)
            self.sym_box.setChecked(bool(_cage.sym and _cage.sym["on"]))
            self.sym_box.blockSignals(False)
            self.levels.blockSignals(True)
            self.levels.setValue(levels)
            self.levels.blockSignals(False)
            self._follow_levels()
            i = self.lines.findData(lines)
            if i >= 0:
                self.lines.setCurrentIndex(i)
        self._sync()

    def _on_auto(self, on: bool) -> None:
        self.levels.setEnabled(not on)

    def _on_group_chosen(self, _i: int) -> None:
        if self._building:
            return
        self.active_uid = self.groups.currentData()
        self._clear_sel()
        self.pending = None
        self.refresh()

    def on_select(self, item) -> None:
        """The viewport tells us what the user clicked (None = let go)."""
        self.sel = item
        self.extra = []
        if self.tool == "bridge" and item is not None and item[0] in "fe":
            first = self._bridge_first
            if first is None or first == item:
                self._bridge_first = item
                self._say(T("Bridge: now click the other face (or an edge of the other opening)"))
            else:                                     # second click: bridge straight away
                self.extra = [first]
                self.apply()
                self._auto_bridged = True
                self._bridge_first = item if self.sel is not None else None
                self.extra = []
        elif self.tool != "bridge":
            self._bridge_first = None
        self._sync()

    def delete_item(self, item) -> None:
        """Supr removes what is selected: the faces, the faces on the edges, the faces
        around the points (all of them, not only the last one picked). Deleting every
        face deletes the piece. One undo step."""
        g = self.active_group()
        if g is None or item is None:
            return
        cage, levels, lines = _state(g)
        cage = cage.copy()
        items = [x for x in self._sels() if subdiv_ops.valid(cage, x)] or [item]
        drop = set()
        for it in items:
            if it[0] == "f":
                drop.add(it[1])
            elif it[0] == "e":
                a, b = it[1], it[2]
                drop |= {i for i, f in enumerate(cage.faces)
                         if any({f[k], f[(k + 1) % len(f)]} == {a, b} for k in range(len(f)))}
            else:                                      # a point
                drop |= {i for i, f in enumerate(cage.faces) if it[1] in f}
        if not drop:
            return
        if len(drop) >= len(cage.faces):               # nothing left: the piece goes
            vp = self.app.viewport
            others = [z for z in [self._zone_info(g)] if z is not None and z["rest"] is not None]
            vp.history.execute(_ReplaceGroups([g] + [z["rest"] for z in others], []))
            self._clear_sel()
            self.active_uid = None
            self.refresh()
            self._say(T("Piece deleted — Ctrl+Z brings it back"))
            vp.update()
            return
        cage.remove_faces(drop)
        cage.prune()
        self._commit(g, cage, levels, lines)
        self._clear_sel()
        self._say(T("Deleted — Ctrl+Z brings it back"))
        self._sync()

    def _activate_under(self, px: float, py: float) -> bool:
        """A press on a point of another SubD group's cage makes that group
        the active one (unless the active cage is hit first)."""
        if self.pick_item(None, px, py) is not None:
            return False
        for other in self._others():
            cage = _state(other)[0]
            xs, ys, front = self.app.world_to_pixels(np.array(cage.verts, dtype=float))
            hit = bool(subdiv_ops.pick(cage, xs.tolist(), ys.tolist(), front.tolist(), px, py))
            if not hit and self.skin_pick.isChecked():          # its skin works too
                hit = self._pick_on_skin(other, px, py) is not None
            if hit:
                if self.active_uid and self.active_uid != other.uid:
                    self._bool_other = self.active_uid   # for a boolean with the next one
                self.active_uid = other.uid
                self._clear_sel()
                self.pending = None
                return True
        return False

    def _make_ribbons(self) -> None:
        """The SubD tools and the sketch tools as two small floating palettes, plus the
        check boxes of the column that call them back."""
        from .ribbon import Ribbon
        win = self.app.viewport.window()
        sp = self.sketch_panel
        tools = [getattr(self, f"_btn_{s.key}") for s in subdiv_ops.TOOL_SPECS
                 if s.key not in self.HIDDEN_TOOLS]
        for k in self.HIDDEN_TOOLS:
            b = getattr(self, f"_btn_{k}", None)
            if b is not None:
                b.setVisible(False)
        extra = self._make_palette_extra()
        bools = self._make_bool_buttons()
        picks = self._make_pick_buttons()
        self.ribbons = [
            Ribbon(win, "tools", T("SubD tools"), [tools, bools, extra, picks], lines=1,
                   order=0),
            Ribbon(win, "sketch", T("SubD sketch"),
                   [list(sp.btns.values()), sp.edit_buttons, sp.make_buttons], lines=1, order=1),
        ]
        head = QLabel(T("Palettes"))
        head.setToolTip(T("The tool icons live in small floating palettes: drag them by "
                          "their grip, flip them horizontal / vertical, close them here or "
                          "with their cross."))
        self.palettes_box.addWidget(head)
        row = QHBoxLayout()
        self.palette_checks = []
        for r in self.ribbons:
            cb = QCheckBox(r.title)
            cb.setChecked(r.wanted())
            cb.toggled.connect(r.set_shown)
            r.visibility_changed.connect(
                lambda on, c=cb: (c.blockSignals(True), c.setChecked(on), c.blockSignals(False)))
            row.addWidget(cb)
            self.palette_checks.append(cb)
        reset = QToolButton()
        reset.setText("↺")
        reset.setAutoRaise(True)
        reset.setToolTip(T("Put the palettes back at their first place"))
        reset.clicked.connect(lambda _c=False: self._reset_ribbons())
        sk = self.ribbons[1]
        self._sketch_btn.setChecked(sk.wanted())
        sk.visibility_changed.connect(lambda on: (self._sketch_btn.blockSignals(True),
                                                  self._sketch_btn.setChecked(on),
                                                  self._sketch_btn.blockSignals(False)))
        row.addWidget(reset)
        row.addStretch(1)
        self.palettes_box.addLayout(row)
        from PySide6.QtCore import QTimer
        QTimer.singleShot(700, self._show_ribbons)   # after the host has laid its window out

    # ---- selecting many: filter (what) and shape (how) --------------------------------
    PICK_KINDS = (("pieces", "pick_pieces", "Select: whole pieces",
                   "A selection box picks whole pieces (IngeTrazo's own selection)."),
                  ("points", "pick_points", "Select: points",
                   "A selection box, a lasso or the brush picks points of the cage."),
                  ("edges", "pick_edges", "Select: edges",
                   "A selection box, a lasso or the brush picks edges of the cage."),
                  ("faces", "pick_faces", "Select: faces",
                   "A selection box, a lasso or the brush picks faces of the cage."),
                  ("curves", "pick_curves", "Select: sketch curves",
                   "A selection box, a lasso or the brush picks sketch curves (to extrude, "
                   "fill or loft them together)."))
    PICK_SHAPES = (("rect", "shape_rect", "Selection box",
                    "Drag left to right: what lies wholly inside. Right to left: what it "
                    "touches too."),
                   ("lasso", "shape_lasso", "Lasso", "Draw a loop round what to pick."),
                   ("brush", "shape_brush", "Brush", "Paint over what to pick. Its size: "
                    "Ctrl + mouse wheel, or + / - (also [ and ])."))

    def _make_pick_buttons(self) -> list:
        """Filter and shape of the selection: what a box, a lasso or the brush picks.
        Shift adds to the selection, Ctrl takes away; a plain click works as before."""
        from PySide6.QtWidgets import QButtonGroup
        st = QSettings()
        self.pick_kind = str(st.value("subdiv/pick/kind", "pieces"))
        self.pick_shape = str(st.value("subdiv/pick/shape", "rect"))
        out = []
        for items, attr, key in ((self.PICK_KINDS, "pick_kind", "kind"),
                                 (self.PICK_SHAPES, "pick_shape", "shape")):
            grp = QButtonGroup(self)
            grp.setExclusive(True)
            for k, icon, label, tip in items:
                b = QToolButton()
                b.setIcon(_icon(icon))
                b.setIconSize(QSize(22, 22))
                b.setFixedSize(30, 30)
                b.setAutoRaise(True)
                b.setCheckable(True)
                b.setChecked(getattr(self, attr) == k)
                b.setToolTip(f"<b>{T(label)}</b><br>{T(tip)}<br>"
                             + T("Shift adds to the selection, Ctrl takes away."))
                b.clicked.connect(lambda _c=False, a=attr, v=k, kk=key: self._set_pick(a, v, kk))
                grp.addButton(b)
                out.append(b)
            setattr(self, f"_pick_group_{key}", grp)
        thr = QToolButton()
        thr.setIcon(_icon("pick_through"))
        thr.setIconSize(QSize(22, 22))
        thr.setFixedSize(30, 30)
        thr.setAutoRaise(True)
        thr.setCheckable(True)
        thr.setChecked(st.value("subdiv/pick/through", False, type=bool))
        thr.setToolTip("<b>" + T("Select through") + "</b><br>"
                       + T("On: the box, the lasso and the brush also take what is hidden behind "
                           "(the far side of an arm). Off: only what you see."))
        thr.toggled.connect(lambda on: (QSettings().setValue("subdiv/pick/through", bool(on)),
                                        self._say(T("Select through: on") if on
                                                  else T("Select through: off"))))
        self.pick_through_btn = thr
        out.append(thr)
        return out

    def _seen_faces(self, g):
        """The faces of ``g`` seen on screen (none hidden behind another part)."""
        vp = self.app.viewport
        skin = self._skin_of(g) if g is self.active_group() else subdiv_ops.build_skin(
            _state(g)[0], min(_state(g)[1], 1))
        sx, sy, front = self.app.world_to_pixels(skin.verts)
        try:
            o, d = _host.pixel_ray(vp, vp.width() / 2.0, vp.height() / 2.0)
            o, d = np.asarray(self._xyz(o)), np.asarray(self._xyz(d))
        except Exception:                                        # noqa: BLE001
            return None
        depth = (np.asarray(skin.verts, float) - o) @ d
        return marquee.visible_faces(skin, sx, sy, front, depth)

    def _set_pick(self, attr, value, key) -> None:
        setattr(self, attr, value)
        QSettings().setValue(f"subdiv/pick/{key}", value)
        self._ready_to_pick()
        if attr == "pick_kind":
            labels = {k: T(lab) for k, _i, lab, _t in self.PICK_KINDS}
            self._say(labels[value])

    def _ready_to_pick(self) -> None:
        """A selection button was pressed: leave a sketch tool (a curve under way is
        finished) and come back to IngeTrazo's Select, so the box, lasso or brush works."""
        sk = getattr(self, "sketch_panel", None)
        try:
            if sk is not None and sk.active:
                if getattr(sk, "pts", None) and hasattr(sk, "finish"):
                    sk.finish()
                if sk.active:
                    sk.choose(sk.tool)                      # (choosing it again turns it off)
        except Exception:                                   # noqa: BLE001
            log.exception("leave sketch tool")
        vp = self.app.viewport
        if getattr(getattr(vp, "active_tool", None), "name", "") != "Select":
            win = vp.window()
            act = getattr(win, "_activate_tool", None)
            if callable(act):
                try:
                    act("select")
                except Exception:                           # noqa: BLE001
                    pass

    _mq = None                  # the selection gesture under way
    _mq_replay = False

    def marquee_event(self, ev, t) -> bool:
        """A box, a lasso or a brush stroke drawn in the view (filter other than whole
        pieces). A click without a drag is handed back to the usual click."""
        if self._mq_replay:
            return False
        vp = self.app.viewport
        if t == QEvent.MouseButtonPress:
            sk0 = getattr(self, "sketch_panel", None)
            if ((self.pick_kind == "pieces" and self.pick_shape == "rect"   # no SubD piece
                 and not any(_state(g) is not None and not getattr(g, "hidden", False)
                             for g in self.app.scene.groups)            # nor sketch curve:
                 and not (sk0 is not None and sk0.curves))              # IngeTrazo's own box
                    or ev.button() != Qt.LeftButton
                    or ev.modifiers() & Qt.AltModifier or self._live is not None
                    or getattr(getattr(vp, "active_tool", None), "name", "") != "Select"):
                return False
            sk = getattr(self, "sketch_panel", None)
            if sk is not None and sk.active:
                return False
            pos = ev.position()
            if self.handle_under(pos) or self.tag_hit(pos):
                return False
            if (sk is not None and sk.curves and not ev.modifiers()
                    and (sk._hit_curve(pos.x(), pos.y()) is not None
                         or sk._arrow_under(pos.x(), pos.y()) is not None)):
                return False                           # a sketch point or line: drag it
            mods = ev.modifiers()
            mode = ("remove" if mods & Qt.ControlModifier else
                    "add" if mods & Qt.ShiftModifier else "replace")
            self._mq = {"start": (pos.x(), pos.y()), "pts": [(pos.x(), pos.y())], "mode": mode,
                        "moved": False, "ev": (pos, ev.button(), ev.buttons(), mods)}
            if self.pick_shape == "brush" and self.pick_kind != "curves":
                self._brush_start(self._mq)
            return True
        if self._mq is None:
            if t == QEvent.MouseMove and self.pick_shape == "brush" and not ev.buttons():
                self._brush_hover = (ev.position().x(), ev.position().y())   # the brush circle
                vp.update()
            sk = getattr(self, "sketch_panel", None)
            if (t in (QEvent.KeyPress, QEvent.ShortcutOverride) and self.pick_shape == "brush"
                    and not (sk is not None and sk.active)
                    and ev.key() in (Qt.Key_BracketLeft, Qt.Key_BracketRight, Qt.Key_Plus,
                                     Qt.Key_Minus, Qt.Key_Equal)):
                if t == QEvent.KeyPress:                     # [ ] or + -: the brush size
                    self._brush_resize(-1 if ev.key() in (Qt.Key_BracketLeft, Qt.Key_Minus)
                                       else 1)
                ev.accept()
                return True
            if (t == QEvent.Wheel and self.pick_shape == "brush"
                    and ev.modifiers() & Qt.ControlModifier):
                dy = ev.angleDelta().y()                      # Ctrl + wheel: the brush size
                if dy:
                    self._brush_resize(1 if dy > 0 else -1)
                return True
            return False
        if t == QEvent.MouseMove:
            pos = ev.position()
            m = self._mq
            p = (pos.x(), pos.y())
            if math.hypot(p[0] - m["start"][0], p[1] - m["start"][1]) > 4.0:
                m["moved"] = True
            if self.pick_shape == "rect":
                m["pts"] = [m["start"], p]
            elif math.hypot(p[0] - m["pts"][-1][0], p[1] - m["pts"][-1][1]) > 2.0:
                if m.get("painter") is not None:
                    self._brush_paint(m, m["pts"][-1], p)
                m["pts"].append(p)
            self._brush_hover = p if self.pick_shape == "brush" else None
            vp.update()
            return True
        if t == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
            m, self._mq = self._mq, None
            if m["moved"] and m.get("painter") is not None:
                self._brush_finish(m)
            elif m["moved"]:
                self._apply_marquee(m)
            else:
                self._replay_click(m)
            vp.update()
            return True
        if t in (QEvent.KeyPress, QEvent.ShortcutOverride) and ev.key() == Qt.Key_Escape:
            self._mq = None
            vp.update()
            ev.accept()
            return True
        return False

    def _replay_click(self, m) -> None:
        """No drag: the press and release go to the usual click (pick, loops, cycling)."""
        from PySide6.QtGui import QMouseEvent
        vp = self.app.viewport
        pos, button, buttons, mods = m["ev"]
        self._mq_replay = True
        try:
            for kind, bts in ((QEvent.MouseButtonPress, buttons), (QEvent.MouseButtonRelease, Qt.NoButton)):
                QApplication.sendEvent(vp, QMouseEvent(kind, pos, vp.mapToGlobal(pos), button, bts, mods))
        finally:
            self._mq_replay = False

    # ---- the brush: paints what is visible under it, live ---------------------------
    _brush_hover = None

    @property
    def brush_px(self) -> float:
        try:
            return float(QSettings().value("subdiv/pick/brush_px", marquee.BRUSH_PX))
        except (TypeError, ValueError):
            return marquee.BRUSH_PX

    def _brush_resize(self, step: int) -> None:
        r = max(4.0, min(120.0, self.brush_px * (1.25 if step > 0 else 0.8)))
        QSettings().setValue("subdiv/pick/brush_px", r)
        self._say(T("Brush size: {n} px (Ctrl + wheel, + / - or [ ] to change it)", n=int(round(r))))
        self.app.viewport.update()

    def _brush_start(self, m) -> None:
        """The piece to paint on (the active one, else the one under the brush) and a
        painter that sees the surface as it is on screen."""
        x, y = m["start"]
        g = self.active_group()
        if g is None or getattr(g, "hidden", False):
            g = None
            for other in self.app.scene.groups:
                if _state(other) is None or getattr(other, "hidden", False):
                    continue
                g = other
                break
        if g is None:
            return
        vp = self.app.viewport
        skin = self._skin_of(g) if g is self.active_group() else subdiv_ops.build_skin(
            _state(g)[0], min(_state(g)[1], 2))
        sx, sy, front = self.app.world_to_pixels(skin.verts)

        def ray_at(px, py):
            try:
                o, d = _host.pixel_ray(vp, px, py)
            except Exception:                                    # noqa: BLE001
                return None, None
            if o is None or d is None:
                return None, None
            return self._xyz(o), self._xyz(d)
        thr = getattr(self, "pick_through_btn", None)
        painter = marquee.BrushPainter(skin, sx, sy, front, ray_at, self.brush_px,
                                       through=thr is not None and thr.isChecked())
        m["painter"], m["group"] = painter, g
        m["old"] = self._sels() if (m["mode"] != "replace" and g is self.active_group()) else []
        painter.dab(x, y)

    def _brush_paint(self, m, last, now) -> None:
        if m["painter"].stroke_to(last, now):
            self._brush_show(m, final=False)

    def _brush_show(self, m, final: bool) -> None:
        g = m["group"]
        if g is not self.active_group():
            self.active_uid = g.uid
        kind = "faces" if self.pick_kind == "pieces" else self.pick_kind
        items = marquee.brush_items(kind, _state(g)[0], m["painter"], m["pts"], self.brush_px)
        zi = self._zone_info(g)
        if zi is not None:
            items = subdiv_zone.keep_in_zone(items, zi["sets"])
        res = marquee.combine(m["old"], items, m["mode"])
        self.sel = res[0] if res else None
        self.extra = res[1:]
        if final:
            clear = getattr(self.app.viewport.scene, "clear_selection", None)
            if callable(clear):
                clear()
            self._sync()
            kinds = {"points": T("points"), "edges": T("edges"), "faces": T("faces")}
            self._say(T("{n} {what} selected", n=len(res), what=kinds.get(kind, "")))

    def _brush_finish(self, m) -> None:
        self._brush_show(m, final=True)

    def _mq_geom(self, m):
        if self.pick_shape == "rect":
            (x0, y0), (x1, y1) = m["start"], m["pts"][-1]
            return "rect", (x0, y0, x1, y1)
        if self.pick_shape == "lasso":
            return "lasso", list(m["pts"])
        return "brush", (list(m["pts"]), self.brush_px)

    def _apply_marquee(self, m) -> None:
        shape, geom = self._mq_geom(m)
        to_px = lambda P: self.app.world_to_pixels(np.asarray(P, dtype=float))
        if self.pick_kind == "curves":
            sk = getattr(self, "sketch_panel", None)
            if sk is not None:
                sk.set_picked(marquee.pick_curves(shape, geom, sk.shown_curves(), to_px), m["mode"])
            return
        kind = self.pick_kind
        if kind == "pieces":
            sk = getattr(self, "sketch_panel", None)
            cids = (marquee.pick_curves(shape, geom, sk.shown_curves(), to_px)
                    if sk is not None and sk.curves else [])
            if cids or (m["mode"] == "replace" and sk is not None and sk.picked):
                sk.set_picked(cids, m["mode"])      # sketch curves under it are taken too
            if not any(_state(g) is not None or getattr(g, "mesh", None) is not None
                       for g in self.app.scene.groups):
                if not cids:
                    self._say(T("Nothing selected"))
                return
            if self._marquee_pieces(shape, geom, m["mode"], to_px) or cids:
                return
            kind = "faces"              # no whole piece: the faces of a SubD piece under it
            if not any(_state(g) is not None for g in self.app.scene.groups):
                self._say(T("Nothing selected: the lasso must hold a whole piece"))
                return
        sk = getattr(self, "sketch_panel", None)
        cids = (marquee.pick_curves(shape, geom, sk.shown_curves(), to_px)
                if sk is not None and sk.curves else [])
        n = self._marquee_items(kind, shape, geom, m["mode"], to_px, quiet=bool(cids))
        if cids and not n:                     # no point, edge or face: the sketch curves
            sk.set_picked(cids, m["mode"])
        elif m["mode"] == "replace" and sk is not None and sk.picked:
            sk.set_picked([], "replace")         # a box elsewhere lets the curves go

    def _marquee_items(self, kind, shape, geom, mode, to_px, quiet=False) -> int:
        groups = [self.active_group()] if self.active_group() is not None else []
        groups += [g for g in self.app.scene.groups if _state(g) is not None and g not in groups]
        groups = [g for g in groups if not getattr(g, "hidden", False)]
        if not groups:
            if not quiet:
                self._say(T("No SubD piece here: choose Pieces to select ordinary groups"))
            return 0
        through = getattr(self, "pick_through_btn", None)
        through = through is not None and through.isChecked()
        g, items = None, []
        for g in groups:
            cage = _state(g)[0]
            items = marquee.pick(kind, shape, geom, cage.verts, cage.faces, to_px)
            if items and not through:
                seen = self._seen_faces(g)
                if seen is not None:
                    items = marquee.keep_visible(items, cage, seen)
            zi = self._zone_info(g)
            if items and zi is not None:
                items = subdiv_zone.keep_in_zone(items, zi["sets"])
            if items or g is groups[-1]:
                break
        if g is not None and g is not self.active_group():
            if not items:
                return 0
            self.active_uid = g.uid
            self.sel, self.extra = None, []
        old = self._sels() if mode != "replace" else []
        res = marquee.combine(old, items, mode)
        self.sel = res[0] if res else None
        self.extra = res[1:]
        clear = getattr(self.app.viewport.scene, "clear_selection", None)
        if callable(clear):
            clear()
        self._sync()
        if quiet and not items:
            return 0
        kinds = {"points": T("points"), "edges": T("edges"), "faces": T("faces")}
        self._say(T("{n} {what} selected", n=len(res), what=kinds.get(kind, "")))
        return len(items)

    def _group_points(self, g):
        """Points to test a whole group with: its cage for a SubD piece, else its mesh
        (placed where the group is)."""
        st = _state(g)
        if st is not None:
            return np.asarray(st[0].verts, dtype=float).reshape(-1, 3)
        mesh = getattr(g, "mesh", None)
        verts = list(getattr(mesh, "vertices", []) or [])
        if not verts:
            return np.zeros((0, 3))
        xf = getattr(g, "xform", None)
        pts = []
        for v in verts[:: max(1, len(verts) // 4000)]:     # a sample is enough to decide
            p = xf.map(v.position) if xf is not None else v.position
            pts.append((p.x(), p.y(), p.z()))
        return np.asarray(pts, dtype=float)

    def _marquee_pieces(self, shape, geom, mode, to_px) -> bool:
        """Lasso or brush with the Pieces filter. The lasso takes the groups lying wholly
        inside it; when it holds none, or for a brush stroke over a SubD piece, the faces of
        that piece are taken instead (False is returned: the caller picks the faces)."""
        touch = shape == "brush" or (shape == "rect" and marquee.crossing(geom))
        if touch and any(
                marquee.pick("faces", shape, geom, _state(g)[0].verts, _state(g)[0].faces, to_px)
                for g in self.app.scene.groups if _state(g) is not None):
            return False
        hits = []
        for g in self.app.scene.groups:
            if getattr(g, "hidden", False):
                continue
            P = self._group_points(g)
            if not len(P):
                continue
            xs, ys, front = to_px(P)
            inside = marquee.inside(shape, geom, np.asarray(xs, float), np.asarray(ys, float))
            inside &= np.asarray(front, bool)
            if (inside.any() if touch else inside.all()):
                hits.append(g)
        if not hits:
            return False
        scene = self.app.viewport.scene
        sel = getattr(scene, "select", None)
        if callable(sel):
            sel(hits, mode={"replace": "replace", "add": "add", "remove": "remove"}[mode])
        if hits and _state(hits[0]) is not None:
            self.active_uid = hits[0].uid
        self.sel, self.extra = None, []
        self._sync()
        sk = getattr(self, "sketch_panel", None)
        ncurves = len(sk.picked) if sk is not None and sk.picked else 0
        if ncurves:                                  # the curves under it were taken too
            self._say(T("{n} pieces and {c} curves selected", n=len(hits), c=ncurves))
        else:
            self._say(T("{n} pieces selected", n=len(hits)))
        return True

    def _draw_brush_circle(self, painter, x, y) -> None:
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setPen(QPen(QColor(40, 110, 220, 200), 1.4))
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(QPointF(x, y), self.brush_px, self.brush_px)
        painter.restore()

    def _draw_marquee(self, painter) -> None:
        m = self._mq
        if m is None and self.pick_shape == "brush" and self._brush_hover is not None:
            self._draw_brush_circle(painter, *self._brush_hover)
        if m is None or not m["moved"]:
            return
        shape, geom = self._mq_geom(m)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        blue, green = QColor(40, 110, 220), QColor(30, 150, 70)
        if shape == "rect":
            cross = marquee.crossing(geom)
            col = green if cross else blue
            painter.setPen(QPen(col, 1.2, Qt.DashLine if cross else Qt.SolidLine))
            painter.setBrush(QBrush(QColor(col.red(), col.green(), col.blue(), 40)))
            x0, y0, x1, y1 = geom
            painter.drawRect(QRectF(min(x0, x1), min(y0, y1), abs(x1 - x0), abs(y1 - y0)))
        elif shape == "lasso":
            painter.setPen(QPen(blue, 1.2, Qt.DashLine))
            painter.setBrush(QBrush(QColor(40, 110, 220, 35)))
            painter.drawPolygon(QPolygonF([QPointF(x, y) for x, y in geom]))
        else:
            path, r = geom
            pen = QPen(QColor(40, 110, 220, 35 if m.get("painter") is not None else 90), 2 * r)
            pen.setCapStyle(Qt.RoundCap)
            pen.setJoinStyle(Qt.RoundJoin)
            painter.setPen(pen)
            for (ax, ay), (bx, by) in zip(path, path[1:]):
                painter.drawLine(QPointF(ax, ay), QPointF(bx, by))
            if path:
                painter.restore()
                self._draw_brush_circle(painter, *path[-1])
                return
        painter.restore()

    def _make_bool_buttons(self) -> list:
        """Cut and booleans in the palette. The booleans combine the piece that was active
        before with the active one (click the first piece, then the second)."""
        def button(icon, tip, run):
            b = QToolButton()
            b.setIcon(_icon(icon))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(34, 34)
            b.setAutoRaise(True)
            b.setToolTip(tip)
            b.clicked.connect(lambda _c=False: QTimer.singleShot(0, run))
            return b
        how = T("Click the icon, then the pieces: the active piece (or the first one "
                "clicked) is kept, the next one clicked is the second. Esc cancels.")
        cut = button("bool_cut_plane", T("Cut the active piece: along the chosen sketch curve, "
                                         "else with the plane of the selected face, else with "
                                         "the sketch plane. Options on the arrow."), self._cut_button)
        from PySide6.QtWidgets import QMenu
        opts = QMenu(cut)
        opts.aboutToShow.connect(lambda m=opts: (m.clear(), self._cut_options(m)))
        cut.setMenu(opts)
        cut.setPopupMode(QToolButton.MenuButtonPopup)
        cut.setFixedSize(44, 34)
        knife = button("bool_knife", T("Knife: new edges on the piece where the sketch curve "
                                       "crosses it (one point on each cage edge crossed); "
                                       "the piece stays whole (it is not cut in two). Click "
                                       "the icon, then the curve, then the piece."),
                       lambda: self._curve_button("knife"))
        out = [cut, knife]
        for icon, op, tip in (("bool_union", "union", T("Union of the two pieces")),
                              ("bool_subtract", "subtract",
                               T("Subtraction: the first piece minus the second")),
                              ("bool_intersect", "intersect",
                               T("Intersection: only what the two pieces share")),
                              ("bool_split", "split",
                               T("Cut a piece in two: click it, then the piece, open "
                                 "surface or sketch curve that cuts it"))):
            out.append(button(icon, tip + ". " + how, lambda o=op: self._bool_button(o)))
        aim = _HoverAim(self)
        for b in out[2:]:
            b.installEventFilter(aim)
        self._hover_aim = aim
        self._bool_buttons = out
        return out

    _BOOL_FIRST = QColor(40, 120, 230)          # the first piece of a boolean
    _BOOL_ACTIVE = QColor(243, 115, 41)

    def _piece_lines(self, g):
        """Index pairs of the panel lines of a piece's surface (its cage edges laid on the
        smooth surface), cached with the surface."""
        skin = self._skin_of(g)
        key = id(skin)
        got = getattr(self, "_lines_cache", {}).get(g.uid)
        if got is not None and got[0] == key:
            return skin, got[1]
        pairs = []
        for chain in skin.curves.values():
            step = max(1, len(chain) // 4)
            pts = list(chain[::step])
            if pts[-1] != chain[-1]:
                pts.append(chain[-1])
            pairs.extend(zip(pts[:-1], pts[1:]))
        arr = np.asarray(pairs, dtype=np.int64).reshape(-1, 2)
        if not isinstance(getattr(self, "_lines_cache", None), dict):
            self._lines_cache = {}
        if len(self._lines_cache) > 8:
            self._lines_cache.clear()
        self._lines_cache[g.uid] = (key, arr)
        return skin, arr

    def _view_dirs(self, P):
        """The sight line through each point (from the eye, or the one direction of a
        parallel view)."""
        vp = self.app.viewport
        w, h = vp.width(), vp.height()
        o1, d1 = _host.pixel_ray(vp, w * 0.5, h * 0.5)
        o2, d2 = _host.pixel_ray(vp, w * 0.1, h * 0.1)
        if o1 is None or d1 is None:
            return None
        o1 = np.array([o1.x(), o1.y(), o1.z()], float)
        d1 = np.array([d1.x(), d1.y(), d1.z()], float)
        d2 = np.array([d2.x(), d2.y(), d2.z()], float) if d2 is not None else d1
        d1 /= np.linalg.norm(d1) or 1.0
        d2 /= np.linalg.norm(d2) or 1.0
        if float(d1 @ d2) > 0.99999:              # a parallel view
            return np.repeat(d1[None, :], len(P), axis=0)
        return P - o1

    def _silhouette(self, g):
        """The outline of a piece as seen now: skin edges between a face turned to the
        eye and one turned away (and the open borders)."""
        skin = self._skin_of(g)
        V = np.asarray(skin.verts, float)
        T = np.asarray(skin.tris, np.int64)
        if not len(T):
            return V, np.zeros((0, 2), np.int64)
        cache = getattr(self, "_sil_cache", None)
        if not isinstance(cache, dict):
            cache = self._sil_cache = {}
        got = cache.get(g.uid)
        if got is None or got[0] != id(skin):
            E = np.concatenate([T[:, [0, 1]], T[:, [1, 2]], T[:, [2, 0]]])
            tid = np.tile(np.arange(len(T)), 3)
            Es = np.sort(E, axis=1)
            key = Es[:, 0] * (len(V) + 1) + Es[:, 1]
            order = np.argsort(key, kind="stable")
            key, Es, tid = key[order], Es[order], tid[order]
            first = np.r_[True, key[1:] != key[:-1]]
            starts = np.flatnonzero(first)
            counts = np.diff(np.r_[starts, len(key)])
            pair_t = np.full((len(starts), 2), -1, np.int64)
            pair_t[:, 0] = tid[starts]
            two = counts >= 2
            pair_t[two, 1] = tid[starts[two] + 1]
            if len(cache) > 8:
                cache.clear()
            got = cache[g.uid] = (id(skin), Es[starts], pair_t)
        _k, edges, pair_t = got
        C = V[T].mean(axis=1)
        N = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]])
        D = self._view_dirs(C)
        if D is None:
            return V, np.zeros((0, 2), np.int64)
        facing = np.einsum("ij,ij->i", N, D) < 0
        a = facing[pair_t[:, 0]]
        b = np.where(pair_t[:, 1] >= 0, facing[np.maximum(pair_t[:, 1], 0)], ~a)
        return V, edges[a != b]

    def _draw_piece_mark(self, painter, g, color, badge=None) -> None:
        """A piece as a pick candidate: its outline drawn thick, its panel lines light,
        a badge in the middle."""
        V, sil = self._silhouette(g)
        if len(V):
            xs, ys, front = self.app.world_to_pixels(V)
            xs, ys = np.asarray(xs), np.asarray(ys)
            from PySide6.QtCore import QLineF
            painter.save()
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setPen(QPen(QColor(color), 3.6))
            painter.drawLines([QLineF(xs[a], ys[a], xs[b], ys[b]) for a, b in sil])
            painter.restore()
        self._draw_piece_outline(painter, g, color, badge)

    def _draw_curve_mark(self, painter, cid, color, badge=None) -> None:
        c = next((x for x in self.sketch_panel.curves if x["id"] == cid), None)
        if c is None or len(c.get("pts") or ()) < 2:
            return
        P = np.asarray(c["pts"], float)
        if c.get("closed"):
            P = np.vstack([P, P[:1]])
        xs, ys, _f = self.app.world_to_pixels(P)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        halo = QColor(color)
        halo.setAlpha(90)
        poly = QPolygonF([QPointF(float(x), float(y)) for x, y in zip(xs, ys)])
        painter.setPen(QPen(halo, 9.0, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPolyline(poly)
        painter.setPen(QPen(QColor(color), 3.4, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
        painter.drawPolyline(poly)
        if badge and len(xs):
            k = len(xs) // 2
            x, y = float(xs[k]), float(ys[k])
            painter.setPen(Qt.NoPen)
            painter.setBrush(QBrush(QColor(color)))
            painter.drawEllipse(QPointF(x, y), 11, 11)
            painter.setPen(QPen(QColor(255, 255, 255)))
            f = painter.font()
            f.setBold(True)
            painter.setFont(f)
            painter.drawText(QRectF(x - 11, y - 11, 22, 22), Qt.AlignCenter, str(badge))
        painter.restore()

    def _draw_piece_outline(self, painter, g, color, badge=None) -> None:
        skin, pairs = self._piece_lines(g)
        V = np.asarray(skin.verts, float)
        if not len(V):
            return
        xs, ys, front = self.app.world_to_pixels(V)
        xs, ys, front = np.asarray(xs), np.asarray(ys), np.asarray(front, bool)
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        c = QColor(color)
        c.setAlpha(int(150 * color.alphaF()))
        painter.setPen(QPen(c, 1.4))
        if len(pairs):
            ok = front[pairs[:, 0]] & front[pairs[:, 1]]
            pr = pairs[ok]
            from PySide6.QtCore import QLineF
            painter.drawLines([QLineF(xs[a], ys[a], xs[b], ys[b]) for a, b in pr])
        if badge:
            cx, cy, cf = self.app.world_to_pixels(V.mean(axis=0, keepdims=True))
            if bool(np.asarray(cf)[0]):
                x, y = float(np.asarray(cx)[0]), float(np.asarray(cy)[0])
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(QColor(color)))
                painter.drawEllipse(QPointF(x, y), 12, 12)
                painter.setPen(QPen(QColor(255, 255, 255)))
                f = painter.font()
                f.setBold(True)
                f.setPointSizeF(max(8.0, f.pointSizeF()))
                painter.setFont(f)
                painter.drawText(QRectF(x - 12, y - 12, 24, 24), Qt.AlignCenter, badge)
        painter.restore()

    _bool_aim = False                # the mouse is on a boolean icon / the menu is open
    _flash_uid = None
    _flash_until = 0.0
    FLASH_S = 0.9

    def _aim_bool(self, on) -> None:
        """``on``: "icon" (the mouse is on a boolean icon), True (the menu is open), or
        False."""
        self._bool_aim = on
        self.app.viewport.update()

    def _flash_tick(self) -> None:
        import time as _t
        self.app.viewport.update()
        if _t.monotonic() < self._flash_until:
            QTimer.singleShot(60, self._flash_tick)

    def _draw_bool_pick(self, painter) -> None:
        """Feedback on the pieces: the piece that has just become active is outlined
        for a moment (fading), and while a boolean is aimed at (mouse on its icon, or
        its menu open) the first piece shows in blue with a 1, the active one in orange
        with a 2."""
        import time as _t
        g = self.active_group()
        if g is not None and _state(g) is None:
            g = None
        now = _t.monotonic()
        if g is None:
            self._flash_uid = None
        elif self._flash_uid != g.uid:            # a piece has just become active
            first_time = self._flash_uid is None and not hasattr(self, "_flash_seen")
            self._flash_seen = True
            self._flash_uid = g.uid
            if not first_time:
                self._flash_until = now + self.FLASH_S
                QTimer.singleShot(60, self._flash_tick)
        m = self._bool_mode
        if m is not None and m.get("op") == "sketch":   # a sketch tool: its curves
            for k, cid in enumerate(m["curves"]):
                self._draw_curve_mark(painter, cid, self._BOOL_FIRST, k + 1)
            hc = self._bool_hover_curve
            if hc is not None and hc not in m["curves"]:
                self._draw_curve_mark(painter, hc, self._BOOL_ACTIVE, len(m["curves"]) + 1)
            return
        if m is not None and "curve" in m:        # knife / curve cut
            sk = self.sketch_panel
            if m["curve"] is None:
                if self._bool_hover_curve is not None:
                    self._draw_curve_mark(painter, self._bool_hover_curve, self._BOOL_ACTIVE)
            else:
                self._draw_curve_mark(painter, m["curve"], self._BOOL_FIRST)
                hov = self._group_by_uid(self._bool_hover_uid)
                if hov is not None:
                    self._draw_piece_mark(painter, hov, self._BOOL_ACTIVE, None)
            return
        if m is not None:                         # picking: 1 = first, 2 = under the mouse
            first = self._group_by_uid(m["first"])
            if first is not None:
                self._draw_piece_mark(painter, first, self._BOOL_FIRST, "1")
            hov = self._group_by_uid(self._bool_hover_uid)
            if hov is not None and hov is not first:
                self._draw_piece_mark(painter, hov, self._BOOL_ACTIVE,
                                      "2" if first is not None else "1")
            if m["op"] == "split" and first is not None and self._bool_hover_curve is not None:
                self._draw_curve_mark(painter, self._bool_hover_curve, self._BOOL_ACTIVE)
            return
        if g is None or self._bool_aim == "icon":  # both pieces are clicked: nothing to show
            return
        if self._bool_aim:
            first = next((x for x in self.app.scene.groups
                          if x.uid == self._bool_other and x is not g
                          and _state(x) is not None and not getattr(x, "hidden", False)),
                         None)
            if first is not None:
                self._draw_piece_outline(painter, first, self._BOOL_FIRST, "1")
            self._draw_piece_outline(painter, g, self._BOOL_ACTIVE,
                                     "2" if first is not None else None)
            return
        segs = getattr(self, "_new_edges_flash", None)
        if segs is not None:
            t_end, P = segs
            if now < t_end and len(P):
                xs, ys, _f = self.app.world_to_pixels(P.reshape(-1, 3))
                from PySide6.QtCore import QLineF
                painter.save()
                painter.setRenderHint(QPainter.Antialiasing, True)
                c = QColor(self._BOOL_ACTIVE)
                c.setAlpha(int(255 * min(1.0, (t_end - now) / 0.6)))
                painter.setPen(QPen(c, 4.0, Qt.SolidLine, Qt.RoundCap))
                painter.drawLines([QLineF(xs[k], ys[k], xs[k + 1], ys[k + 1])
                                   for k in range(0, len(xs) - 1, 2)])
                painter.restore()
            elif now >= t_end:
                self._new_edges_flash = None
        left = self._flash_until - now
        if left > 0:
            c = QColor(self._BOOL_ACTIVE)
            c.setAlpha(int(255 * min(1.0, left / self.FLASH_S)))
            self._draw_piece_outline(painter, g, c, None)

    def _cut_button(self) -> None:
        if self.sketch_panel._chosen():
            self._curve_button("curvecut")
            return
        has_face = any(x and x[0] == "f" for x in self._sels())
        self.cut_with_plane("face" if has_face else "sketch")

    _bool_mode = None                # {"op", "first"}: the pieces of a boolean are picked
    _bool_hover_uid = None
    _BOOL_NAMES = {"union": "Union", "subtract": "Subtraction", "intersect": "Intersection",
                   "split": "Cut a piece in two", "knife": "Knife",
                   "curvecut": "Cut along a curve"}

    def _curve_button(self, op) -> None:
        """Knife / cut along a curve: the chosen curve and the active piece are used at
        once; whatever is missing is clicked (the curve, then the piece)."""
        self._bool_mode = {"op": op, "curve": None, "first": None}   # clicked, not guessed
        self._clear_sel()
        self._bool_hover_uid = None
        self._bool_hover_curve = None
        self._bool_say()
        self.app.viewport.update()

    def _curve_run(self) -> None:
        self._swallow_clicks()
        m, self._bool_mode = self._bool_mode, None
        self._bool_hover_uid = None
        sk = self.sketch_panel
        sk.picked = [m["curve"]]
        sk.sel = m["curve"]
        self.active_uid = m["first"]
        self.cut_with_curve("knife" if m["op"] == "knife" else "split")
        self.app.viewport.update()

    def _bool_button(self, op) -> None:
        """A boolean icon: pick the pieces with two clicks, then it runs. A piece already
        active is taken as the first one: one click on the second piece is enough."""
        self._bool_mode = {"op": op, "first": None}   # both pieces are clicked: no guess
        self._bool_hover_uid = None
        self._bool_hover_curve = None
        self._clear_sel()
        self._bool_say()
        self.app.viewport.update()

    def _bool_say(self) -> None:
        m = self._bool_mode
        name = T(self._BOOL_NAMES[m["op"]])
        if "curve" in m:
            if m["curve"] is None:
                self._say(T("{op}: click the sketch curve — Esc cancels", op=name))
            else:
                self._say(T("{op}: click the piece to cut — Esc cancels", op=name))
            return
        first = self._group_by_uid(m["first"])
        if first is None:
            self._say(T("{op}: click the first piece (the one kept) — Esc cancels", op=name))
        elif m["op"] == "split":
            self._say(T("{op}: «{a}» is the piece to cut — click the piece or the sketch "
                        "curve that cuts it (Esc cancels)", op=name, a=first.name))
        else:
            self._say(T("{op}: «{a}» is the first piece — click the second piece "
                        "(Esc cancels)", op=name, a=first.name))

    def _group_by_uid(self, uid):
        return next((x for x in self.app.scene.groups
                     if uid is not None and x.uid == uid and _state(x) is not None), None)

    def _piece_at(self, pos):
        """The SubD piece whose surface is in front under the pixel, or None."""
        o, d = _host.pixel_ray(self.app.viewport, float(pos.x()), float(pos.y()))
        if o is None or d is None:
            return None
        o = np.array([o.x(), o.y(), o.z()], float)
        d = np.array([d.x(), d.y(), d.z()], float)
        best = None
        for g in self.app.scene.groups:
            if _state(g) is None or getattr(g, "hidden", False):
                continue
            try:
                t = subdiv_ops.skin_ray_t(self._skin_of(g), (o, d))
            except Exception:                                    # noqa: BLE001
                t = None
            if t is not None and (best is None or t < best[0]):
                best = (t, g)
        return best[1] if best else None

    _bool_hover_curve = None

    def bool_hover(self, pos) -> None:
        m = self._bool_mode or {}
        if m.get("op") == "sketch":
            hit = self.sketch_panel._hit_curve(float(pos.x()), float(pos.y()))
            cid = hit[0]["id"] if hit is not None else None
            if cid != self._bool_hover_curve:
                self._bool_hover_curve = cid
                self.app.viewport.update()
            return
        if m.get("op") == "split" and m.get("first") is not None:
            hit = self.sketch_panel._hit_curve(float(pos.x()), float(pos.y()))
            cid = hit[0]["id"] if hit is not None else None
            if cid != self._bool_hover_curve:
                self._bool_hover_curve = cid
                self.app.viewport.update()
            if cid is not None:
                if self._bool_hover_uid is not None:
                    self._bool_hover_uid = None
                    self.app.viewport.update()
                return
        if "curve" in m and m.get("curve") is None:      # looking for the curve
            hit = self.sketch_panel._hit_curve(float(pos.x()), float(pos.y()))
            cid = hit[0]["id"] if hit is not None else None
            if cid != self._bool_hover_curve:
                self._bool_hover_curve = cid
                self.app.viewport.update()
            return
        g = self._piece_at(pos)
        uid = g.uid if g is not None else None
        if uid != self._bool_hover_uid:
            self._bool_hover_uid = uid
            self.app.viewport.update()

    def bool_click(self, pos) -> bool:
        m = self._bool_mode
        if m.get("op") == "sketch":
            return self._sketch_pick_click(pos)
        if "curve" in m:                          # knife / cut along a curve
            if m["curve"] is None:
                hit = self.sketch_panel._hit_curve(float(pos.x()), float(pos.y()))
                if hit is None:
                    return True
                m["curve"] = hit[0]["id"]
                self.sketch_panel.picked = [m["curve"]]
                self.sketch_panel.sel = m["curve"]
                if m["first"] is not None:
                    self._curve_run()
                else:
                    self._bool_say()
                self.app.viewport.update()
                return True
            g = self._piece_at(pos)
            if g is not None:
                m["first"] = g.uid
                self._curve_run()
            return True
        first = self._group_by_uid(m["first"])
        if m["op"] == "split" and first is not None:      # the cutter may be a curve
            hit = self.sketch_panel._hit_curve(float(pos.x()), float(pos.y()))
            if hit is not None:
                self._bool_mode = {"op": "curvecut", "curve": hit[0]["id"],
                                   "first": first.uid}
                self._curve_run()
                return True
        g = self._piece_at(pos)
        if g is None:
            return True                                   # a click in the void: nothing
        if first is None:
            m["first"] = g.uid
            self.active_uid = g.uid
            self._bool_say()
            self.app.viewport.update()
            return True
        if g is first:
            return True
        op = m["op"]
        self._bool_mode = None
        self._bool_hover_uid = None
        self._swallow_clicks()
        self.boolean_with(first, g, op)
        self.app.viewport.update()
        return True

    # ---- sketch tools: their curves are clicked like the pieces of a boolean -------
    def start_curve_pick(self, key, spec) -> None:
        """``spec``: (fewest, most, name of the first curve or None, first must be closed)."""
        self._bool_mode = {"op": "sketch", "key": key, "curves": [], "spec": spec}
        sk = self.sketch_panel
        sk.picked, sk.sel, sk.sel_pt = [], None, None
        self._bool_hover_uid = None
        self._bool_hover_curve = None
        self._sketch_pick_say()
        self.app.viewport.update()

    def _sketch_pick_say(self, extra=None) -> None:
        m = self._bool_mode
        lo, hi, first, closed = m["spec"]
        name = T(self.sketch_panel.ops[m["key"]][0])
        n = len(m["curves"])
        if m["key"] == "sweep":
            msg = (T("{op}: click the profile (a closed curve) — Esc cancels", op=name) if n == 0
                   else T("{op}: click the path — Esc cancels", op=name))
        elif hi == 1:
            msg = T("{op}: click the curve — Esc cancels", op=name)
        elif n < lo:
            msg = T("{op}: click the curves, in order ({n} of at least {lo}) — Esc cancels",
                    op=name, n=n, lo=lo)
        else:
            msg = T("{op}: {n} curves — click more, or Enter / right-click to build "
                    "(a click on a chosen curve takes it back; Esc cancels)", op=name, n=n)
        self._say((extra + " — " if extra else "") + msg)

    def _sketch_pick_click(self, pos) -> bool:
        m = self._bool_mode
        lo, hi, first, closed = m["spec"]
        hit = self.sketch_panel._hit_curve(float(pos.x()), float(pos.y()))
        if hit is None:
            return True                                   # a click in the void: nothing
        cid = hit[0]["id"]
        if cid in m["curves"]:                            # clicked again: taken back
            m["curves"].remove(cid)
        else:
            if closed and not m["curves"] and not hit[0].get("closed"):
                self._sketch_pick_say(T("The profile must be a closed curve"))
                return True
            m["curves"].append(cid)
        sk = self.sketch_panel
        sk.picked = list(m["curves"])
        sk.sel = m["curves"][-1] if m["curves"] else None
        if len(m["curves"]) >= hi:
            self.sketch_pick_done()
        else:
            self._sketch_pick_say()
        self.app.viewport.update()
        return True

    def sketch_pick_done(self) -> None:
        """Enough curves: the tool runs on them (in the order they were clicked)."""
        m = self._bool_mode
        if m is None or m.get("op") != "sketch":
            return
        lo = m["spec"][0]
        if len(m["curves"]) < lo:
            self._sketch_pick_say(T("Not enough curves"))
            return
        self._bool_mode = None
        self._bool_hover_curve = None
        self._swallow_clicks()
        sk = self.sketch_panel
        sk.order_picked(m["curves"])
        sk.sel = m["curves"][0]
        self.app.viewport.update()
        QTimer.singleShot(0, lambda k=m["key"]: sk.trigger(k, curves=False))

    _swallow_until = 0.0

    def _swallow_clicks(self) -> None:
        """The pick is done: the rest of a double-click must not open the group."""
        import time as _t
        self._swallow_until = _t.monotonic() + QApplication.doubleClickInterval() / 1000.0

    def bool_cancel(self) -> None:
        if (self._bool_mode or {}).get("op") == "sketch":
            self.sketch_panel.picked = []
            self.sketch_panel.sel = None
            self._bool_hover_curve = None
        self._bool_mode = None
        self._bool_hover_uid = None
        self._say(T("Cancelled — nothing made"))
        self.app.viewport.update()

    def _make_palette_extra(self) -> list:
        """The palette's last buttons: cage on / off, the sketch palette, More, Finish."""
        def button(icon, tip, checkable=False):
            b = QToolButton()
            b.setIcon(_icon(icon))
            b.setIconSize(QSize(26, 26))
            b.setFixedSize(34, 34)
            b.setAutoRaise(True)
            b.setCheckable(checkable)
            b.setToolTip(tip)
            return b
        cage = button("subd_cage", T("Show or hide the cage"), True)
        cage.setChecked(self.show_cage.isChecked())
        cage.toggled.connect(self.show_cage.setChecked)
        self.show_cage.toggled.connect(lambda on: (cage.blockSignals(True), cage.setChecked(on),
                                                   cage.blockSignals(False)))
        sketch = button("subd_sketch", T("Sketch tools (their own palette)"), True)
        sketch.toggled.connect(lambda on: self.ribbons[1].set_shown(on))
        self._sketch_btn = sketch
        more = button("subd_more", T("More: join, convert, import, export, smoothing, "
                                     "zebra stripes, reference images..."))
        more.setPopupMode(QToolButton.InstantPopup)
        more.setMenu(self._more_menu)
        fin = button("subd_finish", T("Finish: keep the smooth surface as an ordinary group "
                                      "(the cage stays stored in it)"))
        fin.clicked.connect(lambda _c=False: self.finish())
        self._palette_extra = []
        return [cage, sketch, more, fin]

    def _show_ribbons(self) -> None:
        st = QSettings()
        if not self.full_box.isChecked() and not st.value("subdiv/column/one_palette", False,
                                                           type=bool):
            st.setValue("subdiv/column/one_palette", True)   # first time: one palette only,
            self.ribbons[1].set_shown(False)                  # the sketch one on its button
        for r in self.ribbons:
            if r.wanted():
                r.set_shown(True)

    def _reset_ribbons(self) -> None:
        for r in self.ribbons:
            r.reset_position()
            r.set_shown(True)

    # ---- simple column ------------------------------------------------------------------
    COLUMN_BLOCKS = (("tool", "Tool settings and Apply"),
                     ("palettes", "Palette choice"),
                     ("view", "Selection on the skin, cage, symmetry, soft"))
    SECTION_NAMES = (("join", "Join, split, convert"), ("move", "Move by values"),
                     ("sketch", "Sketch"), ("images", "Reference images"),
                     ("analysis", "Analysis"), ("smoothing", "Smoothing, finish, handles"))
    SIMPLE_COLUMN = ("view",)

    def _all_column_keys(self) -> list:
        return [k for k, _t in self.COLUMN_BLOCKS] + [k for k, _t in self.SECTION_NAMES]

    def _load_column(self) -> set:
        """What the column shows, as the user last chose (the old Full column tick counts)."""
        st = QSettings()
        raw = st.value("subdiv/column/show", None)
        if raw is None:
            full = st.value("subdiv/column/full", False, type=bool)
            return set(self._all_column_keys()) if full else set(self.SIMPLE_COLUMN)
        if isinstance(raw, str):
            raw = [x for x in raw.split(",") if x]
        return {str(x) for x in raw} & set(self._all_column_keys())

    def _set_column(self, keys, save: bool = True) -> None:
        keys = set(keys) & set(self._all_column_keys())
        opened = keys - self._col_show
        self._col_show = keys
        if save:
            QSettings().setValue("subdiv/column/show", sorted(keys) or "")
            QSettings().setValue("subdiv/column/full", keys == set(self._all_column_keys()))
        for key, (head, _body) in zip(self._adv_keys, self._adv):
            if key in opened:                          # just ticked: show it open
                head.setChecked(True)
        self._apply_column()

    def _toggle_column(self, key: str, on: bool) -> None:
        keys = set(self._col_show)
        (keys.add if on else keys.discard)(key)
        self._set_column(keys)

    def _fill_column_menu(self, m) -> None:
        m.clear()
        allk = set(self._all_column_keys())
        a = m.addAction(T("Show everything"))
        a.triggered.connect(lambda _c=False: self._set_column(allk))
        a = m.addAction(T("Simple column"))
        a.triggered.connect(lambda _c=False: self._set_column(self.SIMPLE_COLUMN))
        m.addSeparator()
        for group in (self.COLUMN_BLOCKS, self.SECTION_NAMES):
            for key, text in group:
                a = m.addAction(T(text))
                a.setCheckable(True)
                a.setChecked(key in self._col_show)
                a.toggled.connect(lambda on, k=key: self._toggle_column(k, on))
            m.addSeparator()
        m.addAction(T("Put the palettes back at their first place"), self._reset_ribbons)

    def _column_mode(self, full: bool, save: bool = True) -> None:
        """Kept for older calls: everything, or the simple column."""
        self._set_column(self._all_column_keys() if full else self.SIMPLE_COLUMN, save)

    def _apply_column(self) -> None:
        """Show the blocks ticked in Column ▾. With the tool settings shown, a palette icon
        picks its tool and Apply runs it; without, the icon runs it at once and asks for its
        value in a small box."""
        shown = self._col_show
        full = "tool" in shown
        if self.full_box.isChecked() != full:
            self.full_box.setChecked(full)
        solo = getattr(self, "_solo", None)
        for key, (head, body) in zip(self._adv_keys, self._adv):
            vis = key in shown or head is solo
            head.setVisible(vis)
            body.setVisible(vis and head.isChecked())
        self._tool_box.setVisible(full)
        self._view_box.setVisible("view" in shown)
        pal = "palettes" in shown
        for i in range(self.palettes_box.count()):
            it = self.palettes_box.itemAt(i)
            w = it.widget()
            if w is not None:
                w.setVisible(pal)
            elif it.layout() is not None:
                lay = it.layout()
                for k in range(lay.count()):
                    if lay.itemAt(k).widget() is not None:
                        lay.itemAt(k).widget().setVisible(pal)
        for b in getattr(self, "_palette_extra", ()):
            b.setVisible(not full)
        if not self._building:
            self._sync()

    def _tool_clicked(self, key: str) -> None:
        """A palette icon: in the simple column it runs at once (asking for its value in
        a box when it needs one); in the full column it is picked, then Apply."""
        if self.full_box.isChecked():
            self._pick_tool(key)
            return
        self._menu_pos = None
        try:
            from PySide6.QtGui import QCursor
            self._menu_pos = QCursor.pos()
        except Exception:                                        # noqa: BLE001
            pass
        self._run_tool(key)

    def _fill_more_menu(self) -> None:
        m = self._more_menu
        m.clear()
        g = self.active_group()
        m.addAction(T("Import mesh…"), self._mesh_import)
        a = m.addAction(T("Export…"), self._mesh_export)
        a.setEnabled(g is not None)
        m.addAction(T("Convert the selected group to SubD"), self._convert_selected)
        others = [self.join_with.itemText(i) for i in range(self.join_with.count())
                  if self.join_with.itemData(i) is not None]
        jm = m.addMenu(T("Join with"))
        jm.setEnabled(g is not None and bool(others))
        for i in range(self.join_with.count()):
            if self.join_with.itemData(i) is None:
                continue
            jm.addAction(self.join_with.itemText(i),
                         lambda k=i: (self.join_with.setCurrentIndex(k), self.join()))
        a = m.addAction(T("Split"), self.split)
        a.setEnabled(g is not None)
        a = m.addAction(T("Close the volume"), self.close_volume)
        a.setEnabled(g is not None and bool(_state(g)[0].boundary_loops()))
        if g is not None and self._zone_info(g) is not None:
            m.addAction(T("End the work zone"), self.end_zone)
        else:
            a = m.addAction(T("Work on the selection"), self.start_zone)
            a.setEnabled(g is not None and bool(self._sels()))
        self._add_visibility(m)
        m.addSeparator()
        sm = m.addMenu(T("Smoothing"))
        cur = _state(g)[1] if g is not None else None
        for n in range(5):
            a = sm.addAction(str(n))
            a.setCheckable(True)
            a.setChecked(not self.auto.isChecked() and cur == n)
            a.triggered.connect(lambda _c=False, k=n: QTimer.singleShot(0, lambda: self._set_levels(k)))
        a = sm.addAction(T("Auto"))
        a.setCheckable(True)
        a.setChecked(self.auto.isChecked())
        a.triggered.connect(lambda _c=False: QTimer.singleShot(0, lambda: self._set_levels(None)))
        a = m.addAction(T("Zebra stripes"))
        a.setCheckable(True)
        a.setChecked(self.zebra_box.isChecked())
        a.triggered.connect(lambda _c=False: self.zebra_box.toggle())
        m.addAction(T("Reference images…"), lambda: self._open_section(T("Reference images")))
        m.addAction(T("Flip faces"), self.flip)
        m.addSeparator()
        m.addAction(T("Centre on origin"), lambda: self.to_origin("centre"))
        m.addAction(T("Set on the ground"), lambda: self.to_origin("ground"))
        m.addSeparator()
        a = m.addAction(T("Finish"), self.finish)
        a.setEnabled(g is not None)
        m.addSeparator()
        cm = _StayOpenMenu(T("Column"), m)
        self._fill_column_menu(cm)
        m.addMenu(cm)

    def _open_section(self, title: str) -> None:
        """Open one section (for settings with many fields). The simple column stays
        simple: only that section shows, until it is closed; the full column is shown
        only when the user ticks it."""
        for head, body in self._adv:
            if head.text() != title:
                continue
            key = self._adv_keys[self._adv.index((head, body))]
            if key not in self._col_show:               # not chosen for the column: shown
                prev = getattr(self, "_solo", None)      # alone until it is closed
                if prev is not None and prev is not head:
                    prev.setChecked(False)                   # (hides it)
                self._solo = head
                head.setVisible(True)
            head.setChecked(True)
            body.setVisible(True)
            sc = getattr(self, "_scroll", None)
            if sc is not None:
                QTimer.singleShot(0, lambda h=head: sc.ensureWidgetVisible(h, 0, 0))
            return

    def _convert_selected(self) -> None:
        """Convert the group selected in the model (or the one chosen in the list)."""
        sel = getattr(self.app.viewport.scene, "selection", ()) or ()
        for i in range(self.convertible.count()):
            gid = self.convertible.itemData(i)
            if any(getattr(x, "uid", None) == gid or x is gid for x in sel):
                self.convertible.setCurrentIndex(i)
                break
        else:
            k = self.convertible.findData("__loose__")
            if k >= 0 and self._loose()[0]:                    # plain faces are selected
                self.convertible.setCurrentIndex(k)
            else:
                self._say(T("Select a group in the model first"))
                return
        self.convert()

    def _section(self, parent, title: str, opened: bool = False, key: str | None = None):
        """A collapsible block (closed at first): returns its inner layout."""
        head = QToolButton()
        head.setText(title)
        head.setCheckable(True)
        head.setChecked(False)
        head.setAutoRaise(True)
        head.setArrowType(Qt.RightArrow)
        head.setToolButtonStyle(Qt.ToolButtonTextBesideIcon)
        body = QWidget()
        body.setVisible(False)
        inner = QVBoxLayout(body)
        inner.setContentsMargins(0, 0, 0, 0)

        def toggle(on, h=head, b=body):
            h.setArrowType(Qt.DownArrow if on else Qt.RightArrow)
            b.setVisible(on)
            if not on and getattr(self, "_solo", None) is h:     # a section opened alone
                self._solo = None                                 # (not chosen for the column)
                h.setVisible(False)                               # hides again once closed
        head.toggled.connect(toggle)
        parent.addWidget(head)
        parent.addWidget(body)
        self._adv.append((head, body))
        self._adv_keys.append(key or title)
        if opened:
            head.setChecked(True)
        return inner

    def _skin_mode_changed(self) -> None:
        self._skin = {}
        self.app.viewport.update()

    def _skin_of(self, g):
        """The smooth surface of the active group, rebuilt only when the cage or
        the smoothing level has changed."""
        cage, levels = _state(g)[0], _state(g)[1]
        if len(cage.faces) > 3000:
            levels = min(levels, 1)          # a body: one level is plenty to pick on
        key = (g.uid, levels, hash((tuple(cage.verts), tuple(map(tuple, cage.faces)),
                                    tuple(sorted(cage.creases.items())),
                                    tuple(sorted(cage.vcreases.items())))))
        if not isinstance(self._skin, dict):
            self._skin = {}
        got = self._skin.get(g.uid)
        if got is None or got[0] != key:
            if len(self._skin) > 8:
                self._skin.clear()
            got = self._skin[g.uid] = (key, subdiv_ops.build_skin(cage, levels))
        return got[1]

    def _warm_skin(self) -> None:
        """Rebuild the surface clicks are picked on while the mouse rests after an edit,
        so the next click on a large piece does not wait for it."""
        def warm():
            g = self.active_group()
            if g is not None and _state(g) is not None and self._drag is None:
                try:
                    self._skin_of(g)
                except Exception:                                # noqa: BLE001
                    pass
        QTimer.singleShot(250, warm)

    def _pick_on_skin(self, g, px: float, py: float, skip=()):
        cage = _state(g)[0]
        skin = self._skin_of(g)
        try:
            o, d = _host.pixel_ray(self.app.viewport, px, py)
        except Exception:                                        # noqa: BLE001
            return None
        if o is None or d is None:
            return None
        xs, ys, front = self.app.world_to_pixels(skin.verts)
        return subdiv_ops.pick_skin(cage, skin, xs, ys, front,
                                    px, py, (self._xyz(o), self._xyz(d)), skip=skip,
                                    only=self._pick_only())

    def _pick_only(self):
        """The kind a click may take when the filter is on points, edges or faces."""
        return {"points": "v", "edges": "e", "faces": "f"}.get(getattr(self, "pick_kind", ""))

    def pick_item(self, viewport, px: float, py: float, skip=()):
        g = self.active_group()
        if g is None:
            return None
        z = self._zone_info(g)
        if z is not None:                        # a work zone: only its own points, edges, faces
            hit = self._pick_item_any(g, px, py, skip)
            return hit if subdiv_zone.keep_in_zone([hit], z["sets"]) else None
        return self._pick_item_any(g, px, py, skip)

    def _pick_item_any(self, g, px: float, py: float, skip=()):
        only = self._pick_only()
        if self.show_cage.isChecked():
            hit = self._pick_on_cage(g, px, py, skip)
            if only is not None and hit is not None and hit[0] != only:
                hit = None                     # the filter: only that kind
            if hit is not None and (hit[0] != "f" or not self.skin_pick.isChecked()):
                return hit                     # a cage point or edge you aimed at
            if not self.skin_pick.isChecked():
                return hit
        if self.skin_pick.isChecked():
            return self._pick_on_skin(g, px, py, skip)
        return None

    def _pick_on_cage(self, g, px: float, py: float, skip=()):
        cage = _state(g)[0]
        xs, ys, front = self.app.world_to_pixels(np.array(cage.verts, dtype=float))
        z = self._zone_info(g)
        if z is not None:                        # the rest's points must not catch the click
            mask = np.zeros(len(cage.verts), bool)
            mask[list(z["sets"][1])] = True
            front = np.asarray(front, bool) & mask
        ray = None
        try:                                    # lets the face nearest the viewer win
            o, d = _host.pixel_ray(self.app.viewport, px, py)
            if o is not None and d is not None:
                ray = (self._xyz(o), self._xyz(d))
        except Exception:                                        # noqa: BLE001
            ray = None
        return subdiv_ops.pick(cage, xs.tolist(), ys.tolist(), front.tolist(), px, py,
                               ray=ray, skip=skip)

    # ---- changing the model ----------------------------------------------------------
    FAST_TRIS = 2500           # triangles of the light surface shown while you work
    HUGE_TRIS = 40000          # past this at level 1, edits show the cage until the pause
    REFINE_MS = 450            # the full surface is built after this long without an edit

    _mirroring = False

    def _commit(self, old, cage: Cage, levels: int, lines: str, final: bool = False) -> None:
        stack = getattr(self.app.viewport.history, "undo_stack", None)
        before = stack[-1] if stack else None
        self._commit_core(old, cage, levels, lines, final)
        if self._mirroring or old is None:
            return
        stack = getattr(self.app.viewport.history, "undo_stack", None)
        if stack is not None and (not stack or stack[-1] is before):
            return                                # nothing was applied
        g = self.active_group()
        if g is not None and ((g.ext or {}).get(subdiv_group.KEY) or {}).get("mirror"):
            self._mirroring = True
            try:
                self.mirror_partner(g)
            finally:
                self._mirroring = False
                self.active_uid = g.uid

    def mirror_partner(self, g, amend=True) -> None:
        """``g`` changed: its kept mirror piece becomes its exact mirror again, in the same
        undo step."""
        tie = ((g.ext or {}).get(subdiv_group.KEY) or {}).get("mirror")
        if not tie or _state(g) is None:
            return
        other = next((x for x in self.app.scene.groups if x.uid == tie.get("uid")), None)
        if other is None or _state(other) is None:
            g.ext[subdiv_group.KEY].pop("mirror", None)
            return
        m = subdiv_group.mirror_cage(_state(g)[0], tie["point"], tie["normal"])
        _c, levels, lines = _state(other)
        new = subdiv_group.build_group(m, levels, Group, Mesh, QVector3D, name=other.name,
                                       lines=lines)
        subdiv_group.carry_over(other, new)
        vp = self.app.viewport
        stack = getattr(vp.history, "undo_stack", [])
        top = stack[-1] if stack else None
        cmd = _Swap(other, new)
        if not (amend and top is not None and _host.can_amend() and _host.amend_last(top, cmd)):
            vp.history.execute(cmd)

    def lift_piece_symmetry(self) -> None:
        g = self.active_group()
        tie = ((g.ext or {}).get(subdiv_group.KEY) or {}).get("mirror") if g is not None else None
        if not tie:
            return
        other = [x for x in self.app.scene.groups if x.uid == tie.get("uid")]
        src = g if ((g.ext or {}).get(subdiv_group.KEY) or {}).get("link") else (other or [g])[0]
        self.sketch_panel.split_pieces(groups=[src])
        for x in [g] + other:                     # whatever is left of the tie
            ((x.ext or {}).get(subdiv_group.KEY) or {}).pop("mirror", None)
        self._say(T("Symmetry lifted ({n})", n=1))

    def _commit_core(self, old, cage: Cage, levels: int, lines: str, final: bool = False) -> None:
        vp = self.app.viewport
        prior = _state(old)[0] if old is not None and _state(old) is not None else None
        same_faces = prior is not None and len(prior.faces) == len(cage.faces) \
            and prior.faces == cage.faces              # points moved only: winding unchanged
        if not same_faces and not cage.is_consistent():
            cage.orient()                   # mixed winding shows as blue back faces
        if self.auto.isChecked():
            levels = subdiv_group.auto_levels(cage)
        if old is not None and self._zone_info(old) is not None:
            self._commit_zone(old, cage, levels, lines)
            return
        if old is not None and self._tiled_size(old, cage, levels):
            if self._commit_tiles(old, cage, levels, lines, whole=final):
                return
        if old is not None and self._commit_in_place(old, cage, levels, lines):
            return
        light = levels
        if not final and self.fast_edit.isChecked() and levels >= 1:
            # a very large cage (a whole body): while you work, the cage itself is shown,
            # the smooth surface follows at the pause
            light = 0 if subdiv_group.triangle_count(cage, 1) > self.HUGE_TRIS else 1
            for lv in range(levels, light, -1):
                if subdiv_group.triangle_count(cage, lv) <= self.FAST_TRIS:
                    light = lv
                    break
        name = old.name if old is not None else "SubD"
        new = subdiv_group.build_group(cage, light, Group, Mesh, QVector3D,
                                       name=name, lines=lines)
        if light != levels:                 # the group remembers the real smoothing
            new.ext[subdiv_group.KEY]["levels"] = int(levels)
        if old is not None:
            subdiv_group.carry_over(old, new)
        cmd = _Swap(old, new)
        self._refine_gen += 1
        vp.history.execute(cmd)
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not apply: {err}", err=err))
            return
        self.active_uid = new.uid
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        vp.update()
        if light != levels:
            gen = self._refine_gen
            QTimer.singleShot(self.REFINE_MS, lambda: self._refine(gen, cmd, new, cage, levels, lines))

    _refine_gen = 0

    # ---- work zone: edit a part of a large piece without detaching it ------------------
    _ZONE_CACHE: dict = {}

    def _zone_info(self, g):
        """The work zone of ``g`` (edit faces, shown faces, zone sets, rest group), or None."""
        if g is None:
            return None
        data = ((getattr(g, "ext", None) or {}).get(subdiv_group.KEY) or {}).get("zone")
        if not data:
            return None
        st = _state(g)
        if st is None:
            return None
        cage = st[0]
        key = (id(data), id(cage), len(cage.faces))
        hit = self._ZONE_CACHE.get(g.uid)
        if hit is not None and hit[0] == key:
            return hit[1]
        edit = {int(i) for i in data.get("edit", ()) if 0 <= int(i) < len(cage.faces)}
        show = {int(i) for i in data.get("show", ()) if 0 <= int(i) < len(cage.faces)}
        rest = next((x for x in self.app.scene.groups
                     if (getattr(x, "ext", None) or {}).get(subdiv_group.ZONE_REST) == g.uid), None)
        info = {"edit": edit, "show": show, "rest": rest,
                "sets": subdiv_zone.zone_sets(cage, edit)}
        self._ZONE_CACHE.clear()
        self._ZONE_CACHE[g.uid] = (key, info)
        return info

    @staticmethod
    def _set_zone_data(g, edit, show) -> None:
        g.ext[subdiv_group.KEY]["zone"] = {"edit": sorted(int(i) for i in edit),
                                           "show": sorted(int(i) for i in show)}

    def start_zone(self) -> None:
        """Work on the selected faces: the piece stays whole, only the zone (and two rings
        of faces around it) is rebuilt at each edit; the rest waits as it is."""
        g = self.active_group()
        if g is None or self._zone_info(g) is not None:
            return
        cage, levels, lines = _state(g)
        picked = subdiv_zone.faces_of(cage, self._sels())
        if not picked:
            self._say(T("Select the faces to work on first (click, box, lasso or brush)"))
            return
        try:
            edit, show = subdiv_zone.start(cage, picked)
        except ValueError:
            self._say(T("That is the whole piece: select only a part of it"))
            return
        if self.auto.isChecked():
            levels = subdiv_group.auto_levels(cage)
        rest_faces = set(range(len(cage.faces))) - show
        g_zone = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D, name=g.name,
                                          lines=lines, only=show)
        subdiv_group.carry_over(g, g_zone)
        self._set_zone_data(g_zone, edit, show)
        g_rest = subdiv_group.build_rest(cage, levels, rest_faces, Group, Mesh, QVector3D,
                                         g.uid, name=f"{g.name} — {T('rest')}", lines=lines)
        g_rest.layer, g_rest.material = g.layer, g.material
        vp = self.app.viewport
        vp.history.execute(_ReplaceGroups([g], [g_zone, g_rest]))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not apply: {err}", err=err))
            return
        self.active_uid = g_zone.uid
        self._clear_sel()
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self._say(T("Work zone: {n} faces to edit (the rest of the piece stays as it is). "
                    "More ▸ End the work zone when done", n=len(edit)))
        self.refresh()
        self._sync()
        vp.update()

    def end_zone(self, g=None) -> None:
        """The whole piece shown as one surface again."""
        g = g or self.active_group()
        z = self._zone_info(g)
        if z is None:
            self._say(T("No work zone here"))
            return
        cage, levels, lines = _state(g)
        if self.auto.isChecked():
            levels = subdiv_group.auto_levels(cage)
        new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D, name=g.name,
                                       lines=lines)
        subdiv_group.carry_over(g, new)
        new.ext[subdiv_group.KEY].pop("zone", None)
        vp = self.app.viewport
        vp.history.execute(_ReplaceGroups([g, z["rest"]], [new]))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not apply: {err}", err=err))
            return
        self.active_uid = new.uid
        self._clear_sel()
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self._say(T("Work zone ended: the whole piece again ({n} faces)", n=len(cage.faces)))
        self.refresh()
        self._sync()
        vp.update()

    def _commit_zone(self, old, cage: Cage, levels: int, lines: str) -> None:
        """An edit inside a work zone: only the zone's surface is rebuilt, unless the change
        reaches the rest (then both, once)."""
        z = self._zone_info(old)
        before = _state(old)[0]
        edit, show, kept = subdiv_zone.update(before, cage, z["edit"], z["show"])
        if kept and show == z["show"] and self._commit_in_place(old, cage, levels, lines,
                                                                 only=z["show"]):
            return
        vp = self.app.viewport
        new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D, name=old.name,
                                       lines=lines, only=show)
        subdiv_group.carry_over(old, new)
        self._set_zone_data(new, edit, show)
        olds, news = [old], [new]
        if not kept:
            rest_faces = set(range(len(cage.faces))) - show
            rest = subdiv_group.build_rest(cage, levels, rest_faces, Group, Mesh, QVector3D,
                                           old.uid, name=f"{old.name} — {T('rest')}",
                                           lines=lines)
            if z["rest"] is not None:
                rest.layer, rest.material = z["rest"].layer, z["rest"].material
                olds.append(z["rest"])
            news.append(rest)
        self._refine_gen += 1
        vp.history.execute(_ReplaceGroups(olds, news))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not apply: {err}", err=err))
            return
        self.active_uid = new.uid
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        vp.update()

    # ---- tiles: a large piece rebuilds only the part of its surface an edit reaches ----
    TILE_TRIS = 24000          # past this many triangles a piece is cut into tiles
    TILE_PART_TRIS = 5000      # about this many triangles per tile

    def _tiled_size(self, g, cage: Cage, levels: int):
        """The tile size (in cage faces) when ``g`` is (or should be) cut into tiles."""
        try:
            tris = subdiv_group.triangle_count(cage, levels)
        except Exception:                                    # noqa: BLE001
            return 0
        if tris <= self.TILE_TRIS and subdiv_group.own_faces(g) is None:
            return 0
        per_face = max(1.0, tris / max(1, len(cage.faces)))
        return max(16, int(self.TILE_PART_TRIS / per_face))

    def _commit_tiles(self, old, cage: Cage, levels: int, lines: str, whole=False) -> bool:
        """An edit on a large piece: rebuild the piece's own part of the surface and only
        the tiles the change reaches. False when it does not apply (then a whole rebuild)."""
        vp = self.app.viewport
        try:
            size = self._tiled_size(old, cage, levels)
            before = _state(old)[0]
            own = subdiv_group.own_faces(old)
            parts = subdiv_group.tiles_of(old)
            present = {str(t.uid): t for t in subdiv_group.tile_groups(vp.scene.groups, old)}
            look = ((old.ext or {}).get(subdiv_group.KEY) or {}).get("tiles") or {}
            if (whole or set(parts) - set(present)
                    or look.get("levels", levels) != levels or look.get("lines", lines) != lines):
                own = None                                   # cut the whole surface again
            own_new, kept, dropped, fresh = subdiv_tiles.plan(before, cage, own, parts, size)
            if not subdiv_tiles.check(cage, own_new, kept, fresh):
                return False
            if (own is not None and not dropped and not fresh
                    and sorted(own_new) == sorted(subdiv_tiles.follow(before, cage, own)[0])
                    and len(before.faces) == len(cage.faces)
                    and self._commit_in_place(old, cage, levels, lines, only=set(own))):
                return True                                  # points moved inside our part
            new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                           name=old.name, lines=lines, only=set(own_new))
            subdiv_group.carry_over(old, new)
            news, ids = [new], {k: sorted(v) for k, v in kept.items()}
            for faces in fresh:
                t = subdiv_group.build_tile(cage, levels, faces, Group, Mesh, QVector3D,
                                            old.uid, name=f"{old.name} — {T('part')}",
                                            lines=lines)
                t.layer, t.material, t.hidden = old.layer, old.material, old.hidden
                news.append(t)
                ids[str(t.uid)] = sorted(int(i) for i in faces)
            new.ext[subdiv_group.KEY]["tiles"] = {"own": sorted(int(i) for i in own_new),
                                                  "parts": ids, "levels": int(levels),
                                                  "lines": lines}
        except Exception:                                    # noqa: BLE001
            log.exception("SubD tiles")
            return False
        olds = [old] + [present[k] for k in dropped if k in present]
        self._refine_gen += 1
        vp.history.execute(_ReplaceGroups(olds, news))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not apply: {err}", err=err))
            return True
        self.active_uid = new.uid
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        vp.update()
        self._warm_skin()
        return True

    def _commit_in_place(self, old, cage: Cage, levels: int, lines: str, only=None) -> bool:
        """Same faces as the group's surface (points moved, pulled, turned): move the
        surface's points instead of rebuilding it. False when it does not apply."""
        try:
            if not subdiv_group.can_update_in_place(old, cage, levels, lines, only):
                return False
            old_pos = subdiv_group.positions_of(old)
            new_pos = subdiv_group.new_positions(old, cage, levels)
            new_ext = subdiv_group.ext_after_move(old, cage, levels, lines, new_pos)
            cmd = _MoveInPlace(old, old.ext, new_ext, old_pos, new_pos, QVector3D)
        except Exception:                                    # noqa: BLE001
            log.exception("SubD in-place update")
            return False
        vp = self.app.viewport
        self._refine_gen += 1                                # a waiting refine is stale now
        vp.history.execute(cmd)
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not apply: {err}", err=err))
            return True
        self.active_uid = old.uid
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        vp.update()
        self._warm_skin()
        return True

    def _refine(self, gen, cmd, light, cage: Cage, levels: int, lines: str) -> None:
        """Pause reached: swap the light surface for the full one, inside the same undo step."""
        vp = self.app.viewport
        try:
            if gen != self._refine_gen or self._drag is not None or self._live is not None \
                    or self._box_dlg is not None:
                if gen == self._refine_gen:               # busy: look again shortly
                    QTimer.singleShot(self.REFINE_MS, lambda: self._refine(gen, cmd, light, cage,
                                                                           levels, lines))
                return
            groups = vp.scene.groups
            stack = getattr(vp.history, "undo_stack", [])
            if light not in groups or not stack or stack[-1] is not cmd:
                if light in groups:                       # another action came first
                    self._say(T("Light surface kept: press Update look for the full smoothing"))
                return
            full = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                            name=light.name, lines=lines)
            subdiv_group.carry_over(light, full)
            if _host.can_amend():                         # 0.6.6+: the official way
                if not _host.amend_last(cmd, _Swap(light, full)):
                    self._say(T("Light surface kept: press Update look for the full smoothing"))
                    return
            else:                                         # older hosts: refine the step
                groups[groups.index(light)] = full
                cmd.new = full
            sel = getattr(vp.scene, "selection", None)
            if sel is not None and light in sel:          # still selected whole: the full
                sel.discard(light)                        # surface takes its place there
                sel.add(full)
            vp.scene.version += 1
            if self.active_uid == light.uid:              # (the same uid: just keep it)
                self.active_uid = full.uid
            notify = getattr(vp, "notify_scene_changed", None)
            if callable(notify):
                notify()
            vp.update()
        except Exception:                                  # noqa: BLE001
            log.exception(T("SubD drag failed"))

    def _finish_levels(self, cage, levels: int) -> int:
        """The smoothing level to finish with, from the Finish detail menu."""
        pick = self.finish_detail.currentData()
        if pick == "auto":
            return max(1, subdiv_group.auto_levels(cage, FINISH_BUDGET))
        return pick or levels

    def _separate(self) -> bool:
        """Several faces: Ctrl (or the check box) extrudes with a separating edge instead of
        just pulling them along their normals."""
        from PySide6.QtWidgets import QApplication
        return bool(QApplication.keyboardModifiers() & Qt.ControlModifier) \
            or self.extr_sep.isChecked()

    def _mode(self) -> str:
        """The combo that goes with the current tool: wall side for Shell, cut
        style for Divide, the axis for the rest."""
        if self.tool == "shell":
            return self.side.currentData()
        if self.tool == "divide":
            return self.cut.currentData()
        if self.tool in ("loft", "sweep"):
            return self.ends.currentData()
        return self.axis.currentData()

    def _apply_many(self, cage: Cage):
        """Several items are selected: Edit cage moves them together along the
        chosen axis, and Crease sets the sharpness of all their edges."""
        if self.tool == "crease":                      # round off / sharpen them all
            return subdiv_ops.crease_items(cage, self._sels(), self._metres())
        if self.tool == "grow_edge":                   # a whole contour (repeated click)
            return subdiv_ops.grow_items(cage, self._sels(), self._metres(),
                                         self.axis.currentData())
        if self.tool == "squeeze":                     # a whole contour, or any selection
            return subdiv_ops.squeeze_items(cage, self._sels(), self._metres(),
                                            self.axis.currentData())
        if self.tool == "bevel":                       # every edge of a loop
            return subdiv_ops.bevel_items(cage, self._sels(), self._metres())
        if self.tool == "slide":
            return subdiv_ops.slide_items(cage, self._sels(), self._metres())
        if self.tool == "loft":
            return subdiv_ops.loft_items(cage, self._sels(), self._metres(), self._mode(),
                                         twist_deg=float(self.twist.value()))
        if self.tool == "sweep":
            return subdiv_ops.sweep_items(cage, self._sels(), self._metres(), self._mode())
        if self.tool == "grow_face":                   # several faces along their normals
            return subdiv_ops.grow_faces(cage, self._sels(), self._metres(),
                                         separate=self._separate())
        if self.tool == "bridge":                      # click one end, Shift+click the other
            sels = self._sels()
            if len(sels) > 2 and all(x and x[0] == "f" for x in sels):
                return subdiv_ops.bridge_faces(cage, sels, self._metres())
            if len(sels) == 2 and all(x and x[0] == "f" for x in sels) \
                    and len(subdiv_ops._regions(cage, [x[1] for x in sels])) == 1:
                return subdiv_ops.bridge_faces(cage, sels, self._metres())     # one group: error text
            if len(sels) != 2:
                raise ValueError(T("Bridge: select two faces (click one, Shift+click the other)"))
            return subdiv_ops.bridge_two(cage, sels[0], sels[1], self._metres())
        if self.tool != "edit":
            raise ValueError(T("Several items are selected: use Edit cage, Crease, Bevel, "
                             "Slide, Loft or Sweep on them, or click one item for this tool"))
        vec = AXIS_VEC.get(self.axis.currentData())
        if vec is None:
            raise ValueError(T("Choose X, Y or Z to move several items together"))
        delta = tuple(c * self._metres() for c in vec)
        subdiv_ops.symmetric_move(cage, subdiv_ops.vertex_union(cage, self._sels()),
                                  delta, cage.sym, self._soft())
        return subdiv_ops.Result(None, "Moved")

    def _compute(self):
        """Run the current tool on a copy of the cage: ``(group, cage, levels, lines,
        result)``. Nothing is changed in the model."""
        g = self.active_group()
        loose = self._loose_for_tool()
        if g is None and loose is None:
            raise ValueError(T("Create a SubD box first, or choose a SubD group"))
        if g is None:
            cage, levels, lines = Cage(), int(self.levels.value()), self.lines.currentData()
        else:
            cage, levels, lines = _state(g)
            cage = cage.copy()
        if loose is not None:
            loops, segments = loose
            if self.tool == "revolve":
                res = subdiv_ops.revolve_loose(cage, self._sels(), loops, segments,
                                               self._metres(), self._mode())
            elif self.tool == "loft":
                res = subdiv_ops.loft_loose(cage, self._sels(), loops, self._metres(),
                                            self._mode(), twist_deg=float(self.twist.value()))
            else:
                res = subdiv_ops.sweep_loose(cage, self._sels(), loops, segments,
                                             self._metres(), self._mode())
        elif self.extra:
            res = self._apply_many(cage)
        else:
            res = subdiv_ops.apply_tool(
                cage, self.tool, self.sel, self._metres(),
                self._mode(), self.pending, sym=cage.sym, soft=self._soft())
        return g, cage, levels, lines, res

    def apply(self) -> None:
        try:
            if self.tool == "create":
                self._create()
                return
            g, cage, levels, lines, res = self._compute()
        except ValueError as exc:
            self._say(str(exc))
            return
        if res.pending is not None:                    # Bridge: first opening noted
            self.pending = res.pending
            self._say(res.message)
            self._sync()
            return
        self.pending = None
        self._bridge_first = None
        self._auto_ghost = None
        self._commit(g, cage, levels, lines)
        self.sel = res.selection
        self.extra = []
        self._say(res.message)
        self._sync()

    def _create(self) -> None:
        size = self._metres()
        half = size / 2                              # one bottom corner on the origin,
        cage = Cage.box((size, size, size), center=(half, half, half))   # base on the ground
        sharp = 0
        if self.sharp_create.isChecked() and self.angle.value() > 0:
            sharp = cage.crease_by_angle(float(self.angle.value()), 4.0)
        self.pending = None
        self._commit(None, cage, int(self.levels.value()), self.lines.currentData())
        self._clear_sel()
        self._say(T("Sharp-edged SubD box created — click a point, edge or face of the cage")
                  if sharp else T("SubD box created — click a point, edge or face of the cage"))
        self._sync()

    # ---- symmetry ---------------------------------------------------------------------
    def _write_settings(self, g, cage: Cage, levels: int, lines: str, note: str) -> None:
        """Store changed cage settings without rebuilding the surface."""
        vp = self.app.viewport
        ext = subdiv_group.make_ext(cage, levels, lines, g.mesh)
        for k, v in ((g.ext or {}).get(subdiv_group.KEY) or {}).items():
            if k in ("zone", "tiles", "link", "mirror"):   # zone, tiles, curve link, mirror stay
                ext[subdiv_group.KEY][k] = v
        vp.history.execute(_SetExt(g, ext))
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self._say(note)
        vp.update()

    def _plane_centre(self, cage: Cage):
        lo, hi = cage.bounds()
        return tuple((lo[i] + hi[i]) / 2 for i in range(3)), self.sym_axis.currentData()

    def _sym_toggled(self, on: bool) -> None:
        g = self.active_group()
        if g is None:
            self.sym_box.blockSignals(True)
            self.sym_box.setChecked(False)
            self.sym_box.blockSignals(False)
            self._say(T("Create or choose a SubD group first"))
            return
        cage, levels, lines = _state(g)
        cage = cage.copy()
        if cage.sym is None:
            point, normal = self._plane_centre(cage)
            cage.sym = {"on": on, "point": point, "normal": normal}
        else:
            cage.sym["on"] = on
        note = T("Symmetry on") if on else T("Symmetry off")
        if on:
            n = len(subdiv_ops.unpaired(cage, cage.sym))
            if n:
                note = T("Symmetry on — {n} points have no mirror point and move alone: "
                         "right-click ▸ Make symmetric", n=n)
        self._write_settings(g, cage, levels, lines, note)

    # ---- cutting and booleans ---------------------------------------------------------
    _bool_other = None

    def _cut_opt(self, key, default):
        v = QSettings().value("subdiv/" + key, default)
        if isinstance(default, bool):
            return v in (True, "true", "1", 1)
        if isinstance(default, int):
            try:
                return int(v)
            except (TypeError, ValueError):
                return default
        return str(v)

    def _set_cut_opt(self, key, value) -> None:
        QSettings().setValue("subdiv/" + key, value)

    def _cut_menu(self, menu, g) -> None:
        """Right-click ▸ Cut and booleans: cut the active piece with the sketch plane or
        the plane of a selected face; combine it with the piece that was active before."""
        sub = menu.addMenu(T("Cut and booleans"))
        sub.aboutToShow.connect(lambda: self._aim_bool(True))
        sub.aboutToHide.connect(lambda: self._aim_bool(False))
        sub.addAction(T("Cut with the sketch plane"), lambda: self.cut_with_plane("sketch"))
        if self.sketch_panel._chosen():
            sub.addAction(T("Cut along the chosen curve (pieces)"),
                          lambda: self.cut_with_curve("split"))
            sub.addAction(T("Knife along the chosen curve (new edges)"),
                          lambda: self.cut_with_curve("knife"))
        if any(x and x[0] == "f" for x in self._sels()):
            sub.addAction(T("Cut with the plane of the selected face"),
                          lambda: self.cut_with_plane("face"))
        other = next((x for x in self.app.scene.groups
                      if x.uid == self._bool_other and x is not g and _state(x) is not None),
                     None)
        if other is not None:
            sub.addSeparator()
            a, b = other.name or "SubD", g.name or "SubD"
            sub.addAction(T("Union of «{a}» and «{b}»", a=a, b=b),
                          lambda: self.boolean_with(other, g, "union"))
            sub.addAction(T("«{a}» minus «{b}»", a=a, b=b),
                          lambda: self.boolean_with(other, g, "subtract"))
            sub.addAction(T("«{a}» minus «{b}»", a=b, b=a),
                          lambda: self.boolean_with(g, other, "subtract"))
            sub.addAction(T("Intersection of «{a}» and «{b}»", a=a, b=b),
                          lambda: self.boolean_with(other, g, "intersect"))
            sub.addAction(T("Cut «{a}» with «{b}»", a=a, b=b),
                          lambda: self.boolean_with(other, g, "split"))
        else:
            sub.addSeparator()
            hint = sub.addAction(T("Booleans: make the first piece active, then right-click "
                                   "the second one"))
            hint.setEnabled(False)
        sub.addSeparator()
        self._cut_options(sub.addMenu(T("Options")))

    def _cut_options(self, opts) -> None:
        grp_keep = [("both", T("Keep both sides")), ("front", T("Keep the front side")),
                    ("back", T("Keep the back side"))]
        cur = self._cut_opt("cut_keep", "both")
        for key, label in grp_keep:
            act = opts.addAction(label, lambda k=key: self._set_cut_opt("cut_keep", k))
            act.setCheckable(True)
            act.setChecked(cur == key)
        opts.addSeparator()
        act = opts.addAction(T("Close the cut"),
                             lambda: self._set_cut_opt("cut_cap",
                                                       not self._cut_opt("cut_cap", True)))
        act.setCheckable(True)
        act.setChecked(self._cut_opt("cut_cap", True))
        opts.addSeparator()
        cur = self._cut_opt("cut_seam", "sharp")
        for key, label in (("sharp", T("Sharp seam")), ("soft", T("Softened seam")),
                           ("none", T("Smooth seam"))):
            act = opts.addAction(label, lambda k=key: self._set_cut_opt("cut_seam", k))
            act.setCheckable(True)
            act.setChecked(cur == key)
        act = opts.addAction(T("Knife: crease the new edges"),
                             lambda: self._set_cut_opt(
                                 "knife_seam", "none" if self._cut_opt("knife_seam", "none")
                                 != "none" else "sharp"))
        act.setCheckable(True)
        act.setChecked(self._cut_opt("knife_seam", "none") != "none")
        opts.addSeparator()
        cur = self._cut_opt("bool_refine", -1)
        act = opts.addAction(T("Booleans: refine the cages when light (auto)"),
                             lambda: self._set_cut_opt("bool_refine", -1))
        act.setCheckable(True)
        act.setChecked(cur < 0)
        for n in (0, 1, 2):
            act = opts.addAction(T("Booleans: refine the cages {n}×", n=n),
                                 lambda k=n: self._set_cut_opt("bool_refine", k))
            act.setCheckable(True)
            act.setChecked(cur == n)
        act = opts.addAction(T("Keep the second piece"),
                             lambda: self._set_cut_opt("bool_keep",
                                                       not self._cut_opt("bool_keep", False)))
        act.setCheckable(True)
        act.setChecked(self._cut_opt("bool_keep", False))

    def _plane_for_cut(self, how, g):
        cage = _state(g)[0]
        if how == "face":
            fs = [x[1] for x in self._sels() if x and x[0] == "f"]
            if not fs:
                return None
            f = cage.faces[fs[0]]
            P = np.asarray([cage.verts[i] for i in f], float)
            n = np.zeros(3)
            for k in range(len(P)):                      # Newell's normal
                a, b = P[k], P[(k + 1) % len(P)]
                n += np.array([(a[1] - b[1]) * (a[2] + b[2]), (a[2] - b[2]) * (a[0] + b[0]),
                               (a[0] - b[0]) * (a[1] + b[1])])
            L = np.linalg.norm(n)
            return (P.mean(axis=0), n / L) if L > 0 else None
        view, off = self.sketch_panel._plane()
        inn = sketch.plane_axes(view)[2]
        point = np.zeros(3)
        point[inn] = off
        n = np.zeros(3)
        n[inn] = 1.0
        return point, n

    def _result_group(self, src, cage, name=None):
        _c, levels, lines = _state(src)
        new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                       name=name or src.name, lines=lines)
        return new

    def cut_with_plane(self, how="sketch") -> None:
        """Cut the active piece with a plane: the sketch plane, or the plane of the
        selected face. One undo step; the pieces keep the piece's settings."""
        from . import boolean as subdiv_bool
        g = self.active_group()
        if g is None or _state(g) is None:
            return
        pl = self._plane_for_cut(how, g)
        if pl is None:
            self._say(T("Select a face first"))
            return
        cage = _state(g)[0]
        keep = self._cut_opt("cut_keep", "both")
        try:
            pieces, info = subdiv_bool.cut_plane(
                cage, pl[0], pl[1], keep, self._cut_opt("cut_cap", True),
                self._cut_opt("cut_seam", "sharp"), 0, True)
        except Exception:                                        # noqa: BLE001
            log.exception("cut")
            self._say(T("The cut failed"))
            return
        if not info.get("cut") or not pieces:
            self._say(T("The plane does not cross the piece"))
            return
        pairs = []
        for n, c in enumerate(pieces):
            c.sym = cage.sym
            new = self._result_group(g, c, None if n == 0 else f"{g.name} ({n + 1})")
            if n == 0:
                subdiv_group.carry_over(g, new)
                self._unlink(new)
                pairs.append((g, new))
            else:
                pairs.append((None, new))
        self.app.viewport.history.execute(_SwapMany(pairs))
        self.active_uid = pairs[0][1].uid
        self._clear_sel()
        self.refresh()
        self._say(T("Cut: {n} pieces", n=len(pieces)) if len(pieces) > 1
                  else T("Cut: one side kept"))

    def _curve_dirs(self, c, P):
        """Which way a curve cuts through a body: the sight line it was drawn along on
        the piece, or the normal of its plane."""
        how = (c.get("skin") or {}).get("how") or {}
        if how.get("dir") is not None:
            return np.asarray(how["dir"], float)
        if how.get("eye") is not None:
            return P - np.asarray(how["eye"], float)
        n = self.sketch_panel._tilted_normal(c)
        if n is not None:
            return np.asarray(n, float)
        d = np.zeros(3)
        d[sketch.plane_axes(c["view"])[2]] = 1.0
        return d

    def cut_with_curve(self, mode="split") -> None:
        """Cut the active piece along the chosen sketch curve(s): ``split`` into pieces
        (each closed along the cut), or ``knife``: new edges along the curve, one piece.
        The curve cuts straight through the body along the line it was drawn along
        (on the piece) or along its plane's normal."""
        from . import boolean as subdiv_bool
        sk = self.sketch_panel
        cs = [c for c in sk._chosen() if len(c.get("pts") or ()) >= 2]
        if not cs:
            self._say(T("Choose a sketch curve first"))
            return
        g = self.active_group()
        if g is None or _state(g) is None:
            mid = np.asarray(cs[0]["pts"], float).mean(axis=0)
            best = None
            for x in self.app.scene.groups:
                if _state(x) is None or getattr(x, "hidden", False):
                    continue
                V = np.asarray(_state(x)[0].verts, float)
                d = float(np.linalg.norm(V.mean(axis=0) - mid))
                if best is None or d < best[0]:
                    best = (d, x)
            g = best[1] if best else None
        if g is None:
            self._say(T("No SubD piece to cut"))
            return
        cage = _state(g)[0]
        V = np.asarray(cage.verts, float)
        diag = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
        refine = self._cut_opt("bool_refine", -1)
        if refine < 0:
            refine = 1 if len(cage.faces) <= 1500 else 0
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            work = cage
            pieces, info, made = None, {"cut": False}, 0
            levels, sheets = 0, []
            for c in cs:
                P = np.asarray(c["pts"], float)
                # split: straight through the whole body; knife: only the surface the
                # curve lies on (the far side of the body is not touched)
                reach = diag * 1.5 if mode == "split" or not c.get("skin") else diag * 0.06
                dirs = self._curve_dirs(c, P)
                if mode == "split":
                    ext = diag * 1.5
                elif c.get("closed"):
                    ext = 0.0
                else:                              # a short line inside a face: to its sides
                    Vw = np.asarray(work.verts, float)
                    el = [float(np.linalg.norm(Vw[f[k]] - Vw[f[(k + 1) % len(f)]]))
                          for f in work.faces for k in range(len(f))]
                    ext = subdiv_bool.ends_to_edges(work, P, dirs, reach,
                                                    2.0 * (float(np.mean(el)) if el else diag))
                sheet = subdiv_bool.curve_sheet(P, dirs, reach, bool(c.get("closed")), ext)
                if sheet is None:
                    continue
                if mode == "split" and pieces:
                    break                          # several curves: one split at a time
                if mode == "knife":                # like a knife tool: on the cage itself
                    k, inf = subdiv_bool.knife_follow(work, sheet,
                                                      self._cut_opt("knife_seam", "none"))
                    levels += inf.get("levels", 0)
                    sheets.append(sheet)
                    if inf.get("cut"):             # the new edges must not swell the shape
                        k = subdiv_bool.refit(k, cage)
                    got = [k] if inf.get("cut") else None
                    inf.setdefault("lost", 0)
                else:                              # parted along new cage edges
                    got, inf = subdiv_bool.split_along(work, sheet,
                                                       self._cut_opt("cut_seam", "sharp"),
                                                       self._cut_opt("cut_cap", True))
                if got:
                    pieces, info = got, inf
                    made += 1
                    if mode == "knife":
                        work = got[0]              # the next curve cuts the new cage
        except Exception:                                        # noqa: BLE001
            log.exception("curve cut")
            pieces, info = None, {"cut": False}
        finally:
            QApplication.restoreOverrideCursor()
        if not pieces:
            self._say(T("The curve does not cut the piece right through") if mode == "split"
                      else T("The curve does not cross the piece"))
            return
        pairs = []
        for n, c in enumerate(pieces):
            c.sym = cage.sym if mode == "knife" else None
            new = self._result_group(g, c, None if n == 0 else f"{g.name} ({n + 1})")
            if n == 0:
                subdiv_group.carry_over(g, new)
                self._unlink(new)
                pairs.append((g, new))
            else:
                pairs.append((None, new))
        self.app.viewport.history.execute(_SwapMany(pairs))
        self.active_uid = pairs[0][1].uid
        self._clear_sel()
        self.refresh()
        if mode == "knife":
            self._flash_new_edges(pairs[0][1], len(cage.verts),
                                  self._edges_on_sheets(pieces[0], sheets))
        msg = (T("Cut along the curve: {n} pieces", n=len(pieces)) if mode == "split"
               else T("New edges along {n} curves (the piece stays whole — to cut it in two, "
                      "use Cut a piece in two)", n=made))
        if info.get("lost"):
            msg += " — " + T("{n} small crossings could not be cut", n=info["lost"])
        if mode == "knife" and levels:
            msg += " — " + T("cage made {n}x denser so the edges follow the curve", n=levels)
        self._say(msg)

    @staticmethod
    def _edges_on_sheets(cage, sheets):
        """The cage edges lying along the knife's sheets (the edges the knife made)."""
        from . import boolean as subdiv_bool
        if not sheets:
            return None
        V = np.asarray(cage.verts, float)
        E = sorted({ekey(f[k], f[(k + 1) % len(f)]) for f in cage.faces for k in range(len(f))})
        if not E:
            return None
        A = np.asarray([V[a] for a, _b in E])
        B = np.asarray([V[b] for _a, b in E])
        size = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
        on = np.zeros(len(E), bool)
        for sh in sheets:
            d = np.maximum.reduce([subdiv_bool._off_sheet(A + (B - A) * t, sh)
                                   for t in (0.0, 0.5, 1.0)])
            on |= d < 0.02 * size
        return [e for e, k in zip(E, on) if k]

    def _flash_new_edges(self, g, first_new, edges=None) -> None:
        """Show for a moment the edges a knife made (on the smooth surface)."""
        import time as _t
        try:
            cage = _state(g)[0]
            skin = self._skin_of(g)
        except Exception:                                        # noqa: BLE001
            return
        V = np.asarray(skin.verts, float)
        segs = []
        if edges is not None:
            want = set(edges)
        for f in cage.faces:
            for k in range(len(f)):
                a, b = f[k], f[(k + 1) % len(f)]
                if edges is not None:
                    ok = a < b and ekey(a, b) in want
                else:
                    ok = a < b and (a >= first_new or b >= first_new) and \
                        (a >= first_new) == (b >= first_new)
                if ok:
                    chain = skin.curves.get((a, b)) or skin.curves.get((b, a)) or [a, b]
                    for p, q in zip(chain, chain[1:]):
                        segs.extend([V[p], V[q]])
        if not segs:
            return
        self._new_edges_flash = (_t.monotonic() + 1.8, np.asarray(segs, float))
        self._flash_until = 0.0
        QTimer.singleShot(60, self._flash_edges_tick)

    def _flash_edges_tick(self) -> None:
        import time as _t
        self.app.viewport.update()
        f = getattr(self, "_new_edges_flash", None)
        if f is not None and _t.monotonic() < f[0]:
            QTimer.singleShot(60, self._flash_edges_tick)

    def _unlink(self, g) -> None:
        """A piece changed by a cut or a boolean no longer follows its curves."""
        e = (g.ext or {}).get(subdiv_group.KEY) or {}
        e.pop("link", None)
        e.pop("mirror", None)

    def boolean_with(self, a_group, b_group, op) -> None:
        """Union / subtraction / intersection of two SubD pieces, or ``a`` cut by ``b``
        ("split"): one undo step. The second piece goes away unless asked to keep it."""
        from . import boolean as subdiv_bool
        if _state(a_group) is None or _state(b_group) is None:
            return
        A, B = _state(a_group)[0], _state(b_group)[0]
        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            refine = self._cut_opt("bool_refine", -1)
            if refine < 0:                       # auto: a denser cage follows the surface
                refine = 1 if len(A.faces) + len(B.faces) <= 2500 else 0   # closer
            pieces, info = subdiv_bool.boolean(A, B, op, self._cut_opt("cut_seam", "sharp"),
                                               refine, True)
        except Exception:                                        # noqa: BLE001
            log.exception("boolean")
            pieces, info = None, {"cut": False, "error": True}
        finally:
            QApplication.restoreOverrideCursor()
        if info.get("error"):
            self._say(T("The boolean failed"))
            return
        if not pieces:
            self._say(T("The two pieces do not cross") if op != "split" else
                      T("«{b}» does not go right through «{a}»", a=a_group.name, b=b_group.name))
            return
        pairs = []
        for n, c in enumerate(pieces):
            c.sym = None
            new = self._result_group(a_group, c, None if n == 0 else f"{a_group.name} ({n + 1})")
            if n == 0:
                subdiv_group.carry_over(a_group, new)
                self._unlink(new)
                pairs.append((a_group, new))
            else:
                pairs.append((None, new))
        if op != "split" and not self._cut_opt("bool_keep", False):
            pairs.append((b_group, None))
        self.app.viewport.history.execute(_SwapMany(pairs))
        self.active_uid = pairs[0][1].uid
        self._bool_other = None
        self._clear_sel()
        self.refresh()
        msg = {"union": T("Union done"), "subtract": T("Subtraction done"),
               "intersect": T("Intersection done"), "split": T("Cut: {n} pieces",
                                                                n=len(pieces))}[op]
        if info.get("lost"):
            msg += " — " + T("{n} small crossings could not be cut", n=info["lost"])
        if any(info.get("open", ())):
            msg += " — " + T("the result is not closed")
        self._say(msg)

    def make_symmetric(self, where=None) -> None:
        """Make the active cage exactly symmetric, keeping the side that was clicked
        (or the side of the selection): the points that had no mirror point get one."""
        g = self.active_group()
        if g is None or _state(g) is None:
            return
        cage, levels, lines = _state(g)
        sym = cage.sym
        if not sym:
            return
        point, normal = np.asarray(sym["point"], float), np.asarray(sym["normal"], float)
        ref = None
        vs = [x[1] for x in self._sels() if x and x[0] == "v"]
        if vs:
            ref = np.mean([cage.verts[i] for i in vs], axis=0)
        elif where is not None:
            o, ray = _host.pixel_ray(self.app.viewport, float(where[0]), float(where[1]))
            if o is not None:
                o, ray = np.asarray(self._xyz(o), float), np.asarray(self._xyz(ray), float)
                P = np.asarray(cage.verts, float)       # the cage point nearest the click ray
                t = np.clip((P - o) @ ray / max(ray @ ray, 1e-12), 0, None)
                d = np.linalg.norm(P - (o + np.outer(t, ray)), axis=1)
                ref = P[int(np.argmin(d))]
        keep = 1.0 if ref is None or (ref - point) @ normal >= 0 else -1.0
        new, moved, left = subdiv_ops.symmetrize(cage, sym, keep)
        if not moved:
            self._say(T("Nothing to make symmetric"))
            return
        self._commit(g, new, levels, lines, True)
        msg = T("{n} points made symmetric", n=moved)
        if left:
            msg += " — " + T("{n} points too far from any mirror point were left", n=left)
        self._say(msg)

    def _sym_centre(self) -> None:
        g = self.active_group()
        if g is None:
            self._say(T("Create or choose a SubD group first"))
            return
        cage, levels, lines = _state(g)
        cage = cage.copy()
        point, normal = self._plane_centre(cage)
        on = self.sym_box.isChecked() or (cage.sym is not None and cage.sym["on"])
        cage.sym = {"on": on, "point": point, "normal": normal}
        self._write_settings(g, cage, levels, lines, T("Plane set through the centre"))

    def _sym_from_face(self) -> None:
        g = self.active_group()
        if g is None or not self.sel or self.sel[0] != "f":
            self._say(T("Select a face first: its plane becomes the symmetry plane"))
            return
        cage, levels, lines = _state(g)
        cage = cage.copy()
        on = self.sym_box.isChecked() or (cage.sym is not None and cage.sym["on"])
        cage.sym = {"on": on, "point": cage.face_centroid(self.sel[1]),
                    "normal": cage.face_normal(self.sel[1])}
        self._write_settings(g, cage, levels, lines, T("Plane set from the face"))

    def _draw_plane(self, painter, cage: Cage) -> None:
        sym = cage.sym
        if not sym or not sym["on"]:
            return
        n = subdiv_ops._plane(sym)[1]
        helper = (1.0, 0.0, 0.0) if abs(n[0]) < 0.9 else (0.0, 1.0, 0.0)
        u = subdiv_ops._unit_sub(subdiv_ops._cross_(n, helper), (0.0, 0.0, 0.0))
        v = subdiv_ops._cross_(n, u)
        lo, hi = cage.bounds()
        r = 0.65 * (math.dist(lo, hi) or 1.0)
        p = sym["point"]
        corners = [tuple(p[i] + r * (su * u[i] + sv * v[i]) for i in range(3))
                   for su, sv in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        xs, ys, front = self.app.world_to_pixels(np.array(corners, dtype=float))
        if not all(front):
            return
        painter.setPen(QPen(PLANE_LINE, 1.2))
        painter.setBrush(QBrush(PLANE_FILL))
        painter.drawPolygon(QPolygonF([QPointF(float(x), float(y)) for x, y in zip(xs, ys)]))

    # ---- joining two pieces ------------------------------------------------------------
    def join(self) -> None:
        a = self.active_group()
        uid = self.join_with.currentData()
        b = next((x for x in self.app.scene.groups if x.uid == uid), None)
        if a is None or b is None or _state(b) is None:
            self._say(T("Choose a second SubD group under \"Join with\""))
            return
        ca, levels, lines = _state(a)
        cage = subdiv_group.join_cages(ca, _state(b)[0])
        if self.auto.isChecked():
            levels = subdiv_group.auto_levels(cage)
        vp = self.app.viewport
        new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                       name=a.name, lines=lines)
        subdiv_group.carry_over(a, new)
        vp.history.execute(_Join(a, b, new))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not join: {err}", err=err))
            return
        self.active_uid = new.uid
        self._clear_sel()
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self._say(T("Joined. Choose Bridge, then click a face on each piece (Apply after each)"))
        vp.update()

    def _absorb(self, a, b):
        """Join SubD group ``b`` into ``a`` (undoable); returns ``(first point, first face)``
        of what came from ``b`` in the new cage, or None."""
        ca, levels, lines = _state(a)
        cage = ca.copy()
        v0, f0 = cage.merge(_state(b)[0])
        if self.auto.isChecked():
            levels = subdiv_group.auto_levels(cage)
        vp = self.app.viewport
        new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                       name=a.name, lines=lines)
        subdiv_group.carry_over(a, new)
        vp.history.execute(_Join(a, b, new))
        if getattr(vp.history, "last_error", None):
            self._say(T("Could not join: {err}", err=vp.history.last_error))
            return None
        self.active_uid = new.uid
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        return v0, f0

    def _other_hit(self, px: float, py: float):
        """``(group, item)`` for a point, edge or face of ANOTHER SubD group under the
        pointer (on its skin, or on its cage), or None."""
        for other in self._others():
            hit = None
            if self.skin_pick.isChecked():
                hit = self._pick_on_skin(other, px, py)
            if hit is None:
                cage = _state(other)[0]
                hit = self._pick_on_cage(other, px, py)
            if hit is not None:
                return other, hit
        return None

    def _join_pick(self, pos) -> bool:
        """Shift+click on a face of another SubD group while Loft or Bridge is the tool:
        that group is joined into the active one (one undo step) and the face is added to
        the selection, so you can loft or bridge between two pieces."""
        a = self.active_group()
        if a is None or self.pick_item(None, pos.x(), pos.y()) is not None:
            return False
        if self.tool not in ("loft", "bridge") and not self._sels():
            return False
        found = self._other_hit(pos.x(), pos.y())
        if found is None:
            return False
        other, item = found
        keep = self._sels()
        done = self._absorb(a, other)
        if done is None:
            return True
        v0, f0 = done
        if item[0] == "f":
            item = ("f", item[1] + f0)
        elif item[0] == "e":
            item = ("e", item[1] + v0, item[2] + v0)
        else:
            item = ("v", item[1] + v0)
        sels = keep + [item]
        self.sel = sels[-1]
        self.extra = sels[:-1]
        self._swallow = True
        self.pending = None
        if self.tool in ("loft", "bridge"):
            self._say(T("Joined the other piece: now Apply to {tool} between them",
                        tool=T(subdiv_ops.SPECS[self.tool].label)))
        else:
            self._say(T("The other piece joined this one, so both can be worked on together "
                        "(Ctrl+Z to undo)"))
        self.refresh()
        self._sync()
        self.app.viewport.update()
        return True

    def close_volume(self) -> None:
        """Put lids on the openings of the piece (only the ones whose border edge is
        selected, if any): an open box becomes a closed volume (one undo step)."""
        g = self.active_group()
        if g is None:
            return
        cage, levels, lines = _state(g)
        cage = cage.copy()
        sk = getattr(self, "sketch_panel", None)
        if sk is not None and sk.curves:              # sketch guides across an opening
            chosen = sk._chosen() or sk.curves
            try:
                skin = self._skin_of(g).verts
            except Exception:                                    # noqa: BLE001
                skin = None
            chains = modeling.guide_chains(chosen)
            lids, _rest = modeling.close_with_guides(cage, chains, skin)
            if lids:
                self._commit(g, cage, levels, lines)
                self._clear_sel()
                msg = T("{n} lids put along the guide curve", n=lids)
                if cage.is_closed():
                    msg += " — " + T("the piece is a closed volume")
                self._say(msg)
                self._sync()
                return
        ef = cage.edge_faces()
        picked = [(x[1], x[2]) for x in self._sels()
                  if x and x[0] == "e" and len(ef.get(ekey(x[1], x[2]), ())) == 1]
        closed, left = modeling.close_volume(cage, edges=picked or None)
        if not closed:
            self._say(T("No opening could be closed cleanly here: try Bridge on its edges"))
            return
        self._commit(g, cage, levels, lines)
        self._clear_sel()
        msg = T("{n} lids put on the openings", n=closed)
        if left:
            msg += " — " + T("{n} left open (Bridge on their edges)", n=left)
        elif cage.is_closed():
            msg += " — " + T("the piece is a closed volume")
        self._say(msg)
        self._sync()

    def _add_visibility(self, menu) -> None:
        g = self.active_group()
        groups = self.app.scene.groups
        if g is not None and not getattr(g, "hidden", False):
            menu.addAction(T("Hide the others"), self.hide_others)
            menu.addAction(T("Hide this one"), self.hide_this)
        sk = getattr(self, "sketch_panel", None)
        if any(getattr(x, "hidden", False) for x in groups) or (
                sk is not None and any(c.get("hidden") for c in sk.curves)):
            menu.addAction(T("Show all"), self.show_all)

    def _set_hidden(self, changes, message, parts=()) -> None:
        # the rest of a work zone and the tiles of a large piece follow their piece;
        # ``parts``: such groups changed on their own (the rest of the zone being edited)
        changes = [(x, h) for x, h in changes if subdiv_group.part_owner(x) is None]
        owners = {x.uid: h for x, h in changes}
        changes += [(x, owners[subdiv_group.part_owner(x)]) for x in self.app.scene.groups
                    if subdiv_group.part_owner(x) in owners]
        changes += list(parts)
        part_uids = {x.uid: h for x, h in parts}
        changes += [(x, part_uids[(getattr(x, "ext", None) or {}).get(subdiv_group.TILE)])
                    for x in self.app.scene.groups
                    if (getattr(x, "ext", None) or {}).get(subdiv_group.TILE) in part_uids]
        changes = [(x, h) for x, h in changes if bool(getattr(x, "hidden", False)) != h]
        if not changes:
            return
        vp = self.app.viewport
        vp.history.execute(_SetHidden(changes))
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self._say(message)
        self.refresh()
        vp.update()

    def hide_others(self) -> None:
        """Hide every group but the piece being edited (Show all brings them back)."""
        g = self.active_group()
        if g is None:
            return
        rest = [(x, True) for x in self.app.scene.groups      # the rest of its work zone
                if (getattr(x, "ext", None) or {}).get(subdiv_group.ZONE_REST) == g.uid]
        self._set_hidden([(x, True) for x in self.app.scene.groups if x is not g],
                         T("Other groups hidden (Show all brings them back)"), parts=rest)

    def hide_this(self) -> None:
        g = self.active_group()
        if g is None:
            return
        self._clear_sel()
        nxt = next((x for x in self._others()), None)
        self._set_hidden([(g, True)], T("Piece hidden (Show all brings it back)"))
        self.active_uid = nxt.uid if nxt is not None else None
        self.refresh()

    def show_all(self) -> None:
        sk = getattr(self, "sketch_panel", None)
        if sk is not None and any(c.get("hidden") for c in sk.curves):
            sk.show_all_curves()
        self._set_hidden([(x, False) for x in self.app.scene.groups], T("Everything shown"))

    def split(self) -> None:
        """Undo a Join: every piece of the cage that shares no point with the
        others becomes its own SubD group again."""
        g = self.active_group()
        if g is None:
            self._say(T("No SubD group to split"))
            return
        cage, levels, lines = _state(g)
        parts = cage.components()
        if len(parts) < 2:
            self._say(T("Nothing to split: this is one connected piece. After a "
                      "Bridge, delete the bridge's faces (Delete F) to separate the "
                      "pieces first"))
            return
        vp = self.app.viewport
        news = []
        for k, faces in enumerate(parts):
            sub = cage.extract(faces)
            lv = subdiv_group.auto_levels(sub) if self.auto.isChecked() else levels
            name = g.name if k == 0 else f"{g.name} {k + 1}"
            new = subdiv_group.build_group(sub, lv, Group, Mesh, QVector3D,
                                           name=name, lines=lines)
            if k == 0:
                subdiv_group.carry_over(g, new)
            else:
                new.layer, new.ifc, new.material = g.layer, g.ifc, g.material
            news.append(new)
        vp.history.execute(_Split(g, news))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not split: {err}", err=err))
            return
        self.active_uid = news[0].uid
        self._clear_sel()
        self.pending = None
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        self._say(T("Split into {n} separate SubD groups (Ctrl+Z to join them back)", n=len(news)))
        vp.update()

    @staticmethod
    def _mesh_loops(mesh, M=None):
        out = []
        for face in mesh.faces:
            loop = face.loop
            if len(loop) < 3:
                continue
            pts = []
            for v in loop:
                p = v.position
                if M is not None:
                    p = M.map(p)
                pts.append((p.x(), p.y(), p.z()))
            col = face.attrs.get("color") if getattr(face, "attrs", None) else None
            out.append((pts, col))
        return out

    def _face_count(self, g) -> int:
        """How many faces a group and the groups nested in it hold (cheap: no copy)."""
        mesh = getattr(g, "mesh", None)
        n = len(getattr(mesh, "faces", ()) or ()) if mesh is not None else 0
        for kid in getattr(g, "children", None) or ():
            n += self._face_count(kid)
        return n

    def _world_loops(self, g, M=None):
        """The faces of a group and of every group nested in it, in world coordinates."""
        xf = getattr(g, "xform", None)
        if xf is not None:
            M = xf if M is None else M * xf
        out = []
        mesh = getattr(g, "mesh", None)
        if mesh is not None:
            out += self._mesh_loops(mesh, M)
        for kid in getattr(g, "children", None) or ():
            out += self._world_loops(kid, M)
        return out

    def _loose_loops(self):
        mesh = getattr(self.app.scene, "mesh", None)
        return self._mesh_loops(mesh) if mesh is not None else []

    def convert(self) -> None:
        uid = self.convertible.currentData()
        g = next((x for x in self.app.scene.groups if x.uid == uid), None)
        loose = uid == "__loose__"
        if g is None and not loose:
            self._say(T("No group to convert: make or import one first"))
            return
        kept = None if loose or g is None else subdiv_group.read_kept(g)
        if kept is not None:                       # a finished piece: its own cage comes back
            cage, k_levels, k_lines = kept
            self.pending = None
            self._commit(g, cage, k_levels, k_lines)
            self._clear_sel()
            self._say(T("Cage restored: {n} faces", n=len(cage.faces)))
            self._sync()
            return
        try:
            loops = self._loose_loops() if loose else self._world_loops(g)
            cage, holes = subdiv_group.cage_from_loops(loops)
            angle = float(self.angle.value())
            creased = cage.crease_by_angle(angle, 4.0) if angle > 0 else 0
        except ValueError as exc:
            self._say(str(exc))
            return
        self.pending = None
        self._commit(None if loose else g, cage, int(self.levels.value()),
                     self.lines.currentData())
        self._clear_sel()
        note = T(" ({n} faces lost their holes)", n=holes) if holes else ""
        if loose:
            note += " " + T("The loose faces are still there: hide or erase them.")
        self._say(T("Converted: {n} faces, {k} sharp edges", n=len(cage.faces), k=creased) + note)
        self._sync()

    def _mesh_import(self) -> None:
        from . import meshimport
        meshimport.import_mesh(self)

    def _mesh_export(self) -> None:
        from . import meshimport
        meshimport.export_cage(self)

    def to_origin(self, mode="centre") -> None:
        """Move the active piece: its bounding-box middle on the origin, or centred and
        standing on the ground plane."""
        g = self.active_group()
        if g is None:
            self._say(T("No SubD group to move"))
            return
        cage, levels, lines = _state(g)
        if not cage.verts:
            return
        v = np.array(cage.verts, dtype=float)
        lo, hi = v.min(axis=0), v.max(axis=0)
        mid = 0.5 * (lo + hi)
        d = -mid if mode == "centre" else np.array([-mid[0], -mid[1], -lo[2]])
        if float(np.abs(d).max()) < 1e-12:
            self._say(T("Already there"))
            return
        new = cage.copy()
        new.verts = [(float(p[0] + d[0]), float(p[1] + d[1]), float(p[2] + d[2]))
                     for p in new.verts]
        self._commit(g, new, levels, lines)
        self._say(T("Piece moved to the origin") if mode == "centre"
                  else T("Piece set on the ground"))

    def update_look(self) -> None:
        g = self.active_group()
        if g is None:
            self._say(T("No SubD group to update"))
            return
        cage = _state(g)[0].copy()
        self._commit(g, cage, int(self.levels.value()), self.lines.currentData(), final=True)
        self._say(T("Look updated"))

    def flip(self) -> None:
        """Turn the whole piece inside out: the faces seen from behind (the
        blue ones) become the front, and the front ones the back."""
        g = self.active_group()
        if g is None:
            self._say(T("No SubD group to flip"))
            return
        cage = _state(g)[0].copy()
        picked = {x[1] for x in self._sels() if x and x[0] == "f" and 0 <= x[1] < len(cage.faces)}
        part = subdiv_ops.connected_faces(cage, picked) if picked else None
        cage.flip(sorted(part) if part else None)
        self._commit(g, cage, int(self.levels.value()), self.lines.currentData())
        if part and len(part) < len(cage.faces):
            self._say(T("Flipped the connected part of the selected face(s): {n} faces",
                        n=len(part)))
        else:
            self._say(T("Whole piece flipped (select a face to flip only its part)"))

    def finish(self) -> None:
        """Stop treating the active group as SubD: it becomes an ordinary
        group made of the smooth surface, where every flat patch (a box face)
        is a single polygon so the other tools stay fast. A closed, sound cage
        is re-oriented outwards and the volume reported (Solid Group); an open
        one is finished as a plain surface. One undo step brings the cage back."""
        g = self.active_group()
        if g is None:
            self._say(T("No SubD group to finish"))
            return
        if self._zone_info(g) is not None:        # the whole surface first
            self.end_zone(g)
            g = self.active_group()
        cage, levels, lines = _state(g)
        ok, problems, vol = cage.solid_report()
        cage = cage.copy()
        if ok:
            cage.orient()
        levels = self._finish_levels(cage, levels)
        vp = self.app.viewport
        new = subdiv_group.build_group(cage, levels, Group, Mesh, QVector3D,
                                       name=g.name, lines=lines, merge_flat=True)
        subdiv_group.carry_over(g, new)
        new.ext = {k: v for k, v in (g.ext or {}).items() if k != subdiv_group.KEY}
        # the group stops being SubD but keeps its cage (to reopen it, or for the STEP export)
        new.ext[subdiv_group.KEPT_KEY] = subdiv_group.make_kept(
            cage, _state(g)[1], lines, new.mesh)
        vp.history.execute(_Swap(g, new))
        err = getattr(vp.history, "last_error", None)
        if err:
            self._say(T("Could not finish: {err}", err=err))
            return
        self._clear_sel()
        self.pending = None
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        if ok:
            shown = vol / (self._scale ** 3) if self._scale else vol
            u = _SUFFIX.get(self._unit, " m").strip()
            text = T("Finished, solid group ({n} faces): volume {v} {u}³",
                     n=_face_count(new), v=f"{shown:.6g}", u=u)
            if u != "m":
                text += f" ({vol:.4g} m³)"
            try:
                from core import solids
                if solids.solid_volume(new) is None:
                    text += T(" — not counted as a solid by Solid Tools; check for coincident points")
            except Exception:                                    # noqa: BLE001
                pass
        else:
            why = "; ".join(p for p in problems if "re-oriented" not in p)
            text = T("Finished, surface only ({n} faces), not a solid: {why}",
                     n=_face_count(new), why=why)
        self._say(text + T(" (Ctrl+Z to edit the cage again)"))
        vp.update()

    # ---- drawing over the view -------------------------------------------------------
    def _others(self):
        """The SubD groups that are not the active one."""
        return [g for g in self.app.scene.groups
                if g.uid != self.active_uid and _state(g) is not None
                and not getattr(g, "hidden", False)]

    _EDGE_CACHE: dict = {}

    @classmethod
    def _edge_array(cls, cage) -> np.ndarray:
        """The cage's edges as an (n, 2) array, kept while the cage object lives."""
        src = getattr(cage, "_topo_of", None)          # a drag preview: its base's edges
        if src is not None and len(src.faces) == len(cage.faces):
            return cls._edge_array(src)
        hit = cls._EDGE_CACHE.get(id(cage))
        if hit is not None and hit[0] is cage:
            return hit[1]
        E = np.array(list(cage.edge_faces().keys()), dtype=np.int64).reshape(-1, 2)
        if len(cls._EDGE_CACHE) > 8:
            cls._EDGE_CACHE.clear()
        cls._EDGE_CACHE[id(cage)] = (cage, E)
        return E

    def _draw_inactive(self, painter, cage) -> None:
        """A dim cage for a SubD group that is not being edited: it shows the
        group is still SubD; click one of its points to edit it. Drawn in one call for
        the lines and one for the points (a whole body has 20 000 edges)."""
        if not cage.verts:
            return
        from PySide6.QtCore import QLineF
        xs, ys, front = self.app.world_to_pixels(np.array(cage.verts, dtype=float))
        xs, ys, front = np.asarray(xs, float), np.asarray(ys, float), np.asarray(front, bool)
        E = self._edge_array(cage)
        if len(E) > 6000:                           # a large resting piece (the rest of an
            return                                  # isolated body): its surface is enough
        if len(E):
            E = E[front[E[:, 0]] & front[E[:, 1]]]
            painter.setPen(QPen(QColor(243, 115, 41, 90), 1.0))
            painter.drawLines([QLineF(xs[a], ys[a], xs[b], ys[b]) for a, b in E.tolist()])
        if len(cage.verts) <= 4000:                 # the dots only where they stay readable
            pen = QPen(QColor(243, 115, 41, 130), 4.8)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            idx = np.nonzero(front)[0]
            painter.drawPoints([QPointF(xs[i], ys[i]) for i in idx.tolist()])

    def _draw_skin_selection(self, painter, g) -> None:
        """With the cage hidden: the picked items drawn on the skin itself (a
        point where the cage point sits on the surface, an edge as its curve,
        a face as its patch)."""
        cage = _state(g)[0]
        sels = [x for x in self._sels() if subdiv_ops.valid(cage, x)]
        self._draw_skin_items(painter, g, sels, QColor(243, 115, 41, 70),
                              QColor(255, 255, 255), QColor(255, 255, 255))

    _RINGS: dict = {}

    @classmethod
    def _face_ring(cls, skin, cage, fi):
        """The outline of cage face ``fi`` on the skin: the curves of its edges end to
        end, as skin point indices (cached per skin)."""
        key = id(skin)
        cache = cls._RINGS.get(key)
        if cache is None:
            cls._RINGS.clear()
            cache = cls._RINGS[key] = {}
        hit = cache.get(fi)
        if hit is not None or fi in cache:
            return hit
        f = cage.faces[fi] if 0 <= fi < len(cage.faces) else ()
        ring = []
        for i in range(len(f)):
            a, b = f[i], f[(i + 1) % len(f)]
            ch = skin.curves.get(ekey(a, b))
            if not ch:
                ring = None
                break
            ch = list(ch) if ch[0] == a else list(reversed(ch))
            ring += ch[:-1]
        cache[fi] = ring if ring else None
        return cache[fi]

    _TRIS_BY_FACE: dict = {}

    @classmethod
    def _face_tris(cls, skin, fi):
        key = id(skin)
        hit = cls._TRIS_BY_FACE.get("key")
        if hit is None or hit[0] != key:
            order = np.argsort(skin.tri_face, kind="stable")
            faces = skin.tri_face[order]
            starts = np.searchsorted(faces, np.arange(int(faces.max()) + 2 if len(faces) else 1))
            hit = cls._TRIS_BY_FACE["key"] = (key, order, starts)
        _k, order, starts = hit
        if fi + 1 >= len(starts):
            return []
        return order[starts[fi]:starts[fi + 1]]

    def _draw_skin_items(self, painter, g, items, fill, line, dot, width=3.4, radius=5.5) -> None:
        cage = _state(g)[0]
        if not items:
            return
        skin = self._skin_of(g)
        xs, ys, front = self.app.world_to_pixels(skin.verts)
        pt = _LazyPoints(xs, ys)                      # only the points drawn are made
        for sel in items:
            if not subdiv_ops.valid(cage, sel):
                continue
            if sel[0] == "f":
                if fill is None:
                    continue
                painter.setPen(Qt.NoPen)
                painter.setBrush(QBrush(fill))
                ring = self._face_ring(skin, cage, sel[1])   # one outline per face: light
                if ring is not None and all(front[k] for k in ring):
                    painter.drawPolygon(QPolygonF([pt[k] for k in ring]))
                    continue
                for t in self._face_tris(skin, sel[1]):
                    tri = skin.tris[t]
                    if all(front[int(k)] for k in tri):
                        painter.drawPolygon(QPolygonF([pt[int(k)] for k in tri]))
            elif sel[0] == "e":
                chain = skin.curves.get(ekey(sel[1], sel[2]), [])
                painter.setPen(QPen(line, width))
                painter.setBrush(Qt.NoBrush)
                painter.drawPolyline(QPolygonF([pt[k] for k in chain if front[k]]))
            else:
                if front[sel[1]] and dot is not None:
                    painter.setPen(Qt.NoPen)
                    painter.setBrush(QBrush(dot))
                    painter.drawEllipse(pt[sel[1]], radius, radius)

    # ---- what a click would select: the item under the cursor lights up ---------------------
    _hover = None
    _hover_t = 0.0

    def hover_move(self, ev) -> bool:
        """A mouse move with no button down: find what a click here would select.
        Moves come faster than we need: one is handled at once, and the last one is
        always handled a moment later, so the highlight never stays where the mouse was."""
        import time
        now = time.monotonic()
        self._hover_last = (ev.position().x(), ev.position().y(), bool(
            ev.buttons() or ev.modifiers() & (Qt.ControlModifier | Qt.AltModifier)))
        if now - self._hover_t < 0.03:
            if not self._hover_timer_on:
                self._hover_timer_on = True
                QTimer.singleShot(40, self._hover_trailing)
            return False
        self._hover_t = now
        self._hover_apply()
        return False

    _hover_last = None
    _hover_timer_on = False

    def _hover_trailing(self) -> None:
        self._hover_timer_on = False
        self._hover_t = time.monotonic()
        self._hover_apply()

    def _hover_apply(self) -> None:
        vp = self.app.viewport
        last = self._hover_last
        item = None
        if (last is not None and not last[2] and self._drag is None and self._live is None
                and getattr(getattr(vp, "active_tool", None), "name", "") == "Select"
                and self.active_group() is not None
                and getattr(getattr(self, "sketch_panel", None), "tool", None) is None
                and (self.skin_pick.isChecked() or self.show_cage.isChecked())):
            try:
                item = self.pick_item(None, last[0], last[1])
            except Exception:                                    # noqa: BLE001
                item = None
        if item != self._hover:
            self._hover = item
            vp.update()

    def clear_hover(self) -> None:
        if self._hover is not None:
            self._hover = None
            self.app.viewport.update()

    def _draw_hover(self, painter) -> None:
        g = self.active_group()
        if self._hover is None or g is None or self._drag is not None or self._live is not None:
            return
        h = self._hover                      # a quiet highlight: what a click would take
        if h in self._sels():
            return                           # already shown as selected
        self._draw_skin_items(painter, g, [h], QColor(40, 130, 255, 55),
                              QColor(40, 130, 255, 200), QColor(40, 130, 255), 3.0, 6.0)
        if (h[0] in "fe" and not self.show_cage.isChecked()     # the points you can grab,
                and self._pick_only() is None):                  # unless a filter is on
            cage = _state(g)[0]
            if subdiv_ops.valid(cage, h):
                ids = list(cage.faces[h[1]]) if h[0] == "f" else [h[1], h[2]]
                skin = self._skin_of(g)
                xs, ys, front = self.app.world_to_pixels(skin.verts[ids])
                painter.setPen(QPen(QColor(30, 30, 30), 1.2))
                painter.setBrush(QBrush(QColor(255, 255, 255)))
                for x, y, fr in zip(xs, ys, front):
                    if fr:
                        painter.drawEllipse(QPointF(float(x), float(y)), 3.6, 3.6)

    def _draw_slice_plane(self, painter) -> None:
        """Slice: the cutting plane, drawn as a see-through sheet so you see where it cuts."""
        if self.tool != "slice":
            return
        g = self.active_group()
        axis = self.axis.currentData()
        if g is None or axis not in AXIS_VEC:
            return
        cage = _state(g)[0]
        if not cage.verts:
            return
        sels = [x for x in self._sels() if subdiv_ops.valid(cage, x)]
        lo, hi = cage.bounds()
        if sels:
            pts = [cage.verts[i] for i in subdiv_ops.vertex_set(cage, sels[0])]
        else:
            pts = [lo, hi]
        c = [sum(p[k] for p in pts) / len(pts) for k in range(3)]
        live = self._live
        v = live["v"] if live is not None and live.get("key") == "slice" else self._metres()
        n = AXIS_VEC[axis]
        point = [c[k] + n[k] * v for k in range(3)]
        u, w = subdiv_ops.plane_basis(n)
        half = 0.62 * max(hi[k] - lo[k] for k in range(3)) or 1.0
        mid = [(lo[k] + hi[k]) / 2 for k in range(3)]
        for k in range(3):                       # keep the sheet centred on the piece
            d = (mid[k] - point[k]) * (1 - abs(n[k]))
            point[k] += d
        corners = [[point[k] + u[k] * a * half + w[k] * b * half for k in range(3)]
                   for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
        xs, ys, front = self.app.world_to_pixels(np.array(corners, dtype=float))
        col = AXIS_COLOR[axis]
        poly = QPolygonF([QPointF(float(x), float(y)) for x, y in zip(xs, ys)])
        painter.setPen(QPen(QColor(col.red(), col.green(), col.blue(), 220), 1.6, Qt.DashLine))
        painter.setBrush(QBrush(QColor(col.red(), col.green(), col.blue(), 45)))
        painter.drawPolygon(poly)

    def _whole_pieces_selected(self) -> None:
        """A piece cut into tiles (or with a work zone) is selected whole with all its
        parts, so IngeTrazo's Move, Rotate, Copy or Delete take the whole surface; a click
        on a part selects its piece."""
        sel = getattr(self.app.scene, "selection", None)
        if not sel:
            return
        try:
            items = list(sel)
        except Exception:                                        # noqa: BLE001
            return
        groups = self.app.scene.groups
        want = set()
        for it in items:
            owner = subdiv_group.part_owner(it)
            if owner is not None:
                want.add(owner)
            elif _state(it) is not None and (subdiv_group.tiles_of(it)
                                             or self._zone_info(it) is not None):
                want.add(it.uid)
        if not want:
            return
        for g in groups:
            if g.uid in want or subdiv_group.part_owner(g) in want:
                if g not in sel:
                    sel.add(g)

    def draw(self, viewport, painter) -> None:
        self._whole_pieces_selected()
        rp = getattr(self, "ref_panel", None)
        if rp is not None:
            rp.draw(viewport, painter)            # the pictures lie behind everything else
        zb = getattr(self, "zebra", None)
        if zb is not None:
            zb.draw(viewport, painter)
        sk = getattr(self, "sketch_panel", None)
        if sk is not None:
            sk.draw(viewport, painter)
        self._draw_marquee(painter)
        try:
            self._draw_bool_pick(painter)
        except Exception:                                        # noqa: BLE001
            log.exception("boolean pick")
        self._draw_curve_handles(painter)
        multi = self._multi()
        if multi and self.active_group() not in multi:        # a selection box took pieces
            self.active_uid = multi[0].uid
        mv = getattr(self, "move_panel", None)
        if mv is not None:
            mv.draw(painter)
        gd = getattr(self, "guides", None)
        if gd is not None:
            g0 = self.active_group()
            shown = False
            if g0 is not None and self.handles.currentData() != "none":
                shown = bool(self._handle_idx(_state(g0)[0])[0])
            if not shown:                           # the chosen sketch curves' handle
                shown = self._curve_set() is not None
            QTimer.singleShot(0, lambda s=shown: gd.refresh(s))
            gd.draw(painter)
        self._draw_live(painter)
        self._draw_hover(painter)
        self._draw_slice_plane(painter)
        if not self.show_cage.isChecked():
            g0 = self.active_group()
            if g0 is not None and self.skin_pick.isChecked():
                self._draw_skin_selection(painter, g0)
            if g0 is not None:                  # the move / rotate handles stay usable
                drag = self._drag
                live = drag is not None and drag.get("preview") is not None
                cage = drag["preview"] if live else _state(g0)[0]
                if cage.verts:
                    self._draw_plane(painter, cage)       # the symmetry plane too
                    if live:
                        self._draw_ghost(painter, drag["ghost"])
                    self._draw_handles(painter, cage)
            return
        for other in self._others():
            self._draw_inactive(painter, _state(other)[0])
        g = self.active_group()
        if g is None:
            return
        drag = self._drag
        live = drag is not None and drag.get("preview") is not None
        cage = drag["preview"] if live else _state(g)[0]
        if not cage.verts:
            return
        self._draw_plane(painter, cage)
        if live:
            self._draw_ghost(painter, drag["ghost"])
        from PySide6.QtCore import QLineF
        xs, ys, front = self.app.world_to_pixels(np.array(cage.verts, dtype=float))
        xs, ys, front = np.asarray(xs, float), np.asarray(ys, float), np.asarray(front, bool)
        z = self._zone_info(self.active_group())
        if z is not None:                          # a work zone: only its cage is drawn
            mask = np.zeros(len(front), bool)
            mask[list(z["sets"][1])] = True
            front = front & mask
        dense = int(front.sum()) > 3000            # a whole body: lighter lines, no dots
        sels = [x for x in self._sels() if subdiv_ops.valid(cage, x)]
        hot_edges = {frozenset((x[1], x[2])) for x in sels if x[0] == "e"}
        hot_points = {x[1] for x in sels if x[0] == "v"}

        # lines: one call per kind (a body has 20 000 edges)
        E = self._edge_array(cage)
        if len(E):
            E = E[front[E[:, 0]] & front[E[:, 1]]]
        if z is not None and len(E):
            zedges = z["sets"][2]
            E = np.array([e for e in E.tolist() if (e[0], e[1]) in zedges], dtype=np.int64).reshape(-1, 2)
        plain, creased, hot = [], [], []
        for a_, b_ in E.tolist():
            line = QLineF(xs[a_], ys[a_], xs[b_], ys[b_])
            if hot_edges and frozenset((a_, b_)) in hot_edges:
                hot.append(line)
            elif cage.creases.get((a_, b_), 0) > 0:
                creased.append(line)
            else:
                plain.append(line)
        if plain:
            pen = QPen(CAGE_LINE, 0.8 if dense else 1.3)
            if dense:
                c = QColor(CAGE_LINE)
                c.setAlpha(110)
                pen.setColor(c)
            painter.setPen(pen)
            painter.drawLines(plain)
        if creased:
            painter.setPen(QPen(CREASE_LINE, 2.2))
            painter.drawLines(creased)

        # the selected faces over the lines, clearly filled
        polys = []
        for sel in sels:
            if sel[0] == "f":
                face = cage.faces[sel[1]]
                if front[list(face)].all():
                    polys.append(QPolygonF([QPointF(xs[v], ys[v]) for v in face]))
        if polys:
            painter.setPen(QPen(QColor(40, 110, 230, 230), 1.0))
            painter.setBrush(QBrush(QColor(60, 140, 255, 120 if dense else 90)))
            for poly in polys:
                painter.drawPolygon(poly)
        if hot:
            painter.setPen(QPen(CAGE_LINE, 3.2))
            painter.drawLines(hot)

        idx = np.nonzero(front)[0]
        if not dense and len(idx):
            pen = QPen(ACCENT, 6.4)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.drawPoints([QPointF(xs[i], ys[i]) for i in idx.tolist() if i not in hot_points])
        if hot_points:
            painter.setPen(QPen(QColor(40, 40, 40), 1.0))
            painter.setBrush(QBrush(QColor(255, 255, 255)))
            for i in hot_points:
                if i < len(front) and front[i]:
                    painter.drawEllipse(QPointF(xs[i], ys[i]), 5.5, 5.5)
        self._draw_handles(painter, cage)

    def _draw_handles(self, painter, cage) -> None:
        mode = self.handles.currentData()
        if mode in ("both", "rotate"):
            self._draw_rings(painter, cage)
        if mode in ("both", "move") and not (self._drag and self._drag.get("rot")):
            self._draw_gizmo(painter, cage)
        if mode != "none":
            self._draw_pull(painter, cage)
        self._draw_tags(painter)

    RING_STEPS = 72
    RING_PX = 56.0                   # handles keep the same size on screen,
    REACH_PX = 84.0                  # whatever the piece or the zoom

    def _world_len(self, c, pixels: float) -> float:
        """The world length that spans ``pixels`` on screen around point ``c``."""
        h = 1e-3                     # a small step: a metre away can be behind the eye up close
        pts = np.array([c, [c[0] + h, c[1], c[2]], [c[0], c[1] + h, c[2]],
                        [c[0], c[1], c[2] + h]], dtype=float)
        xs, ys, _f = self.app.world_to_pixels(pts)
        d2 = sum((float(xs[i]) - float(xs[0])) ** 2 + (float(ys[i]) - float(ys[0])) ** 2
                 for i in (1, 2, 3))
        per_unit = math.sqrt(d2 / 2.0) / h           # three axes project to 2 s^2 in all
        return pixels / per_unit if per_unit > 1e-9 else 1.0

    def _rings(self, cage):
        """The protractor: ``(pivot, radius, {axis: [pixel points]})`` or None.
        One ring per axis (only the chosen one when X, Y or Z is picked in the
        direction list), centred on the selection, in the plane at right
        angles to that axis."""
        idx, _whole = self._handle_idx(cage)
        if not idx:
            return None
        keys = list(AXIS_VEC)                  # always the three: the direction list is for Apply
        fr = self.frame()
        c = self.handle_centre(cage, idx)
        radius = self._world_len(c, self.RING_PX)
        rings = {}
        for a in keys:
            u, v = subdiv_ops.plane_basis(fr[a])
            world = []
            for i in range(self.RING_STEPS + 1):
                t = 2.0 * math.pi * i / self.RING_STEPS
                co, si = math.cos(t) * radius, math.sin(t) * radius
                world.append([c[k] + u[k] * co + v[k] * si for k in range(3)])
            xs, ys, _f = self.app.world_to_pixels(np.array(world, dtype=float))
            rings[a] = [QPointF(float(x), float(y)) for x, y in zip(xs, ys)]
        return c, radius, rings

    def _draw_rings(self, painter, cage) -> None:
        """Rotation handles: a coloured ring per axis (X red, Y green, Z blue).
        While turning, the ring in use gets a tick every 15 degrees (a
        protractor) and the angle swept is written next to the pointer."""
        r = self._rings(cage)
        if r is None:
            return
        pivot, radius, rings = r
        d = self._drag
        turning = d is not None and d.get("rot") and d.get("started")
        for axis, poly in rings.items():
            if turning and d["rot"] != axis:
                continue
            col = AXIS_COLOR[axis]
            painter.setPen(QPen(col, 3.4 if turning else 2.4))
            painter.setBrush(Qt.NoBrush)
            painter.drawPolyline(QPolygonF(poly))
        if turning:
            axis = d["rot"]
            u, v = subdiv_ops.plane_basis(d.get("rot_axis") or self.frame()[axis])
            ticks = []
            for k in range(24):                                  # every 15 degrees
                t = 2.0 * math.pi * k / 24
                for rr in (radius, radius * (0.86 if k % 6 else 0.78)):
                    ticks.append([pivot[j] + (u[j] * math.cos(t) + v[j] * math.sin(t)) * rr
                                  for j in range(3)])
            xs, ys, _f = self.app.world_to_pixels(np.array(ticks, dtype=float))
            painter.setPen(QPen(AXIS_COLOR[axis], 1.4))
            for k in range(24):
                painter.drawLine(QPointF(float(xs[2 * k]), float(ys[2 * k])),
                                 QPointF(float(xs[2 * k + 1]), float(ys[2 * k + 1])))
            deg = math.degrees(d.get("angle", 0.0))
            cx, cy = self.app.world_to_pixels(np.array([pivot], dtype=float))[:2]
            painter.setPen(QPen(QColor(30, 30, 30), 1.0))
            painter.setBrush(QBrush(QColor(255, 255, 255, 230)))
            painter.drawRoundedRect(float(cx[0]) - 34, float(cy[0]) - 12, 68, 24, 5, 5)
            painter.drawText(float(cx[0]) - 34, float(cy[0]) - 12, 68, 24,
                             int(Qt.AlignCenter), f"{deg:+.1f}\u00b0")
        else:
            painter.setPen(QPen(QColor(40, 40, 40), 1.2))
            painter.setBrush(QBrush(QColor(255, 255, 255)))
            cx, cy = self.app.world_to_pixels(np.array([pivot], dtype=float))[:2]
            painter.drawEllipse(QPointF(float(cx[0]), float(cy[0])), 4.0, 4.0)

    def _grab_ring(self, g, pos) -> bool:
        """Press on a protractor ring: start a rotation about that axis."""
        cage = _state(g)[0]
        r = self._rings(cage)
        if r is None:
            return False
        pivot, _radius, rings = r
        best, best_d = None, 9.0
        for axis, poly in rings.items():
            for a, b in zip(poly, poly[1:]):
                dx, dy = b.x() - a.x(), b.y() - a.y()
                L2 = dx * dx + dy * dy
                t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, (
                    (pos.x() - a.x()) * dx + (pos.y() - a.y()) * dy) / L2))
                dist = math.hypot(pos.x() - (a.x() + t * dx), pos.y() - (a.y() + t * dy))
                if dist < best_d:
                    best, best_d = axis, dist
        if best is None:
            return False
        self._drag = {
            "press": (pos.x(), pos.y()), "hit": None, "group": g,
            "vset": self._move_idx(cage)[0], "base": cage.copy(),
            "levels": _state(g)[1], "lines": _state(g)[2],
            "sym": None if self._move_idx(cage)[1] else cage.sym,
            "whole": self._move_idx(cage)[1],
            "started": False, "delta": (0.0, 0.0, 0.0), "preview": None,
            "rot": best, "angle": 0.0, "total": 0.0,
        }
        self._drag["others"] = [(o, _state(o)[0].copy()) for o in self._multi() if o is not g]
        return True

    def _gizmo(self, cage):
        """Pixel positions of the move handles: ``(centre, {axis: tip})`` or
        None. One handle per axis (only the chosen one when X, Y or Z is
        picked in the direction list); each tip drags along its axis."""
        idx, _whole = self._handle_idx(cage)
        if not idx:
            return None
        keys = list(AXIS_VEC)                  # always the three: the direction list is for Apply
        fr = self.frame()
        c = list(self.handle_centre(cage, idx))
        reach = self._world_len(c, self.REACH_PX)
        world = [c] + [[c[k] + fr[a][k] * reach for k in range(3)] for a in keys]
        xs, ys, _front = self.app.world_to_pixels(np.array(world, dtype=float))
        centre = QPointF(float(xs[0]), float(ys[0]))
        tips = {a: QPointF(float(xs[i + 1]), float(ys[i + 1])) for i, a in enumerate(keys)}
        return centre, tips

    SCALE_AT = 0.42                  # the scale squares sit this far along each arrow

    def _scale_squares(self, cage):
        """Pixel positions of the scale squares: ``{axis or "all": point}`` or None. One
        square on each arrow (scale along that axis) and one in the middle (every way)."""
        gz = self._gizmo(cage)
        if gz is None:
            return None
        centre, tips = gz
        out = {"all": centre}
        for a, tip in tips.items():
            if math.hypot(tip.x() - centre.x(), tip.y() - centre.y()) < 20.0:
                continue                             # the axis points at the eye
            out[a] = QPointF(centre.x() + (tip.x() - centre.x()) * self.SCALE_AT,
                             centre.y() + (tip.y() - centre.y()) * self.SCALE_AT)
        return out

    def _scale_under(self, cage, pos):
        sq = self._scale_squares(cage)
        if sq is None:
            return None
        best = None
        for k, q in sq.items():
            dd = max(abs(pos.x() - q.x()), abs(pos.y() - q.y()))
            if dd <= 7.0 and (best is None or dd < best[0]):
                best = (dd, k)
        return None if best is None else best[1]

    def _draw_gizmo(self, painter, cage) -> None:
        """Move handles on the selection: a line and a round tip per axis, in
        the axis colour (X red, Y green, Z blue). Drag a tip to move the
        selection along that axis only."""
        g = self._gizmo(cage)
        if g is None:
            return
        centre, tips = g
        d = self._drag
        busy = d.get("forced") if d is not None and d.get("started") else None
        for axis, tip in tips.items():
            col = AXIS_COLOR[axis]
            if busy and busy != axis:
                col = QColor(col.red(), col.green(), col.blue(), 70)
            dx, dy = tip.x() - centre.x(), tip.y() - centre.y()
            n = math.hypot(dx, dy)
            painter.setPen(QPen(col, 3.0 if busy == axis else 2.4))
            if n < 6.0:                                  # the axis points at the eye
                painter.setBrush(QBrush(col))
                painter.drawEllipse(tip, 6.5, 6.5)
                continue
            ux, uy = dx / n, dy / n
            base = QPointF(tip.x() - ux * 16.0, tip.y() - uy * 16.0)
            painter.drawLine(centre, base)
            head = QPolygonF([QPointF(tip.x() + ux * 4.0, tip.y() + uy * 4.0),
                              QPointF(base.x() - uy * 7.0, base.y() + ux * 7.0),
                              QPointF(base.x() + uy * 7.0, base.y() - ux * 7.0)])
            painter.setPen(QPen(QColor(255, 255, 255), 1.2))
            painter.setBrush(QBrush(col))
            painter.drawPolygon(head)
        sq = self._scale_squares(cage) or {}
        scaling = d.get("scale") if d is not None and d.get("started") else None
        for key, q in sq.items():
            col = QColor(255, 255, 255) if key == "all" else AXIS_COLOR[key]
            if (busy or scaling) and scaling != key:
                col = QColor(col.red(), col.green(), col.blue(), 70)
            size = 6.0 if scaling == key else 4.5
            painter.setPen(QPen(QColor(40, 40, 40) if key == "all" else QColor(255, 255, 255),
                                1.2))
            painter.setBrush(QBrush(col))
            painter.drawRect(QRectF(q.x() - size, q.y() - size, 2 * size, 2 * size))

    def _grab_handle(self, g, pos) -> bool:
        """Press on a move handle: start a drag locked to that axis."""
        cage = _state(g)[0]
        gz = self._gizmo(cage)
        if gz is None:
            return False
        _centre, tips = gz
        key = self._scale_under(cage, pos)
        if key is not None:
            self._drag = {
                "press": (pos.x(), pos.y()), "hit": None, "group": g,
                "vset": self._move_idx(cage)[0], "base": cage.copy(),
                "levels": _state(g)[1], "lines": _state(g)[2],
                "sym": None if self._move_idx(cage)[1] else cage.sym,
                "whole": self._move_idx(cage)[1],
                "started": False, "delta": (0.0, 0.0, 0.0), "preview": None,
                "scale": key, "factor": 1.0,
            }
            self._drag["others"] = [(o, _state(o)[0].copy()) for o in self._multi()
                                   if o is not g]
            return True
        for axis, tip in tips.items():
            if math.hypot(pos.x() - tip.x(), pos.y() - tip.y()) <= 13.0:
                self._drag = {
                    "press": (pos.x(), pos.y()), "hit": None, "group": g,
                    "vset": self._move_idx(cage)[0], "base": cage.copy(),
                    "levels": _state(g)[1], "lines": _state(g)[2],
                    "sym": None if self._move_idx(cage)[1] else cage.sym,
                    "whole": self._move_idx(cage)[1],
                    "started": False, "delta": (0.0, 0.0, 0.0), "preview": None,
                    "forced": axis,
                }
                self._drag["others"] = [(o, _state(o)[0].copy()) for o in self._multi()
                                       if o is not g]
                return True
        return False

    def _ghost_of(self, prev: Cage, base: Cage | None = None):
        """The light wireframe shown while dragging: on a large piece only the part of
        the surface the change reaches (the rest of the surface does not move)."""
        level = 1 if len(prev.faces) > 150 else 2

        def whole():
            verts, faces = prev.smooth(level)
            return (verts, {(min(f[i], f[(i + 1) % len(f)]), max(f[i], f[(i + 1) % len(f)]))
                            for f in faces for i in range(len(f))})
        if base is None or len(prev.faces) < 600:
            return whole()
        same = len(prev.faces) == len(base.faces) and prev.faces == base.faces
        if same:
            prev._topo_of = base                       # the same edges as the base: kept
            cache = getattr(self, "_ghost_cache", None)
            if cache is None or cache[0] is not base:
                cache = self._ghost_cache = (base, subdiv_zone._around(base))
            around = cache[1]
        else:
            around = subdiv_zone._around(prev)
        show = subdiv_tiles.reach(base, prev, around)
        if not show:
            return ([], set())
        region = sorted(subdiv_zone.grow(prev, show, 2, around))
        if len(region) > 0.6 * len(prev.faces):
            return whole()
        det = prev.extract(region).smooth_detailed(level, line_level=0)
        edges = set()
        for f, src in zip(det.faces, det.source):
            if region[src] in show:
                for i in range(len(f)):
                    a, b = f[i], f[(i + 1) % len(f)]
                    edges.add((min(a, b), max(a, b)))
        return (det.verts, edges)

    def _draw_ghost(self, painter, ghost) -> None:
        """A light wireframe of the smoothed surface while a point is dragged
        (the real surface is rebuilt when the mouse is released)."""
        verts, edges = ghost
        if not verts:
            return
        zb = getattr(self, "zebra", None)
        if zb is not None and zb.enabled and not zb.only_selected and not zb._live_slow:
            return                       # the zebra stripes already show the new surface
        xs, ys, front = self.app.world_to_pixels(np.array(verts, dtype=float))
        painter.setPen(QPen(GHOST_LINE, 1.0))
        for a, b in edges:
            if front[a] and front[b]:
                painter.drawLine(QPointF(float(xs[a]), float(ys[a])),
                                 QPointF(float(xs[b]), float(ys[b])))

    # ---- freestyle dragging ------------------------------------------------------
    _cc = None                         # (time, (x, y), count) of the last quick left clicks

    def click_count(self, ev, kind):
        """Counts quick clicks on the same spot. On a SubD piece: the second click of
        a double-click is kept from the model (it would enter group editing, which hides
        the SubD handles) and the third selects the whole piece, to move, copy or delete.
        Returns True when the event is used up, None to go on as usual."""
        import time
        now = time.monotonic()
        pos = ev.position()
        last = self._cc
        n = 1
        if last and now - last[0] < 0.55 and math.hypot(pos.x() - last[1][0], pos.y() - last[1][1]) < 6.0:
            n = last[2] + 1
        self._cc = (now, (pos.x(), pos.y()), n)
        vp = self.app.viewport
        if (n == 2 and kind == QEvent.MouseButtonDblClick
                and not (ev.modifiers() & ~Qt.ShiftModifier)
                and getattr(getattr(vp, "active_tool", None), "name", "") == "Select"
                and self.active_group() is not None):
            if self._loop_pick(pos, bool(ev.modifiers() & Qt.ShiftModifier)):
                return True
        if n < 2 or ev.modifiers() or \
                getattr(getattr(vp, "active_tool", None), "name", "") != "Select":
            return None
        if self._activate_under(pos.x(), pos.y()):
            self.refresh()
        g = self.active_group()
        if g is None or self.pick_item(None, pos.x(), pos.y()) is None:
            return None
        if n == 2:
            return True if kind == QEvent.MouseButtonDblClick else None
        self._cc = None
        self._drag = None
        self._click = None
        self.clear_hover()
        vp.clear_extension_pick()
        self._clear_sel()
        vp.scene.select([g])
        self._swallow = True                       # the release that follows
        self._say(T("Whole piece selected: move it, copy it, or press Delete to remove it"))
        vp.update()
        return True

    def _loop_pick(self, pos, add) -> bool:
        """Double-click: on an edge its whole loop, on a face the loop of faces running
        across the edge of that face nearest the mouse. Shift adds it to the selection."""
        g = self.active_group()
        cage = _state(g)[0]
        item = self.pick_item(None, pos.x(), pos.y())
        if item is None or item[0] not in "ef":
            return False
        if item[0] == "e":
            edges = subdiv_ops.edge_loop(cage, item[1], item[2]) or [(item[1], item[2])]
            new = [("e", a, b) for a, b in edges]
            what = T("Loop of {n} edges", n=len(new))
        else:
            fi = item[1]
            f = cage.faces[fi]
            skin = self._skin_of(g)
            xs, ys, front = self.app.world_to_pixels(skin.verts)
            best = None
            for i in range(len(f)):
                a, b = f[i], f[(i + 1) % len(f)]
                chain = skin.curves.get(ekey(a, b), [a, b])
                for p_, q_ in zip(chain, chain[1:]):
                    ax, ay, bx, by = xs[p_], ys[p_], xs[q_], ys[q_]
                    dx, dy = bx - ax, by - ay
                    L2 = dx * dx + dy * dy
                    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((pos.x() - ax) * dx + (pos.y() - ay) * dy) / L2))
                    dd = math.hypot(pos.x() - (ax + t * dx), pos.y() - (ay + t * dy))
                    if best is None or dd < best[0]:
                        best = (dd, a, b)
            faces = [fi]
            if best is not None and len(f) == 4:
                try:
                    _ring, faces, _closed = cage.edge_ring(best[1], best[2])
                except ValueError:
                    faces = [fi]
                faces = list(dict.fromkeys(list(faces) + [fi]))
            new = [("f", x) for x in faces]
            what = T("Loop of {n} faces", n=len(new))
        old = self._sels() if add else []
        sels = old + [x for x in new if x not in old]
        self.sel = sels[-1] if sels else None
        self.extra = sels[:-1]
        self._click = None
        self._drag = None
        self._swallow = True
        self._sync()
        self._say(what + " — " + T("Shift+double-click adds a loop"))
        self.app.viewport.update()
        return True

    def _press_copy(self, ev) -> bool:
        """Ctrl held on a move handle with faces selected: the drag carries a copy of
        the faces (or of the whole piece when every face is selected)."""
        vp = self.app.viewport
        if getattr(getattr(vp, "active_tool", None), "name", "") != "Select":
            return False
        if ev.modifiers() & Qt.ShiftModifier:
            return False
        if self.handles.currentData() not in ("both", "move"):
            return False
        g = self.active_group()
        if g is None:
            return False
        whole = (not self._sels() and g in self.selected_pieces())
        if not whole and not self._has_face_sel():
            return False
        if not self._grab_handle(g, ev.position()):
            return False
        d = self._drag
        cage = _state(g)[0]
        if whole:                                   # the piece(s) selected whole: copies
            faces = list(range(len(cage.faces)))
        else:
            faces = sorted({x[1] for x in self._sels()
                            if x and x[0] == "f" and x[1] < len(cage.faces)})
        d["sym"] = None
        if len(faces) == len(cage.faces):                       # the whole piece: a new group
            d["newgroup"] = True
            d["base"] = cage.copy()
            d["vset"] = list(range(len(cage.verts)))
            d["copy_faces"] = list(range(len(cage.faces)))
        else:                                                   # some faces: copied in place
            base = cage.copy()
            newv, newf = modeling.duplicate_faces(base, faces)
            d["copy"] = True
            d["base"] = base
            d["vset"] = newv
            d["copy_faces"] = newf
        self._say(T("Option: dragging a copy") if _host.on_mac() else T("Ctrl: dragging a copy"))
        return True

    def mouse_press(self, ev) -> bool:
        """Press on a cage handle with the Select tool: select it and get
        ready to drag. Anything else is left to the viewport (returns False)."""
        vp = self.app.viewport
        mods = ev.modifiers()
        if (_host.on_mac() and mods & (Qt.AltModifier | Qt.MetaModifier)
                and not mods & (Qt.ControlModifier | Qt.ShiftModifier)
                and getattr(getattr(vp, "active_tool", None), "name", "") == "Select"):
            # macOS: Option (or the Ctrl key) + a move handle drags a copy, as in
            # IngeTrazo's own Move tool (issue #5)
            if self._curve_press(ev) or self._press_copy(ev):
                return True
        if mods & Qt.AltModifier:
            # Alt is IngeTrazo's (navigation), except Ctrl+Alt on the yellow arrow: each
            # selected face extruded on its own
            g0 = self.active_group()
            if (mods & Qt.ControlModifier and g0 is not None
                    and getattr(getattr(vp, "active_tool", None), "name", "") == "Select"
                    and self.handles.currentData() != "none"
                    and self._grab_pull(g0, ev.position(), True, True)):
                return True
            return False
        if (getattr(getattr(vp, "active_tool", None), "name", "") == "Select"
                and not mods & Qt.ShiftModifier and self._curve_press(ev)):
            return True
        if (getattr(getattr(vp, "active_tool", None), "name", "") == "Select"
                and not mods & Qt.ShiftModifier and self.handles.currentData() != "none"):
            g0 = self.active_group()
            if g0 is not None and self._grab_pull(g0, ev.position(),
                                                  bool(mods & Qt.ControlModifier),
                                                  bool(mods & Qt.AltModifier)):
                return True
        sk = getattr(self, "sketch_panel", None)
        if (mods & (Qt.ControlModifier | Qt.ShiftModifier) and sk is not None and sk.curves
                and not sk.active and not self.handle_under(ev.position())
                and not self._sels()):              # SubD items picked: they come first
            hit = sk._hit_curve(ev.position().x(), ev.position().y())
            if hit is not None:                        # Ctrl / Shift + a curve: choose several
                sk.toggle_pick(hit[0]["id"])
                return True
        if mods & Qt.ControlModifier:                  # Ctrl + a move handle: drag a copy
            return self._press_copy(ev)
        shift = bool(mods & Qt.ShiftModifier)
        if getattr(getattr(vp, "active_tool", None), "name", "") != "Select":
            return False
        if not (self.show_cage.isChecked() or self.skin_pick.isChecked()):
            return False
        pos = ev.position()
        if shift and self._join_pick(pos):
            return True
        if self._activate_under(pos.x(), pos.y()):
            self.refresh()
            vp.update()
        g = self.active_group()
        if g is None:
            return False
        if shift:
            return self._toggle_pick(g, pos)
        mode = self.handles.currentData()
        if mode in ("both", "move") and self._grab_handle(g, pos):     # tips first
            return True
        if mode in ("both", "rotate") and self._grab_ring(g, pos):
            return True
        hit = vp.pick_extension_item(pos.x(), pos.y())
        if hit is None or hit[0].get("key") != self.app.key:
            return False
        cage = _state(g)[0]
        group_drag = len(self._sels()) > 1 and hit[1] in self._sels()
        lc = self._click
        again = (lc is not None and not group_drag and self.sel == lc["expect"]
                 and math.hypot(pos.x() - lc["pos"][0], pos.y() - lc["pos"][1]) <= 4.0)
        if not again:
            self._click = {"pos": (pos.x(), pos.y()), "seen": [hit[1]], "stage": 0,
                           "expect": hit[1]}
        if not group_drag:
            clear = getattr(vp.scene, "clear_selection", None)
            if callable(clear):
                clear()
            vp.set_extension_pick(hit)                # -> self.on_select(item)
        if self._auto_bridged:                        # the click already made the bridge:
            self._auto_bridged = False                # nothing to drag
            self._swallow = True
            return True
        self._drag = {
            "press": (pos.x(), pos.y()), "hit": None if group_drag else hit, "group": g,
            "vset": (subdiv_ops.vertex_union(cage, self._sels()) if group_drag
                     else subdiv_ops.vertex_set(cage, hit[1])), "base": cage.copy(),
            "levels": _state(g)[1], "lines": _state(g)[2], "sym": cage.sym,
            "started": False, "delta": (0.0, 0.0, 0.0), "preview": None,
            "cycle": again,
        }
        return True

    def _cycle_click(self) -> None:
        """A click repeated on the same spot goes on to the next thing there:
        for a face, the face behind it (round again at the last one); for an
        edge, the whole contour it belongs to, then back to the edge alone."""
        lc = self._click
        g = self.active_group()
        if lc is None or g is None:
            return
        cage = _state(g)[0]
        x, y = lc["pos"]
        first = lc["seen"][0]
        if first[0] == "f":
            nxt = self.pick_item(None, x, y, skip=lc["seen"])
            if nxt is None or nxt[0] != "f":
                lc["seen"] = []                                 # the last one: start over
                nxt = self.pick_item(None, x, y)
            if nxt is None:
                return
            lc["seen"].append(nxt)
            items = [nxt]
        elif first[0] == "e":
            stages = subdiv_ops.edge_contours(cage, first[1], first[2])
            lc["stage"] = (lc["stage"] + 1) % len(stages)
            label, edges = stages[lc["stage"]]
            items = [("e", x, y) for x, y in edges]
            note = label if lc["stage"] else "Edge"
        else:
            return
        self.sel = items[-1]
        self.extra = items[:-1]
        lc["expect"] = self.sel
        self._sync()
        if first[0] == "e":
            self._say((T("{note} ({n} edges) - click again for the next contour", note=T(note), n=len(items))
                       if len(items) > 1 else
                       T("{note} ({n} edge) - click again for the next contour", note=T(note), n=len(items))))
        self.app.viewport.update()

    def _toggle_pick(self, g, pos) -> bool:
        """Shift+click: add the item under the pointer to the selection, or
        take it out if it is already there. A click on nothing is ignored."""
        item = self.pick_item(None, pos.x(), pos.y())
        if item is None:
            return False                           # Shift+click elsewhere: the viewport's
        self._swallow = True                       # the viewport never sees this click
        sels = self._sels()
        if item in sels and item[0] == "f":        # a selected face hides the one behind it:
            behind = self.pick_item(None, pos.x(), pos.y(), skip=sels)   # reach through it
            if behind is not None and behind[0] == "f":
                item = behind
        if item in sels:
            sels.remove(item)
        else:
            sels.append(item)
        self.sel = sels[-1] if sels else None
        self.extra = sels[:-1]
        self._sync()
        self.app.viewport.update()
        return True

    @staticmethod
    def _xyz(v):
        return (float(v.x()), float(v.y()), float(v.z()))

    def _begin_drag(self, d) -> bool:
        vp = self.app.viewport
        pivot = self.handle_centre(d["base"], d["vset"])
        o, ray = _host.pixel_ray(vp, *d["press"])
        _o2, view = _host.pixel_ray(vp, vp.width() / 2, vp.height() / 2)
        if o is None or view is None:
            return False
        d["pivot"] = QVector3D(*pivot)
        d["view"] = view
        if d.get("pull"):
            s0 = subdiv_ops.closest_on_axis(self._xyz(o), self._xyz(ray), d["pivot_t"], d["dir"])
            d["s0"] = 0.0 if s0 is None else s0
            d["started"] = True
            return True
        if d.get("scale"):
            # the selection scales about its own middle (an edge grows from its centre,
            # never from the handle's anchor at one end of it)
            pts = [d["base"].verts[v] for v in d["vset"]]
            from PySide6.QtWidgets import QApplication
            if QApplication.keyboardModifiers() & Qt.AltModifier:
                pts = []                                 # Alt: about the handles' anchor
            if pts:
                lo = [min(p_[k] for p_ in pts) for k in range(3)]
                hi = [max(p_[k] for p_ in pts) for k in range(3)]
                d["pivot_t"] = tuple((lo[k] + hi[k]) / 2.0 for k in range(3))
            else:
                d["pivot_t"] = pivot
            key = d["scale"]
            d["scale_axis"] = None if key == "all" else tuple(self.frame()[key])
            xs, ys, _f = self.app.world_to_pixels(np.array([pivot], dtype=float))
            cpx = (float(xs[0]), float(ys[0]))
            d["cpx"] = cpx
            px, py = d["press"]
            if d["scale_axis"] is None:              # every way: drag up / right to grow
                r0 = self.REACH_PX
                d["sdir"] = None
            else:
                tip = [pivot[k] + d["scale_axis"][k] * self._world_len(pivot, self.REACH_PX)
                       for k in range(3)]
                xs, ys, _f = self.app.world_to_pixels(np.array([tip], dtype=float))
                ux, uy = float(xs[0]) - cpx[0], float(ys[0]) - cpx[1]
                n = math.hypot(ux, uy) or 1.0
                d["sdir"] = (ux / n, uy / n)
                r0 = (px - cpx[0]) * ux / n + (py - cpx[1]) * uy / n
            if abs(r0) < 3.0:
                return False
            d["r0"] = r0
            d["size0"] = subdiv_ops.extent(d["base"], d["vset"], d["scale_axis"])
            d["started"] = True
            return True
        if d.get("rot"):
            d["pivot_t"] = pivot
            d["rot_axis"] = tuple(self.frame()[d["rot"]])
            a0 = subdiv_ops.angle_in_plane(self._xyz(o), self._xyz(ray), pivot,
                                           d["rot_axis"])
            if a0 is None:
                return False
            d["last"] = a0
            d["started"] = True
            return True
        axis = d.get("forced") or self.axis.currentData()
        d["axis"] = (tuple(self.frame()[axis]) if d.get("forced") else
                     {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}.get(axis))
        if d.get("forced"):
            self._last_axis = d["axis"]
        if d["axis"] is not None:
            s0 = subdiv_ops.closest_on_axis(self._xyz(o), self._xyz(ray), pivot, d["axis"])
            d["s0"] = 0.0 if s0 is None else s0
        else:
            p0 = _host.ray_plane(vp, o, ray, d["pivot"], view)
            d["p0"] = p0 if p0 is not None else d["pivot"]
        d["started"] = True
        return True

    def mouse_move(self, ev) -> bool:
        d = self._drag
        if d is None:
            return False
        if d.get("curves"):
            return self._curve_move(ev, d)
        if not (ev.buttons() & Qt.LeftButton):
            self._drag = None
            return False
        vp = self.app.viewport
        pos = ev.position()
        if not d["started"]:
            if math.hypot(pos.x() - d["press"][0], pos.y() - d["press"][1]) < 4.0:
                return True
            if not self._begin_drag(d):
                self._drag = None
                return False
        o, ray = _host.pixel_ray(vp, pos.x(), pos.y())
        if o is None:
            return True
        if d.get("pull"):
            s1 = subdiv_ops.closest_on_axis(self._xyz(o), self._xyz(ray), d["pivot_t"], d["dir"])
            if s1 is None:
                return True
            v = s1 - d["s0"]
            d["value"] = v
            d["delta"] = tuple(c * v for c in d["dir"])
            d["at"] = (pos.x(), pos.y())
            prev = d["base"].copy()
            try:
                self._pull_apply(prev, d, v)
            except ValueError:
                return True
            d["preview"] = prev
            d["ghost"] = self._ghost_of(prev, d["base"])
            vp.update()
            return True
        if d.get("scale"):
            cx, cy = d["cpx"]
            if d["sdir"] is None:
                r = d["r0"] + ((pos.x() - d["press"][0]) - (pos.y() - d["press"][1])) / math.sqrt(2.0)
            else:
                r = (pos.x() - cx) * d["sdir"][0] + (pos.y() - cy) * d["sdir"][1]
            f = max(0.01, r / d["r0"])
            if ev.modifiers() & Qt.ControlModifier:
                f = max(0.05, round(f / 0.05) * 0.05)       # Ctrl: steps of 5 %
            d["factor"] = f
            d["value"] = f
            d["at"] = (pos.x(), pos.y())
            prev = d["base"].copy()
            subdiv_ops.symmetric_scale(prev, d["vset"], d["pivot_t"], d["scale_axis"], f,
                                       d["sym"])
            d["preview"] = prev
            d["ghost"] = self._ghost_of(prev, d["base"])
            vp.update()
            return True
        if d.get("rot"):
            a = subdiv_ops.angle_in_plane(self._xyz(o), self._xyz(ray), d["pivot_t"],
                                          d["rot_axis"])
            if a is None:
                return True
            d["total"] += (a - d["last"] + math.pi) % (2.0 * math.pi) - math.pi
            d["last"] = a
            ang = d["total"]
            if ev.modifiers() & Qt.ControlModifier:
                ang = math.radians(round(math.degrees(ang) / 15.0) * 15.0)
            d["angle"] = ang
            d["value"] = ang
            d["at"] = (pos.x(), pos.y())
            prev = d["base"].copy()
            subdiv_ops.symmetric_rotate(prev, d["vset"], d["pivot_t"], d["rot_axis"],
                                        ang, d["sym"])
            d["preview"] = prev
            d["ghost"] = self._ghost_of(prev, d["base"])
            vp.update()
            return True
        if d["axis"] is not None:
            s = subdiv_ops.closest_on_axis(self._xyz(o), self._xyz(ray),
                                           self._xyz(d["pivot"]), d["axis"])
            if s is None:
                return True
            k = s - d["s0"]
            delta = tuple(c * k for c in d["axis"])
            d["value"] = k
        else:
            p = _host.ray_plane(vp, o, ray, d["pivot"], d["view"])
            if p is None:
                return True
            delta = self._xyz(p - d["p0"])
            if ev.modifiers() & Qt.ShiftModifier:              # Shift: along one axis only
                fr = self.frame()
                best = max(("x", "y", "z"), key=lambda a: abs(sum(
                    delta[k] * fr[a][k] for k in range(3))))
                u = tuple(float(c) for c in fr[best])
                k_ = sum(delta[k] * u[k] for k in range(3))
                delta = tuple(c * k_ for c in u)
            d["value"] = math.sqrt(sum(c * c for c in delta))
        d["delta"] = delta
        d["at"] = (pos.x(), pos.y())
        prev = d["base"].copy()
        subdiv_ops.symmetric_move(prev, d["vset"], delta, d["sym"], 0.0 if d.get("whole") else self._soft())
        d["preview"] = prev
        d["ghost"] = self._ghost_of(prev, d["base"])
        vp.update()
        return True

    def mouse_release(self, ev) -> bool:
        d = self._drag
        if d is None:
            swallowed, self._swallow = self._swallow, False
            return swallowed
        self._drag = None
        vp = self.app.viewport
        if d.get("curves"):
            moved = (abs(d.get("value", 1.0) - 1.0) > 1e-9 if d["ckind"] == "scale"
                     else abs(d.get("value", 0.0)) > 1e-12)
            if d["started"] and moved:
                self._curve_apply(d, d["value"])
            elif d["started"]:
                self.sketch_panel.load()                    # nothing moved: as it was
            vp.update()
            return True
        if not d["started"] and d.get("cycle"):
            self._cycle_click()                      # same spot again: the next item
            return True
        if d["started"] and d.get("pull"):
            if abs(d.get("value", 0.0)) > 1e-9:
                self._apply_moved(d, d["value"])
            vp.update()
            return True
        if d["started"] and d.get("scale"):
            if abs(d.get("factor", 1.0) - 1.0) > 1e-6:
                self._apply_moved(d, d["factor"])
        elif d["started"] and d.get("rot") and abs(d["angle"]) > 1e-9:
            self._apply_moved(d, d["angle"])
        elif d["started"] and any(abs(c) > 1e-9 for c in d["delta"]):
            self._apply_moved(d, d["value"])
        vp.update()
        return True

    # ---- sketch curves: the same move / turn / pull handles as the cage ---------------
    def _curve_set(self):
        """``(curves, centre, (iu, iv, inn))`` for the chosen sketch curves, or None."""
        sk = getattr(self, "sketch_panel", None)
        if (sk is None or sk.active or not sk.curves or self.handles.currentData() == "none"
                or self._sels() or self._mq is not None or self._bool_mode is not None):
            return None
        d = self._drag
        if not (d is not None and d.get("curves")) and self.selected_pieces():
            return None                     # pieces selected too: their gizmo moves both
        if sk.sel_pt is not None and not (d is not None and d.get("curves")):
            return None                     # one point chosen: its own arrows instead
        if d is not None and d.get("curves"):
            ids = set(d["ids"])
            cs = [c for c in sk.curves if c["id"] in ids]
        else:
            cs = sk._chosen()
        if not cs:
            return None
        P = np.vstack([np.asarray(c["pts"], float).reshape(-1, 3) for c in cs])
        if d is not None and d.get("curves") and d.get("started"):
            c0 = np.asarray(d["pivot_t"], float) + np.asarray(d["delta"], float)
        else:
            c0 = P.mean(axis=0)
            a = self._anchor                   # placed with the guide Place the handle
            if a is not None and a[0] == self._curve_key(cs):
                c0 = np.asarray(a[1], float)
        return cs, c0, sketch.plane_axes(cs[0]["view"])

    def _curve_handles(self):
        cs_info = self._curve_set()
        if cs_info is None:
            return None
        cs, c, (iu, iv, inn) = cs_info
        reach = self._world_len(c, self.REACH_PX)
        fr = self.frame()                   # the world's axes, or those set with Orient
        unit = {}
        for i in (iu, iv, inn):
            e = np.asarray(fr["xyz"[i]], float)
            unit[i] = e / (np.linalg.norm(e) or 1.0)
        world = [c] + [c + unit[i] * reach for i in (iu, iv, inn)]
        pull = np.zeros(3)                  # out of the sketch plane, whatever the handle
        pull[inn] = 1.0                     # drawn on a SubD piece: out of its surface
        try:
            sn = self.sketch_panel.skin_curve_normal(cs)
        except Exception:                                        # noqa: BLE001
            sn = None
        if sn is not None:
            pull = np.asarray(sn, float)
        world += [c + pull * self._world_len(c, self.PULL_FROM_PX),
                  c + pull * self._world_len(c, self.PULL_TO_PX)]
        radius = self._world_len(c, self.RING_PX)
        ring = []
        order = (inn, iu, iv)                    # a ring about each axis: turn in 3D
        for i in order:
            a, b = [unit[k] for k in (iu, iv, inn) if k != i]
            ring += [c + (a * math.cos(t) + b * math.sin(t)) * radius
                     for t in np.linspace(0, 2 * math.pi, self.RING_STEPS + 1)]
        xs, ys, _f = self.app.world_to_pixels(np.array(world + ring, dtype=float))
        pts = [QPointF(float(x), float(y)) for x, y in zip(xs, ys)]
        squares = {"all": pts[0]}                # scale: in the sketch plane only
        for i, k in ((iu, 1), (iv, 2)):
            tip = pts[k]
            if math.hypot(tip.x() - pts[0].x(), tip.y() - pts[0].y()) >= 20.0:
                squares[i] = QPointF(pts[0].x() + (tip.x() - pts[0].x()) * self.SCALE_AT,
                                     pts[0].y() + (tip.y() - pts[0].y()) * self.SCALE_AT)
        k = self.RING_STEPS + 1
        rings = {i: pts[6 + j * k:6 + (j + 1) * k] for j, i in enumerate(order)}
        return {"c": c, "unit": unit, "axes": (iu, iv, inn), "centre": pts[0],
                "tips": {iu: pts[1], iv: pts[2], inn: pts[3]},
                "pull": (pts[4], pts[5]), "pull_dir": pull, "ring": rings[inn],
                "rings": rings,
                "squares": squares}

    def _draw_curve_handles(self, painter) -> None:
        h = self._curve_handles()
        if h is None:
            return
        names = "xyz"
        d = self._drag if (self._drag or {}).get("curves") else None
        busy = d["ckind"] if d is not None and d.get("started") else None
        painter.save()
        painter.setRenderHint(QPainter.Antialiasing, True)
        iu, iv, inn = h["axes"]
        if busy in (None, "rot"):
            painter.setBrush(Qt.NoBrush)
            for i, ring in h["rings"].items():
                if busy and d.get("axis_i") != i:
                    continue
                painter.setPen(QPen(AXIS_COLOR[names[i]], 3.2 if busy else
                                    (2.4 if i == inn else 1.8)))
                painter.drawPolyline(QPolygonF(ring))
        if busy in (None, "move"):
            for i, tip in h["tips"].items():
                if busy and d.get("axis_i") != i:
                    continue
                col = AXIS_COLOR[names[i]]
                dx, dy = tip.x() - h["centre"].x(), tip.y() - h["centre"].y()
                n = math.hypot(dx, dy)
                painter.setPen(QPen(col, 2.4))
                if n < 6.0:
                    painter.setBrush(QBrush(col))
                    painter.drawEllipse(tip, 6.5, 6.5)
                    continue
                ux, uy = dx / n, dy / n
                base = QPointF(tip.x() - ux * 16.0, tip.y() - uy * 16.0)
                painter.drawLine(h["centre"], base)
                painter.setPen(QPen(QColor(255, 255, 255), 1.2))
                painter.setBrush(QBrush(col))
                painter.drawPolygon(QPolygonF([QPointF(tip.x() + ux * 4.0, tip.y() + uy * 4.0),
                                               QPointF(base.x() - uy * 7.0, base.y() + ux * 7.0),
                                               QPointF(base.x() + uy * 7.0, base.y() - ux * 7.0)]))
        if busy in (None, "pull"):
            a, b = h["pull"]
            dx, dy = b.x() - a.x(), b.y() - a.y()
            L = math.hypot(dx, dy)
            col = self.PULL_COLOR
            if L >= 6.0:
                ux, uy = dx / L, dy / L
                base = QPointF(b.x() - ux * 18.0, b.y() - uy * 18.0)
                painter.setPen(QPen(col, 4.0))
                painter.drawLine(a, base)
                painter.setPen(QPen(QColor(120, 90, 0), 1.2))
                painter.setBrush(QBrush(col))
                painter.drawPolygon(QPolygonF([QPointF(b.x() + ux * 4.0, b.y() + uy * 4.0),
                                               QPointF(base.x() - uy * 9.0, base.y() + ux * 9.0),
                                               QPointF(base.x() + uy * 9.0, base.y() - ux * 9.0)]))
        if d is not None and d.get("ckind") == "pull" and d.get("started"):
            self._draw_curve_ghost(painter, d)
        scaling = d.get("scale") if busy == "scale" else None
        if busy in (None, "scale"):
            for key, q in h["squares"].items():
                if key == "all":
                    continue                              # drawn as the middle square below
                if scaling is not None and scaling != key:
                    continue
                size = 6.0 if scaling == key else 4.5
                painter.setPen(QPen(QColor(255, 255, 255), 1.2))
                painter.setBrush(QBrush(AXIS_COLOR[names[key]]))
                painter.drawRect(QRectF(q.x() - size, q.y() - size, 2 * size, 2 * size))
        size = 6.0 if scaling == "all" else 4.5     # the middle: scale every way
        painter.setPen(QPen(QColor(40, 40, 40), 1.2))
        painter.setBrush(QBrush(QColor(255, 255, 255)))
        painter.drawRect(QRectF(h["centre"].x() - size, h["centre"].y() - size,
                                2 * size, 2 * size))
        painter.restore()
        self._draw_tags(painter, curves=True)

    def _draw_curve_ghost(self, painter, d) -> None:
        """The surface a pull will make: the curves offset, joined to where they are."""
        sk = self.sketch_panel
        off = np.asarray(d["dir"], float) * float(d.get("value", 0.0))
        painter.setPen(QPen(QColor(235, 185, 25, 220), 1.6, Qt.DashLine))
        for c in sk.curves:
            if c["id"] not in d["ids"]:
                continue
            P = np.asarray(c["pts"], float).reshape(-1, 3)
            Q = P + off
            xs, ys, _f = self.app.world_to_pixels(np.vstack([P, Q]))
            n = len(P)
            top = [QPointF(float(xs[n + i]), float(ys[n + i])) for i in range(n)]
            if c.get("closed"):
                top.append(top[0])
            painter.drawPolyline(QPolygonF(top))
            step = max(1, n // 12)
            for i in list(range(0, n, step)) + ([n - 1] if not c.get("closed") else []):
                painter.drawLine(QPointF(float(xs[i]), float(ys[i])),
                                 QPointF(float(xs[n + i]), float(ys[n + i])))

    def _curve_press(self, ev) -> bool:
        """Press on a handle of the chosen curves: move along an axis, turn in their
        plane, or pull them into a surface (the yellow arrow). Ctrl + move or turn: a copy."""
        h = self._curve_handles()
        if h is None:
            return False
        pos = ev.position()
        kind, axis_i, skey = None, None, None
        best = None
        for k, q in h["squares"].items():
            dd = max(abs(pos.x() - q.x()), abs(pos.y() - q.y()))
            if dd <= 7.0 and (best is None or dd < best[0]):
                best = (dd, k)
        if best is not None:
            kind, skey = "scale", best[1]
        for i, tip in ({} if kind else h["tips"]).items():
            if math.hypot(pos.x() - tip.x(), pos.y() - tip.y()) <= 13.0:
                kind, axis_i = "move", i
                break
        if kind is None:
            a, b = h["pull"]
            dx, dy = b.x() - a.x(), b.y() - a.y()
            L2 = dx * dx + dy * dy
            t = 0.0 if L2 < 1e-6 else max(0.0, min(1.0, ((pos.x() - a.x()) * dx
                                                         + (pos.y() - a.y()) * dy) / L2))
            if (math.hypot(pos.x() - b.x(), pos.y() - b.y()) <= 15.0
                    or math.hypot(pos.x() - (a.x() + t * dx), pos.y() - (a.y() + t * dy)) <= 7.0):
                kind = "pull"
        if kind is None:
            near = None
            for i, ring in h["rings"].items():
                for p, q in zip(ring, ring[1:]):
                    dx, dy = q.x() - p.x(), q.y() - p.y()
                    L2 = dx * dx + dy * dy
                    t = 0.0 if L2 < 1e-9 else max(0.0, min(1.0, ((pos.x() - p.x()) * dx
                                                                 + (pos.y() - p.y()) * dy) / L2))
                    dd = math.hypot(pos.x() - (p.x() + t * dx), pos.y() - (p.y() + t * dy))
                    if dd <= 9.0 and (near is None or dd < near[0]):
                        near = (dd, i)
            if near is not None:
                kind, axis_i = "rot", near[1]
        if kind is None:
            return False
        sk = self.sketch_panel
        cs = self._curve_set()[0]
        iu, iv, inn = h["axes"]
        self._drag = {
            "curves": True, "ckind": kind, "axis_i": axis_i, "press": (pos.x(), pos.y()),
            "started": False, "pivot_t": tuple(map(float, h["c"])),
            "dir": tuple(map(float, h["unit"][axis_i if kind == "move" else inn])),
            "normal": tuple(map(float, h["unit"][inn])), "delta": (0.0, 0.0, 0.0),
            "ids": [c["id"] for c in cs], "copy": kind != "pull" and _host.copy_held(
                ev.modifiers()),
            "source": [json.loads(json.dumps(c)) for c in cs],
            "rot": kind == "rot", "scale": skey, "centre_t": tuple(map(float, h["c"])),
            "rot_n": tuple(map(float, h["unit"][axis_i if kind == "rot" else inn])),
        }
        if kind == "pull":                   # along the yellow arrow (out of a surface)
            self._drag["dir"] = self._drag["normal"] = tuple(map(float, h["pull_dir"]))
        if kind == "scale":
            self._drag["copy"] = False
            self._drag["dir"] = (None if skey == "all"
                                 else tuple(map(float, h["unit"][skey])))
        self._say({"move": T("Moving the curves"), "rot": T("Turning the curves"),
                   "pull": T("Pulling the curves into a surface"),
                   "scale": T("Scaling the curves (Alt: about the middle of the handles)")}[kind])
        return True

    def _curve_transformed(self, src, d, value):
        """A copy of curve ``src`` moved or turned by ``value``."""
        c = json.loads(json.dumps(src))
        if d["ckind"] == "scale":
            piv = np.asarray(d["pivot_t"], float)
            ax = d["dir"]
            f0 = float(value)

            def f(P):
                P = np.asarray(P, float)
                if ax is None:
                    return (piv + (P - piv) * f0).tolist()
                a = np.asarray(ax, float)
                return (P + np.outer((P - piv) @ a * (f0 - 1.0), a)).tolist()
        elif d["ckind"] == "move":
            delta = np.asarray(d["dir"], float) * value

            def f(P):
                return (np.asarray(P, float) + delta).tolist()
            _iu, _iv, inn = sketch.plane_axes(c["view"])
            c["offset"] = float(c.get("offset", 0.0)) + float(delta[inn])
        else:
            n = np.asarray(d.get("rot_n") or d["normal"], float)
            piv = np.asarray(d["pivot_t"], float)
            co, si = math.cos(value), math.sin(value)

            def f(P):
                P = np.asarray(P, float) - piv
                rot = P * co + np.cross(n, P) * si + np.outer(P @ n, n) * (1 - co)
                return (rot + piv).tolist()
        c["pts"] = f(c["pts"])
        if c.get("ctrl"):
            c["ctrl"] = f(c["ctrl"])
        if d["ckind"] == "rot":                  # turned out of its plane: the plane it is in now
            view = sketch.view_of_points(c["pts"], c["view"])
            if view != c["view"]:
                c["view"] = view
            inn2 = sketch.plane_axes(c["view"])[2]
            c["offset"] = float(np.mean(np.asarray(c["pts"], float)[:, inn2]))
        return c

    def _curve_show(self, d, value) -> None:
        """Put the moved / turned curves in place of the originals (or the copies)."""
        sk = self.sketch_panel
        new = [self._curve_transformed(src, d, value) for src in d["source"]]
        if d["copy"]:
            if "copy_ids" not in d:
                start = sketch.next_id(sk.curves)
                d["copy_ids"] = [start + k for k in range(len(new))]
            for c, cid in zip(new, d["copy_ids"]):
                c["id"] = cid
                c.pop("sym", None)                  # tied again (to copies) at the end
            keep = [c for c in sk.curves if c["id"] not in d["copy_ids"]]
            sk.curves = keep + new
        else:
            by = {c["id"]: c for c in new}
            sk.curves = [by.get(c["id"], c) for c in sk.curves]

    def _curve_move(self, ev, d) -> bool:
        if not (ev.buttons() & Qt.LeftButton):
            self._drag = None
            return False
        vp = self.app.viewport
        pos = ev.position()
        o, ray = _host.pixel_ray(vp, pos.x(), pos.y())
        if o is None:
            return True
        o, ray = self._xyz(o), self._xyz(ray)
        if not d["started"]:
            if math.hypot(pos.x() - d["press"][0], pos.y() - d["press"][1]) < 4.0:
                return True
            if d["ckind"] == "scale":
                return self._curve_scale_start(ev, d)
            if d["ckind"] == "rot":
                d["s0"] = subdiv_ops.angle_in_plane(o, ray, d["pivot_t"], d.get("rot_n") or d["normal"])
                d["total"] = 0.0
                if d["s0"] is None:
                    return True
                d["last"] = d["s0"]
            else:
                d["s0"] = subdiv_ops.closest_on_axis(o, ray, d["pivot_t"], d["dir"])
                if d["s0"] is None:
                    return True
            d["started"] = True
        if d["ckind"] == "scale":
            cx, cy = d["cpx"]
            if d["sdir"] is None:                    # every way: drag up / right to grow
                r = d["r0"] + ((pos.x() - d["press"][0]) - (pos.y() - d["press"][1])) / math.sqrt(2.0)
            else:
                r = (pos.x() - cx) * d["sdir"][0] + (pos.y() - cy) * d["sdir"][1]
            fct = max(0.01, r / d["r0"])
            if ev.modifiers() & Qt.ControlModifier:
                fct = max(0.05, round(fct / 0.05) * 0.05)    # Ctrl: steps of 5 %
            d["value"] = fct
        elif d["ckind"] == "rot":
            a = subdiv_ops.angle_in_plane(o, ray, d["pivot_t"], d.get("rot_n") or d["normal"])
            if a is None:
                return True
            d["total"] += (a - d["last"] + math.pi) % (2.0 * math.pi) - math.pi
            d["last"] = a
            ang = d["total"]
            if ev.modifiers() & Qt.ControlModifier and not d["copy"]:
                ang = math.radians(round(math.degrees(ang) / 15.0) * 15.0)
            d["value"] = ang
        else:
            s1 = subdiv_ops.closest_on_axis(o, ray, d["pivot_t"], d["dir"])
            if s1 is None:
                return True
            d["value"] = s1 - d["s0"]
            d["delta"] = tuple(c * d["value"] for c in d["dir"])
        d["at"] = (pos.x(), pos.y())
        if d["ckind"] in ("move", "rot", "scale"):
            self._curve_show(d, d["value"])
            if not d["copy"]:
                try:
                    self.sketch_panel.link_ghosts()      # the pieces made from them, live
                except Exception:                                # noqa: BLE001
                    pass
        vp.update()
        return True

    def _curve_scale_start(self, ev, d) -> bool:
        """First move of a curve scale: the pivot (the middle of the curves' box, Alt: the
        handles' middle point) and how far the press was from it on screen."""
        P = np.vstack([np.asarray(c["pts"], float).reshape(-1, 3) for c in d["source"]])
        if ev.modifiers() & Qt.AltModifier:
            piv = np.asarray(d["centre_t"], float)
        else:
            piv = (P.min(axis=0) + P.max(axis=0)) / 2.0
        d["pivot_t"] = tuple(map(float, piv))
        xs, ys, _f = self.app.world_to_pixels(np.array([piv], dtype=float))
        cpx = (float(xs[0]), float(ys[0]))
        d["cpx"] = cpx
        px, py = d["press"]
        if d["dir"] is None:
            d["sdir"] = None
            r0 = self.REACH_PX
            d["size0"] = float(max(P.max(axis=0) - P.min(axis=0)))
        else:
            a = np.asarray(d["dir"], float)
            tip = piv + a * self._world_len(piv, self.REACH_PX)
            xs, ys, _f = self.app.world_to_pixels(np.array([tip], dtype=float))
            ux, uy = float(xs[0]) - cpx[0], float(ys[0]) - cpx[1]
            n = math.hypot(ux, uy) or 1.0
            d["sdir"] = (ux / n, uy / n)
            r0 = (px - cpx[0]) * ux / n + (py - cpx[1]) * uy / n
            t = P @ a
            d["size0"] = float(t.max() - t.min())
        if abs(r0) < 3.0:
            return True
        d["r0"] = r0
        d["value"] = 1.0
        d["started"] = True
        return True

    def _curve_apply(self, d, value: float) -> None:
        """Finish a curve move, turn or pull for ``value``: one undo step, and the value
        tag stays to type the exact number."""
        sk = self.sketch_panel
        vp = self.app.viewport
        sk.load()                                      # the curves as saved, then the change
        d["value"] = value
        if d["ckind"] == "pull":
            d["delta"] = tuple(c * value for c in d["dir"])
            sk.picked = list(d["ids"])
            sk._make(value * (1.0 if d["dir"] == d["normal"] else -1.0))
        else:
            if d["ckind"] == "move":
                d["delta"] = tuple(c * value for c in d["dir"])
            self._curve_show(d, value)
            if d["ckind"] == "move":
                self._curve_guides_follow(d)
            if d["copy"] and d.get("copy_ids"):             # go on with the copies
                sk.sel = d["copy_ids"][0]
                sk.picked = list(d["copy_ids"])
                by = {c["id"]: c for c in sk.curves}
                sk.mirror_copies([(src["id"], by[cid]) for src, cid
                                  in zip(d["source"], d["copy_ids"]) if cid in by])
            sk._save()
            sk._fill_list()
            what = {"move": T("{n} curves moved"), "rot": T("{n} curves turned"),
                    "scale": T("{n} curves scaled")}[d["ckind"]]
            if d["copy"]:
                what = T("{n} curves copied")
            self._say(what.replace("{n}", str(len(d["ids"]))))
        stack = getattr(vp.history, "undo_stack", [])
        self._tag = ({"drag": d, "cmd": stack[-1], "kind": "angle" if d["ckind"] == "rot"
                      else "scale" if d["ckind"] == "scale" else "length"} if stack and not getattr(vp.history, "last_error", None)
                     else None)
        vp.update()

    def _curve_guides_follow(self, d) -> None:
        """A placed handle travels with the curves it was placed for (and goes to the
        copies with Ctrl); an orientation set with Orient goes to the copies too."""
        key = self._curve_key(d["source"])
        new = key
        if d["copy"] and d.get("copy_ids"):
            new = ("curves", tuple(sorted(d["copy_ids"])))
        a = self._anchor
        if a is not None and a[0] in (key, new):
            a0 = d.setdefault("anchor0", tuple(a[1]))
            self._anchor = (new, tuple(a0[k] + d["delta"][k] for k in range(3)))
        o = self._orient
        if o is not None and o[0] == key and new != key:
            self._orient = (new, o[1])

    def _curve_move_to(self, h, target, direction=None) -> bool:
        """Up to for sketch curves: move them so that their handle lands on ``target``
        (or, along ``direction``, level with it). One undo step, value box kept."""
        cs = self._curve_set()[0]
        c = np.asarray(h["c"], dtype=float)
        delta = np.asarray(target, dtype=float) - c
        if direction is not None:
            u = np.asarray(direction, dtype=float)
            u = u / (np.linalg.norm(u) or 1.0)
        else:
            n = float(np.linalg.norm(delta))
            if n < 1e-12:
                self._say(T("Already there"))
                return False
            u = delta / n
        value = float(delta @ u)
        if abs(value) < 1e-12:
            self._say(T("Already there"))
            return False
        inn = h["axes"][2]
        d = {"curves": True, "ckind": "move", "axis_i": None, "press": (0.0, 0.0),
             "started": True, "pivot_t": tuple(map(float, c)), "dir": tuple(map(float, u)),
             "normal": tuple(map(float, h["unit"][inn])), "delta": tuple(map(float, u * value)),
             "ids": [x["id"] for x in cs], "copy": False,
             "source": [json.loads(json.dumps(x)) for x in cs], "rot": False, "scale": None,
             "centre_t": tuple(map(float, c)), "rot_n": tuple(map(float, h["unit"][inn]))}
        self._curve_apply(d, value)
        self.app.viewport.update()
        return True

    # ---- Pull: the yellow arrow on selected faces or open edges -----------------------
    PULL_FROM_PX = 96.0                # the yellow arrow starts beyond the move arrows
    PULL_TO_PX = 140.0
    PULL_COLOR = QColor(235, 185, 25)

    def _pull_target(self, cage):
        """``(kind, centre, direction)`` for the yellow arrow, or None. Faces: along
        their mean normal. Open edges (a border): outward, in the plane of their face."""
        sels = [x for x in self._sels() if subdiv_ops.valid(cage, x)]
        if not sels:
            return None
        if all(x[0] == "f" for x in sels):
            cs = [cage.face_centroid(x[1]) for x in sels]
            ns = [cage.face_normal(x[1]) for x in sels]
            n = np.sum(np.array(ns, dtype=float), axis=0)
            if np.linalg.norm(n) < 0.35 * len(ns):
                # faces looking different ways (both ends of a piece, all around it): the
                # arrow sits on the first one; each face still goes along its own normal
                n0 = np.array(ns[0], dtype=float)
                if np.linalg.norm(n0) < 1e-12:
                    return None
                return "faces", np.array(cs[0], dtype=float), n0 / np.linalg.norm(n0)
            c = np.mean(np.array(cs, dtype=float), axis=0)
            return "faces", c, n / np.linalg.norm(n)
        ef = cage.edge_faces()
        if all(x[0] == "e" for x in sels) and all(
                len(ef.get(ekey(x[1], x[2]), ())) == 1 for x in sels):
            dirs, mids = [], []
            for x in sels:
                o = subdiv_ops._outward(cage, x[1], x[2])
                if o is None:
                    return None
                dirs.append(o)
                pa, pb = cage.verts[x[1]], cage.verts[x[2]]
                mids.append([(pa[k] + pb[k]) / 2 for k in range(3)])
            n = np.sum(np.array(dirs, dtype=float), axis=0)
            if np.linalg.norm(n) < 0.35 * len(dirs):    # borders facing different ways
                return "edges", np.array(mids[0], dtype=float), np.array(dirs[0], dtype=float)
            return "edges", np.mean(np.array(mids, dtype=float), axis=0), n / np.linalg.norm(n)
        # points, inner edges, or a mix: each point along the surface's normal there
        vset = subdiv_ops.vertex_union(cage, sels)
        normals = subdiv_ops.vertex_normals(cage, vset)
        if not normals:
            return None
        n = np.sum(np.array(list(normals.values()), dtype=float), axis=0)
        if np.linalg.norm(n) < 1e-9:                    # a ring all round: the first one's
            n = np.array(next(iter(normals.values())), dtype=float)
        c = np.mean(np.array([cage.verts[v] for v in vset], dtype=float), axis=0)
        return "points", c, n / np.linalg.norm(n)

    def _pull_pixels(self, cage):
        t = self._pull_target(cage)
        if t is None:
            return None
        kind, c, n = t
        a = c + n * self._world_len(c, self.PULL_FROM_PX)
        b = c + n * self._world_len(c, self.PULL_TO_PX)
        xs, ys, front = self.app.world_to_pixels(np.array([a, b], dtype=float))
        return kind, c, n, QPointF(float(xs[0]), float(ys[0])), QPointF(float(xs[1]), float(ys[1]))

    def _draw_pull(self, painter, cage) -> None:
        d = self._drag
        if d is not None and d.get("started") and not d.get("pull"):
            return
        pp = self._pull_pixels(cage)                 # (the preview while pulling)
        if pp is None:
            return
        _k, _c, _n, a, b = pp
        dx, dy = b.x() - a.x(), b.y() - a.y()
        L = math.hypot(dx, dy)
        col = self.PULL_COLOR
        if L < 6.0:
            painter.setPen(QPen(QColor(120, 90, 0), 1.2))
            painter.setBrush(QBrush(col))
            painter.drawEllipse(b, 8.0, 8.0)
            return
        ux, uy = dx / L, dy / L
        base = QPointF(b.x() - ux * 18.0, b.y() - uy * 18.0)
        painter.setPen(QPen(col, 4.0))
        painter.drawLine(a, base)
        painter.setPen(QPen(QColor(120, 90, 0), 1.2))
        painter.setBrush(QBrush(col))
        painter.drawPolygon(QPolygonF([QPointF(b.x() + ux * 4.0, b.y() + uy * 4.0),
                                       QPointF(base.x() - uy * 9.0, base.y() + ux * 9.0),
                                       QPointF(base.x() + uy * 9.0, base.y() - ux * 9.0)]))

    def _grab_pull(self, g, pos, ctrl: bool, alt: bool = False) -> bool:
        """Press on the yellow arrow: get ready to pull (Ctrl: extrude a new block;
        Ctrl+Alt: extrude each selected face on its own, along its own normal)."""
        cage = _state(g)[0]
        pp = self._pull_pixels(cage)
        if pp is None:
            return False
        kind, c, n, a, b = pp
        if math.hypot(pos.x() - b.x(), pos.y() - b.y()) > 15.0:
            # anywhere on the shaft counts too
            dx, dy = b.x() - a.x(), b.y() - a.y()
            L2 = dx * dx + dy * dy
            if L2 < 1e-6:
                return False
            t = max(0.0, min(1.0, ((pos.x() - a.x()) * dx + (pos.y() - a.y()) * dy) / L2))
            if math.hypot(pos.x() - (a.x() + t * dx), pos.y() - (a.y() + t * dy)) > 7.0:
                return False
        sels = [x for x in self._sels() if subdiv_ops.valid(cage, x)]
        self._drag = {
            "press": (pos.x(), pos.y()), "hit": None, "group": g, "pull": kind,
            "separate": bool(ctrl), "each": bool(ctrl and alt),
            "vset": subdiv_ops.vertex_union(cage, sels),
            "base": cage.copy(), "levels": _state(g)[1], "lines": _state(g)[2],
            "sym": cage.sym, "whole": False, "started": False, "delta": (0.0, 0.0, 0.0),
            "preview": None, "pivot_t": tuple(map(float, c)), "dir": tuple(map(float, n)),
            "axis": tuple(map(float, n)), "items": sels, "sel0": self.sel,
            "extra0": list(self.extra),
        }
        if ctrl and alt and kind == "faces":
            self._say(T("Ctrl+Alt: extruding each face along its own normal"))
        else:
            self._say(T("Ctrl: extruding a new block") if ctrl and kind != "points"
                      else T("Pulling"))
        return True

    def _pull_apply(self, cage, d, value: float) -> str:
        """Pull ``cage`` (a copy) by ``value``: returns the message to show."""
        items = list(d["items"])
        if d["pull"] == "faces":
            sym = d.get("sym")
            if sym and sym.get("on"):                        # the mirror faces too
                partners = subdiv_ops.mirror_partners(cage, sym)
                for x in list(items):
                    m = subdiv_ops.mirror_selection(cage, x, partners)
                    if m is not None and m not in items:
                        items.append(m)
            res = subdiv_ops.grow_faces(cage, items, value, separate=d.get("separate"),
                                        each=d.get("each"))
            return res.message if hasattr(res, "message") else T("Pulled")
        if d["pull"] == "points":
            res = subdiv_ops.pull_points(cage, subdiv_ops.vertex_union(cage, items), value,
                                         d.get("sym"))
            return res.message
        if len(items) == 1:
            res = subdiv_ops.apply_tool(cage, "grow_edge", items[0], value, "auto", None,
                                        sym=d.get("sym"))
        else:
            res = subdiv_ops.grow_items(cage, items, value, "auto")
        return res.message if hasattr(res, "message") else T("Pulled")

    def _curve_handle_under(self, pos) -> bool:
        h = self._curve_handles()
        if h is None:
            return False
        for tip in list(h["tips"].values()) + [h["pull"][1]]:
            if math.hypot(pos.x() - tip.x(), pos.y() - tip.y()) <= 15.0:
                return True
        if any(max(abs(pos.x() - q.x()), abs(pos.y() - q.y())) <= 7.0
               for q in h["squares"].values()):
            return True
        return any(math.hypot(pos.x() - q.x(), pos.y() - q.y()) <= 7.0
                   for ring in h["rings"].values() for q in ring)

    def handle_under(self, pos) -> bool:
        """A move arrow, a turning ring or the yellow Pull arrow under ``pos``."""
        if self.arrow_under(pos) is not None or self._curve_handle_under(pos):
            return True
        g = self.active_group()
        if g is None:
            return False
        cage = _state(g)[0]
        if self.handles.currentData() in ("both", "move") and self._scale_under(cage, pos):
            return True
        pp = self._pull_pixels(cage)
        if pp is not None and math.hypot(pos.x() - pp[4].x(), pos.y() - pp[4].y()) <= 15.0:
            return True
        r = self._rings(cage)
        if r is not None:
            for pts in r[2].values():
                for q in pts:
                    if math.hypot(pos.x() - q.x(), pos.y() - q.y()) <= 6.0:
                        return True
        return False

    def arrow_under(self, pos):
        """The axis (``"x"``...) of the move arrow under ``pos``, or None."""
        h = self._curve_handles()
        if h is not None:                       # the chosen sketch curves' handle
            for i, tip in h["tips"].items():
                if math.hypot(pos.x() - tip.x(), pos.y() - tip.y()) <= 13.0:
                    return "xyz"[i]
            return None
        g = self.active_group()
        if g is None:
            return None
        gz = self._gizmo(_state(g)[0])
        if gz is None:
            return None
        for axis, tip in gz[1].items():
            if math.hypot(pos.x() - tip.x(), pos.y() - tip.y()) <= 13.0:
                return axis
        return None

    def move_handle_to(self, target, direction=None) -> bool:
        """Up to: move the selection so that its handle lands on ``target`` (or, along
        ``direction``, level with it). Same undo step and value box as a drag."""
        h = self._curve_handles()
        if h is not None:                       # the chosen sketch curves
            return self._curve_move_to(h, target, direction)
        g = self.active_group()
        if g is None:
            return False
        cage = _state(g)[0]
        idx, whole = self._handle_idx(cage)
        if not idx:
            self._say(T("Select something on the piece first"))
            return False
        c = np.array(self.handle_centre(cage, idx), dtype=float)
        delta = np.asarray(target, dtype=float) - c
        if direction is not None:
            u = np.asarray(direction, dtype=float)
            u = u / (np.linalg.norm(u) or 1.0)
        else:
            n = float(np.linalg.norm(delta))
            if n < 1e-12:
                self._say(T("Already there"))
                return False
            u = delta / n
        value = float(delta @ u)
        if abs(value) < 1e-12:
            self._say(T("Already there"))
            return False
        d = {"press": (0.0, 0.0), "hit": None, "group": g, "vset": idx, "base": cage.copy(),
             "levels": _state(g)[1], "lines": _state(g)[2], "sym": None if whole else cage.sym,
             "whole": whole, "started": True, "delta": tuple(map(float, u * value)),
             "axis": tuple(map(float, u)), "preview": None}
        self._apply_moved(d, value)
        self.app.viewport.update()
        return True

    # ---- the value tag: the distance or angle of the last drag, typed again ----------
    _tag = None

    def _move_dir(self, d):
        """The unit direction a typed distance follows (the axis, or the free drag's)."""
        if d.get("axis") is not None:
            return d["axis"]
        n = math.sqrt(sum(c * c for c in d["delta"]))
        return tuple(c / n for c in d["delta"]) if n > 1e-12 else (0.0, 0.0, 1.0)

    def _apply_moved(self, d, value: float) -> None:
        """Commit drag ``d`` for ``value`` (an angle for a turn, a distance otherwise),
        then keep the tag so the value can be typed again."""
        if d.get("curves"):
            self._curve_apply(d, value)
            return
        vp = self.app.viewport
        cage = d["base"].copy()
        soft = 0.0 if d.get("whole") else d.get("soft", self._soft())
        d["soft"] = soft
        if d.get("pull"):
            try:
                note = self._pull_apply(cage, d, value)
            except ValueError as exc:
                self._say(str(exc))
                return
            d["delta"] = tuple(c * value for c in d["dir"])
            d["value"] = value
            self._commit(d["group"], cage, d["levels"], d["lines"])
            self.sel, self.extra = d["sel0"], list(d["extra0"])
            self._sync()
            self._say(T("{what} - type a value to change it", what=note))
            stack = getattr(vp.history, "undo_stack", [])
            self._tag = ({"drag": d, "cmd": stack[-1], "kind": "length"}
                         if stack and not getattr(vp.history, "last_error", None) else None)
            return
        if d.get("scale"):
            d["factor"] = value
            subdiv_ops.symmetric_scale(cage, d["vset"], d["pivot_t"], d["scale_axis"],
                                       value, d["sym"])
        elif d.get("rot"):
            d["angle"] = value
            subdiv_ops.symmetric_rotate(cage, d["vset"], d["pivot_t"], d["rot_axis"],
                                        value, d["sym"])
        else:
            direction = self._move_dir(d)
            d["dir"] = direction
            prev_delta = d.get("applied", (0.0, 0.0, 0.0))
            d["delta"] = tuple(c * value for c in direction)
            a = self._anchor
            if a is not None and a[0] == self._hkey():       # the placed handle travels too
                self._anchor = (a[0], tuple(a[1][k] - prev_delta[k] + d["delta"][k]
                                            for k in range(3)))
            d["applied"] = d["delta"]
            subdiv_ops.symmetric_move(cage, d["vset"], d["delta"], d["sym"], soft)
        d["value"] = value
        sel = getattr(vp.scene, "selection", None)
        was_whole = sel is not None and d["group"] in sel
        if d.get("others"):
            self._commit_many(d, cage, value)
        elif d.get("newgroup") or d.get("copy"):
            self._commit(None if d.get("newgroup") else d["group"], cage,
                         d["levels"], d["lines"])
            faces = d["copy_faces"]
            if was_whole and d.get("newgroup"):          # a whole piece copied: the copy is
                self.sel, self.extra = None, []          # selected whole, as the original was
                g2 = self.active_group()
                if g2 is not None:
                    vp.scene.select([g2])
                self._say(T("Piece copied - type a value to change the distance"))
            else:
                self.sel = ("f", faces[0])
                self.extra = [("f", i) for i in faces[1:]]
                self._say(T("Copy made: {n} faces", n=len(faces)))
        else:
            self._commit(d["group"], cage, d["levels"], d["lines"])
            if d.get("hit") is not None:
                vp.set_extension_pick(d["hit"])       # keep it selected
            if d.get("scale"):
                self._say(T("Scaled {f} - type a factor or a size to change it",
                            f=valuetag.format_scale(value)))
            elif d.get("rot"):
                self._say(T("Rotated {a}° around {axis}", a=f"{math.degrees(value):+.1f}",
                            axis=d['rot'].upper()))
            else:
                self._say(T("Moved {v} - type a value to change it", v=valuetag.format_length(value)))
        if d.get("others"):
            pass                                         # (reselected by _commit_many)
        elif was_whole and not d.get("newgroup"):        # the piece stays selected whole
            g2 = self.active_group()
            if g2 is not None:
                vp.scene.select([g2])
        if (was_whole or d.get("others") or d.get("with_curves")) and not d.get("newgroup") \
                and not d.get("copy"):
            self._curves_follow(d, value)
        stack = getattr(vp.history, "undo_stack", [])
        if not getattr(vp.history, "last_error", None) and stack:
            self._tag = {"drag": d, "cmd": stack[-1], "kind": self._kind_of(d)}
        else:
            self._tag = None

    def _curves_follow(self, d, value) -> None:
        """Whole pieces and sketch curves chosen together: the curves get the very same
        move, turn or scale, in the same undo step."""
        sk = getattr(self, "sketch_panel", None)
        if sk is None:
            return
        ids = d.get("with_curves")
        if ids is None:
            ids = d["with_curves"] = list(sk.picked or ([sk.sel] if sk.sel else []))
        if not ids:
            return
        cs = [c for c in sk.curves if c["id"] in set(ids)]
        if not cs:
            return
        keys = ("pts", "ctrl", "view", "offset")
        if "with_start" not in d:                 # where they were before this move
            d["with_start"] = {c["id"]: json.loads(json.dumps({k: c.get(k) for k in keys}))
                               for c in cs}
        else:                                     # a retyped value: from the start again
            for c in cs:
                was = d["with_start"].get(c["id"])
                if was:
                    for k in keys:
                        if was[k] is None:
                            c.pop(k, None)
                        else:
                            c[k] = json.loads(json.dumps(was[k]))

        def moved(P):
            P = [tuple(map(float, q)) for q in P]
            c = Cage(P, [])
            allv = list(range(len(P)))
            if d.get("scale"):
                subdiv_ops.symmetric_scale(c, allv, d["pivot_t"], d["scale_axis"], value, None)
            elif d.get("rot"):
                subdiv_ops.symmetric_rotate(c, allv, d["pivot_t"], d["rot_axis"], value, None)
            else:
                subdiv_ops.symmetric_move(c, allv, d["delta"], None, 0.0)
            return [[float(x) for x in q] for q in c.verts]

        for c in cs:
            c["pts"] = moved(c["pts"])
            if c.get("ctrl"):
                c["ctrl"] = moved(c["ctrl"])
            if d.get("rot"):                      # turned out of its plane: the plane it is in
                c["view"] = sketch.view_of_points(c["pts"], c["view"])
                inn = sketch.plane_axes(c["view"])[2]
                c["offset"] = float(np.mean(np.asarray(c["pts"], float)[:, inn]))
            else:
                inn = sketch.plane_axes(c["view"])[2]
                c["offset"] = float(np.mean(np.asarray(c["pts"], float)[:, inn]))
        try:
            sk.sync_mirrors()
        except Exception:                                        # noqa: BLE001
            pass
        vp = self.app.viewport
        stack = getattr(vp.history, "undo_stack", [])
        top = stack[-1] if stack else None
        done = False
        if top is not None and _host.can_amend():
            try:
                from core.history import SetPluginDataCommand
                data = docstore.read(self.app)
                data["curves"] = json.loads(json.dumps(sk.curves))
                done = _host.amend_last(top, SetPluginDataCommand(self.app.key, data))
            except Exception:                                    # noqa: BLE001
                done = False
        if not done:
            docstore.write_key(self.app, "curves", sk.curves)
        note = " — " + T("{n} curves moved with it", n=len(cs))
        text = self.status.text()
        if note not in text:
            self._say(text + note)

    @staticmethod
    def _kind_of(d) -> str:
        return "scale" if d.get("scale") is not None else "angle" if d.get("rot") else "length"

    def _commit_many(self, d, cage, value: float) -> None:
        """Several pieces moved, turned or copied together: every piece gets the same
        motion (about the common centre), in one undo step; they stay selected."""
        vp = self.app.viewport
        jobs = [(d["group"], cage)]
        for other, base in d["others"]:
            c2 = base.copy()
            allv = list(range(len(c2.verts)))
            if d.get("scale"):
                subdiv_ops.symmetric_scale(c2, allv, d["pivot_t"], d["scale_axis"], value, None)
            elif d.get("rot"):
                subdiv_ops.symmetric_rotate(c2, allv, d["pivot_t"], d["rot_axis"], value, None)
            else:
                subdiv_ops.symmetric_move(c2, allv, d["delta"], None, 0.0)
            jobs.append((other, c2))
        copy = bool(d.get("newgroup"))
        pairs, news = [], []
        for old, c in jobs:
            st = _state(old)
            lv = subdiv_group.auto_levels(c) if self.auto.isChecked() else st[1]
            new = subdiv_group.build_group(c, lv, Group, Mesh, QVector3D, name=old.name,
                                           lines=st[2])
            if not copy:
                subdiv_group.carry_over(old, new)
            pairs.append((None if copy else old, new))
            news.append(new)
        vp.history.execute(_SwapMany(pairs))
        if getattr(vp.history, "last_error", None):
            self._say(T("Could not apply: {err}", err=vp.history.last_error))
            return
        self.active_uid = news[0].uid
        vp.scene.select(news)
        notify = getattr(vp, "notify_scene_changed", None)
        if callable(notify):
            notify()
        if copy:
            self._say(T("{n} pieces copied", n=len(news)))
        elif d.get("scale"):
            self._say(T("{n} pieces scaled {f}", n=len(news), f=valuetag.format_scale(value)))
        elif d.get("rot"):
            self._say(T("{n} pieces turned {a}°", n=len(news), a=f"{math.degrees(value):+.1f}"))
        else:
            self._say(T("{n} pieces moved {v} - type a value to change it", n=len(news),
                        v=valuetag.format_length(value)))

    def _tag_alive(self):
        """The tag, while its drag is still the last thing done (else it is dropped)."""
        t = self._tag
        if t is None:
            return None
        stack = getattr(self.app.viewport.history, "undo_stack", [])
        if not stack or stack[-1] is not t["cmd"]:
            self._tag = None
            return None
        return t

    def _tag_anchor(self, t):
        """Pixel position of the tag: next to where the handle ended."""
        d = t["drag"]
        if d.get("pivot_t") is not None:
            c = list(d["pivot_t"])
        elif "pivot" in d:
            c = list(self._xyz(d["pivot"]))
        else:
            c = list(self.handle_centre(d["base"], d["vset"]))
        if not d.get("rot"):
            c = [c[k] + d["delta"][k] for k in range(3)]
        xs, ys, _f = self.app.world_to_pixels(np.array([c], dtype=float))
        return float(xs[0]) + 22.0, float(ys[0]) + 22.0

    def _tag_rect(self, painter_or_none, text: str, x: float, y: float):
        from PySide6.QtCore import QRectF
        from PySide6.QtGui import QFontMetricsF
        fm = QFontMetricsF(self.app.viewport.font())
        w = fm.horizontalAdvance(text) + 12.0
        h = fm.height() + 6.0
        return QRectF(x, y, w, h)

    def _draw_tag_box(self, painter, text: str, x: float, y: float, editable: bool) -> None:
        r = self._tag_rect(painter, text, x, y)
        painter.setPen(QPen(QColor(13, 63, 128), 1.0))
        painter.setBrush(QBrush(QColor(31, 111, 209) if editable else QColor(255, 255, 255, 235)))
        painter.drawRect(r)
        painter.setPen(QPen(QColor(255, 255, 255) if editable else QColor(20, 20, 20), 1.0))
        painter.drawText(r, int(Qt.AlignCenter), text)

    def _draw_tags(self, painter, curves: bool = False) -> None:
        d = self._drag
        t0 = self._tag
        if bool((d or {}).get("curves") or ((t0 or {}).get("drag") or {}).get("curves")) != curves:
            return                       # curve drags draw their tag with the curve handles
        if d is not None and d.get("started") and d.get("at") is not None and "value" in d:
            kind = self._kind_of(d)
            self._draw_tag_box(painter, valuetag.text_of(kind, d["value"]),
                               d["at"][0] + 18.0, d["at"][1] + 14.0, False)
            return
        t = self._tag_alive()
        if t is None or t.get("editing"):
            return
        x, y = self._tag_anchor(t)
        self._draw_tag_box(painter, valuetag.text_of(t["kind"], t["drag"]["value"]), x, y, True)

    def tag_hit(self, pos) -> bool:
        """Whether a click lands on the value tag."""
        t = self._tag_alive()
        if t is None or t.get("editing"):
            return False
        x, y = self._tag_anchor(t)
        r = self._tag_rect(None, valuetag.text_of(t["kind"], t["drag"]["value"]), x, y)
        return r.contains(pos)

    def tag_wants_key(self, ev) -> bool:
        """A key that starts typing a value: while dragging, or just after."""
        if ev.modifiers() & (Qt.ControlModifier | Qt.AltModifier | Qt.MetaModifier):
            return False
        text = ev.text()
        if not text or text not in valuetag.START_CHARS:
            return False
        d = self._drag
        if d is not None and d.get("started") and "value" in d:
            return True
        return self._tag_alive() is not None

    def open_tag(self, first: str | None = None) -> bool:
        """Open the field on the tag. A drag still going is finished first."""
        d = self._drag
        if d is not None and d.get("started") and "value" in d:
            self._drag = None
            self._apply_moved(d, d["value"])
        t = self._tag_alive()
        if t is None:
            return False
        vp = self.app.viewport
        x, y = self._tag_anchor(t)
        t["editing"] = True

        def done(val):
            t["editing"] = False
            if val is not None:
                self.retype(val)
            vp.setFocus()
            vp.update()

        parser = None
        if t["kind"] == "scale":
            dd = t["drag"]
            size = dd.get("size0") or (subdiv_ops.extent(dd["base"], dd["vset"],
                                                          dd.get("scale_axis"))
                                       if "base" in dd else 0.0)
            parser = (lambda text, _s=size: valuetag.parse_scale(text, _s))
        ed = valuetag.make_editor(vp, t["kind"], t["drag"]["value"], first, done,
                                  parser=parser)
        if parser is not None:
            ed.setText(first if first is not None else valuetag.edit_text("scale", t["drag"]["value"]))
            if first is None:
                ed.selectAll()
        ed.move(int(x), int(y))
        ed.show()
        ed.setFocus()
        if first is not None:
            ed.end(False)
        vp.update()
        return True

    def retype(self, value: float) -> bool:
        """Replace the last drag by ``value`` (metres or radians): one undo step."""
        t = self._tag_alive()
        if t is None:
            return False
        vp = self.app.viewport
        if not vp.history.undo():
            return False
        self._tag = None
        d = t["drag"]
        if d.get("curves"):
            self.sketch_panel.load()
        self._apply_moved(d, value)
        vp.update()
        return True

    def cancel_drag(self) -> bool:
        if self._drag is None or not self._drag["started"]:
            return False
        self._drag = None
        self.app.viewport.update()
        return True


class _DragFilter(QObject):
    """Lets the panel see the viewport's mouse events before the viewport does.
    It only ever claims a press that lands on a cage handle (Select tool)."""

    def __init__(self, panel) -> None:
        super().__init__(panel)
        self.panel = panel

    def eventFilter(self, obj, ev) -> bool:                      # noqa: N802
        try:
            t = ev.type()
            if (t in (QEvent.MouseButtonPress, QEvent.MouseButtonRelease,
                      QEvent.MouseButtonDblClick)
                    and time.monotonic() < self.panel._swallow_until):
                return True                               # the end of the last pick's click
            if self.panel._bool_mode is not None:        # picking the pieces of a boolean
                pn = self.panel
                if t == QEvent.MouseMove and not ev.buttons():
                    pn.bool_hover(ev.position())
                    return False                          # orbit / pan still work
                if t in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick) and \
                        ev.button() == Qt.LeftButton:
                    return pn.bool_click(ev.position())   # (never "edit the group")
                if t == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                    return True
                if pn._bool_mode.get("op") == "sketch":
                    if t == QEvent.MouseButtonPress and ev.button() == Qt.RightButton:
                        pn.sketch_pick_done()
                        return True
                    if t == QEvent.MouseButtonRelease and ev.button() == Qt.RightButton:
                        return True
                    if t == QEvent.ContextMenu:
                        return True
                    if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and \
                            ev.key() in (Qt.Key_Return, Qt.Key_Enter):
                        if t == QEvent.KeyPress:
                            pn.sketch_pick_done()
                        ev.accept()
                        return True
                if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and \
                        ev.key() == Qt.Key_Escape:
                    if t == QEvent.KeyPress:
                        pn.bool_cancel()
                    ev.accept()
                    return True
            gd = getattr(self.panel, "guides", None)
            if gd is not None and gd.armed and self.panel._live is None:
                if t in (QEvent.MouseMove, QEvent.MouseButtonPress, QEvent.MouseButtonRelease,
                         QEvent.ShortcutOverride, QEvent.KeyPress) and gd.handle(ev, t):
                    return True
            mv = getattr(self.panel, "move_panel", None)
            if mv is not None and mv.armed and self.panel._live is None:
                if t in (QEvent.MouseMove, QEvent.MouseButtonPress, QEvent.ShortcutOverride,
                         QEvent.KeyPress) and mv.handle(ev, t):
                    return True
            sk = getattr(self.panel, "sketch_panel", None)
            if sk is not None and sk.picking_axis and self.panel._live is None:
                if sk.axis_pick_event(ev, t):            # Mirror / Revolve: the axis
                    return True
            if sk is not None and (sk.active or sk.dragging) and self.panel._live is None:
                if t in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick):
                    if sk.press(ev, dbl=t == QEvent.MouseButtonDblClick):
                        return True
                elif t == QEvent.MouseMove:
                    if sk.move(ev):
                        return True
                elif t == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                    if sk.release(ev):
                        return True
                elif t == QEvent.ContextMenu:
                    if sk.context(ev):
                        return True
                elif t in (QEvent.ShortcutOverride, QEvent.KeyPress):
                    if sk.key(ev, t == QEvent.KeyPress):
                        return True
            pn0 = self.panel
            if t in (QEvent.MouseButtonPress, QEvent.MouseMove, QEvent.MouseButtonRelease,
                     QEvent.KeyPress, QEvent.ShortcutOverride, QEvent.Wheel) \
                    and pn0.marquee_event(ev, t):
                return True
            if (t in (QEvent.ShortcutOverride, QEvent.KeyPress) and pn0._live is None
                    and pn0._box_dlg is None and pn0.tag_wants_key(ev)):
                if t == QEvent.KeyPress:                 # a digit after a drag: type its value
                    pn0.open_tag(ev.text())
                ev.accept()
                return True
            if (t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton
                    and pn0._live is None and pn0.tag_hit(ev.position())
                    and not pn0.handle_under(ev.position())):     # a handle wins over the box
                pn0.open_tag()
                return True
            if (t == QEvent.MouseButtonDblClick and ev.button() == Qt.LeftButton
                    and sk is not None and sk.curves and not sk.active
                    and not (ev.modifiers() & ~Qt.ShiftModifier)
                    and sk.dbl_chain(ev)):
                return True                            # a sketch curve: its whole chain
            if (t in (QEvent.MouseButtonPress, QEvent.MouseButtonDblClick)
                    and ev.button() == Qt.LeftButton and self.panel._live is None):
                used = self.panel.click_count(ev, t)
                if used:
                    return True
            if self.panel._live is not None:
                pn = self.panel
                if t == QEvent.MouseMove:
                    return pn.live_move(ev)
                if t == QEvent.MouseButtonPress:
                    return pn.live_confirm(right=ev.button() == Qt.RightButton)
                if t == QEvent.MouseButtonRelease:
                    return True
                if t == QEvent.ContextMenu:
                    return True
                if t in (QEvent.ShortcutOverride, QEvent.KeyPress):
                    if ev.key() == Qt.Key_Escape:
                        if t == QEvent.KeyPress:
                            pn.live_cancel()
                        ev.accept()
                        return True
                    if ev.key() in (Qt.Key_Return, Qt.Key_Enter):
                        if t == QEvent.KeyPress:
                            pn.live_exact()
                        ev.accept()
                        return True
                    if ev.key() in (Qt.Key_X, Qt.Key_Y, Qt.Key_Z, Qt.Key_A) and \
                            pn._live["spec"].axis:
                        if t == QEvent.KeyPress:
                            pn.live_key(ev.key())
                        ev.accept()
                        return True
            rp = getattr(self.panel, "ref_panel", None)
            if rp is not None and rp.dragging:           # a picture follows the mouse
                if t == QEvent.MouseMove:
                    return rp.drag_move(ev)
                if t == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                    return rp.drag_end()
            if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
                pos = ev.position()
                if (sk is not None and sk.curves and not ev.modifiers()
                        and sk._arrow_under(pos.x(), pos.y()) is not None
                        and sk.passive_press(ev)):
                    return True                        # an arrow of the chosen sketch point
                if (sk is not None and sk.curves and not ev.modifiers()
                        and not self.panel.handle_under(pos)):
                    hit = sk._hit_curve(pos.x(), pos.y())
                    if hit is not None and hit[1] is not None and sk.passive_press(ev):
                        return True                    # a sketch point wins over the cage
                if self.panel.mouse_press(ev):
                    return True
                if sk is not None and sk.passive_press(ev):
                    return True
                return bool(rp.drag_start(ev)) if rp is not None else False
            if t == QEvent.Leave:
                self.panel.clear_hover()
            if t == QEvent.ContextMenu:
                self.panel.clear_hover()
                if sk is not None and sk.context_curve(ev):
                    return True
                return bool(self.panel.context_event(ev))
            if (t == QEvent.MouseButtonRelease and ev.button() == Qt.RightButton
                    and hasattr(obj, "_right_drag_start")):
                # IngeTrazo 0.6.6+ opens its menu here, on a right click (not a drag)
                start = getattr(obj, "_right_drag_start", None)
                if start is not None and not getattr(obj, "_right_drag_active", False):
                    try:
                        far = obj._right_drag_exceeds_threshold(ev.position())
                    except Exception:                            # noqa: BLE001
                        far = False
                    if not far:
                        cev = _ClickMenuEvent(ev.position().toPoint(),
                                              ev.globalPosition().toPoint())
                        self.panel.clear_hover()
                        used = ((sk is not None and sk.context_curve(cev))
                                or self.panel.context_event(cev))
                        if used:
                            obj._right_drag_start = None
                            return True
            if t == QEvent.MouseMove:
                if not ev.buttons():
                    self.panel.hover_move(ev)
                return bool(self.panel.mouse_move(ev))
            if t == QEvent.MouseButtonRelease and ev.button() == Qt.LeftButton:
                QTimer.singleShot(60, self.panel._sync)       # the drawing selection may have changed
                return bool(self.panel.mouse_release(ev))
            if t == QEvent.KeyPress and ev.key() == Qt.Key_Escape:
                if self.panel.cancel_drag():
                    return True
                if self.panel._live is None and self.panel._box_dlg is None:
                    done = bool(self.panel.cancel_tool())
                    return self.panel.leave_editing() or done
                return False
            if (t == QEvent.ShortcutOverride and ev.key() == Qt.Key_Escape
                    and self.panel._live is None and self.panel._box_dlg is None
                    and (self.panel.tool != "edit" or self.panel.pending is not None
                         or self.panel._auto_ghost is not None
                         or self.panel.editing_shown())):
                ev.accept()                          # the model's Esc must not take it first
                return True
            if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and \
                    ev.key() in (Qt.Key_Delete, Qt.Key_Backspace) and not ev.modifiers():
                vp = self.panel.app.viewport                # Supr: the SubD item picked
                if (self.panel.sel is not None and self.panel.active_group() is not None
                        and not vp.scene.selection):         # (a whole piece selected: host erases it)
                    if t == QEvent.KeyPress:
                        self.panel.delete_item(self.panel.sel)
                    ev.accept()
                    return True
                sk = getattr(self.panel, "sketch_panel", None)
                if (sk is not None and sk.curves and (sk.sel is not None or sk.picked)
                        and not vp.scene.selection and sk.tool in (None, "edit")):
                    if t == QEvent.KeyPress:                 # Supr: the sketch curves chosen
                        sk.delete_selected()
                    ev.accept()
                    return True
            if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and \
                    ev.modifiers() & Qt.ControlModifier and not ev.modifiers() & Qt.ShiftModifier:
                if ev.key() == Qt.Key_C:
                    if self.panel._has_face_sel():
                        if t == QEvent.KeyPress:
                            self.panel.copy_faces()
                            self.panel._last_copy = "faces"
                        ev.accept()
                        return True
                    sk0 = getattr(self.panel, "sketch_panel", None)
                    if (any(x and x[0] == "e" for x in self.panel._sels())
                            or (sk0 is not None and sk0._chosen()
                                and not self.panel.app.viewport.scene.selection)):
                        if t == QEvent.KeyPress:          # edges, or sketch curves: curves
                            self.panel.copy_curves()
                        ev.accept()
                        return True
                    self.panel._clip_owner = False
                elif (ev.key() == Qt.Key_V and self.panel._last_copy == "curves"
                      and self.panel._curve_clip and self.panel._has_clip_focus()):
                    if t == QEvent.KeyPress:
                        self.panel.paste_curves()
                    ev.accept()
                    return True
                elif ev.key() == Qt.Key_V and self.panel._clip and self.panel._has_clip_focus():
                    if t == QEvent.KeyPress:
                        self.panel.paste_faces()
                    ev.accept()
                    return True
        except Exception:                                        # noqa: BLE001
            log.exception(T("SubD drag failed"))
            self.panel._drag = None
        return False


class _LazyPoints:
    """``pt[k]`` as a QPointF, made when asked (a skin can have tens of thousands)."""
    def __init__(self, xs, ys) -> None:
        self.xs, self.ys = xs, ys

    def __getitem__(self, k):
        return QPointF(float(self.xs[int(k)]), float(self.ys[int(k)]))


def _face_count(group) -> int:
    try:
        return len(group.mesh.faces)
    except Exception:                                            # noqa: BLE001
        return 0


def _icon(key: str):
    from . import icons
    return icons.tool_icon(key)




class _ClickMenuEvent:
    """A right click seen as a context-menu event (``pos`` / ``globalPos``)."""

    def __init__(self, pos, global_pos) -> None:
        self._pos, self._global = pos, global_pos

    def pos(self):
        return self._pos

    def globalPos(self):                                        # noqa: N802
        return self._global

def _edge_chains(edges):
    """Cage edges (a, b) joined into chains: [(points in order, closed)]. A point where
    three or more edges meet ends a chain."""
    adj: dict = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    left = {tuple(sorted(e)) for e in edges}
    out = []

    def walk(start, nxt):
        vs = [start, nxt]
        left.discard(tuple(sorted((start, nxt))))
        while True:
            cur = vs[-1]
            if len(adj[cur]) != 2:
                return vs, False
            n2 = next((x for x in adj[cur] if tuple(sorted((cur, x))) in left), None)
            if n2 is None:
                return vs, vs[-1] == vs[0]
            left.discard(tuple(sorted((cur, n2))))
            vs.append(n2)
            if n2 == vs[0]:
                return vs, True

    for v in [v for v in adj if len(adj[v]) != 2]:          # open chains from their ends
        for n in adj[v]:
            if tuple(sorted((v, n))) in left:
                out.append(walk(v, n))
    while left:                                             # what is left: loops
        a, b = next(iter(left))
        out.append(walk(a, b))
    return out

def setup(app) -> None:
    global _SCENE
    _SCENE = app.scene
    _host.bind(app)
    panel = SubdPanel(app)
    scroll = QScrollArea()                    # the panel is taller than many screens
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QScrollArea.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)   # never cut a row off
    scroll.setWidget(panel)
    panel._scroll = scroll
    try:                                   # the tab's icon (older hosts: no icon= argument)
        dock = app.add_panel("SubD", scroll, icon=_icon("subd_create"))
    except TypeError:
        dock = app.add_panel("SubD", scroll)
    app.on_document_changed(panel.refresh)
    app.add_overlay(panel.draw)
    app.add_pickable(panel.pick_item, on_select=panel.on_select, delete=panel.delete_item)
    if hasattr(app, "add_context_menu"):
        app.add_context_menu(panel.context_menu)
    panel.axis.currentIndexChanged.connect(lambda _i: app.viewport.update())
    panel._filter = _DragFilter(panel)                 # freestyle dragging
    panel.watch_viewports()                            # (and again for each new tab: refresh)
    app.add_menu_action(T("SubD panel"), lambda: app.show_panel(dock), None,
                        tip=T("Show the subdivision-modelling panel."))
