"""Pieces built from sketch curves face outwards, whichever way the profile runs."""
import numpy as np
import pytest

pytest.importorskip("PySide6")

from subdiv.edit import Cage
from subdiv import modeling
from subdiv.sketchpanel import SketchPanel


@pytest.mark.parametrize("caps", [True, False])
@pytest.mark.parametrize("turn", [1, -1])
def test_sweep_faces_outwards(caps, turn):
    cage = Cage()
    th = np.linspace(0, 2 * np.pi, 8, endpoint=False)
    prof = [(0.0, 0.1 * np.cos(t), 0.1 * turn * np.sin(t)) for t in th]
    path = [(x + 5, 0.3 * np.sin(x * 3) + 3, 0.0) for x in np.linspace(0, 2, 8)]
    pid = [cage._new_vert(p) for p in prof]
    qid = [cage._new_vert(p) for p in path]
    modeling.sweep(cage, pid, qid, False, caps)
    cage.prune()
    SketchPanel._outward(cage)
    if caps:
        assert cage.signed_volume() > 0
    else:                                      # an open tube: inside out shows dark
        V = np.asarray(cage.verts, float)
        axis_pt = np.asarray(path, float)
        out = 0.0
        for fi in range(len(cage.faces)):
            c = np.asarray(cage.face_centroid(fi))
            near = axis_pt[np.argmin(np.linalg.norm(axis_pt - c, axis=1))]
            out += float(np.asarray(cage.face_normal(fi)) @ (c - near))
        assert out > 0


def test_flat_strip_is_left_alone():
    for f in [(0, 1, 2, 3), (3, 2, 1, 0)]:
        c = Cage([(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)], [f])
        SketchPanel._outward(c)
        assert c.faces == [f]
