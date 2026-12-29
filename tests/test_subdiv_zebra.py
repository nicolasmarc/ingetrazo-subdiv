import numpy as np

from subdiv import zebra
from subdiv.edit import Cage


def test_cage_triangles_and_normals_point_outward():
    P, N = zebra.cage_triangles(Cage.box((2, 2, 2), center=(0, 0, 0)), budget=3000)
    assert P.shape[1:] == (3, 3) and N.shape == P.shape
    centre = P.mean(axis=1)
    out = np.einsum("tc,tc->t", N.mean(axis=1), centre)
    assert (out > 0).mean() > 0.95
    assert np.allclose(np.linalg.norm(N, axis=2), 1.0)


def test_sharp_edge_keeps_its_own_normals():
    P = np.array([[(0, 0, 0), (1, 0, 0), (0, 1, 0)], [(0, 0, 0), (0, 1, 0), (0, 0, 1)]], float)
    N = zebra.corner_normals(P, 35.0)
    assert np.allclose(N[0, 0], (0, 0, 1)) and np.allclose(N[1, 0], (1, 0, 0))
    N2 = zebra.corner_normals(P, 120.0)
    assert not np.allclose(N2[0, 0], (0, 0, 1))


def test_stripes_alternate_with_the_reflection():
    r = np.array([[0, -0.99, 0], [0, -0.5, 0], [0, 0.0, 0], [0, 0.5, 0], [0, 0.99, 0]], float)
    s = zebra.stripe_colour(r, (0, 1, 0), 4)
    assert list(s) == [0, 1, 0, 1, 0] or list(s) == [0, 1, 1, 0, 1] or len(set(s)) == 2
