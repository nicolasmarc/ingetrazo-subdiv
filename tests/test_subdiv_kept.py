"""A finished group keeps its cage; it follows the group when it is moved."""
from types import SimpleNamespace

from subdiv import group as g
from subdiv.edit import Cage


def _mesh(points):
    return SimpleNamespace(faces=[0] * 6, vertices=[SimpleNamespace(position=SimpleNamespace(
        x=lambda p=p: p[0], y=lambda p=p: p[1], z=lambda p=p: p[2])) for p in points])


def _box():
    v = [(x, y, z) for x in (0, 1) for y in (0, 1) for z in (0, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return Cage(v, f)


def test_kept_cage_roundtrip_and_follow():
    cage = _box()
    pts = [(x, y, z) for x in (0, 1, 2) for y in (0, 1) for z in (0, 1)]
    kept = g.make_kept(cage, 3, "cage", _mesh(pts))
    grp = SimpleNamespace(ext={g.KEPT_KEY: kept}, mesh=_mesh(pts))
    c, levels, lines = g.read_kept(grp)
    assert kept["nverts"] == len(pts) and kept["nfaces"] == 6
    assert g.KEPT_KEY == "subdiv_source"
    assert levels == 3 and lines == "cage" and len(c.faces) == 6
    assert not g.is_subdiv(grp)
    # the group is moved by (5, 0, 0): the cage goes with it
    grp.mesh = _mesh([(x + 5, y, z) for x, y, z in pts])
    c2, _, _ = g.read_kept(grp)
    assert abs(min(p[0] for p in c2.verts) - 5.0) < 1e-6
    assert g.read_kept(SimpleNamespace(ext={}, mesh=_mesh(pts))) is None
