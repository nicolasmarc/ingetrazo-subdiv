"""Fill (a flat SubD face from a closed sketch) follows its outline."""
import math

import numpy as np

from subdiv import sketch
from subdiv.edit import Cage


def _area(verts, faces):
    V = np.array(verts)
    a = 0.0
    for f in faces:
        p = V[list(f)]
        for i in range(1, len(f) - 1):
            a += 0.5 * np.linalg.norm(np.cross(p[i] - p[0], p[i + 1] - p[0]))
    return a


def _fill(pts):
    v, f = sketch.cage_from_curve(pts, True, "top", 0.0)
    n = len(v) - 1
    src = sketch._clean(np.asarray(pts, float), True)
    same = np.allclose(src, np.array(v[:n]))
    cps = [i if same else n - 1 - i for i in sketch.corner_points(pts, True)]
    ring = sketch.through_points(np.array(v[:n]), cps)
    return Cage([tuple(q) for q in ring] + list(v[n:]), f, vcreases={i: 10.0 for i in cps})


def test_polygons_keep_their_corners():
    for n in (3, 4, 5, 6, 8):
        pts = [(math.cos(2 * math.pi * k / n), math.sin(2 * math.pi * k / n), 0.0) for k in range(n)]
        assert sketch.corner_points(pts, True) == list(range(n))
        sv, sf = _fill(pts).smooth(4)
        exact = 0.5 * n * math.sin(2 * math.pi / n)
        assert abs(_area(sv, sf) / exact - 1.0) < 1e-6, n         # was 16 % short (hexagon)


def test_a_smooth_outline_passes_through_its_points():
    pts = [(math.cos(2 * math.pi * k / 24), math.sin(2 * math.pi * k / 24), 0.0) for k in range(24)]
    assert sketch.corner_points(pts, True) == []                   # 15° turns stay smooth
    sv, _sf = _fill(pts).smooth(5)
    V = np.array(sv)
    assert max(np.linalg.norm(V - np.array(p), axis=1).min() for p in pts) < 1e-4


def test_clockwise_outline_and_mixed_corners():
    half = [(math.cos(math.pi * k / 12), math.sin(math.pi * k / 12), 0.0) for k in range(13)]
    pts = half[::-1]                                               # drawn the other way round
    assert sketch.corner_points(pts, True) == [0, 12]
    sv, _sf = _fill(pts).smooth(5)
    V = np.array(sv)
    assert max(np.linalg.norm(V - np.array(p), axis=1).min() for p in pts) < 1e-4
