# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""A large piece shown as tiles: a part of the surface smoothed on its own is the same
surface, and an edit rebuilds only what it reaches."""
import random

from subdiv import group as G
from subdiv import ops
from subdiv import tiles
from subdiv.edit import Cage


def _body(n=3, seed=4):
    c = Cage.box((2.0, 1.0, 1.0))
    for _ in range(n):
        d = c.smooth_detailed(1)
        c = Cage(d.verts, d.faces)
    rnd = random.Random(seed)
    c.verts = [tuple(x + rnd.uniform(-0.02, 0.02) for x in v) for v in c.verts]
    a, b = c.faces[7][0], c.faces[7][1]
    c.creases[(min(a, b), max(a, b))] = 2.0
    return c


def _patch(cage, levels, only):
    region = G.local_region(cage, only)
    src = cage.extract(region) if region else cage
    det = src.smooth_detailed(levels, line_level=0)
    out = {}
    for f, s in zip(det.faces, det.source):
        s = region[s] if region else s
        if s in only:
            out.setdefault(s, []).append(sorted(tuple(round(x, 9) for x in det.verts[k]) for k in f))
    return {k: sorted(v) for k, v in out.items()}


def test_a_part_smoothed_alone_is_the_same_surface():
    cage = _body()
    only = {3, 4, 5, 7, 50, 51}
    for levels in (1, 2, 3):
        assert G.local_region(cage, only) is not None
        whole = {k: v for k, v in _patch_whole(cage, levels).items() if k in only}
        assert _patch(cage, levels, only) == whole


def _patch_whole(cage, levels):
    det = cage.smooth_detailed(levels, line_level=0)
    out = {}
    for f, s in zip(det.faces, det.source):
        out.setdefault(s, []).append(sorted(tuple(round(x, 9) for x in det.verts[k]) for k in f))
    return {k: sorted(v) for k, v in out.items()}


def test_chunks_cover_every_face_once():
    cage = _body()
    blocks = tiles.chunk(cage, range(len(cage.faces)), 40)
    assert all(len(b) <= 40 for b in blocks)
    assert sorted(f for b in blocks for f in b) == list(range(len(cage.faces)))


def test_first_edit_cuts_then_edits_rebuild_little():
    cage = _body()
    size = 40
    new = cage.copy()
    ops.apply_tool(new, "grow_face", ("f", 10), 0.05, "auto", None)
    own, kept, dropped, fresh = tiles.plan(cage, new, None, {}, size)
    assert tiles.check(new, own, kept, fresh) and not kept and len(fresh) > 3
    parts = {f"t{i}": b for i, b in enumerate(fresh)}
    # a second extrusion next to the first: only our part, or a tile or two
    new2 = new.copy()
    ops.apply_tool(new2, "grow_face", ("f", len(new.faces) - 1), 0.05, "auto", None)
    own2, kept2, dropped2, fresh2 = tiles.plan(new, new2, own, parts, size)
    assert tiles.check(new2, own2, kept2, fresh2)
    assert len(dropped2) <= 2 and len(kept2) >= len(parts) - 2
    # a point moved far away: its tile(s) only
    new3 = new2.copy()
    far = max(range(len(new3.verts)), key=lambda v: -new3.verts[v][0])
    new3.verts[far] = tuple(x + 0.01 for x in new3.verts[far])
    parts2 = dict(kept2)
    parts2.update({f"u{i}": b for i, b in enumerate(fresh2)})
    own3, kept3, dropped3, fresh3 = tiles.plan(new2, new3, own2, parts2, size)
    assert tiles.check(new3, own3, kept3, fresh3)
    assert 1 <= len(dropped3) <= 4 and len(kept3) >= len(parts2) - 4


def test_a_deleted_face_drops_its_tile_and_keeps_the_count_right():
    cage = _body()
    own, kept, dropped, fresh = tiles.plan(cage, cage.copy(), None, {}, 40)
    parts = {f"t{i}": b for i, b in enumerate(fresh)}
    victim = parts["t3"][0]
    new = cage.copy()
    del new.faces[victim]
    del new.colors[victim]
    own2, kept2, dropped2, fresh2 = tiles.plan(cage, new, own, parts, 40)
    assert "t3" in dropped2 and tiles.check(new, own2, kept2, fresh2)
