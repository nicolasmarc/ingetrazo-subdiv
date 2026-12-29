from subdiv import ops
from subdiv.edit import Cage


def _two_faces(cage):
    top = [i for i in range(len(cage.faces)) if cage.face_normal(i)[2] > 0.9][0]
    bot = [i for i in range(len(cage.faces)) if cage.face_normal(i)[2] < -0.9][0]
    return top, bot


def _run(**opts):
    c = Cage.box((2, 2, 1), center=(0, 0, 0))
    c.divide_face(0)                       # a 2 x 2 grid on each side: faces that can be drilled
    top, bot = _two_faces(c)
    ops._DRILL.update(dict(rings=1, size=1.0, curved=False))
    ops._DRILL.update(opts)
    ops.bridge_two(c, ("f", top), ("f", bot))
    c.orient()
    return c


def test_drill_makes_a_through_hole():
    for opts in ({}, {"rings": 3}, {"rings": 3, "size": 0.5}, {"rings": 4, "size": 0.5, "curved": True}):
        c = _run(**opts)
        assert c.is_closed() and c.is_consistent() and c.euler() == 0      # a torus
    ops._DRILL.update(dict(rings=1, size=1.0, curved=False))


def test_drill_matches_different_side_counts():
    c = Cage.box((2, 2, 1), center=(0, 0, 0))
    c.divide_face(0)
    top, bot = _two_faces(c)
    f = c.faces[bot]
    c.split_edge(f[0], f[1])
    ops._DRILL.update(dict(rings=2, size=0.6, curved=False))
    ops.bridge_two(c, ("f", top), ("f", bot))
    c.orient()
    assert c.is_closed() and c.euler() == 0
    ops._DRILL.update(dict(rings=1, size=1.0, curved=False))


def test_edge_loops_insert_even_and_delete():
    c = Cage.box((4, 1, 1), center=(0, 0, 0))
    e = [x for x in c.edges() if abs(c.verts[x[0]][0] - c.verts[x[1]][0]) > 3][0]
    ops.insert_loops(c, e[0], e[1], 3)
    assert sorted({round(v[0], 3) for v in c.verts}) == [-2.0, -1.0, 0.0, 1.0, 2.0]
    g = Cage.box((2, 2, 1), center=(0, 0, 0))
    g.divide_face(0)
    for e in g.edges():
        d = g.copy()
        try:
            ops.delete_loop(d, *e)
        except ValueError:
            continue
        d.orient()
        assert d.is_closed() and d.euler() == 2 and len(d.faces) < len(g.faces)
        break
    else:
        raise AssertionError("no loop could be deleted")
