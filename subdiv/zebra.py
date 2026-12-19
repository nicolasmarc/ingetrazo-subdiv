"""Zebra stripes: a surface analysis to check how smoothly surfaces join.

The SubD piece is painted with black and white stripes that mirror a striped room, as seen
from the camera. Where two patches meet with the same tangent (G1) the stripes run on without
a kink; a kink or a jump shows a crease or a gap in the continuity; stripes that bend sharply
show a sudden change of curvature.

The picture is made in software from the piece's smoothed mesh (a painter's-order id image,
then the reflection of the view ray at every pixel) and drawn over the viewport, so it needs no
change to the host's renderer. While the camera turns or a handle is dragged, a light version
(a coarser surface, a quarter of the pixels) is redrawn at every frame so the stripes stay on
and follow the change; the fine picture comes back a moment after the motion stops.
"""
from __future__ import annotations

import logging

import numpy as np
from PySide6.QtCore import QRectF, QTimer, Qt
from PySide6.QtGui import QBrush, QColor, QImage, QPainter, QPolygonF
from PySide6.QtCore import QPointF

from . import host as _host

log = logging.getLogger(__name__)

AXES = {"x": (1.0, 0.0, 0.0), "y": (0.0, 1.0, 0.0), "z": (0.0, 0.0, 1.0)}
CREASE_DEG = 35.0           # across an edge sharper than this the normals are not blended
LIVE_TRIANGLES = 12000      # the light version, while moving
LIVE_PIXELS = 0.6e6         # its pixel budget (the fine one: 6 Mpx, 2x supersampled)
LIVE_MAX_S = 0.25           # slower than this per frame: wait for the rest instead
REST_S = 0.30               # the motion is over when nothing changed for this long


def mesh_triangles(group):
    """The group's mesh as ``(P, N)``: world corners (T, 3, 3) and per-corner normals
    (T, 3, 3) blended only across soft edges, or ``None``."""
    mesh = getattr(group, "mesh", None)
    if mesh is None:
        return None
    pos, tris = {}, []
    for face in mesh.faces:
        loop = [v.position for v in face.loop]
        if len(loop) < 3:
            continue
        pts = [(p.x(), p.y(), p.z()) for p in loop]
        for k in range(1, len(pts) - 1):                      # a fan
            tris.append((pts[0], pts[k], pts[k + 1]))
    if not tris:
        return None
    P = np.array(tris, dtype=float)
    return P, corner_normals(P)


def cage_triangles(cage, budget=120000, max_level=4, with_source=False):
    """The cage smoothed as finely as ``budget`` triangles allow, as ``(P, N)`` (and, with
    ``with_source``, the cage face behind each triangle as a third array)."""
    lv = 1
    for k in range(max_level, 0, -1):
        if len(cage.faces) * (4 ** k) * 2 <= budget:
            lv = k
            break
    det = cage.smooth_detailed(lv, 0)
    verts, faces, source = det.verts, det.faces, det.source
    tris, src = [], []
    for f, o in zip(faces, source):
        for k in range(1, len(f) - 1):
            tris.append((verts[f[0]], verts[f[k]], verts[f[k + 1]]))
            src.append(o)
    P = np.array(tris, dtype=float)
    if with_source:
        return P, corner_normals(P), np.array(src, dtype=np.int64)
    return P, corner_normals(P)


def corner_normals(P, crease_deg=CREASE_DEG):
    T = len(P)
    e1, e2 = P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]
    fn = np.cross(e1, e2)                                    # area-weighted
    ln = np.linalg.norm(fn, axis=1)
    fu = fn / np.maximum(ln, 1e-18)[:, None]
    flat = P.reshape(-1, 3)
    key = np.round(flat * 1e5).astype(np.int64)
    _u, inv = np.unique(key, axis=0, return_inverse=True)
    inv = inv.reshape(-1)
    face_of = np.repeat(np.arange(T), 3)
    order = np.argsort(inv, kind="stable")
    sorted_v = inv[order]
    cuts = np.flatnonzero(np.diff(sorted_v)) + 1
    cos = np.cos(np.radians(crease_deg))
    out = np.zeros((T * 3, 3))
    for grp in np.split(order, cuts):
        fs = face_of[grp]
        F = fu[fs]
        M = (F @ F.T) > cos
        out[grp] = M @ fn[fs]
    n = np.linalg.norm(out, axis=1)
    out = out / np.maximum(n, 1e-18)[:, None]
    bad = n < 1e-18
    if bad.any():
        out[bad] = fu[face_of[bad]]
    return out.reshape(T, 3, 3)


def stripe_colour(refl, axis, count):
    """Black (0) or white (1) per reflected direction: ``count`` stripes across the
    range of the reflection along ``axis``."""
    u = refl @ np.asarray(axis, dtype=float)
    return (np.floor((u * 0.5 + 0.5) * count) % 2).astype(np.uint8)


def stripe_phase(refl, axis, count):
    """Continuous stripe coordinate: the integer part counts the stripes."""
    u = refl @ np.asarray(axis, dtype=float)
    return (u * 0.5 + 0.5) * count


def stripe_shade(phase, width):
    """Anti-aliased stripes: 0 (dark) .. 1 (white). ``phase`` is the stripe coordinate and
    ``width`` how much it changes across one pixel; edges are blurred over that width."""
    f = np.mod(phase, 2.0)                      # 0..1 dark, 1..2 white
    d = np.minimum(np.abs(f - 1.0), np.minimum(f, 2.0 - f))     # distance to the nearest edge
    sgn = np.where(f >= 1.0, 1.0, -1.0)
    w = np.maximum(width, 1e-3)
    return np.clip(0.5 + sgn * (d / w), 0.0, 1.0)


def reflect(view, n):
    d = np.sum(view * n, axis=1, keepdims=True)
    return view - 2.0 * d * n


class Zebra:
    def __init__(self, panel) -> None:
        self.panel = panel
        self.app = panel.app
        self.enabled = False
        self.only_selected = False
        self.axis = "y"
        self.count = 12
        self._mesh = None            # (key, P, N)
        self._img = None
        self._key = None
        self._timer = QTimer()
        self._timer.setSingleShot(True)
        self._timer.setInterval(140)
        self._timer.timeout.connect(self._compute)
        self._live_mesh = None       # (key, P, N, SRC) of the light version
        self._live_slow = False      # the light version was too slow on this piece
        self._moved_at = 0.0         # when the view or the piece last changed
        self._live_key = None        # the view the light picture was made for

    # ---- settings -----------------------------------------------------------------
    def set(self, enabled=None, axis=None, count=None, only_selected=None) -> None:
        self._live_key = None
        if enabled is not None:
            self.enabled = bool(enabled)
        if only_selected is not None:
            self.only_selected = bool(only_selected)
        if axis is not None:
            self.axis = axis
        if count is not None:
            self.count = int(count)
        self._key = None
        self._img = None
        if self.enabled:
            self._compute()
        self.app.viewport.update()

    # ---- drawing ------------------------------------------------------------------
    def _view_key(self):
        vp = self.app.viewport
        pts = np.array([[0, 0, 0], [1, 0, 0], [0, 1, 0], [0, 0, 1]], dtype=float)
        px, py, _f = self.app.world_to_pixels(pts)
        g = self.panel.active_group()
        return (vp.width(), vp.height(), tuple(np.round(np.asarray(px), 1)),
                tuple(np.round(np.asarray(py), 1)), getattr(g, "uid", None),
                getattr(vp.scene, "version", 0), self.axis, self.count, self._chosen_faces(),
                id(self._preview()))

    def _preview(self):
        """The cage being dragged (the surface the user is changing), or None."""
        d = getattr(self.panel, "_drag", None)
        if d is not None and d.get("started"):
            return d.get("preview")
        live = getattr(self.panel, "_live", None)
        return live.get("preview") if isinstance(live, dict) else None

    def _chosen_faces(self):
        """The selected cage faces when only those get stripes, else None."""
        if not self.only_selected:
            return None
        try:
            faces = {int(x[1]) for x in self.panel._sels() if x and x[0] == "f"}
        except Exception:                                       # noqa: BLE001
            faces = set()
        return tuple(sorted(faces)) or None

    def draw(self, viewport, painter) -> None:
        if not self.enabled or self.panel.active_group() is None:
            return
        key = self._view_key()
        if key != self._key:
            import time
            if key == self._live_key:                 # drawn again, nothing moved since
                if self._img is not None:
                    painter.drawImage(QRectF(0, 0, viewport.width(), viewport.height()),
                                      self._img)
                return
            self._moved_at = time.monotonic()
            self._timer.start()                       # the fine picture, once the motion rests
            self._live_key = key
            if not self._live_slow:
                t0 = time.perf_counter()
                try:
                    self._render(live=True)           # the light one, now
                except Exception:                                  # noqa: BLE001
                    log.exception("zebra (live)")
                    self._img = None
                if time.perf_counter() - t0 > LIVE_MAX_S:
                    self._live_slow = True            # too heavy here: fine picture only
            if self._img is not None:
                painter.drawImage(QRectF(0, 0, viewport.width(), viewport.height()), self._img)
            return
        if self._img is not None:
            painter.drawImage(QRectF(0, 0, viewport.width(), viewport.height()), self._img)

    # ---- the picture ----------------------------------------------------------------
    def _triangles(self, g):
        sig = (getattr(g, "uid", None), getattr(self.app.viewport.scene, "version", 0))
        if self._mesh is None or self._mesh[0] != sig:
            data = None
            try:
                from .panel import _state
                st = _state(g)
                if st is not None:
                    data = cage_triangles(st[0], with_source=True)
            except Exception:                                   # noqa: BLE001
                log.exception("zebra cage")
            if data is None:
                data = mesh_triangles(g)
            if data is not None and len(data) == 2:
                data = (*data, None)
            self._mesh = (sig, *(data if data is not None else (None, None, None)))
        return self._mesh[1], self._mesh[2], self._mesh[3]

    def _live_triangles(self, g):
        """The light surface: the dragged cage if there is one, else the piece's cage."""
        prev = self._preview()
        sig = ("live", id(prev) if prev is not None else None, getattr(g, "uid", None),
               getattr(self.app.viewport.scene, "version", 0))
        if self._live_mesh is None or self._live_mesh[0] != sig:
            cage = prev
            if cage is None:
                from .panel import _state
                st = _state(g)
                cage = st[0] if st is not None else None
            data = (cage_triangles(cage, budget=LIVE_TRIANGLES, with_source=True)
                    if cage is not None else None)
            self._live_mesh = (sig, *(data if data is not None else (None, None, None)))
        return self._live_mesh[1], self._live_mesh[2], self._live_mesh[3]

    def _compute(self) -> None:
        import time
        if time.monotonic() - self._moved_at < REST_S:
            self._timer.start()                       # still moving (slow frames): wait
            return
        self._live_slow = False
        try:
            self._render()
        except Exception:                                       # noqa: BLE001
            log.exception("zebra")
            self._img = None
        self.app.viewport.update()

    def _render(self, live: bool = False) -> None:
        vp = self.app.viewport
        g = self.panel.active_group()
        key = self._view_key()
        if g is None:
            self._img, self._key = None, key
            return
        if not live and self._preview() is not None:
            self._timer.start()                       # still dragging: stay on the light one
            return
        P, N, SRC = self._live_triangles(g) if live else self._triangles(g)
        if P is None:
            self._img, self._key = None, key
            return
        W, H = vp.width(), vp.height()
        budget = LIVE_PIXELS if live else 6.0e6
        sc = min(2.0, (budget / max(1.0, W * H)) ** 0.5)      # 2x supersampled, capped
        w, h = max(8, int(W * sc)), max(8, int(H * sc))
        flat = P.reshape(-1, 3)
        px, py, front = self.app.world_to_pixels(flat)
        px = np.asarray(px, dtype=float).reshape(-1, 3) * sc
        py = np.asarray(py, dtype=float).reshape(-1, 3) * sc
        front = np.asarray(front, dtype=bool).reshape(-1, 3).all(axis=1)
        o, r0 = _host.pixel_ray(vp, W / 2.0, H / 2.0)
        o = np.array([o.x(), o.y(), o.z()])
        D = np.array([r0.x(), r0.y(), r0.z()])
        D /= max(np.linalg.norm(D), 1e-12)
        depth = ((P.mean(axis=1) - o) @ D)
        on = front & (px.max(axis=1) >= 0) & (px.min(axis=1) <= w) & \
            (py.max(axis=1) >= 0) & (py.min(axis=1) <= h)
        idx = np.flatnonzero(on)
        idx = idx[np.argsort(-depth[idx])]                    # far first
        img = QImage(w, h, QImage.Format_RGB32)
        img.fill(0)
        qp = QPainter(img)
        qp.setPen(Qt.NoPen)
        qp.setRenderHint(QPainter.Antialiasing, False)
        for t in idx:
            c = int(t) + 1
            qp.setBrush(QBrush(QColor((c >> 16) & 255, (c >> 8) & 255, c & 255)))
            qp.drawPolygon(QPolygonF([QPointF(px[t, 0], py[t, 0]), QPointF(px[t, 1], py[t, 1]),
                                      QPointF(px[t, 2], py[t, 2])]))
        qp.end()
        stride = img.bytesPerLine() // 4
        ids = np.frombuffer(img.constBits(), dtype=np.uint32).reshape(h, stride)[:, :w] & 0xFFFFFF
        hit = ids > 0
        ys, xs = np.nonzero(hit)
        t = ids[hit].astype(np.int64) - 1
        chosen = self._chosen_faces()
        if chosen is not None and SRC is not None:
            keep = np.isin(SRC[t], np.array(chosen))
            ys, xs, t = ys[keep], xs[keep], t[keep]
        # barycentric coordinates of each pixel centre in its triangle
        ax, ay = px[t, 0], py[t, 0]
        bx, by = px[t, 1], py[t, 1]
        cx, cy = px[t, 2], py[t, 2]
        qx, qy = xs + 0.5, ys + 0.5
        den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
        den = np.where(np.abs(den) < 1e-12, 1e-12, den)
        l1 = ((by - cy) * (qx - cx) + (cx - bx) * (qy - cy)) / den
        l2 = ((cy - ay) * (qx - cx) + (ax - cx) * (qy - cy)) / den
        l3 = 1.0 - l1 - l2
        L = np.clip(np.stack([l1, l2, l3], axis=1), -0.2, 1.2)
        nrm = np.einsum("pk,pkc->pc", L, N[t])
        nrm /= np.maximum(np.linalg.norm(nrm, axis=1, keepdims=True), 1e-12)
        pos = np.einsum("pk,pkc->pc", L, P[t])
        # the view direction: parallel in an orthographic view, from the eye otherwise
        _o2, r2 = _host.pixel_ray(vp, 0.0, 0.0)
        d2 = np.array([r2.x(), r2.y(), r2.z()])
        d2 /= max(np.linalg.norm(d2), 1e-12)
        if float(d2 @ D) > 0.999999:
            view = np.tile(D, (len(pos), 1))
        else:
            view = pos - o
            view /= np.maximum(np.linalg.norm(view, axis=1, keepdims=True), 1e-12)
        flip = np.sum(nrm * view, axis=1) > 0                   # the side facing the eye
        nrm[flip] *= -1.0
        ph = stripe_phase(reflect(view, nrm), AXES[self.axis], self.count)
        grid = np.full((h, w), np.nan)
        grid[ys, xs] = ph
        # how fast the stripe coordinate changes per pixel (beyond the silhouette: ignored)
        gy = np.abs(np.diff(grid, axis=0, prepend=np.nan))
        gx = np.abs(np.diff(grid, axis=1, prepend=np.nan))
        gy2 = np.abs(np.diff(grid, axis=0, append=np.nan))
        gx2 = np.abs(np.diff(grid, axis=1, append=np.nan))
        wid = np.fmin(np.fmin(gx, gx2), np.fmin(gy, gy2))
        wid = np.where(np.isfinite(wid), wid, 0.0)
        wid = np.minimum(wid, 0.3)                              # a jump is an edge, not a blur
        shade = stripe_shade(ph, np.maximum(wid[ys, xs], 0.05) + 0.0)
        lo, hi = 0x20, 0xF2
        g = (lo + (hi - lo) * shade).astype(np.uint32)
        out = np.zeros((h, w), dtype=np.uint32)
        out[ys, xs] = 0xFF000000 | (g << 16) | (g << 8) | g
        out = np.ascontiguousarray(out)
        qimg = QImage(out.data, w, h, w * 4, QImage.Format_ARGB32).copy()
        qimg = qimg.convertToFormat(QImage.Format_ARGB32_Premultiplied)
        self._img = (qimg if (w, h) == (W, H)
                     else qimg.scaled(W, H, Qt.IgnoreAspectRatio,
                                      Qt.FastTransformation if live else Qt.SmoothTransformation))
        if not live:
            self._key = key
