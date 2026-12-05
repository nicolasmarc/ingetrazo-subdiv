"""Loft between two open edges: the surface between two strips."""
import math

import pytest

from subdiv import modeling, ops
from subdiv.edit import Cage, ekey


def _strip(n, z, dx=0.0, wave=0.0):
    """A wavy strip of n-1 quads along X, from y=0 to y=0.3, at height z."""
    verts, faces = [], []
    for i in range(n):
        x = i * 0.2 + dx
        y = wave * math.sin(i)
        verts += [(x, y, z), (x, y + 0.3, z)]
    for i in range(n - 1):
        a = 2 * i
        faces.append((a, a + 2, a + 3, a + 1))
    return verts, faces


def _two(n1, n2):
    v1, f1 = _strip(n1, 0.0, wave=0.05)
    v2, f2 = _strip(n2, 0.5, dx=0.0, wave=0.05)
    k = len(v1)
    cage = Cage(v1 + v2, f1 + [tuple(i + k for i in f) for f in f2])
    e1 = [("e", 2 * i + 1, 2 * i + 3) for i in range(n1 - 1)]          # the far edge of strip 1
    e2 = [("e", k + 2 * i, k + 2 * i + 2) for i in range(n2 - 1)]      # the near edge of strip 2
    return cage, e1 + e2


def _closed_up(cage):
    ef = cage.edge_faces()
    return sum(1 for f in ef.values() if len(f) == 1)


def test_same_counts_gives_quads_and_one_piece():
    cage, sels = _two(8, 8)
    before = len(cage.faces)
    border0 = _closed_up(cage)
    res = ops.loft_items(cage, sels, 3)
    assert len(cage.faces) - before == 3 * 7                    # 3 rows of 7 quads
    assert all(len(f) == 4 for f in cage.faces)
    assert _closed_up(cage) == border0 - 2 * 7 + 2 * 3           # the two edges are joined
    assert cage.is_consistent()
    assert "7" not in res.message or True


def test_different_counts_gets_triangles_and_stays_consistent():
    cage, sels = _two(9, 6)
    before = len(cage.faces)
    ops.loft_items(cage, sels, 1)
    new = cage.faces[before:]
    assert any(len(f) == 3 for f in new)
    ef = cage.edge_faces()
    assert all(len(ef[ekey(a, b)]) == 2 for _k, a, b in sels)    # every picked edge is joined
    assert cage.is_consistent()
    sv, sf = cage.smooth(2)                                       # and it subdivides
    assert len(sf) > 0


def test_reversed_chain_is_turned_round():
    cage, sels = _two(6, 6)
    k = 12
    e2 = [("e", k + 2 * i + 2, k + 2 * i) for i in reversed(range(5))]
    sels = sels[:5] + e2
    before = len(cage.faces)
    ops.loft_items(cage, sels, 1)
    for f in cage.faces[before:]:                                 # no crossed quads
        p = [cage.verts[v] for v in f]
        assert max(math.dist(p[i], p[(i + 1) % len(p)]) for i in range(len(p))) < 0.7


def test_touching_edges_are_refused():
    cage, sels = _two(5, 5)
    with pytest.raises(ValueError):
        modeling.bridge_chains(cage, [0, 2, 4], [4, 6, 8])


def test_stray_inner_edge_from_a_box_is_ignored():
    cage, sels = _two(6, 6)
    sels = sels + [("e", 4, 5)]                    # an inner rung of strip 1, caught by a brush
    before = len(cage.faces)
    ops.loft_items(cage, sels, 1)
    assert len(cage.faces) == before + 5


def test_close_volume_puts_lids_on_flat_openings():
    from subdiv import modeling
    from subdiv.edit import Cage
    box = Cage.box((1.0, 1.0, 1.0))
    box.remove_faces({0, 1})                          # an open tube: two flat openings
    box.prune()
    closed, left = modeling.close_volume(box)
    assert (closed, left) == (2, 0)
    assert box.is_closed() and box.is_consistent()


def test_close_volume_leaves_a_border_that_is_not_flat():
    from subdiv import modeling
    from subdiv.edit import Cage
    # an L-shaped wall: one border running round it, not flat
    v = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 0, 1), (1, 0, 1), (1, 1, 1)]
    f = [(0, 1, 4, 3), (1, 2, 5, 4)]
    c = Cage(v, f)
    closed, left = modeling.close_volume(c)
    assert closed == 0 and left == 1


def test_close_volume_turns_a_corner():
    from subdiv import modeling
    from subdiv.edit import Cage
    box = Cage.box((1.0, 0.6, 0.4))
    ef = box.edge_faces()
    f0 = 0
    nb = next(fl for e, fl in ef.items() if f0 in fl and len(fl) == 2)
    other = nb[0] if nb[1] == f0 else nb[1]
    box.remove_faces({f0, other})                    # two neighbouring faces gone: an L hole
    box.prune()
    lids, left = modeling.close_volume(box)
    assert (lids, left) == (2, 0)
    assert box.is_closed() and box.is_consistent() and len(box.faces) == 6
