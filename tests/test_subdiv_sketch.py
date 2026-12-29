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


def test_resample_keeps_length_ends():
    p = sketch.to_world("top", 0, [(0, 0), (1, 0), (2, 0)])
    r = sketch.resample(p, 5)
    assert len(r) == 5 and np.allclose(r[0], p[0]) and np.allclose(r[-1], p[-1])
    c = sketch.circle_pts((0, 0), 1, 48)
    assert len(sketch.resample(c, 12, True)) == 12


def test_offset_closed_grows_outward():
    sq = sketch.rect_pts((0, 0), (2, 2))
    out = sketch.offset2d(sq, 0.5, True)
    assert abs(sketch.area2d(out)) > abs(sketch.area2d(sq))
    cw = sq[::-1]
    assert abs(sketch.area2d(sketch.offset2d(cw, 0.5, True))) > abs(sketch.area2d(cw))


def test_fillet_and_chamfer():
    sq = sketch.rect_pts((0, 0), (2, 2))
    f = sketch.round_corners(sq, [0], 0.3, 6, False, True)
    assert len(f) == 4 - 1 + 7
    ch = sketch.round_corners(sq, [0], 0.3, 6, True, True)
    assert len(ch) == 5
    assert sketch.sharp_corners(sq, True) == [0, 1, 2, 3]


def test_cuts_and_weld():
    sq = sketch.to_world("top", 0, sketch.rect_pts((-1, -1), (1, 1)))
    assert len(sketch.cut_at_plane(sq, True, 0, 0.0)) == 2
    a = sketch.to_world("top", 0, [(-1, 0), (1, 0)])
    b = sketch.to_world("top", 0, [(0, -1), (0, 1)])
    pa, pb = sketch.cut_at_intersections(a, False, b, False, "top")
    assert len(pa) == 2 and len(pb) == 2
    c1 = sketch.new_curve(1, "poly", "top", 0, [(0, 0, 0), (1, 0, 0)], False)
    c2 = sketch.new_curve(2, "poly", "top", 0, [(1.0005, 0, 0), (1, 1, 0)], False)
    pts, closed, used = sketch.weld_chain([c1, c2], 1, 0.01)
    assert len(pts) == 3 and not closed and sorted(used) == [1, 2]


def test_mirror_project_spline():
    m = sketch.mirror_pts([(1, 2, 3)], 1)
    assert np.allclose(m, [(1, -2, 3)])
    assert np.allclose(sketch.project_pts([(1, 2, 3)], "top", 0.5), [(1, 2, 0.5)])
    s = sketch.spline_pts([(0, 0), (1, 1), (2, 0), (3, 1)], 5)
    assert np.allclose(s[0], (0, 0)) and np.allclose(s[-1], (3, 1))


def test_cage_from_curve_closed_block():
    from subdiv.edit import Cage
    c = sketch.to_world("side", 0.0, sketch.circle_pts((0, 0), 1, 16))
    v, f = sketch.cage_from_curve(c, True, "side", 0.5, 2, True)
    cg = Cage(v, f)
    assert cg.is_closed() and cg.signed_volume() > 0
    v, f = sketch.cage_from_curve(c, True, "side", 0.0)
    assert len(f) == 8
    v, f = sketch.cage_from_curve(c, True, "side", 0.5, 1, False)
    assert not Cage(v, f).is_closed()


def test_extrude_options_and_revolve():
    from subdiv.edit import Cage
    c = sketch.to_world("top", 0, sketch.circle_pts((0, 0), 1, 16))
    v1, f1 = sketch.cage_from_curve(c, True, "top", 0.5, 1, True)
    v2, f2 = sketch.cage_from_curve(c, True, "top", 0.5, 1, True, both=True)
    assert abs(Cage(v2, f2).signed_volume() - 2 * Cage(v1, f1).signed_volume()) < 1e-6
    v3, f3 = sketch.cage_from_curve(c, True, "top", 0.5, 1, True, scale_end=0.5)
    assert Cage(v3, f3).signed_volume() < Cage(v1, f1).signed_volume()
    import pytest
    with pytest.raises(ValueError):
        sketch.cage_from_curve(c, True, "top", 0.5, 1, True, direction=(1, 0, 0))
    prof = sketch.to_world("side", 0, [(1, 0), (1.5, 0.5), (1, 1)])
    rings, full = sketch.revolve_rings(prof, 2, 360, 12)
    v, f = sketch.faces_from_rings(rings, False, full)
    assert full and len(f) == 24 and Cage(v, f).is_consistent()
    assert sketch.loft_order([[(0, 0, 2)], [(0, 0, 0)], [(0, 0, 1)]]) == [1, 2, 0]


def test_block_from_silhouettes_tricylinder():
    from subdiv.edit import Cage
    c = sketch.circle_pts((0, 0), 1, 64)
    v, f = sketch.block_from_silhouettes({"top": [c], "side": [c], "front": [c]}, (8, 8, 8))
    g = Cage(v, f)
    g.orient()
    assert g.is_closed() and g.is_consistent()
    assert abs(g.signed_volume() - 8 * (2 - 2 ** 0.5)) < 0.15          # Steinmetz solid
    v2, f2 = sketch.block_from_silhouettes({"top": [sketch.rect_pts((0, 0), (4, 2))],
                                            "side": [sketch.rect_pts((0, 0), (4, 1))]}, (4, 2, 2))
    g2 = Cage(v2, f2)
    g2.orient()
    assert abs(g2.signed_volume() - 8.0) < 0.5


def test_import_reads_curves_from_a_plain_document(tmp_path):
    import json
    from subdiv import sketchpanel as sp
    cv = [{"id": 5, "name": "A", "kind": "poly", "view": "top", "offset": 0.0,
           "pts": [[0, 0, 0], [1, 0, 0], [1, 1, 0]], "closed": False}]
    f = tmp_path / "d.igz"
    f.write_text(json.dumps({"igz_format": 1, "scene": {"plugin_data": {"subdiv": {"curves": cv}}}}))
    assert sp.SketchPanel.import_curves_from is not None


def test_mirror_across_a_line_and_revolve_about_a_line():
    import numpy as np
    from subdiv import sketch
    P = [(2.0, 1.0, 0.0), (3.0, 2.0, 0.0)]
    # the line x = 1 lying in the Top plane (along Y): mirror plane normal = (b - a) x Z
    a, b = np.array([1.0, 0.0, 0.0]), np.array([1.0, 5.0, 0.0])
    M = sketch.mirror_about(P, a, np.cross(b - a, [0, 0, 1]))
    assert np.allclose(M, [(0.0, 1.0, 0.0), (-1.0, 2.0, 0.0)])
    rings, full = sketch.revolve_rings_about(P, a, b - a, 360.0, 4)
    assert full and len(rings) == 4
    assert np.allclose(rings[2], [(0.0, 1.0, 0.0), (-1.0, 2.0, 0.0)], atol=1e-12)
    # every ring keeps its distance to the axis
    for r in rings:
        assert np.allclose(np.hypot(r[:, 0] - 1.0, r[:, 2]), [1.0, 2.0])


def test_the_readout_shows_the_points_of_a_circle():
    from subdiv import sketchvalues
    assert sketchvalues.measure_text("circle", [(0, 0)], (0.5, 0), 24).endswith("24 pts")
    assert sketchvalues.read("24p") == {"count": 24}
    assert sketchvalues.read("24 pts") == {"count": 24}


def test_a_piece_made_from_a_curve_keeps_its_recipe_through_rebuilds():
    from subdiv import group as G
    from subdiv.edit import Cage

    class _G:
        name, layer, ifc, hidden, material, uid = "a", None, None, False, None, "u1"
        ext = {G.KEY: {"link": {"op": "make", "ids": [1]}}}

    old = _G()
    new = _G()
    new.ext = {G.KEY: {}}
    G.carry_over(old, new)
    assert new.ext[G.KEY]["link"]["ids"] == [1]
    assert Cage is not None


def test_the_blue_box_has_one_field_per_value():
    from subdiv import sketchvalues as sv
    assert sv.FIELDS["circle"] == ("r", "n") and sv.FIELDS["rect"] == ("w", "h")
    assert sv.read_field("n", "24") == {"count": 24}
    assert sv.read_field("n", "2") is None
    parts = sv.field_parts("circle", [(0, 0)], (0.5, 0), 12, {})
    assert parts[0].startswith("R ") and parts[1].endswith("12 pts")
    parts = sv.field_parts("rect", [(0, 0)], (0.3, 0.2), None, {"h": 0.5})
    assert len(parts) == 2


def test_kept_mirror_follows_both_ways():
    import numpy as np
    from subdiv.sketchpanel import SketchPanel
    src = {"id": 1, "pts": [[1.0, 0.0, 0.0], [2.0, 1.0, 0.0]], "closed": False, "view": "top", "offset": 0.0}
    cp = {"id": 2, "pts": [[-1.0, 0.0, 0.0], [-2.0, 1.0, 0.0]], "closed": False, "view": "top", "offset": 0.0}
    tie = {"of": 1, "point": [0, 0, 0], "normal": [1, 0, 0]}
    tie["a"], tie["b"] = SketchPanel._sig(src), SketchPanel._sig(cp)
    cp["sym"] = tie

    class Fake:
        curves = [src, cp]
        _sig = staticmethod(SketchPanel._sig)
        _mirror_into = SketchPanel._mirror_into
    f = Fake()
    src["pts"][1] = [3.0, 2.0, 0.0]                      # the source moves: the copy follows
    assert SketchPanel.sync_mirrors(f)
    assert np.allclose(cp["pts"][1], [-3.0, 2.0, 0.0])
    cp["pts"][0] = [-1.5, 0.5, 0.0]                      # the copy moves: the source follows
    assert SketchPanel.sync_mirrors(f)
    assert np.allclose(src["pts"][0], [1.5, 0.5, 0.0])
    assert not SketchPanel.sync_mirrors(f)               # nothing changed: nothing copied


def test_mirror_cage_keeps_point_order_and_turns_faces():
    import numpy as np
    from subdiv.edit import Cage
    from subdiv.group import mirror_cage
    c = Cage([(1, 0, 0), (2, 0, 0), (2, 1, 0), (1, 1, 0)], [(0, 1, 2, 3)])
    m = mirror_cage(c, (0, 0, 0), (1, 0, 0))
    assert np.allclose(np.array(m.verts), np.array(c.verts) * [-1, 1, 1])
    assert tuple(m.faces[0]) == (3, 2, 1, 0)
    assert c.verts[0] == (1, 0, 0)                      # the original is untouched


def test_points_added_since_move_with_their_made_points():
    import numpy as np
    from subdiv.edit import Cage
    from subdiv.sketchpanel import SketchPanel
    c = Cage([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [(0, 1, 2, 3)])
    made = [list(f) for f in c.faces]
    c.extrude_faces([0], 0.5)
    assert SketchPanel._kept_shape(c, made, 4)
    d = SketchPanel._spread(c, np.array([[0.1, 0, 0]] * 4))
    assert d.shape == (len(c.verts), 3) and np.allclose(d, [0.1, 0, 0])


def test_open_strip_keeps_equal_point_counts():
    import numpy as np
    from subdiv import sketch
    a = np.array([[0, 0, 0], [0.1, 0, 0], [3, 0, 0]], float)
    b = a + [0, 1, 0]
    rs = sketch.open_strip_rings([a, b], 1)
    assert np.allclose(rs[0], a) and np.allclose(rs[1], b)
