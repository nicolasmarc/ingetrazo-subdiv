"""The value tag of a drag: reading and writing distances and angles in the document's units."""
import math
from types import SimpleNamespace

import pytest

units = pytest.importorskip("core.units")

from subdiv import valuetag


@pytest.fixture
def doc():
    scene = SimpleNamespace(units=None)
    units.bind_scene(scene)

    def use(length, precision=2):
        units.apply_units(scene, {"length": length, "precision": precision})
    yield use
    units.bind_scene(None)


def test_mm_document(doc):
    doc("mm")
    assert valuetag.parse("length", "200") == pytest.approx(0.2)
    assert valuetag.parse("length", "-12,5") == pytest.approx(-0.0125)
    assert valuetag.parse("length", "3cm") == pytest.approx(0.03)
    assert "200" in valuetag.format_length(0.2) and "mm" in valuetag.format_length(0.2)
    assert valuetag.format_length(-0.05).startswith("-")
    assert valuetag.parse("length", valuetag.edit_text("length", 0.2)) == pytest.approx(0.2)


def test_metre_and_feet_documents(doc):
    doc("m")
    assert valuetag.parse("length", "2") == pytest.approx(2.0)
    doc("ft-in", 2)
    assert valuetag.parse("length", "1'6\"") == pytest.approx(0.4572)
    back = valuetag.parse("length", valuetag.edit_text("length", 0.4572))
    assert back == pytest.approx(0.4572, abs=1e-3)
    doc("in")
    assert valuetag.parse("length", "10") == pytest.approx(0.254)


def test_angles_are_degrees(doc):
    doc("mm")                                # a mm document must not shrink an angle
    assert valuetag.parse("angle", "45") == pytest.approx(math.radians(45))
    assert valuetag.parse("angle", "-90") == pytest.approx(-math.pi / 2)
    assert "45" in valuetag.format_angle(math.radians(45))
    assert valuetag.parse("angle", valuetag.edit_text("angle", math.radians(30))) == \
        pytest.approx(math.radians(30))


def test_unreadable(doc):
    doc("mm")
    assert valuetag.parse("length", "") is None
    assert valuetag.parse("length", "abc") is None
    assert set("0123456789-.=") <= valuetag.START_CHARS
