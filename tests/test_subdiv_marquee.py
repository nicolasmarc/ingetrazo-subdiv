"""Rectangle, lasso and brush selection (screen geometry only)."""
import numpy as np

from subdiv import marquee as mq

# a 3 x 1 strip of quads on screen: points at x = 0, 10, 20, 30 ; y = 0, 10
VERTS = [(x, y, 0.0) for y in (0, 10) for x in (0, 10, 20, 30)]
FACES = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6)]


def to_px(P):
    P = np.asarray(P, float)
    return P[:, 0], P[:, 1], np.ones(len(P), bool)


def test_window_takes_what_is_wholly_inside():
    win = (-1, -1, 21, 11)                                  # left to right
    assert mq.pick("faces", "rect", win, VERTS, FACES, to_px) == [("f", 0), ("f", 1)]
    pts = mq.pick("points", "rect", win, VERTS, FACES, to_px)
    assert len(pts) == 6
    edges = mq.pick("edges", "rect", win, VERTS, FACES, to_px)
    assert ("e", 2, 3) not in edges and ("e", 0, 1) in edges


def test_crossing_takes_what_it_touches():
    cross = (15, 4, 14, 6)                                  # right to left, inside face 1 only
    assert mq.crossing(cross)
    assert mq.pick("faces", "rect", cross, VERTS, FACES, to_px) == []    # no vertex, no edge
    cross = (21, 4, 19, 6)                                  # across the edge x = 20
    assert set(mq.pick("faces", "rect", cross, VERTS, FACES, to_px)) == {("f", 1), ("f", 2)}
    assert ("e", 2, 6) in mq.pick("edges", "rect", cross, VERTS, FACES, to_px)


def test_lasso_and_brush():
    loop = [(-1, -1), (11, -1), (11, 11), (-1, 11)]
    assert mq.pick("faces", "lasso", loop, VERTS, FACES, to_px) == [("f", 0)]
    stroke = ([(5, 5), (25, 5)], 3.0)                        # along the middle of the strip
    assert mq.pick("faces", "brush", stroke, VERTS, FACES, to_px) == [("f", 0), ("f", 1), ("f", 2)]
    assert mq.pick("points", "brush", stroke, VERTS, FACES, to_px) == []
    top = ([(0, 10), (30, 10)], 2.0)                         # along the top border
    assert set(mq.pick("edges", "brush", top, VERTS, FACES, to_px)) >= {("e", 4, 5), ("e", 5, 6), ("e", 6, 7)}


def test_behind_the_camera_is_never_picked():
    def half(P):
        xs, ys, f = to_px(P)
        return xs, ys, np.array([x < 15 for x in xs])
    assert mq.pick("points", "rect", (-1, -1, 31, 11), VERTS, FACES, half) == \
        [("v", 0), ("v", 1), ("v", 4), ("v", 5)]


def test_curves_and_combining():
    curves = [{"id": 1, "pts": [(0, 0, 0), (5, 5, 0)]}, {"id": 2, "pts": [(20, 0, 0), (40, 0, 0)]}]
    assert mq.pick_curves("rect", (-1, -1, 10, 10), curves, to_px) == [1]
    assert mq.pick_curves("rect", (25, 1, -1, -1), curves, to_px) == [1, 2]   # crossing
    assert mq.combine([1, 2], [2, 3], "add") == [1, 2, 3]
    assert mq.combine([1, 2], [2], "remove") == [1]
    assert mq.combine([1, 2], [3], "replace") == [3]


def test_brush_edges_need_their_middle_painted():
    from subdiv import marquee
    import numpy as np
    verts = [(0, 0, 0), (10, 0, 0), (20, 0, 0), (0, 10, 0), (10, 10, 0), (20, 10, 0)]
    faces = [(0, 1, 4, 3), (1, 2, 5, 4)]
    to_px = lambda V: (np.asarray(V)[:, 0], np.asarray(V)[:, 1], np.ones(len(V), bool))
    got = marquee.pick("edges", "brush", ([(0, 0), (20, 0)], 2.0), verts, faces, to_px)
    assert sorted(got) == [("e", 0, 1), ("e", 1, 2)]     # not the uprights touching the stroke


def test_brush_paints_only_what_is_seen():
    """Two sheets one above the other, seen from above: the brush takes the top one only."""
    import numpy as np
    from subdiv import marquee, ops
    from subdiv.edit import Cage
    verts, faces = [], []
    for z in (0.0, 1.0):                                  # 4 x 4 quads per sheet
        base = len(verts)
        for j in range(5):
            for i in range(5):
                verts.append((i * 1.0, j * 1.0, z))
        for j in range(4):
            for i in range(4):
                a = base + j * 5 + i
                faces.append((a, a + 1, a + 6, a + 5))
    cage = Cage(verts, faces)
    skin = ops.build_skin(cage, 1)
    V = np.asarray(skin.verts)
    sx, sy, front = V[:, 0] * 40.0, V[:, 1] * 40.0, np.ones(len(V), bool)
    ray_at = lambda px, py: ((px / 40.0, py / 40.0, 10.0), (0.0, 0.0, -1.0))
    p = marquee.BrushPainter(skin, sx, sy, front, ray_at, 10.0)
    p.stroke_to((40.0, 60.0), (120.0, 60.0))
    assert p.faces and all(f >= 16 for f in p.faces)      # the top sheet: faces 16..31
    p.stroke_to((40.0, 40.0), (120.0, 40.0))
    items = marquee.brush_items("points", cage, p, [(40.0, 40.0), (120.0, 40.0)], 10.0)
    assert items and all(v >= 25 for _k, v in items)


def test_visible_faces_leave_the_hidden_sheet_out():
    import numpy as np
    from subdiv import marquee, ops
    from subdiv.edit import Cage
    verts, faces = [], []
    for z in (0.0, 1.0):
        base = len(verts)
        for j in range(5):
            for i in range(5):
                verts.append((i * 1.0, j * 1.0, z))
        for j in range(4):
            for i in range(4):
                a = base + j * 5 + i
                faces.append((a, a + 1, a + 6, a + 5))
    cage = Cage(verts, faces)
    skin = ops.build_skin(cage, 1)
    V = np.asarray(skin.verts)
    depth = 10.0 - V[:, 2]                                  # seen from above
    seen = marquee.visible_faces(skin, V[:, 0] * 40, V[:, 1] * 40, np.ones(len(V), bool), depth)
    assert seen and all(f >= 16 for f in seen)
    items = [("f", 3), ("f", 20), ("v", 2), ("v", 30)]
    assert marquee.keep_visible(items, cage, seen) == [("f", 20), ("v", 30)]


def test_brush_through_takes_the_hidden_sheet_too():
    import numpy as np
    from subdiv import marquee, ops
    from subdiv.edit import Cage
    verts, faces = [], []
    for z in (0.0, 1.0):
        base = len(verts)
        for j in range(5):
            for i in range(5):
                verts.append((i * 1.0, j * 1.0, z))
        for j in range(4):
            for i in range(4):
                a = base + j * 5 + i
                faces.append((a, a + 1, a + 6, a + 5))
    skin = ops.build_skin(Cage(verts, faces), 1)
    V = np.asarray(skin.verts)
    ray_at = lambda px, py: ((px / 40.0, py / 40.0, 10.0), (0.0, 0.0, -1.0))
    p = marquee.BrushPainter(skin, V[:, 0] * 40.0, V[:, 1] * 40.0, np.ones(len(V), bool),
                             ray_at, 10.0, through=True)
    p.stroke_to((40.0, 60.0), (120.0, 60.0))
    assert any(f < 16 for f in p.faces) and any(f >= 16 for f in p.faces)
