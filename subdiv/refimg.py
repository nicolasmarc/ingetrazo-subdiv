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


def draw_reference(app, painter, ref, selected=False) -> None:
    """Draw one picture over the viewport, warped onto its plane."""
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
    painter.save()
    painter.setRenderHint(painter.RenderHint.SmoothPixmapTransform, True)
    painter.setOpacity(max(0.0, min(1.0, float(ref.get("opacity", 0.5)))))
    painter.setTransform(tr, True)
    painter.drawImage(0, 0, img)
    painter.restore()
    if selected:
        painter.save()
        painter.setPen(QPen(QColor(232, 112, 42), 1.5))
        painter.drawPolygon(dst)
        painter.restore()
