"""Work zone: what an edit reaches, and when the rest must be rebuilt."""
from subdiv import zone
from subdiv.edit import Cage


def _sheet(n=12):
    verts = [(float(i), float(j), 0.0) for j in range(n + 1) for i in range(n + 1)]
    faces = []
    for j in range(n):
        for i in range(n):
            a = j * (n + 1) + i
            faces.append((a, a + 1, a + n + 2, a + n + 1))
    return Cage(verts, faces), n


def test_start_grows_two_rings():
    c, n = _sheet()
    edit, show = zone.start(c, [0])
    assert edit == {0} and len(show) == 9            # a corner face and 2 rings: 3 x 3


def test_moving_a_zone_point_keeps_the_rest():
    c, n = _sheet()
    mid = (n // 2) * n + n // 2
    edit, show = zone.start(c, [mid])
    new = c.copy()
    v = c.faces[mid][0]
    new.verts[v] = (new.verts[v][0], new.verts[v][1], 0.3)
    e2, s2, kept = zone.update(c, new, edit, show)
    assert kept and e2 == edit and s2 == show


def test_moving_a_far_point_rebuilds_the_rest():
    c, n = _sheet()
    edit, show = zone.start(c, [(n // 2) * n + n // 2])
    new = c.copy()
    new.verts[0] = (0.0, 0.0, 1.0)                       # a corner, far away (a mirror move)
    _e, _s, kept = zone.update(c, new, edit, show)
    assert not kept


def test_new_faces_in_the_zone_are_editable():
    c, n = _sheet()
    mid = (n // 2) * n + n // 2
    edit, show = zone.start(c, zone.grow(c, [mid], 1))
    new = c.copy()
    new.extrude_face(mid, 0.5)
    e2, s2, kept = zone.update(c, new, edit, show)
    assert kept
    assert len(e2) == len(edit) + 4 and all(i in s2 for i in e2)


def test_items_kept_in_the_zone():
    c, n = _sheet()
    edit, _show = zone.start(c, [0])
    sets = zone.zone_sets(c, edit)
    f = c.faces[0]
    far = c.faces[-1]
    items = [("f", 0), ("f", len(c.faces) - 1), ("v", f[2]), ("v", far[2]), ("e", f[0], f[1])]
    assert zone.keep_in_zone(items, sets) == [("f", 0), ("v", f[2]), ("e", f[0], f[1])]


def test_pull_points_along_their_normal():
    from subdiv import ops
    c = Cage.box((1.0, 1.0, 1.0))
    top = max(range(len(c.verts)), key=lambda i: c.verts[i][2] + c.verts[i][0] + c.verts[i][1])
    p0 = c.verts[top]
    ops.pull_points(c, [top], 0.1)
    d = [c.verts[top][k] - p0[k] for k in range(3)]
    assert abs(sum(x * x for x in d) ** 0.5 - 0.1) < 1e-9
    assert all(x > 0 for x in d)                       # a corner goes out diagonally
