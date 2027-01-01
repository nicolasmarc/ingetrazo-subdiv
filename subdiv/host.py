# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""The few host calls SubD needs, through IngeTrazo's public API when it has it
(0.6.6+: ``app.pixel_to_ray``, ``app.ray_plane``, ``app.amend_last``) and through
the viewport's older private methods otherwise, so SubD keeps running on 0.5.7+."""

_APP = None


def bind(app) -> None:
    """Remember the extension app (called once from ``setup``)."""
    global _APP
    _APP = app


def _vec(t):
    from PySide6.QtGui import QVector3D
    return QVector3D(float(t[0]), float(t[1]), float(t[2]))


def _tuple(v):
    if hasattr(v, "x"):
        return (float(v.x()), float(v.y()), float(v.z()))
    return (float(v[0]), float(v[1]), float(v[2]))


def pixel_ray(vp, x, y):
    """``(origin, direction)`` as QVector3D through the view pixel, or ``(None, None)``."""
    app = _APP
    if app is not None and hasattr(app, "pixel_to_ray") and getattr(app, "viewport", None) is vp:
        hit = app.pixel_to_ray(float(x), float(y))
        if hit is None:
            return None, None
        return _vec(hit[0]), _vec(hit[1])
    return vp._pixel_to_ray(x, y)


def ray_plane(vp, origin, direction, point, normal):
    """Where the ray meets the plane, as a QVector3D, or None."""
    app = _APP
    if app is not None and hasattr(app, "ray_plane") and getattr(app, "viewport", None) is vp:
        if origin is None or direction is None:
            return None
        hit = app.ray_plane(_tuple(origin), _tuple(direction), _tuple(point), _tuple(normal))
        return None if hit is None else _vec(hit)
    return vp._ray_plane(origin, direction, point, normal)


def can_amend() -> bool:
    return _APP is not None and hasattr(_APP, "amend_last")


def amend_last(cmd, extra) -> bool:
    """Refine ``cmd`` (still on top) with the command ``extra`` in the same undo step."""
    return bool(_APP.amend_last(cmd, extra))


def on_mac() -> bool:
    import sys
    return sys.platform == "darwin"


def copy_held(mods) -> bool:
    """The copy key of a drag: Ctrl on Windows / Linux; on macOS Option (as IngeTrazo's
    own Move tool), the Ctrl key (Qt reads it as Meta there) or Command."""
    from PySide6.QtCore import Qt
    if mods & Qt.ControlModifier:
        return True
    return on_mac() and bool(mods & (Qt.AltModifier | Qt.MetaModifier))
