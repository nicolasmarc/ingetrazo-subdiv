import struct

import numpy as np

from subdiv import meshio

CUBE_OBJ = """# cube
o box
v 0 0 0
v 1 0 0
v 1 1 0
v 0 1 0
v 0 0 1
v 1 0 1
v 1 1 1
v 0 1 1
f 1 4 3 2
f 5 6 7 8
f 1 2 6 5
f 2 3 7 6
f 3 4 8 7
f 4 1 5 8
"""


def test_obj_keeps_quads_and_negative_indices(tmp_path):
    p = tmp_path / "c.obj"
    p.write_text(CUBE_OBJ + "o tri\nf -3 -2 -1\n")
    m = meshio.read(p)
    assert len(m.faces) == 7 and sum(len(f) == 4 for f in m.faces) == 6
    assert [n for n, _ in m.parts] == ["box", "tri"]


def test_unit_up_turn_and_placement():
    v = np.array([[0, 0, 0], [1000, 0, 0], [1000, 500, 2000]], dtype=float)
    w = meshio.place(v, unit="mm", up="y", placement="ground")
    assert abs(w[:, 2].min()) < 1e-12                       # on the ground
    assert np.allclose((w[:, 0].min() + w[:, 0].max()) / 2, 0)
    assert np.isclose(np.ptp(w[:, 2]), 0.5)                 # file Y (500 mm) is now height
    w2 = meshio.place(np.array([[1.0, 0, 0]]), turn=90)
    assert np.allclose(w2, [[0, 1, 0]])
    assert meshio.guess_unit(v) == "mm" and meshio.guess_unit(v / 1000) == "m"


def test_cage_from_cube_is_closed_and_weld_joins_points(tmp_path):
    p = tmp_path / "c.obj"
    p.write_text(CUBE_OBJ)
    m = meshio.read(p)
    (name, cage), = meshio.to_cages(m, meshio.place(m.verts))
    assert cage.is_closed() and cage.euler() == 2 and len(cage.faces) == 6
    # the same cube with every face carrying its own copies of the points
    lines = ["o soup"]
    f = []
    for face in m.faces:
        base = len(lines) - 1
        for i in face:
            lines.append("v %f %f %f" % tuple(m.verts[i]))
        f.append("f " + " ".join(str(base + k) for k in range(1, len(face) + 1)))
    q = tmp_path / "s.obj"
    q.write_text("\n".join(lines[:1] + lines[1:] + f))
    m2 = meshio.read(q)
    (_n, c2), = meshio.to_cages(m2, meshio.place(m2.verts))
    assert len(c2.verts) == 8 and c2.is_closed()


def test_split_by_object(tmp_path):
    p = tmp_path / "c.obj"
    p.write_text(CUBE_OBJ + "o other\nv 5 5 5\nv 6 5 5\nv 6 6 5\nf 9 10 11\n")
    m = meshio.read(p)
    out = meshio.to_cages(m, meshio.place(m.verts), split=True)
    assert [n for n, _ in out] == ["box", "other"] and len(out[1][1].faces) == 1


def test_ply_ascii_and_binary_and_off(tmp_path):
    verts = [(0, 0, 0), (1, 0, 0), (1, 1, 0), (0, 1, 0)]
    a = tmp_path / "a.ply"
    meshio.write_ply(a, verts, [(0, 1, 2, 3)])
    ma = meshio.read(a)
    assert len(ma.faces) == 1 and np.allclose(ma.verts, verts)
    head = b"ply\nformat binary_little_endian 1.0\nelement vertex 4\nproperty float x\n" \
           b"property float y\nproperty float z\nelement face 1\n" \
           b"property list uchar int vertex_indices\nend_header\n"
    body = b"".join(struct.pack("<fff", *v) for v in verts) + struct.pack("<B4i", 4, 0, 1, 2, 3)
    b = tmp_path / "b.ply"
    b.write_bytes(head + body)
    assert meshio.read(b).faces == [(0, 1, 2, 3)]
    o = tmp_path / "o.off"
    o.write_text("OFF\n4 1 0\n0 0 0\n1 0 0\n1 1 0\n0 1 0\n4 0 1 2 3\n")
    assert meshio.read(o).faces == [(0, 1, 2, 3)]


def test_obj_round_trip(tmp_path):
    p = tmp_path / "c.obj"
    p.write_text(CUBE_OBJ)
    m = meshio.read(p)
    q = tmp_path / "out.obj"
    meshio.write_obj(q, m.verts, m.faces, unit="mm")
    m2 = meshio.read(q)
    assert np.allclose(m2.verts, m.verts * 1000) and m2.faces == m.faces


def test_ray_triangles_and_segment_distance():
    from subdiv import movepanel as mp
    tris = np.array([[[0, 0, 0], [1, 0, 0], [0, 1, 0]], [[0, 0, 1], [1, 0, 1], [0, 1, 1]]], float)
    t, i = mp.ray_triangles(np.array([0.2, 0.2, 5.0]), np.array([0, 0, -1.0]), tris)
    assert i == 1 and abs(t - 4.0) < 1e-9
    assert mp.ray_triangles(np.array([2.0, 2.0, 5.0]), np.array([0, 0, -1.0]), tris) is None
    d, tt = mp.nearest_on_segments(5.0, 3.0, np.array([0.0]), np.array([0.0]),
                                   np.array([10.0]), np.array([0.0]))
    assert abs(d[0] - 3.0) < 1e-9 and abs(tt[0] - 0.5) < 1e-9
