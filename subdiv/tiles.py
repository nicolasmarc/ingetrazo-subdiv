# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""Tiles: a large SubD piece (a whole body) shown as several surfaces, so an edit rebuilds
only the part of the surface it reaches.

The piece stays one SubD piece with one cage. Its surface is cut into the piece's own
group, which shows the faces around the last edits (``own``), and plain groups, the tiles,
each showing a block of the other cage faces. All of them come from the whole cage, so
they meet exactly. A cage point changes the smooth surface up to two rings of faces away:
an edit rebuilds the piece's own group and only the tiles those rings reach.

Faces are numbered by the cage, and an edit may renumber them (an extrusion adds faces, a
deletion removes some): they are followed from one cage to the next by their points.

Pure Python (no Qt).
"""
from __future__ import annotations

from .edit import Cage
from .zone import changed_points, grow, _around

RINGS = 2


def follow(old: Cage, new: Cage, faces, index=None) -> tuple[list, bool]:
    """``faces`` (numbers in ``old``) as numbers in ``new``; False when one is gone."""
    if index is None:
        index = {tuple(f): i for i, f in enumerate(new.faces)}
    out, whole = [], True
    for i in faces:
        if not 0 <= int(i) < len(old.faces):
            whole = False
            continue
        j = index.get(tuple(old.faces[int(i)]))
        if j is None:
            whole = False
        else:
            out.append(j)
    return out, whole


def added(old: Cage, new: Cage) -> set:
    """Faces of ``new`` that ``old`` did not have."""
    known = {tuple(f) for f in old.faces}
    return {i for i, f in enumerate(new.faces) if tuple(f) not in known}


def reach(old: Cage, new: Cage, around=None) -> set:
    """Faces of ``new`` whose smooth surface the edit may have changed: the new faces and
    the faces within two rings of every changed point."""
    around = around if around is not None else _around(new)
    core = added(old, new)
    for v in changed_points(old, new):
        core.update(around.get(v, ()))
    return grow(new, core, RINGS - 1, around) if core else set()


def _centre(cage: Cage, fi: int):
    f = cage.faces[fi]
    n = float(len(f))
    return tuple(sum(cage.verts[v][k] for v in f) / n for k in range(3))


def chunk(cage: Cage, faces, size: int) -> list:
    """``faces`` cut into blocks of at most ``size`` faces lying together (each block is
    halved across its longest side until it is small enough)."""
    faces = sorted(set(faces))
    if not faces:
        return []
    size = max(1, int(size))
    pts = {fi: _centre(cage, fi) for fi in faces}
    out, todo = [], [faces]
    while todo:
        block = todo.pop()
        if len(block) <= size:
            out.append(sorted(block))
            continue
        lo = [min(pts[f][k] for f in block) for k in range(3)]
        hi = [max(pts[f][k] for f in block) for k in range(3)]
        k = max(range(3), key=lambda a: hi[a] - lo[a])
        block = sorted(block, key=lambda f: (pts[f][k], f))
        half = len(block) // 2
        todo += [block[:half], block[half:]]
    out.sort(key=lambda b: b[0])
    return out


def plan(old: Cage, new: Cage, own, tiles: dict, size: int):
    """What an edit rebuilds. ``own``: the faces the piece's group shows (numbers in
    ``old``; None = the piece is not cut yet, its group shows everything). ``tiles``:
    tile id -> its faces (numbers in ``old``).

    Returns ``(own_new, kept, dropped, fresh)``: the faces the piece's group shows now,
    the tiles kept as they are (id -> their faces, numbers in ``new``), the tile ids to
    rebuild or drop, and the new tiles to build (lists of faces). ``dropped`` and
    ``fresh`` both empty means only the piece's own group changes."""
    near = reach(old, new)
    if own is None:                                   # first edit: cut the whole piece
        own_new = set(near or ())
        rest = set(range(len(new.faces))) - own_new
        blocks = chunk(new, rest, size)
        if not own_new and blocks:
            own_new = set(blocks.pop(0))
        return own_new, {}, list(tiles), blocks
    same = len(old.faces) == len(new.faces) and all(
        tuple(f) == tuple(g) for f, g in zip(old.faces, new.faces))
    index = None if not same else {}
    if index is None:
        index = {tuple(f): i for i, f in enumerate(new.faces)}

    def _follow(faces):
        if same:
            return [int(i) for i in faces if 0 <= int(i) < len(new.faces)], True
        return follow(old, new, faces, index)
    own_map, _whole = _follow(own)
    pool = set(own_map) | (set() if same else added(old, new))
    kept, dropped = {}, []
    for tid, faces in tiles.items():
        now, whole = _follow(faces)
        if whole and not (set(now) & near):
            kept[tid] = now
        else:
            dropped.append(tid)
            pool.update(now)
    if not dropped and near <= pool and len(pool) <= 2 * size:
        return pool, kept, [], []                     # only the piece's own group
    own_new = near & pool if near else set()
    if not own_new:
        own_new = set(list(pool)[:1])
    rest = pool - own_new
    return own_new, kept, dropped, chunk(new, rest, size)


def check(new: Cage, own, kept: dict, fresh) -> bool:
    """Every face of ``new`` shown exactly once."""
    seen = list(own)
    for faces in kept.values():
        seen += list(faces)
    for faces in fresh:
        seen += list(faces)
    return sorted(seen) == list(range(len(new.faces)))
