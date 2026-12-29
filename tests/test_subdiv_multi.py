import math

from subdiv import ops as subdiv_ops
from subdiv.edit import Cage


def _ring_tube(n=6, h=1.0, r=1.0):
    """An open tube of n quads (the strip an extruded hexagon outline gives)."""
    verts = []
    for z in (0.0, h):
        for i in range(n):
            a = 2 * math.pi * i / n
            verts.append((r * math.cos(a), r * math.sin(a), z))
    faces = [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]
    cage = Cage(verts, faces)
    cage.orient()
    return cage


def test_pull_moves_without_adding():
    cage = _ring_tube()
    nv, nf = len(cage.verts), len(cage.faces)
    r = subdiv_ops.grow_faces(cage, [("f", i) for i in range(6)], 0.5, separate=False)
    assert len(cage.verts) == nv and len(cage.faces) == nf
    # every point moved by 0.5 straight out (a mitred corner keeps the faces 0.5 away)
    assert all(abs(math.hypot(x, y) - 1.5 * 1.0) < 0.2 for x, y, _z in cage.verts)
    assert "pulled" in r.message or "tir" in r.message


def test_extrude_block_adds_a_loop_at_each_border():
    cage = _ring_tube()
    nf = len(cage.faces)
    subdiv_ops.grow_faces(cage, [("f", i) for i in range(6)], 0.5, separate=True)
    assert len(cage.faces) == nf + 12            # a wall row along the top and the bottom contour
    assert cage.euler() == 0                     # still a tube


def test_bridge_two_groups_of_faces():
    # two flat 2x1 plates facing each other
    verts = [(0, 0, 0), (1, 0, 0), (2, 0, 0), (0, 1, 0), (1, 1, 0), (2, 1, 0),
             (0, 0, 2), (1, 0, 2), (2, 0, 2), (0, 1, 2), (1, 1, 2), (2, 1, 2)]
    faces = [(0, 3, 4, 1), (1, 4, 5, 2), (6, 7, 10, 9), (7, 8, 11, 10)]
    cage = Cage(verts, faces)
    res = subdiv_ops.bridge_faces(cage, [("f", i) for i in range(4)], 0.0)
    assert "1" in res.message and len(cage.faces) == 6          # 6 walls, the plates are gone


def test_bridge_pairs_by_what_faces_what():
    def plate(x, z):
        return [(x, 0, z), (x + 1, 0, z), (x + 1, 1, z), (x, 1, z)]
    verts = plate(0, 0) + plate(0, 2) + plate(10, 0) + plate(10, 2)
    faces = [(0, 3, 2, 1), (4, 5, 6, 7), (8, 11, 10, 9), (12, 13, 14, 15)]
    cage = Cage(verts, faces)
    res = subdiv_ops.bridge_faces(cage, [("f", i) for i in range(4)], 0.0)
    assert "2" in res.message and len(cage.faces) == 8           # two tubes of 4 walls
    xs = sorted({round(sum(cage.verts[v][0] for v in f) / 4) for f in cage.faces})
    assert xs[0] < 3 and xs[-1] > 8                              # each tube stayed at home
