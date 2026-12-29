"""Exact moves for the gizmo: typed X / Y / Z values (relative, or the absolute position of the
selection), a visible "whole piece" mode, and "move until…": bring the selection (or the whole
piece) onto a point, an edge or a face of another piece, of the model, or onto a sketch curve."""
from __future__ import annotations

import numpy as np
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPen
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QHBoxLayout, QLabel,
                               QPushButton, QVBoxLayout, QWidget)

from . import host as _host
from . import ops as subdiv_ops
from .lang import T

PICK_POINT_PX = 14.0
PICK_EDGE_PX = 9.0
MAX_TRIS = 300000


def ray_triangles(o, d, tris):
    """Nearest hit of a ray on triangles ``tris`` (n, 3, 3): returns ``(t, index)`` or None."""
    if len(tris) == 0:
        return None
    a, b, c = tris[:, 0], tris[:, 1], tris[:, 2]
    e1, e2 = b - a, c - a
    p = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, p)
    ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = o - a
    u = np.einsum("ij,ij->i", s, p) * inv
    q = np.cross(s, e1)
    v = (q @ d) * inv
    t = np.einsum("ij,ij->i", e2, q) * inv
    hit = ok & (u >= 0) & (v >= 0) & (u + v <= 1) & (t > 1e-9)
    if not hit.any():
        return None
    ts = np.where(hit, t, np.inf)
    i = int(np.argmin(ts))
    return float(ts[i]), i


def nearest_on_segments(px, py, ax, ay, bx, by):
    """Per segment: distance in pixels from (px, py) to the segment and the parameter t."""
    dx, dy = bx - ax, by - ay
    ll = dx * dx + dy * dy
    t = np.where(ll > 1e-12, ((px - ax) * dx + (py - ay) * dy) / np.where(ll > 1e-12, ll, 1.0), 0.0)
    t = np.clip(t, 0.0, 1.0)
    cx, cy = ax + t * dx, ay + t * dy
    return np.hypot(cx - px, cy - py), t


class MovePanel(QWidget):
    def __init__(self, panel) -> None:
        super().__init__(panel)
        self.panel = panel
        self.armed = 0                     # 0 off, 1 pick the point to bring, 2 pick the target
        self.src = None                    # the point being brought (world, metres)
        self.hover = None                  # (point, kind) under the cursor
        self._key = None
        self._cand_cache = None
        lay = QVBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(3)

        self.target = QLabel()
        self.target.setWordWrap(True)
        lay.addWidget(self.target)
        r1 = QHBoxLayout()
        self.whole = QCheckBox(T("Whole piece"))
        self.whole.setToolTip(T("Handles and values act on the whole piece, even when points, "
                                "edges or faces are selected. The handles also appear on the "
                                "piece when you select it whole (triple-click)."))
        self.whole.toggled.connect(lambda *_: self._changed())
        self.mode = QComboBox()
        self.mode.addItem(T("Relative (move by)"), "rel")
        self.mode.addItem(T("Absolute (go to)"), "abs")
        self.mode.setToolTip(T("Relative: move by the typed amounts. Absolute: put the middle of "
                               "the selection (or of the piece) at the typed coordinates."))
        self.mode.currentIndexChanged.connect(lambda *_: self._mode_changed())
        r1.addWidget(self.whole)
        r1.addWidget(self.mode, 1)
        lay.addLayout(r1)
        r2 = QHBoxLayout()
        self.vals = []
        for lab in "XYZ":
            s = QDoubleSpinBox()
            s.setPrefix(lab + " ")
            s.setKeyboardTracking(False)
            s.setRange(-1e7, 1e7)
            s.setDecimals(2)
            s.setMinimumWidth(70)
            s.setToolTip(T("Press Enter to move."))
            s.lineEdit().returnPressed.connect(self.apply_values)
            self.vals.append(s)
            r2.addWidget(s, 1)
        self.apply_btn = QPushButton(T("Move"))
        self.apply_btn.clicked.connect(self.apply_values)
        lay.addLayout(r2)
        r3 = QHBoxLayout()
        r3.addWidget(self.apply_btn)
        self.goto_btn = QPushButton(T("Move until…"))
        self.goto_btn.setToolTip(T("Click a point, an edge or a face of another piece, of the "
                                   "model or of a sketch: the selection (or, for the whole "
                                   "piece, the point you first click on it) goes there. Esc "
                                   "cancels."))
        self.goto_btn.clicked.connect(self.start_goto)
        self.goto_axis = QComboBox()
        for lab, k in (("Any direction", -1), ("Along X only", 0), ("Along Y only", 1),
                       ("Along Z only", 2)):
            self.goto_axis.addItem(T(lab), k)
        self.goto_axis.setToolTip(T("Along one axis only, the piece slides until it reaches "
                                    "the coordinate of the target on that axis."))
        r3.addWidget(self.goto_btn)
        r3.addWidget(self.goto_axis, 1)
        lay.addLayout(r3)
        self.units()

    # ---- units and state ---------------------------------------------------------------
    def _sc(self) -> float:
        return float(getattr(self.panel, "_scale", 1.0)) or 1.0

    def units(self) -> None:
        from .panel import _SUFFIX
        sc = self._sc()
        suffix = _SUFFIX.get(getattr(self.panel, "_unit", "m"), " m")
        for s in self.vals:
            s.blockSignals(True)
            s.setDecimals(self.panel._decimals())
            s.setSuffix(suffix)
            s.setRange(-1e7 / sc, 1e7 / sc)
            s.setSingleStep(0.01 / sc)
            s.blockSignals(False)
        self._key = None

    def _changed(self) -> None:
        self._key = None
        self.panel.app.viewport.update()

    def _mode_changed(self) -> None:
        self._key = None
        if self.mode.currentData() == "rel":
            for s in self.vals:
                s.setValue(0.0)
        self.tick()

    def _context(self):
        """(group, cage, levels, lines, indices, whole) or None."""
        from .panel import _state
        g = self.panel.active_group()
        if g is None or _state(g) is None:
            return None
        cage, levels, lines = _state(g)
        if not cage.verts:
            return None
        idx, whole = self.panel._move_idx(cage)
        return g, cage, levels, lines, idx, whole

    @staticmethod
    def reference(cage, idx):
        pts = np.array([cage.verts[i] for i in idx], dtype=float)
        return 0.5 * (pts.min(axis=0) + pts.max(axis=0))

    def tick(self) -> None:
        """Keep the label and, in absolute mode, the coordinates in step with the selection."""
        ctx = self._context()
        if ctx is None:
            if self._key != "none":
                self._key = "none"
                self.target.setText(T("No SubD piece selected"))
            return
        g, cage, _lv, _ln, idx, whole = ctx
        key = (g.uid, tuple(idx[:40]), len(idx), whole, self.mode.currentData(),
               getattr(self.panel.app.scene, "version", 0))
        if key == self._key:
            return
        self._key = key
        if whole:
            why = (T("whole piece (nothing selected)") if not self.whole.isChecked()
                   else T("whole piece"))
            self.target.setText(T("<b>Acts on:</b> {what}", what=why))
        else:
            self.target.setText(T("<b>Acts on:</b> {n} point(s) of the selection", n=len(set(idx))))
        if self.mode.currentData() == "abs" and not any(s.hasFocus() for s in self.vals):
            ref = self.reference(cage, idx) / self._sc()
            for s, v in zip(self.vals, ref):
                s.blockSignals(True)
                s.setValue(float(v))
                s.blockSignals(False)

    # ---- moving --------------------------------------------------------------------------
    def move_by(self, delta) -> bool:
        ctx = self._context()
        if ctx is None:
            self.panel._say(T("No SubD piece selected"))
            return False
        g, cage, levels, lines, idx, whole = ctx
        if float(np.abs(delta).max()) < 1e-12:
            self.panel._say(T("Already there"))
            return False
        new = cage.copy()
        subdiv_ops.symmetric_move(new, idx, tuple(float(x) for x in delta),
                                  None if whole else cage.sym,
                                  0.0 if whole else self.panel._soft())
        self.panel._commit(g, new, levels, lines)
        d = np.asarray(delta, dtype=float) / self._sc()
        self.panel._say(T("Moved by {x}, {y}, {z}", x=f"{d[0]:+.{self.panel._decimals()}f}",
                          y=f"{d[1]:+.{self.panel._decimals()}f}",
                          z=f"{d[2]:+.{self.panel._decimals()}f}"))
        self._key = None
        return True

    def apply_values(self) -> None:
        ctx = self._context()
        if ctx is None:
            self.panel._say(T("No SubD piece selected"))
            return
        _g, cage, _lv, _ln, idx, _whole = ctx
        vals = np.array([s.value() for s in self.vals], dtype=float) * self._sc()
        delta = vals if self.mode.currentData() == "rel" else vals - self.reference(cage, idx)
        if self.move_by(delta) and self.mode.currentData() == "rel":
            for s in self.vals:
                s.blockSignals(True)
                s.setValue(0.0)
                s.blockSignals(False)

    # ---- move until ----------------------------------------------------------------------
    def start_goto(self) -> None:
        ctx = self._context()
        if ctx is None:
            self.panel._say(T("No SubD piece selected"))
            return
        _g, cage, _lv, _ln, idx, whole = ctx
        self.src = None if whole else self.reference(cage, idx)
        self.armed = 1 if whole else 2
        self.hover = None
        self._cand_cache = None
        self.panel._say(T("Click the point of the piece to bring (Esc cancels)") if whole
                        else T("Click the target: a point, an edge or a face (Esc cancels)"))
        self.panel.app.viewport.update()

    def cancel(self) -> None:
        self.goto_dir = None
        self.armed = 0
        self.src = None
        self.hover = None
        self.panel._say(T("Cancelled"))
        self.panel.app.viewport.update()

    def _candidates(self, only_active: bool, keep_selection: bool = False, cages: bool = True,
                    skip_curves=()):
        """Points, segments and triangles (world arrays) that can be picked. The faces
        of the selection itself are left out (they move), unless ``keep_selection``."""
        from .panel import _state
        app, panel = self.panel.app, self.panel
        ctx = self._context()
        g0, cage0, idx0 = (ctx[0], ctx[1], set(ctx[4])) if ctx else (None, None, set())
        pts, seg_a, seg_b, tris = [], [], [], []

        def add_poly(loop):
            p = np.asarray(loop, dtype=float)
            if len(p) < 2:
                return
            pts.append(p)
            n = len(p)
            for i in range(n):
                seg_a.append(p[i])
                seg_b.append(p[(i + 1) % n])
            for k in range(1, n - 1):
                tris.append((p[0], p[k], p[k + 1]))

        scene = app.scene
        for g in scene.groups:
            st = _state(g)
            if st is not None:
                if not cages:                       # SubD pieces: their smooth surface instead
                    continue
                c = st[0]
                act = g is g0
                if only_active and not act:
                    continue
                for f in c.faces:
                    if act and not keep_selection and any(v in idx0 for v in f):
                        continue
                    add_poly([c.verts[v] for v in f])
                continue
            if only_active:
                continue
            for pts_f, _col in panel._world_loops(g):
                add_poly(pts_f)
        if not only_active:
            for pts_f, _col in panel._loose_loops():
                add_poly(pts_f)
            mesh = getattr(scene, "mesh", None)
            for e in (getattr(mesh, "edges", None) or ()):
                if not e.faces:                                      # free edges (lines)
                    a, b = e.v0.position, e.v1.position
                    pts.append(np.array([[a.x(), a.y(), a.z()], [b.x(), b.y(), b.z()]]))
                    seg_a.append(np.array([a.x(), a.y(), a.z()]))
                    seg_b.append(np.array([b.x(), b.y(), b.z()]))
            sk = getattr(panel, "sketch_panel", None)
            for c in (getattr(sk, "curves", None) or []):
                if c["id"] in skip_curves:               # the curves being moved
                    continue
                cp = np.asarray(c["pts"], dtype=float)
                if len(cp) == 1:                         # a sketch point (Point tool)
                    pts.append(cp.reshape(1, 3))
                if len(cp) >= 2:
                    pts.append(cp)
                    last = len(cp) if c.get("closed") else len(cp) - 1
                    for i in range(last):
                        seg_a.append(cp[i])
                        seg_b.append(cp[(i + 1) % len(cp)])
        P = np.unique(np.round(np.vstack(pts), 7), axis=0) if pts else np.zeros((0, 3))
        A = np.array(seg_a, dtype=float).reshape(-1, 3)
        B = np.array(seg_b, dtype=float).reshape(-1, 3)
        Tr = np.array(tris[:MAX_TRIS], dtype=float).reshape(-1, 3, 3)
        return P, A, B, Tr

    def _snap(self, px, py):
        """What lies under the cursor: ``(point, kind)`` or None."""
        if self._cand_cache is None or self._cand_cache[0] != self.armed:
            self._cand_cache = (self.armed, self._candidates(only_active=self.armed == 1))
        hit = self.snap_in(self._cand_cache[1], px, py)
        return None if hit is None else (hit[0], hit[1])

    def snap_in(self, cands, px, py):
        """``(point, kind, direction)`` under the cursor among ``cands`` (see
        ``_candidates``), or None. The direction is the edge's for an edge, the
        face's normal for a face, None for a point."""
        P, A, B, Tr = cands
        app = self.panel.app
        if len(P):
            xs, ys, front = app.world_to_pixels(P)
            d2 = np.where(front, (xs - px) ** 2 + (ys - py) ** 2, np.inf)
            i = int(np.argmin(d2))
            if d2[i] <= PICK_POINT_PX ** 2:
                return P[i].copy(), "Point", None
        if len(A):
            ax, ay, fa = app.world_to_pixels(A)
            bx, by, fb = app.world_to_pixels(B)
            dist, t = nearest_on_segments(px, py, ax, ay, bx, by)
            dist = np.where(fa & fb, dist, np.inf)
            i = int(np.argmin(dist))
            if dist[i] <= PICK_EDGE_PX:
                kind = "Midpoint" if abs(t[i] - 0.5) < 0.08 else "Edge"
                tt = 0.5 if kind == "Midpoint" else float(t[i])
                return A[i] + tt * (B[i] - A[i]), kind, B[i] - A[i]
        if len(Tr):
            try:
                o, d = _host.pixel_ray(app.viewport, px, py)
            except Exception:                                        # noqa: BLE001
                return None
            if o is None or d is None:
                return None
            o = np.array([o.x(), o.y(), o.z()], dtype=float)
            d = np.array([d.x(), d.y(), d.z()], dtype=float)
            hit = ray_triangles(o, d / (np.linalg.norm(d) or 1.0), Tr)
            if hit is not None:
                tri = Tr[hit[1]]
                n = np.cross(tri[1] - tri[0], tri[2] - tri[0])
                return o + hit[0] * d / (np.linalg.norm(d) or 1.0), "Face", n
        return None

    def handle(self, ev, t) -> bool:
        """Mouse and key events while "move until" is armed. True = the event is used."""
        if t == QEvent.MouseMove:
            p = ev.position()
            self.hover = self._snap(p.x(), p.y())
            self.panel.app.viewport.update()
            return False
        if t == QEvent.MouseButtonPress and ev.button() == Qt.LeftButton:
            p = ev.position()
            snap = self._snap(p.x(), p.y())
            if snap is None:
                self.panel._say(T("Nothing to snap to here"))
                return True
            pt = snap[0]
            if self.armed == 1:
                self.src = pt
                self.armed = 2
                self._cand_cache = None
                self.panel._say(T("Now click the target: a point, an edge or a face"))
                self.panel.app.viewport.update()
                return True
            delta = pt - self.src
            gd = getattr(self, "goto_dir", None)
            if gd is not None:                        # along the handle the user picked
                u = np.asarray(gd, dtype=float)
                u = u / (np.linalg.norm(u) or 1.0)
                delta = u * float(delta @ u)
                self.goto_dir = None
            axis = self.goto_axis.currentData()
            if axis is not None and axis >= 0:
                keep = np.zeros(3)
                keep[axis] = delta[axis]
                delta = keep
            self.armed = 0
            self.src = None
            self.hover = None
            self.move_by(delta)
            self.panel.app.viewport.update()
            return True
        if t in (QEvent.ShortcutOverride, QEvent.KeyPress) and ev.key() == Qt.Key_Escape:
            if t == QEvent.KeyPress:
                self.cancel()
            ev.accept()
            return True
        if t == QEvent.MouseButtonPress and ev.button() == Qt.RightButton:
            self.cancel()
            return True
        return False

    # ---- drawing -------------------------------------------------------------------------
    def draw(self, painter) -> None:
        self.tick()
        app = self.panel.app
        if self.armed:
            painter.save()
            if self.src is not None:
                sx, sy, sf = app.world_to_pixels(np.array([self.src]))
                if sf[0]:
                    painter.setPen(QPen(QColor(40, 170, 90), 2))
                    painter.setBrush(QColor(40, 170, 90, 120))
                    painter.drawEllipse(QPointF(sx[0], sy[0]), 6, 6)
                    if self.hover is not None:
                        hx, hy, hf = app.world_to_pixels(np.array([self.hover[0]]))
                        if hf[0]:
                            painter.setPen(QPen(QColor(40, 170, 90), 1.2, Qt.DotLine))
                            painter.drawLine(QPointF(sx[0], sy[0]), QPointF(hx[0], hy[0]))
            if self.hover is not None:
                hx, hy, hf = app.world_to_pixels(np.array([self.hover[0]]))
                if hf[0]:
                    painter.setPen(QPen(QColor(255, 120, 0), 2))
                    painter.setBrush(QColor(255, 120, 0, 110))
                    painter.drawEllipse(QPointF(hx[0], hy[0]), 7, 7)
                    painter.setPen(QColor(255, 120, 0))
                    painter.drawText(QPointF(hx[0] + 10, hy[0] - 10), T(self.hover[1]))
            painter.restore()
