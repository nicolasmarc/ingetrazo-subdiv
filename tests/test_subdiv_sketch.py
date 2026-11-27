import math

import numpy as np

from subdiv import sketch


def test_plane_roundtrip():
    for v in sketch.PLANES:
        w = sketch.to_world(v, 0.5, [(1.0, 2.0)])
        assert np.allclose(sketch.to_plane(v, w), [(1.0, 2.0)])
        assert abs(w[0][sketch.plane_axes(v)[2]] - 0.5) < 1e-12


def test_axes_mapping():
    assert np.allclose(sketch.to_world("side", 3.0, [(1, 2)]), [[1, 3, 2]])
    assert np.allclose(sketch.to_world("front", 3.0, [(1, 2)]), [[3, 1, 2]])


def test_circle_from_3():
    c, r = sketch.circle_from_3((1, 0), (0, 1), (-1, 0))
    assert np.allclose(c, (0, 0)) and abs(r - 1) < 1e-9
    assert sketch.circle_from_3((0, 0), (1, 1), (2, 2)) is None


def test_circle_pts_radius():
    p = sketch.circle_pts((1, 1), 2.0, 32)
    assert len(p) == 32
    assert np.allclose(np.hypot(p[:, 0] - 1, p[:, 1] - 1), 2.0)


def test_arc_passes_through_points():
    pts = sketch.arc_pts((1, 0), (0, 1), (-1, 0))
    assert np.allclose(pts[0], (1, 0)) and np.allclose(pts[-1], (-1, 0))
    assert np.allclose(np.hypot(pts[:, 0], pts[:, 1]), 1.0)
    assert np.any(np.hypot(pts[:, 0], pts[:, 1] - 1) < 0.05)
    assert sketch.arc_pts((0, 0), (1, 1), (2, 2)) is None


def test_rect_and_ortho():
    assert len(sketch.rect_pts((0, 0), (2, 1))) == 4
    assert sketch.ortho((0, 0), (3, 1)) == (3, 0)
    assert sketch.ortho((0, 0), (1, 3)) == (0, 3)


def test_segments_and_ids():
    c = sketch.new_curve(1, "poly", "top", 0, [(0, 0, 0), (1, 0, 0), (1, 1, 0)], True)
    assert len(sketch.segments(c)) == 3
    assert sketch.next_id([c]) == 2 and sketch.next_id([]) == 1


def test_snap():
    px = lambda p: (p[:, 0] * 100, p[:, 1] * 100, np.ones(len(p), bool))
    c = np.array([[0.0, 0, 0], [1.0, 0, 0]])
    assert np.allclose(sketch.snap_point(None, c, px, (98, 3)), [1, 0, 0])
    assert sketch.snap_point(None, c, px, (50, 50)) is None
