"""Isolate a zone of a large cage, work on it alone, then sew it back.

A whole body is ten thousand faces or more: every rebuild of its surface takes seconds.
Isolating the hand (or the head) makes it a piece of its own, a few hundred faces: edits
rebuild only that. The rest stays as it was, untouched, beside it. «Sew back» merges the two
again: the points of the seam, which both pieces hold, are joined into one.

Pure Python (no Qt): the panel calls these and builds the groups.
"""
from __future__ import annotations

import numpy as np

from .edit import Cage, ekey

KEY = "isolated"          # in the zone's SubD data: {"rest": uid of the rest, "seam": n}
SEAM_TOL = 1e-6           # metres: the seam points are the same points, copied exactly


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


def grow(cage: Cage, faces, rings: int = 1) -> set:
    """``faces`` and the faces touching them, ``rings`` times: the seam then lies a little
    away from where you work."""
    faces = set(faces)
    around = {}
    for fi, f in enumerate(cage.faces):
        for v in f:
            around.setdefault(v, []).append(fi)
    for _ in range(max(0, int(rings))):
        verts = {v for fi in faces for v in cage.faces[fi]}
        faces |= {fi for v in verts for fi in around.get(v, ())}
    return faces


def border_verts(cage: Cage) -> list:
    """Points on open edges (edges with one face)."""
    out = set()
    for (a, b), fl in cage.edge_faces().items():
        if len(fl) == 1:
            out.add(a)
            out.add(b)
    return sorted(out)


def split(cage: Cage, faces) -> tuple[Cage, Cage, int]:
    """``(zone, rest, seam points)``: the faces to work on, the others, and how many
    points they share."""
    faces = set(int(f) for f in faces)
    others = [i for i in range(len(cage.faces)) if i not in faces]
    if not faces or not others:
        raise ValueError("nothing to isolate")
    used_in = {v for fi in faces for v in cage.faces[fi]}
    used_out = {v for fi in others for v in cage.faces[fi]}
    return cage.extract(sorted(faces)), cage.extract(others), len(used_in & used_out)


def sew(rest: Cage, zone: Cage, tol: float = SEAM_TOL) -> tuple[Cage, int]:
    """One cage again: ``zone`` appended to ``rest`` and its seam points joined onto the
    rest's (the ones at the same place on both open borders). Returns ``(cage, joined)``."""
    out = rest.copy()
    v0, _f0 = out.merge(zone)
    rb = border_verts(rest)
    zb = [v + v0 for v in border_verts(zone)]
    remap = {}
    if rb and zb:
        R = np.asarray([out.verts[v] for v in rb], dtype=float)
        for v in zb:
            d = np.linalg.norm(R - np.asarray(out.verts[v], dtype=float), axis=1)
            k = int(np.argmin(d))
            if d[k] <= tol:
                remap[v] = rb[k]
    if remap:
        out.faces = [tuple(remap.get(v, v) for v in f) for f in out.faces]
        creases = {}
        for (a, b), s in out.creases.items():
            a, b = remap.get(a, a), remap.get(b, b)
            if a != b:
                k = ekey(a, b)
                creases[k] = max(s, creases.get(k, 0.0))
        out.creases = creases
        vc = {}
        for v, s in out.vcreases.items():
            v = remap.get(v, v)
            vc[v] = max(s, vc.get(v, 0.0))
        out.vcreases = vc
        out.prune()
    if not out.is_consistent():
        out.orient()
    return out, len(remap)
