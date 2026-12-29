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


def test_knife_follows_a_wavy_curve_over_a_coarse_cage():
    """A plain cube has one cage face per side: a wavy curve across it needs smaller
    faces, else the knife's straight edges miss the curve by a long way."""
    V = [(x, y, z) for x in (0, .5) for y in (0, .5) for z in (0, .5)]
    F = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    cage = Cage(V, F)
    t = np.linspace(-0.2, 0.7, 40)
    P = np.c_[t, np.full_like(t, -0.1), 0.25 + 0.12 * np.sin(t * 14)]
    sheet = bo.curve_sheet(P, np.array([0, 1.0, 0]), 1.3, False, 1.3)
    k0, i0 = bo.knife(cage, sheet)                # straight cuts only
    K = np.asarray(k0.verts)
    Q = np.vstack([K[a] + (K[b] - K[a]) * 0.5 for a, b in i0["edges"]])
    assert float(bo._off_sheet(Q, sheet).max()) > 0.04     # one straight edge per face: far off
    k, inf = bo.knife_follow(cage, sheet)
    assert inf["cut"] and inf["levels"] == 0      # bent inside the faces, no denser cage
    assert len(k.verts) < 40
    assert inf["stray"] <= 0.015 * np.linalg.norm([.5, .5, .5]) + 1e-9
    # once refitted, the smooth surface stays close to the old one (2.5 % of the size)
    from subdiv.ops import build_skin
    r = bo.refit(k, cage)
    A = np.asarray(build_skin(cage, 4).verts, float)
    S = np.asarray(build_skin(r, 2).verts, float)
    dev = max(np.min(np.linalg.norm(S[i:i + 400, None, :] - A[None], axis=2), axis=1).max()
              for i in range(0, len(S), 400))
    assert dev < 0.025 * np.linalg.norm([.5, .5, .5])


def test_knife_short_line_inside_a_face_cuts_it_side_to_side():
    """A line drawn inside one big cage face reaches none of its sides: its ends are
    carried on straight to the first edge, so the face is still cut in two."""
    cage = Cage([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2, 3)])
    P = np.array([(0.3, 0.4, 0.0), (0.7, 0.6, 0.0)])
    d = np.array([0, 0, 1.0])
    assert not bo.knife(cage, bo.curve_sheet(P, d, 0.5))[1]["cut"]
    ext = bo.ends_to_edges(cage, P, d, 0.5)
    assert 0.3 < ext[0] < 0.4 and 0.3 < ext[1] < 0.4      # to x = 0 and x = 1
    k, inf = bo.knife(cage, bo.curve_sheet(P, d, 0.5, False, ext))
    assert inf["cut"] and len(k.faces) == 2
    # an end already past the piece is not carried on
    P2 = np.array([(0.5, 0.5, 0.0), (1.5, 0.5, 0.0)])
    e0, e1 = bo.ends_to_edges(cage, P2, d, 0.5)
    assert e1 == 0.0 and 0.49 < e0 < 0.53
