"""Reference images: photos or plans stood on a view plane, behind the modelling.

A reference is a plain dict (JSON-safe, saved in the document):

    {"name": "Side", "view": "side", "png": <base64 PNG>, "w": 1099, "h": 286,
     "width": 4.7,            # real horizontal size of the picture in metres
     "height": 1.22,          # its vertical size (optional: from the proportions)
     "keep": True,            # edits keep the proportions
     "u": -2.35, "v": 0.0,    # world position of its lower-left corner (metres)
     "depth": 0.0,            # offset of the plane along its normal (metres)
     "opacity": 0.5, "visible": True, "locked": False, "flip": False}

The views (world axes: X forward, Y sideways, Z up):

    side   profile  -> plane X-Z, picture right = +X, up = +Z, at y = depth
    top    plan     -> plane X-Y, picture right = +X, up = +Y, at z = depth
    front  front    -> plane Y-Z, picture right = +Y, up = +Z, at x = depth
    back   rear     -> plane Y-Z, picture right = -Y, up = +Z, at x = depth

``flip`` mirrors the picture left-right. This module is pure (numpy + base64);
the Qt drawing lives in ``draw_reference``.
"""
from __future__ import annotations

import base64

import numpy as np

VIEWS = ("side", "top", "front", "back")
MAX_SIDE = 1800                  # stored pictures are scaled down to this many pixels


def new_reference(name, view, png_b64, w, h, width, **extra):
    ref = {"name": str(name), "view": view if view in VIEWS else "side",
           "png": png_b64, "w": int(w), "h": int(h), "width": float(width),
           "u": 0.0, "v": 0.0, "depth": 0.0, "opacity": 0.5,
           "visible": True, "locked": False, "flip": False}
    ref.update(extra)
    return ref


def height_of(ref) -> float:
    """The picture's other dimension in metres: the one given, else from its proportions."""
    ht = ref.get("height")
    if ht:
        return float(ht)
    return float(ref["width"]) * float(ref["h"]) / max(1.0, float(ref["w"]))


def corners(ref) -> np.ndarray:
    """World corners (metres) of the picture: top-left, top-right, bottom-right,
    bottom-left, as seen when the picture is shown upright."""
    wd = float(ref["width"])
    ht = height_of(ref)
    u0, v0, d = float(ref.get("u", 0.0)), float(ref.get("v", 0.0)), float(ref.get("depth", 0.0))
    left, right = (u0 + wd, u0) if ref.get("flip") else (u0, u0 + wd)
    bottom, top = v0, v0 + ht
    view = ref.get("view", "side")
    if view == "top":
        pts = [(left, top, d), (right, top, d), (right, bottom, d), (left, bottom, d)]
    elif view in ("front", "back"):
        sgn = -1.0 if view == "back" else 1.0
        pts = [(d, sgn * left, top), (d, sgn * right, top),
               (d, sgn * right, bottom), (d, sgn * left, bottom)]
    else:
        pts = [(left, d, top), (right, d, top), (right, d, bottom), (left, d, bottom)]
    return np.array(pts, dtype=float)


def fit_to_length(ref, length_m: float, along: str = "width") -> None:
    """Scale the picture so that its width (or height) is ``length_m`` metres."""
    if along == "height":
        ref["width"] = float(length_m) * float(ref["w"]) / max(1.0, float(ref["h"]))
    else:
        ref["width"] = float(length_m)


def encode_image(path):
    """Read a picture file, scale it to at most MAX_SIDE pixels and return
    ``(base64 PNG, width, height)``. Needs Qt (called from the panel only)."""
    from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt
    from PySide6.QtGui import QImage
    img = QImage(str(path))
    if img.isNull():
        raise ValueError(str(path))
    if max(img.width(), img.height()) > MAX_SIDE:
        img = img.scaled(MAX_SIDE, MAX_SIDE, Qt.KeepAspectRatio, Qt.SmoothTransformation)
    data = QByteArray()
    buf = QBuffer(data)
    buf.open(QIODevice.WriteOnly)
    img.save(buf, "PNG")
    buf.close()
    return base64.b64encode(bytes(data)).decode("ascii"), img.width(), img.height()


_CACHE: dict = {}


def _qimage(ref):
    from PySide6.QtGui import QImage
    key = hash(ref.get("png", ""))
    hit = _CACHE.get(key)
    if hit is None:
        img = QImage.fromData(base64.b64decode(ref["png"]), "PNG")
        if len(_CACHE) > 12:
            _CACHE.clear()
        hit = _CACHE[key] = img
    return hit


_MESH_CACHE: dict = {}          # id(mesh) -> (face count, positions, loops)
_MASK_CACHE: dict = {}


def _mesh_arrays(mesh):
    """The mesh's corner positions as one array and its faces as index lists (cached)."""
    key = id(mesh)
    hit = _MESH_CACHE.get(key)
    n = len(mesh.faces)
    if hit is not None and hit[0] == n and hit[3] is mesh:
        return hit[1], hit[2]
    index, pos, loops = {}, [], []
    for face in mesh.faces:
        ids = []
        for v in face.loop:
            k = id(v)
            i = index.get(k)
            if i is None:
                i = index[k] = len(pos)
                p = v.position
                pos.append((p.x(), p.y(), p.z()))
            ids.append(i)
        if len(ids) >= 3:
            loops.append(ids)
    if len(_MESH_CACHE) > 32:
        _MESH_CACHE.clear()
    P = np.asarray(pos, dtype=float).reshape(-1, 3)
    _MESH_CACHE[key] = (n, P, loops, mesh)
    return P, loops


def _view_key(app, width, height):
    """A fingerprint of the camera: where a few fixed points land on screen."""
    probe = np.array([[0.0, 0.0, 0.0], [1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]])
    px, py, front = app.world_to_pixels(probe)
    return (int(width), int(height), tuple(np.round(np.asarray(px, float), 3)),
            tuple(np.round(np.asarray(py, float), 3)), tuple(bool(f) for f in front))


def body_mask(app, groups, width, height, version=None):
    """An ARGB image the size of the viewport, opaque where a SubD body shows on screen.
    Built once per camera and model state: every corner is projected in one call."""
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor, QImage, QPainter, QPolygonF
    def _ident(g):
        if isinstance(g, tuple):                 # (key, points, loops): a ready outline
            return g[0]
        return (id(getattr(g, "mesh", None)), len(getattr(getattr(g, "mesh", None), "faces", ())))
    key = (_view_key(app, width, height), version, tuple(_ident(g) for g in groups))
    hit = _MASK_CACHE.get("last")
    if hit is not None and hit[0] == key:
        return hit[1]
    img = QImage(max(1, int(width)), max(1, int(height)), QImage.Format_ARGB32_Premultiplied)
    img.fill(0)
    qp = QPainter(img)
    qp.setPen(QColor(0, 0, 0, 255))            # a hairline so seams between faces stay shut
    qp.setBrush(QColor(0, 0, 0, 255))
    drew = False
    for g in groups:
        if isinstance(g, tuple):
            _k, P, loops = g
        else:
            mesh = getattr(g, "mesh", None)
            if mesh is None or not getattr(mesh, "faces", None):
                continue
            P, loops = _mesh_arrays(mesh)
        if not len(P):
            continue
        px, py, front = app.world_to_pixels(P)
        px, py, front = np.asarray(px, float), np.asarray(py, float), np.asarray(front, bool)
        for ids in loops:
            if not front[ids].all():
                continue
            qp.drawPolygon(QPolygonF([QPointF(px[i], py[i]) for i in ids]))
            drew = True
    qp.end()
    out = img if drew else None
    _MASK_CACHE["last"] = (key, out)
    return out


def draw_reference(app, painter, ref, selected=False, hole=None) -> None:
    """Draw one picture over the viewport, warped onto its plane. ``hole`` is an image
    (see body_mask): where it is opaque the picture is left out, so bodies show on top."""
    if not ref.get("visible", True) or not ref.get("png"):
        return
    from PySide6.QtCore import QPointF
    from PySide6.QtGui import QColor, QPen, QPolygonF, QTransform
    px, py, front = app.world_to_pixels(corners(ref))
    if not bool(np.all(front)):
        return
    img = _qimage(ref)
    if img.isNull():
        return
    src = QPolygonF([QPointF(0, 0), QPointF(img.width(), 0),
                     QPointF(img.width(), img.height()), QPointF(0, img.height())])
    dst = QPolygonF([QPointF(float(x), float(y)) for x, y in zip(px, py)])
    tr = QTransform()
    if not QTransform.quadToQuad(src, dst, tr):
        return
    opacity = max(0.0, min(1.0, float(ref.get("opacity", 0.5))))
    if hole is not None:
        from PySide6.QtGui import QImage, QPainter
        layer = QImage(hole.width(), hole.height(), QImage.Format_ARGB32_Premultiplied)
        layer.fill(0)
        lp = QPainter(layer)
        lp.setRenderHint(QPainter.SmoothPixmapTransform, True)
        lp.setOpacity(opacity)
        lp.setTransform(tr, True)
        lp.drawImage(0, 0, img)
        lp.resetTransform()
        lp.setOpacity(1.0)
        lp.setCompositionMode(QPainter.CompositionMode_DestinationOut)
        lp.drawImage(0, 0, hole)
        lp.end()
        painter.save()
        painter.resetTransform()
        painter.drawImage(0, 0, layer)
        painter.restore()
    else:
        painter.save()
        painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform, True)
        painter.setOpacity(opacity)
        painter.setTransform(tr, True)
        painter.drawImage(0, 0, img)
        painter.restore()
    if selected:
        painter.save()
        painter.setPen(QPen(QColor(232, 112, 42), 1.5))
        painter.drawPolygon(dst)
        painter.restore()


# ---- snapping one picture against the others ---------------------------------------
_H_AXIS = {"side": 0, "top": 0, "front": 1, "back": 1}      # world axis of the picture's width
_V_AXIS = {"side": 2, "top": 1, "front": 2, "back": 2}      # ... and of its height


def axes_of(ref):
    """World axes (0 X, 1 Y, 2 Z) of the picture's horizontal and vertical sides."""
    v = ref.get("view", "side")
    return _H_AXIS.get(v, 0), _V_AXIS.get(v, 2)


def snap_offset(ref, others, tol):
    """How far to move ``ref`` (world metres along its two axes) so that its edges or its
    middle line up with an edge, the middle or the origin of another picture, within
    ``tol``. Returns ``(dh, dv, guides)``: shifts along the horizontal and vertical world
    axes, and ``guides`` = [(world axis, coordinate)] for the lines that snapped."""
    c = corners(ref)
    out, guides = [], []
    for axis in axes_of(ref):
        lo, hi = float(c[:, axis].min()), float(c[:, axis].max())
        mine = (lo, 0.5 * (lo + hi), hi)
        cands = [0.0]
        for o in others:
            if o.get("visible", True):
                co = corners(o)[:, axis]
                cands += [float(co.min()), float(0.5 * (co.min() + co.max())), float(co.max())]
        best = None
        for m in mine:
            for k in cands:
                d = k - m
                if abs(d) <= tol and (best is None or abs(d) < abs(best[0])):
                    best = (d, k)
        if best is None:
            out.append(0.0)
        else:
            out.append(best[0])
            guides.append((axis, best[1]))
    return out[0], out[1], guides


_N_AXIS = {"side": 1, "top": 2, "front": 0, "back": 0}      # world axis of the picture's normal


def normal_axis(ref) -> int:
    return _N_AXIS.get(ref.get("view", "side"), 1)


def place_value(ref, others, which):
    """Plane offset (metres) that puts ``ref``'s plane at the low end, the middle or the
    high end of the box the other pictures make along its normal axis
    (``which`` = "low", "mid" or "high"). ``None`` when no other picture spans that axis."""
    n = normal_axis(ref)
    lo, hi = None, None
    for o in others:
        if not o.get("visible", True) or n not in axes_of(o):
            continue
        col = corners(o)[:, n]
        a, b = float(col.min()), float(col.max())
        lo = a if lo is None else min(lo, a)
        hi = b if hi is None else max(hi, b)
    if lo is None:
        return None
    return {"low": lo, "mid": 0.5 * (lo + hi), "high": hi}[which]
