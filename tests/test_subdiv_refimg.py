import numpy as np
from subdiv import refimg


def _ref(view, **kw):
    r = refimg.new_reference("t", view, "", 400, 100, 4.0)
    r.update(kw)
    return r


def test_side_view_stands_in_the_x_z_plane():
    c = refimg.corners(_ref("side", u=-2.0, v=0.5, depth=0.3))
    assert np.allclose(c[0], (-2.0, 0.3, 1.5))       # top-left: height = width * h / w = 1.0
    assert np.allclose(c[2], (2.0, 0.3, 0.5))        # bottom-right


def test_top_view_lies_in_the_x_y_plane():
    c = refimg.corners(_ref("top", u=-2.0, v=-0.5, depth=1.0))
    assert np.allclose(c[:, 2], 1.0)
    assert np.allclose(c[0], (-2.0, 0.5, 1.0)) and np.allclose(c[2], (2.0, -0.5, 1.0))


def test_front_and_rear_face_opposite_ways():
    f = refimg.corners(_ref("front", u=-2.0))
    b = refimg.corners(_ref("back", u=-2.0))
    assert np.allclose(f[:, 0], 0.0) and np.allclose(b[:, 0], 0.0)
    assert np.allclose(f[0, 1], -2.0) and np.allclose(b[0, 1], 2.0)


def test_flip_mirrors_left_right():
    a = refimg.corners(_ref("side", u=-2.0))
    b = refimg.corners(_ref("side", u=-2.0, flip=True))
    assert np.allclose(a[0, 0], b[1, 0]) and np.allclose(a[1, 0], b[0, 0])


def test_fit_to_length():
    r = _ref("side")
    refimg.fit_to_length(r, 4.7)
    assert abs(r["width"] - 4.7) < 1e-9
    refimg.fit_to_length(r, 1.0, "height")
    assert abs(r["width"] - 4.0) < 1e-9


def test_centering_a_plan_puts_its_middle_on_the_origin():
    r = _ref("top", u=3.0, v=3.0)
    c = refimg.corners(r)
    # simulate the panel's centring rule
    r["u"] = -r["width"] / 2.0
    r["v"] = -r["width"] * r["h"] / r["w"] / 2.0
    c = refimg.corners(r)
    assert np.allclose(c.mean(axis=0)[:2], (0.0, 0.0))


def test_snapping_lines_a_picture_up_with_another_one():
    top = _ref("top", u=-2.35, v=-1.0)           # x from -2.35 to 1.65, along the car
    side = _ref("side", u=-2.30, v=0.0)          # 0.05 m off in x
    dh, dv, guides = refimg.snap_offset(side, [top], 0.1)
    assert abs(dh - (-0.05)) < 1e-9 and (0, -2.35) in guides
    far = _ref("side", u=-1.0, v=0.0)
    assert refimg.snap_offset(far, [top], 0.01)[:2] == (0.0, 0.0)


def test_snapping_uses_the_origin_too():
    side = _ref("side", u=-2.04, v=0.0)          # its middle is 0.04 m from x = 0
    dh, dv, g = refimg.snap_offset(side, [], 0.1)
    assert abs(dh - 0.04) < 1e-9


def test_placing_a_plane_in_the_box_of_the_other_pictures():
    top = _ref("top", u=-2.35, v=-1.0)              # y from -1.0 to 0.0 + ... (4.0 x 1.0)
    side = _ref("side", u=-2.0)
    lo = refimg.place_value(side, [top], "low")
    hi = refimg.place_value(side, [top], "high")
    mid = refimg.place_value(side, [top], "mid")
    assert abs(lo - (-1.0)) < 1e-9 and abs(hi - 0.0) < 1e-9 and abs(mid - (-0.5)) < 1e-9
    assert refimg.place_value(side, [], "low") is None
