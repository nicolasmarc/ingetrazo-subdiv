"""Isolate a zone, edit it alone, sew it back."""
import numpy as np

from subdiv import isolate
from subdiv.edit import Cage


def _ball():
    c = Cage.box((1.0, 1.0, 1.0))
    for _ in range(2):                                   # 6 -> 96 quads, closed
        v, f = c.smooth(1)
        c = Cage(v, f)
    return c


def _sorted_pts(c):
    return np.array(sorted(tuple(round(x, 9) for x in p) for p in c.verts))


def test_split_and_sew_back_gives_the_same_cage():
    c = _ball()
    zone_f = isolate.grow(c, {0}, 1)
    zone, rest, seam = isolate.split(c, zone_f)
    assert len(zone.faces) + len(rest.faces) == len(c.faces)
    assert seam > 0 and len(isolate.border_verts(zone)) == seam
    back, joined = isolate.sew(rest, zone)
    assert joined == seam
    assert len(back.faces) == len(c.faces) and len(back.verts) == len(c.verts)
    assert back.is_closed() and back.is_consistent()
    assert np.allclose(_sorted_pts(back), _sorted_pts(c))


def test_edits_in_the_zone_come_back_with_new_faces():
    c = _ball()
    zone, rest, seam = isolate.split(c, isolate.grow(c, {5}, 1))
    inner = [v for v in range(len(zone.verts)) if v not in set(isolate.border_verts(zone))]
    zone.move([inner[0]], (0.0, 0.0, 0.2))
    fi = next(i for i, f in enumerate(zone.faces) if not set(f) & set(isolate.border_verts(zone)))
    zone.extrude_face(fi, 0.1)                           # new faces in the zone
    back, joined = isolate.sew(rest, zone)
    assert joined == seam
    assert len(back.faces) == len(c.faces) + 4
    assert back.is_closed() and back.is_consistent()


def test_selection_to_faces():
    c = _ball()
    a, b = c.faces[3][0], c.faces[3][1]
    assert 3 in isolate.faces_of(c, [("e", a, b)])
    assert 3 in isolate.faces_of(c, [("v", a)])
    assert isolate.faces_of(c, [("f", 7)]) == {7}
