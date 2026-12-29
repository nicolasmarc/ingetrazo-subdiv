"""Values typed while sketching: lengths, two sizes, sides."""
import math
from types import SimpleNamespace

import pytest

units = pytest.importorskip("core.units")

from subdiv import sketchvalues as sv


@pytest.fixture
def doc():
    scene = SimpleNamespace(units=None)
    units.bind_scene(scene)

    def use(length, precision=1):
        units.apply_units(scene, {"length": length, "precision": precision})
    yield use
    units.bind_scene(None)


def test_lengths_sizes_and_sides(doc):
    doc("mm")
    assert sv.read("600") == {"sizes": [pytest.approx(0.6)]}
    r = sv.read("600;400")
    assert r["sizes"] == [pytest.approx(0.6), pytest.approx(0.4)]
    assert sv.read("600 x 400")["sizes"][1] == pytest.approx(0.4)
    assert sv.read("60cm")["sizes"][0] == pytest.approx(0.6)
    for text in ("8s", "8 S", "8c", "8 côtés", "8 cotes", "8 sides", "8 lados", "8seg"):
        assert sv.read(text) == {"count": 8}, text
    assert sv.read("2s") is None                       # a polygon needs 3 sides at least
    assert sv.read("") is None and sv.read("abc") is None and sv.read("1;2;3") is None


def test_feet_and_inches_document(doc):
    doc("ft-in")
    assert sv.read("2'")["sizes"][0] == pytest.approx(0.6096)
    r = sv.read("1'6\";10\"")
    assert r["sizes"] == [pytest.approx(0.4572), pytest.approx(0.254)]


def test_points_from_values():
    assert sv.point_at((0, 0), (3, 4), 10) == pytest.approx((6, 8))
    assert sv.point_at((1, 1), (1, 1), 2) == pytest.approx((3, 1))      # no direction: +u
    assert sv.corner_at((0, 0), (5, 5), 2, 1) == pytest.approx((2, 1))
    assert sv.corner_at((0, 0), (-5, -5), 2, 1) == pytest.approx((-2, -1))
    assert sv.corner_at((0, 0), None, 2, 1) == pytest.approx((2, 1))


def test_readout(doc):
    doc("mm")
    T = lambda s, **k: s.format(**k)
    assert sv.measure_text("poly", [(0, 0)], (0.3, 0.4), None, T) == "500.0 mm"
    assert "×" in sv.measure_text("rect", [(0, 0)], (0.6, -0.4), None, T)
    t = sv.measure_text("polygon", [(0, 0)], (0.5, 0), 6, T)
    assert t.startswith("R 500") and "6 sides" in t
    assert sv.measure_text("polygon", [], None, 6, T) == "6 sides"
    assert sv.measure_text("arc3", [(0, 0)], (1, 1), None, T) == ""
    assert math.isclose(0.5, math.dist((0, 0), (0.3, 0.4)))
