"""Moving cage points updates the surface's points in place (same faces)."""
import numpy as np
import pytest

core_mesh = pytest.importorskip("core.mesh")
core_group = pytest.importorskip("core.group")
QtGui = pytest.importorskip("PySide6.QtGui")

from subdiv import group as sg
from subdiv.edit import Cage


def _cube():
    v = [(x, y, z) for x in (0.0, 1.0) for y in (0.0, 1.0) for z in (0.0, 1.0)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return Cage(v, f)


def _points(g):
    return np.array(sorted((round(v.position.x(), 5), round(v.position.y(), 5),
                            round(v.position.z(), 5)) for v in g.mesh.vertices))


class _Scene:
    version = 0


def test_move_in_place_matches_a_rebuild_and_undoes():
    V3 = QtGui.QVector3D
    cage = _cube()
    g = sg.build_group(cage, 2, core_group.Group, core_mesh.Mesh, V3, name="c")
    before = _points(g)
    moved = cage.copy()
    moved.verts[7] = (1.4, 1.3, 1.2)
    assert sg.can_update_in_place(g, moved, 2, "cage")
    old_pos, new_pos = sg.positions_of(g), sg.new_positions(g, moved, 2)
    cmd = sg.MoveInPlace(g, g.ext, sg.ext_after_move(g, moved, 2, "cage", new_pos),
                         old_pos, new_pos, V3)
    sc = _Scene()
    cmd.do(sc)
    full = sg.build_group(moved, 2, core_group.Group, core_mesh.Mesh, V3, name="c")
    assert np.allclose(_points(g), _points(full), atol=1e-4)
    assert sg.read(g)[0].verts[7] == pytest.approx((1.4, 1.3, 1.2))
    cmd.undo(sc)
    assert np.allclose(_points(g), before, atol=1e-5)
    assert sc.version == 2


def test_new_faces_or_creases_need_a_rebuild():
    V3 = QtGui.QVector3D
    cage = _cube()
    g = sg.build_group(cage, 1, core_group.Group, core_mesh.Mesh, V3)
    c2 = cage.copy()
    c2.creases[(0, 1)] = 2.0
    assert not sg.can_update_in_place(g, c2, 1, "cage")
    assert not sg.can_update_in_place(g, cage, 2, "cage")
