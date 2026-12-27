"""Cutting and booleans of SubD cages: exact on boxes, closed on curved cages."""
import numpy as np
import pytest

from subdiv.edit import Cage
from subdiv import boolean as bo


def _vol(c):
    P = np.asarray(c.verts)
    v = 0.0
    for f in c.faces:
        for k in range(1, len(f) - 1):
            v += np.dot(P[f[0]], np.cross(P[f[k]], P[f[k + 1]])) / 6
    return v


def test_plane_cut_box_two_closed_pieces():
    pcs, info = bo.cut_plane(Cage.box((1, 1, 1)), (0, 0, 0.1), (0, 0, 1), "both", True,
                             "sharp", 0, snap=False)
    assert info["cut"] and len(pcs) == 2
    assert all(bo._closed(c.faces) for c in pcs)
    assert sorted(round(_vol(c), 6) for c in pcs) == [0.4, 0.6]


def test_plane_cut_keeps_one_side_and_misses():
    pcs, _ = bo.cut_plane(Cage.box((1, 1, 1)), (0, 0, 0.1), (0, 0, 1), "front", True,
                          "sharp", 0, snap=False)
    assert len(pcs) == 1 and abs(_vol(pcs[0]) - 0.4) < 1e-9
    pcs, info = bo.cut_plane(Cage.box((1, 1, 1)), (0, 0, 3), (0, 0, 1))
    assert not info["cut"]


@pytest.mark.parametrize("op,v", [("union", 1.72), ("subtract", 0.72), ("intersect", 0.28)])
def test_box_booleans_are_exact(op, v):
    a = Cage.box((1, 1, 1))
    b = Cage.box((1, 1, 1), (0.5, 0.3, 0.2))
    pcs, info = bo.boolean(a, b, op, "sharp", 0, snap=False)
    assert info["cut"] and len(pcs) == 1
    assert bo._closed(pcs[0].faces)
    assert abs(_vol(pcs[0]) - v) < 1e-9


def test_curved_booleans_close_and_crease_the_seam():
    a = bo.refined(Cage.box((2, 2, 2)), 2)
    b = bo.refined(Cage.box((1.4, 1.4, 1.4), (0.9, 0.3, 0.2)), 2)
    for op in ("union", "subtract", "intersect"):
        pcs, info = bo.boolean(a, b, op, "sharp", 1, snap=True)
        assert bo._closed(pcs[0].faces), op
        assert info["lost"] == 0
        assert any(s >= bo.SHARP for s in pcs[0].creases.values())


def test_split_by_open_sheet_gives_two_closed_pieces():
    a = bo.refined(Cage.box((2, 2, 2)), 1)
    n = 4
    xs = np.linspace(-2, 2, n + 1)
    V = [(x, y, 0.2) for y in xs for x in xs]
    F = [(j * (n + 1) + i, j * (n + 1) + i + 1, (j + 1) * (n + 1) + i + 1, (j + 1) * (n + 1) + i)
         for j in range(n) for i in range(n)]
    pcs, info = bo.boolean(a, Cage(V, F), "split", "sharp", 0, snap=False)
    assert info["cut"] and len(pcs) == 2
    assert all(bo._closed(c.faces) for c in pcs)
    assert abs(sum(_vol(c) for c in pcs) - _vol(a)) < 1e-9


def test_no_crossing():
    pcs, info = bo.boolean(Cage.box((1, 1, 1)), Cage.box((1, 1, 1), (5, 0, 0)), "union")
    assert pcs is None and not info["cut"]


def test_cut_and_knife_along_a_curve():
    a = bo.refined(Cage.box((2, 2, 2)), 2)
    x = np.linspace(-0.7, 0.7, 15)
    P = np.c_[x, 0.25 * np.sin(3 * x), np.full_like(x, 0.9)]
    diag = float(np.linalg.norm(np.ptp(np.asarray(a.verts), axis=0)))
    sheet = bo.curve_sheet(P, np.array([0, 0, -1.0]), diag * 1.5, False, diag * 1.5)
    pcs, info = bo.boolean(a, sheet, "split", "sharp", 0, False, refine_b=0)
    assert info["cut"] and len(pcs) == 2 and all(bo._closed(c.faces) for c in pcs)
    short = bo.curve_sheet(P, np.array([0, 0, -1.0]), 0.3, False, 0.0)
    pcs, info = bo.boolean(a, short, "knife", "none", 0, False, refine_b=0)
    assert len(pcs) == 1 and bo._closed(pcs[0].faces) and info["lost"] == 0
    assert len(pcs[0].faces) > len(a.faces)


def test_knife_puts_one_point_per_crossed_edge():
    x = np.linspace(-1, 2, 9)
    P = np.c_[x, np.full_like(x, 0.04), 0.5 + 0.2 * np.sin(x)]
    sheet = bo.curve_sheet(P, np.array([0, 1.0, 0]), 3.0, False, 0.0)
    c, info = bo.knife(Cage.box((1, 1, 1), (0.5, 0.5, 0.5)), sheet)
    assert info["cut"] and info["points"] == 4 and info["faces"] == 4
    assert len(c.verts) == 12 and len(c.faces) == 10 and bo._closed(c.faces)


def test_refit_keeps_the_shape_after_a_knife():
    from subdiv.ops import build_skin
    box = Cage.box((1, 1, 1), (0.5, 0.5, 0.5))
    x = np.linspace(-1, 2, 9)
    P = np.c_[x, np.full_like(x, 0.04), 0.5 + 0.2 * np.sin(x)]
    k, _ = bo.knife(box, bo.curve_sheet(P, np.array([0, 1.0, 0]), 3.0, False, 0.0))
    ref = np.asarray(build_skin(box, 4).verts)

    def dev(c):
        S = np.asarray(build_skin(c, 3).verts)
        return float(np.sqrt(((S[:, None] - ref[None]) ** 2).sum(-1).min(1)).max())
    assert dev(bo.refit(k, box)) < 0.5 * dev(k)


def test_split_along_a_curve_parts_the_cage():
    a = bo.refined(Cage.box((2, 2, 2)), 1)
    x = np.linspace(-1.5, 1.5, 21)
    P = np.c_[x, np.full_like(x, -1.5), 0.3 * np.sin(2 * x)]
    sheet = bo.curve_sheet(P, np.array([0, 1.0, 0]), 6.0, False, 6.0)
    pcs, info = bo.split_along(a, sheet)
    assert info["cut"] and len(pcs) == 2 and all(bo._closed(c.faces) for c in pcs)
