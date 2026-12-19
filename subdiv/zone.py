"""Work zone: edit a part of a large piece without detaching it.

The piece stays one SubD piece (one cage). Only its display is cut in two while the zone
lasts: the surface of the zone (the faces you work on and two rings of faces around them,
whose smooth shape a change in the zone can reach) and the surface of the rest, left as it
is. Both come from the whole cage, so they meet exactly. An edit rebuilds only the zone's
surface — unless it reaches further (a loop cut round the body, a mirrored move): then the
rest is rebuilt too, once.

Pure Python (no Qt).
"""
from __future__ import annotations

from .edit import Cage, ekey

RINGS = 2          # a cage point moves the smooth surface up to two rings of faces away


def _around(cage: Cage) -> dict:
    out: dict = {}
    for fi, f in enumerate(cage.faces):
        for v in f:
            out.setdefault(v, []).append(fi)
    return out


def faces_of(cage: Cage, sels) -> set:
    """The cage faces a selection names: faces, faces along edges, faces around points."""
    out = set()
    ef = None
    around = None
    for it in sels or ():
        if not it:
            continue
        if it[0] == "f":
            out.add(int(it[1]))
        elif it[0] == "e":
            ef = ef or cage.edge_faces()
            out.update(ef.get(ekey(it[1], it[2]), ()))
        elif it[0] == "v":
            if around is None:
                around = {}
                for fi, f in enumerate(cage.faces):
                    for v in f:
                        around.setdefault(v, []).append(fi)
            out.update(around.get(int(it[1]), ()))
    return out


def grow(cage: Cage, faces, rings: int = RINGS, around=None) -> set:
    """``faces`` and the faces sharing a point with them, ``rings`` times."""
    faces = set(faces)
    if rings <= 0:
        return faces
    around = around if around is not None else _around(cage)
    for _ in range(rings):
        verts = {v for fi in faces for v in cage.faces[fi]}
        faces |= {fi for v in verts for fi in around.get(v, ())}
    return faces


def start(cage: Cage, picked) -> tuple[set, set]:
    """``(edit, show)``: the faces you may change, and the faces whose surface the zone
    shows (``edit`` and two rings around)."""
    edit = {int(f) for f in picked if 0 <= int(f) < len(cage.faces)}
    if not edit:
        raise ValueError("no faces")
    show = grow(cage, edit)
    if len(show) >= len(cage.faces):
        raise ValueError("the whole piece")
    return edit, show


def zone_verts(cage: Cage, edit) -> set:
    return {v for fi in edit for v in cage.faces[fi]}


def _incident(cage: Cage) -> dict:
    """point -> the faces around it, as their point tuples (order-free)."""
    out: dict = {}
    for f in cage.faces:
        key = tuple(f)
        for v in f:
            out.setdefault(v, set()).add(key)
    return out


def changed_points(old: Cage, new: Cage) -> set:
    """Points whose place, faces around, or sharpness changed (new points included)."""
    out = set(range(len(old.verts), len(new.verts)))
    n = min(len(old.verts), len(new.verts))
    try:
        import numpy as np
        A = np.asarray(old.verts[:n], dtype=float).reshape(-1, 3)
        B = np.asarray(new.verts[:n], dtype=float).reshape(-1, 3)
        out.update(np.nonzero((A != B).any(axis=1))[0].tolist())
    except Exception:                                        # noqa: BLE001
        for v in range(n):
            if tuple(old.verts[v]) != tuple(new.verts[v]):
                out.add(v)
    same = len(old.faces) == len(new.faces) and all(
        tuple(f) == tuple(g) for f, g in zip(old.faces, new.faces))
    if not same:
        a, b = _incident(old), _incident(new)
        for v in set(a) | set(b):
            if a.get(v) != b.get(v):
                out.add(v)
    for e in set(old.creases) | set(new.creases):
        if old.creases.get(e, 0.0) != new.creases.get(e, 0.0):
            out.update(e)
    for v in set(old.vcreases) | set(new.vcreases):
        if old.vcreases.get(v, 0.0) != new.vcreases.get(v, 0.0):
            out.add(v)
    return out


def update(old: Cage, new: Cage, edit, show) -> tuple[set, set, bool]:
    """After an edit: ``(edit, show, rest_kept)`` for the new cage. ``rest_kept`` is False
    when the change reaches the surface of the rest (it must be rebuilt too); ``show``
    is then the new zone with its two rings."""
    show = set(show)
    rest_old = [tuple(old.faces[i]) for i in range(len(old.faces)) if i not in show]
    index = {tuple(f): i for i, f in enumerate(new.faces)}
    old_tuples = {tuple(f) for f in old.faces}
    edit_new = {index[tuple(old.faces[i])] for i in edit if tuple(old.faces[i]) in index}
    edit_new |= {i for i, f in enumerate(new.faces) if tuple(f) not in old_tuples}
    rest_new = [index.get(t) for t in rest_old]
    kept = all(i is not None for i in rest_new)
    if kept:
        rest_set = set(rest_new)
        around = _around(new)
        ring1 = {fi for v in changed_points(old, new) for fi in around.get(v, ())}
        near = {v for fi in ring1 for v in new.faces[fi]}
        reach = {fi for v in near for fi in around.get(v, ())}
        kept = not (reach & rest_set)
    if kept:
        show_new = set(range(len(new.faces))) - set(rest_new)
    else:
        show_new = grow(new, edit_new) if edit_new else set(range(len(new.faces)))
    return edit_new, show_new, kept


def zone_sets(cage: Cage, edit) -> tuple[set, set, set]:
    """The zone's faces, points and edges."""
    edit = set(edit)
    verts, edges = set(), set()
    for fi in edit:
        f = cage.faces[fi]
        verts.update(f)
        for i in range(len(f)):
            edges.add(ekey(f[i], f[(i + 1) % len(f)]))
    return edit, verts, edges


def keep_in_zone(items, sets) -> list:
    """Only the picked items that belong to the zone (``sets`` from :func:`zone_sets`)."""
    faces, verts, edges = sets
    out = []
    for it in items or ():
        if not it:
            continue
        if (it[0] == "f" and it[1] in faces) or (it[0] == "v" and it[1] in verts) or (
                it[0] == "e" and ekey(it[1], it[2]) in edges):
            out.append(it)
    return out
