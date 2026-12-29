# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""SubD uses IngeTrazo's public ray / undo calls (0.6.6+) and falls back to the
viewport's older private methods on earlier versions."""
import pytest

pytest.importorskip("PySide6")
from PySide6.QtGui import QVector3D

from subdiv import host


class _OldVp:
    def _pixel_to_ray(self, x, y):
        return QVector3D(0, 0, 5), QVector3D(x, y, -1)

    def _ray_plane(self, o, d, p, n):
        return QVector3D(1, 2, 3)


class _NewApp:
    def __init__(self, vp):
        self.viewport, self.calls = vp, []

    def pixel_to_ray(self, x, y):
        self.calls.append("ray")
        return (0.0, 0.0, 5.0), (float(x), float(y), -1.0)

    def ray_plane(self, o, d, p, n):
        self.calls.append("plane")
        assert all(isinstance(t, tuple) for t in (o, d, p, n))
        return (1.0, 2.0, 3.0)

    def amend_last(self, cmd, extra):
        self.calls.append("amend")
        return cmd == "top"


def test_older_host_uses_the_viewport():
    vp = _OldVp()
    host.bind(type("A", (), {"viewport": vp})())
    o, d = host.pixel_ray(vp, 2, 3)
    assert (d.x(), d.y()) == (2, 3)
    assert host.ray_plane(vp, o, d, QVector3D(), QVector3D(0, 0, 1)).z() == 3
    assert not host.can_amend()


def test_new_host_uses_the_public_calls():
    vp = _OldVp()
    app = _NewApp(vp)
    host.bind(app)
    o, d = host.pixel_ray(vp, 2, 3)
    assert isinstance(o, QVector3D) and d.y() == 3
    assert host.ray_plane(vp, o, d, QVector3D(), QVector3D(0, 0, 1)).y() == 2
    assert host.can_amend() and host.amend_last("top", None)
    assert not host.amend_last("old", None)
    assert app.calls == ["ray", "plane", "amend", "amend"]
    other = _OldVp()                       # another 3D view: its own camera
    host.pixel_ray(other, 1, 1)
    assert app.calls.count("ray") == 1
    host.bind(None)
