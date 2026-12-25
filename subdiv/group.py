# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""Keep a subdivision cage inside a group, and rebuild its surface from it.

A subdivision group is an ordinary IngeTrazo group whose mesh holds the
smoothed surface (triangles, so the viewport, picking and exports see plain
geometry) and whose ``ext["subdiv"]`` holds the control cage. Editing the cage
and calling :func:`build_group` again regenerates the surface; saving the
document saves both, with no change to the ``.igz`` format.

Nothing here imports Qt: the caller passes the ``Group``, ``Mesh`` and vector
classes in, so the logic is testable without a window.

Look of the surface (``lines``):
  "cage"  only the cage's own edges are drawn, as curved panel lines on the
          smooth skin (the default; reads like a hand-modelled SubD)
  "all"   every edge of the smoothed mesh (a wireframe of the result)
  "none"  no edge lines at all
Cage faces painted with :meth:`Cage.set_color` carry their colour onto the
surface.
"""
from __future__ import annotations

from .lang import T as _T

import math
from types import SimpleNamespace

from . import follow as subdiv_follow
from .edit import Cage, ekey

KEY = "subdiv"
KEPT_KEY = "subdiv_source"      # a finished group keeps its cage here (see make_kept / read_kept);
                                # the STEP export reads this very key (cage, ref, nverts, nfaces)
LINES = ("cage", "all", "none")


def _flat_loop(det, quads, tol):
    """If the output quads of one cage face lie in a single plane and form one
    simple patch, the loop of vertex indices around it (wound like the quads);
    otherwise None."""
    verts = det.verts
    f0 = det.faces[quads[0]]
    n = _newell3([verts[i] for i in f0])
    ln = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    if ln < 1e-18:
        return None
    n = (n[0] / ln, n[1] / ln, n[2] / ln)
    p0 = verts[f0[0]]
    for q in quads:
        for i in det.faces[q]:
            v = verts[i]
            if abs((v[0] - p0[0]) * n[0] + (v[1] - p0[1]) * n[1] + (v[2] - p0[2]) * n[2]) > tol:
                return None
    directed = set()
    for q in quads:
        f = det.faces[q]
        for i, a in enumerate(f):
            directed.add((a, f[(i + 1) % len(f)]))
    nxt = {}
    for (a, b) in directed:
        if (b, a) not in directed:
            if a in nxt:
                return None                              # the border pinches
            nxt[a] = b
    if not nxt:
        return None
    start = next(iter(nxt))
    loop, cur = [start], nxt[start]
    while cur != start:
        loop.append(cur)
        cur = nxt.get(cur)
        if cur is None or len(loop) > len(nxt):
            return None
    return loop if len(loop) == len(nxt) else None       # more than one border: a hole


def _newell3(pts):
    x = y = z = 0.0
    for i, p in enumerate(pts):
        q = pts[(i + 1) % len(pts)]
        x += (p[1] - q[1]) * (p[2] + q[2])
        y += (p[2] - q[2]) * (p[0] + q[0])
        z += (p[0] - q[0]) * (p[1] + q[1])
    return (x, y, z)


def _straight(a, p, b) -> bool:
    """Is ``p`` on the straight run from ``a`` to ``b`` (and between them)?"""
    u = (p[0] - a[0], p[1] - a[1], p[2] - a[2])
    w = (b[0] - p[0], b[1] - p[1], b[2] - p[2])
    lu = math.sqrt(u[0] ** 2 + u[1] ** 2 + u[2] ** 2)
    lw = math.sqrt(w[0] ** 2 + w[1] ** 2 + w[2] ** 2)
    if lu < 1e-18 or lw < 1e-18:
        return False
    cr = (u[1] * w[2] - u[2] * w[1], u[2] * w[0] - u[0] * w[2], u[0] * w[1] - u[1] * w[0])
    sin = math.sqrt(cr[0] ** 2 + cr[1] ** 2 + cr[2] ** 2) / (lu * lw)
    return sin < 1e-7 and (u[0] * w[0] + u[1] * w[1] + u[2] * w[2]) > 0


def _plane_of(det, loop):
    pts = [det.verts[i] for i in loop]
    n = _newell3(pts)
    ln = math.sqrt(n[0] * n[0] + n[1] * n[1] + n[2] * n[2])
    if ln < 1e-18:
        return None
    n = (n[0] / ln, n[1] / ln, n[2] / ln)
    return n, n[0] * pts[0][0] + n[1] * pts[0][1] + n[2] * pts[0][2]


def _flat_regions(det, colors=None) -> list:
    """``[(cage faces, loop)]`` for every flat patch of the smoothed surface.
    Neighbouring cage faces that lie in the same plane (a box face cut up with
    Divide, say) join into ONE patch, and the points that only sit on a
    straight run are left out (when no curved neighbour needs them), so a box
    face comes out as one clean polygon."""
    pts = det.verts
    if not pts:
        return []
    ext = max(max(p[k] for p in pts) - min(p[k] for p in pts) for k in range(3)) or 1.0
    tol = 1e-7 * ext
    by: dict = {}
    for qi, src in enumerate(det.source):
        by.setdefault(src, []).append(qi)
    loops, planes = {}, {}
    for src, qs in by.items():
        loop = _flat_loop(det, qs, tol)
        if loop:
            loops[src] = loop
            planes[src] = _plane_of(det, loop)
    # cage faces that touch along an edge of the output, in the same plane
    owner: dict = {}
    parent = {src: src for src in loops}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for qi, f in enumerate(det.faces):
        src = det.source[qi]
        if src not in loops:
            continue
        for i, a in enumerate(f):
            key = (a, f[(i + 1) % len(f)]) if a < f[(i + 1) % len(f)] else (f[(i + 1) % len(f)], a)
            o = owner.setdefault(key, src)
            if o == src or planes[o] is None or planes[src] is None:
                continue
            (n1, d1), (n2, d2) = planes[o], planes[src]
            same = n1[0] * n2[0] + n1[1] * n2[1] + n1[2] * n2[2] > 1.0 - 1e-9
            if same and abs(d1 - d2) < tol * 10 and (colors is None or colors[o] == colors[src]):
                parent[find(o)] = find(src)
    groups: dict = {}
    for src in loops:
        groups.setdefault(find(src), []).append(src)
    regions = []
    for srcs in groups.values():
        if len(srcs) > 1:
            loop = _flat_loop(det, [q for s_ in srcs for q in by[s_]], tol)
            if loop:
                regions.append((srcs, loop))
                continue
        regions.extend(([s_], loops[s_]) for s_ in srcs)
    curved = {i for qi, f in enumerate(det.faces) if det.source[qi] not in loops for i in f}
    straight: dict = {}
    for _, loop in regions:
        m = len(loop)
        for i, v in enumerate(loop):
            ok = _straight(pts[loop[i - 1]], pts[v], pts[loop[(i + 1) % m]])
            straight[v] = straight.get(v, True) and ok
    drop = {v for v, ok in straight.items() if ok and v not in curved}
    out = []
    for srcs, loop in regions:
        kept = [v for v in loop if v not in drop]
        out.append((srcs, kept if len(kept) >= 3 else loop))
    return out


def _wipe(mesh) -> None:
    """Empty a mesh again after a failed fast fill (it was new, so nothing is lost)."""
    for name in ("faces", "edges", "vertices"):
        seq = getattr(mesh, name, None)
        if hasattr(seq, "clear"):
            seq.clear()
    for name in ("_vertex_cells", "_cells", "_registry", "_grid"):
        reg = getattr(mesh, name, None)
        if hasattr(reg, "clear"):
            reg.clear()


def _fill_bulk(mesh, bulk, det, cage, regions, flat, quad_of, tri_of, poly_of) -> list:
    """The same faces as the one-by-one fill, made by the host's vectorised builder
    (welding, edges and faces in a few array passes): several times faster."""
    import numpy as np
    verts = np.asarray(det.verts, dtype=float).reshape(-1, 3)
    loops, attrs, kinds = [], [], []
    for srcs, loop in regions:
        color = cage.colors[srcs[0]]
        loops.append(tuple(loop))
        attrs.append({"color": tuple(color)} if color is not None else None)
        kinds.append((None, tuple(loop)))
    for qi, f in enumerate(det.faces):
        if det.source[qi] in flat:
            continue
        color = cage.colors[det.source[qi]]
        for i in range(1, len(f) - 1):
            tri = (f[0], f[i], f[i + 1])
            loops.append(tri)
            attrs.append({"color": tuple(color)} if color is not None else None)
            kinds.append((qi, tri))
    if not loops:
        return []
    sizes = np.fromiter((len(l) for l in loops), dtype=np.int64, count=len(loops))
    idx = np.fromiter((k for l in loops for k in l), dtype=np.int64, count=int(sizes.sum()))
    faces = bulk(verts[idx], sizes, np.ones(len(loops), dtype=np.int64), attrs)
    if len(faces) != len(loops):
        raise RuntimeError("bulk fill returned another number of faces")
    for face, (qi, ids) in zip(faces, kinds):
        if qi is None:
            poly_of[face] = ids
        else:
            quad_of[face], tri_of[face] = qi, ids
    return list(faces)


LOCAL_SHARE = 0.6     # a part smaller than this share of the cage is smoothed on its own
_AROUND = None        # (cage, face count, faces around each point): the tiles of one edit


def local_region(cage: Cage, only):
    """The cage faces to smooth for the surface of ``only``: ``only`` and two rings of
    faces around it (the smooth surface of a face depends on the points around it, so
    the outer ring's open border cannot reach it), or None for the whole cage."""
    if only is None or len(only) >= LOCAL_SHARE * len(cage.faces):
        return None
    from .zone import grow, _around
    global _AROUND
    hit = _AROUND
    if hit is None or hit[0] is not cage or hit[1] != len(cage.faces):
        hit = _AROUND = (cage, len(cage.faces), _around(cage))
    region = sorted(grow(cage, only, 2, hit[2]))
    return region if len(region) < len(cage.faces) else None


def fill_mesh(mesh, cage: Cage, levels: int, vec3, lines: str = "cage",
              merge_flat: bool = False, info: dict | None = None, only=None) -> list:
    """Add the smoothed cage to ``mesh`` as triangles. Returns the faces added.
    With ``merge_flat`` every flat patch (a box face) becomes ONE polygon
    instead of hundreds of triangles: far lighter for the ordinary tools that
    take the group over once it is finished."""
    if lines not in LINES:
        raise ValueError(f"lines must be one of {LINES}")
    region = local_region(cage, only)
    det = (cage.extract(region) if region else cage).smooth_detailed(levels, line_level=0)
    if only is not None:                   # a part of the surface: the faces of these cage faces
        from .subdivide import Detailed
        src = [region[s] for s in det.source] if region else det.source
        keep = [i for i, s in enumerate(src) if s in only]
        det = Detailed(det.verts, [det.faces[i] for i in keep], [src[i] for i in keep],
                       det.lines)
        merge_flat = False
    added, quad_of, tri_of, poly_of = [], {}, {}, {}
    regions = _flat_regions(det, cage.colors) if merge_flat else []
    flat = {src for srcs, _ in regions for src in srcs}
    fresh = not getattr(mesh, "faces", None)
    bulk = getattr(mesh, "add_faces_bulk", None) if fresh else None
    if bulk is not None:
        try:
            added = _fill_bulk(mesh, bulk, det, cage, regions, flat, quad_of, tri_of, poly_of)
        except Exception:                                    # noqa: BLE001
            bulk = None
            _wipe(mesh)
            quad_of.clear(), tri_of.clear(), poly_of.clear()
    if bulk is None:
        added = []
        for srcs, loop in regions:
            color = cage.colors[srcs[0]]
            face = mesh.add_face([vec3(*det.verts[k]) for k in loop])
            if color is not None:
                face.attrs["color"] = tuple(color)
            added.append(face)
            poly_of[face] = loop
        for qi, f in enumerate(det.faces):             # quads are not planar:
            if det.source[qi] in flat:
                continue
            color = cage.colors[det.source[qi]]
            for i in range(1, len(f) - 1):             # fan-triangulate each face
                tri = (f[0], f[i], f[i + 1])
                face = mesh.add_face([vec3(*det.verts[k]) for k in tri])
                if color is not None:
                    face.attrs["color"] = tuple(color)
                added.append(face)
                quad_of[face], tri_of[face] = qi, tri

    vindex = {}                                     # mesh vertex -> output index
    for face, ids in list(tri_of.items()) + list(poly_of.items()):
        for vertex, k in zip(face.loop, ids):
            vindex[vertex] = k
    if info is not None:
        info["vindex"] = vindex
        info["flat"] = bool(regions)
        info["region"] = region

    mine = set(added)
    for e in mesh.edges:
        fl = e.faces
        if not fl or any(face not in mine for face in fl):
            continue
        if any(face in poly_of for face in fl):     # the border of a flat patch is a real edge
            if lines == "none":
                e.soft = True
            continue
        if len(fl) == 2 and quad_of[fl[0]] == quad_of[fl[1]]:
            e.soft = True                           # a triangulation diagonal
        elif lines == "none":
            e.soft = True
        elif lines == "cage":
            a, b = vindex.get(e.v0), vindex.get(e.v1)
            if a is None or b is None or ekey(a, b) not in det.lines:
                e.soft = True
    return added


MAX_CAGE_FACES = 7000
# a cage file from a modeller (a whole body is 10-20 thousand quads): read as it is,
# the smoothing level adapts to its size (auto_levels)
IMPORT_MAX_FACES = 40000


def cage_from_mesh(mesh, max_faces: int = MAX_CAGE_FACES):
    """Read any IngeTrazo mesh (a group's, or one built by another tool) as a
    control cage: shared vertices stay shared, face colours come along, the
    winding is made consistent. Returns ``(cage, holes_ignored)`` — a face's
    inner holes cannot be part of a cage. Raises ValueError when the mesh is
    empty or too dense to be a sensible cage."""
    index: dict = {}
    verts: list = []
    faces: list = []
    colors: list = []
    holes = 0
    for face in mesh.faces:
        loop = face.loop
        if len(loop) < 3:
            continue
        ids = []
        for v in loop:
            k = index.get(v)
            if k is None:
                p = v.position
                k = index[v] = len(verts)
                verts.append((p.x(), p.y(), p.z()))
            ids.append(k)
        if len(set(ids)) < 3:
            continue
        faces.append(tuple(ids))
        col = face.attrs.get("color") if getattr(face, "attrs", None) else None
        colors.append(tuple(col[:3]) if col else None)
        if getattr(face, "hole_loops", None):
            holes += 1
    if not faces:
        raise ValueError(_T("That group has no faces to convert"))
    if len(faces) > max_faces:
        raise ValueError(_T('That group has {v0} faces: a cage should be coarse (under {max_faces}). Simplify it first.', v0=len(faces), max_faces=max_faces))
    cage = Cage(verts, faces, None, colors)
    cage.orient()
    return cage, holes


def cage_from_loops(loops, max_faces: int = MAX_CAGE_FACES):
    """Like :func:`cage_from_mesh`, from plain polygons: ``loops`` is a list of
    ``(points, colour)`` with world points as (x, y, z). Points at the same place are
    welded, so faces from several meshes join into one cage."""
    index: dict = {}
    verts: list = []
    faces: list = []
    colors: list = []
    for pts, col in loops:
        ids = []
        for p in pts:
            key = (round(p[0] * 1e6), round(p[1] * 1e6), round(p[2] * 1e6))
            k = index.get(key)
            if k is None:
                k = index[key] = len(verts)
                verts.append((float(p[0]), float(p[1]), float(p[2])))
            if not ids or ids[-1] != k:
                ids.append(k)
        if len(ids) > 1 and ids[0] == ids[-1]:
            ids.pop()
        if len(set(ids)) < 3:
            continue
        faces.append(tuple(ids))
        colors.append(tuple(col[:3]) if col else None)
    if not faces:
        raise ValueError(_T("That group has no faces to convert"))
    if len(faces) > max_faces:
        raise ValueError(_T('That group has {v0} faces: a cage should be coarse (under {max_faces}). Simplify it first.', v0=len(faces), max_faces=max_faces))
    cage = Cage(verts, faces, None, colors)
    cage.orient()
    return cage, 0


def triangle_count(cage: Cage, levels: int) -> int:
    """How many triangles the smoothed surface will have (without building it)."""
    if levels <= 0:
        return sum(max(len(f) - 2, 0) for f in cage.faces)
    quads = sum(len(f) for f in cage.faces) * 4 ** (levels - 1)
    return 2 * quads


#: Triangles the automatic smoothing may show while editing. The host rebuilds and redraws
#: the whole surface after each change: on a 1 256-quad hand (measured in IngeTrazo, software
#: rendering) about 1.5 s at level 1 (10 000 triangles) and 6 s at level 2 (40 000). So a dense
#: cage is edited at level 1 (never 0: facets look broken); a higher level is for looking
#: (More ▸ Smoothing) and for Finish (its own budget).
AUTO_BUDGET = 12000


def auto_levels(cage: Cage, budget: int = AUTO_BUDGET, max_level: int = 4,
                minimum: int = 1) -> int:
    """The smoothest level (``minimum``..max_level) whose surface stays within ``budget``
    triangles — dense where the cage is simple, lighter where it is big. Never below
    ``minimum``: a dense cage shown unsmoothed looks broken (facets everywhere)."""
    best = min(max(int(minimum), 0), max_level)
    for lv in range(best + 1, max_level + 1):
        if triangle_count(cage, lv) <= budget:
            best = lv
    return best


def build_group(cage: Cage, levels: int, Group, Mesh, vec3,
                name: str | None = None, lines: str = "cage", merge_flat: bool = False,
                only=None):
    """A new group holding the smoothed surface, with the cage in ``ext``. With ``only``
    (cage face indices) the group shows just the surface of those faces (a work zone)."""
    group = Group(Mesh(), name=name) if name else Group(Mesh())
    info: dict = {}
    fill_mesh(group.mesh, cage, levels, vec3, lines, merge_flat, info, only=only)
    group.ext = make_ext(cage, levels, lines, group.mesh)
    remember_build(group, cage, levels, lines, info, merge_flat, only)
    return group


ZONE_REST = "subdiv_zone_rest"     # ext key of the surface left aside during a work zone


def build_rest(cage: Cage, levels: int, faces, Group, Mesh, vec3, owner_uid,
               name: str | None = None, lines: str = "cage"):
    """The surface of the cage faces outside a work zone, as a plain group (not SubD):
    it stays as it is while the zone is edited, and goes away when the zone ends."""
    group = Group(Mesh(), name=name) if name else Group(Mesh())
    fill_mesh(group.mesh, cage, levels, vec3, lines, False, None, only=set(faces))
    group.ext = {ZONE_REST: owner_uid}
    return group


TILE = "subdiv_tile"               # ext key of a tile of a large piece's surface (see tiles.py)


def build_tile(cage: Cage, levels: int, faces, Group, Mesh, vec3, owner_uid,
               name: str | None = None, lines: str = "cage"):
    """One tile of a large piece's surface, as a plain group (not SubD)."""
    group = Group(Mesh(), name=name) if name else Group(Mesh())
    fill_mesh(group.mesh, cage, levels, vec3, lines, False, None, only=set(faces))
    group.ext = {TILE: owner_uid}
    return group


def part_owner(group):
    """The uid of the SubD piece a zone rest or a tile belongs to, else None."""
    ext = getattr(group, "ext", None) or {}
    return ext.get(TILE) or ext.get(ZONE_REST)


def tiles_of(group) -> dict:
    """Tile uid -> its cage faces, for a SubD piece cut into tiles ({} otherwise)."""
    data = ((getattr(group, "ext", None) or {}).get(KEY) or {}).get("tiles") or {}
    return {str(k): list(v) for k, v in (data.get("parts") or {}).items()}


def own_faces(group):
    """The faces a tiled piece's own group shows, or None when it is not tiled."""
    data = ((getattr(group, "ext", None) or {}).get(KEY) or {}).get("tiles")
    return None if not data else list(data.get("own") or [])


def tile_groups(scene_groups, group) -> list:
    """The tile groups of ``group`` present in the scene."""
    want = set(tiles_of(group))
    if not want:
        return []
    return [g for g in scene_groups
            if (getattr(g, "ext", None) or {}).get(TILE) == group.uid and str(g.uid) in want]


def sweep_tiles(groups: list) -> list:
    """Take out the tiles no piece claims any more (the piece was rebuilt whole, deleted,
    finished, joined...). Returns ``[(index, tile)]`` to put them back on undo."""
    claimed = {}
    for g in groups:
        t = tiles_of(g)
        if t:
            claimed.setdefault(g.uid, set()).update(t)
    out = []
    for i, g in enumerate(groups):
        owner = (getattr(g, "ext", None) or {}).get(TILE)
        if owner is not None and str(g.uid) not in claimed.get(owner, ()):
            out.append((i, g))
    if out:
        drop = {id(g) for _i, g in out}
        groups[:] = [g for g in groups if id(g) not in drop]
    return out


def unsweep(groups: list, swept) -> None:
    for i, g in sorted(swept or (), key=lambda p: p[0]):
        groups.insert(min(i, len(groups)), g)


# ---- moving the surface's points in place -------------------------------------------
# A move, pull or turn of cage points keeps the cage's faces: the smoothed surface has the
# same faces too, only its points move. Rebuilding the whole mesh for that is what makes a
# large cage (a whole body) slow; instead the mesh's points are put at their new places.
_FAST: dict = {}                    # id(group) -> what in-place updates need (not saved)


def topology_key(cage: Cage, levels: int, lines: str):
    """What must stay the same for the surface to keep its faces and edge looks."""
    return (int(levels), lines, tuple(tuple(f) for f in cage.faces),
            tuple(sorted((k, float(v)) for k, v in cage.creases.items())),
            tuple(sorted((int(k), float(v)) for k, v in (cage.vcreases or {}).items())),
            tuple(None if c is None else tuple(c) for c in cage.colors))


def remember_build(group, cage: Cage, levels: int, lines: str, info: dict, merge_flat,
                   only=None) -> None:
    import numpy as np
    vindex = info.get("vindex")
    mesh = group.mesh
    if not vindex or merge_flat or info.get("flat"):
        _FAST.pop(id(group), None)
        return
    hv = list(getattr(mesh, "vertices", []) or [])
    if not hv or any(v not in vindex for v in hv):
        _FAST.pop(id(group), None)
        return
    while len(_FAST) >= 6:                       # the pieces being worked on (keeps memory low)
        _FAST.pop(next(iter(_FAST)))
    _FAST[id(group)] = {"group": group, "mesh": mesh, "nv": len(hv), "verts": hv,
                        "idx": np.fromiter((vindex[v] for v in hv), dtype=np.int64, count=len(hv)),
                        "key": topology_key(cage, levels, lines),
                        "only": None if only is None else frozenset(only),
                        "region": info.get("region")}


def forget_build(group) -> None:
    _FAST.pop(id(group), None)


def can_update_in_place(group, cage: Cage, levels: int, lines: str, only=None) -> bool:
    fast = _FAST.get(id(group))
    if fast is None or fast["group"] is not group or fast["mesh"] is not group.mesh:
        return False
    if getattr(group, "xform", None) is not None and not group.xform.isIdentity():
        return False
    if len(getattr(group.mesh, "vertices", []) or []) != fast["nv"]:
        return False
    if fast.get("only") != (None if only is None else frozenset(only)):
        return False
    return fast["key"] == topology_key(cage, levels, lines)


def positions_of(group):
    """The current points of a group's surface, in the order in-place updates use."""
    import numpy as np
    fast = _FAST[id(group)]
    return np.array([(v.position.x(), v.position.y(), v.position.z()) for v in fast["verts"]],
                    dtype=float)


def new_positions(group, cage: Cage, levels: int):
    import numpy as np
    fast = _FAST[id(group)]
    region = fast.get("region")
    src = cage.extract(region) if region else cage
    V = np.asarray(src.smooth(levels)[0], dtype=float).reshape(-1, 3)
    return V[fast["idx"]]


def place_positions(group, P, vec3) -> None:
    """Put the surface's points at ``P`` (rows in the in-place order)."""
    fast = _FAST[id(group)]
    mesh = group.mesh
    place = getattr(mesh, "place_vertex", None)
    for v, (x, y, z) in zip(fast["verts"], P.tolist()):
        if place is not None:
            place(v, vec3(x, y, z))
        else:
            v.position = vec3(x, y, z)
    for name in ("_chunk_dirty",):
        if hasattr(mesh, name):
            setattr(mesh, name, True)


def ext_after_move(group, cage: Cage, levels: int, lines: str, P) -> dict:
    """The group's ``ext`` once its surface points are ``P``: new cage, and the reference
    points the cage follows the group with, read at the same places."""
    import copy
    ext = copy.copy(group.ext)
    data = dict(ext.get(KEY) or {})
    data["cage"] = cage.to_dict()
    data["levels"] = int(levels)
    data["lines"] = lines
    ref = data.get("ref")
    if ref:
        idx = ref["idx"]
        ref = dict(ref)
        ref["pts"] = [list(map(float, P[i])) for i in idx]
        ref["c"] = [float(x) for x in P.mean(axis=0)]
        data["ref"] = ref
    ext[KEY] = data
    return ext


class MoveInPlace:
    """Undoable change of a SubD group's points (same faces): the group stays, its
    surface points and stored cage change. Qt-free; the plugin mixes in ``Command``."""

    def __init__(self, group, old_ext, new_ext, old_pos, new_pos, vec3) -> None:
        self.group, self.old_ext, self.new_ext = group, old_ext, new_ext
        self.old_pos, self.new_pos, self.vec3 = old_pos, new_pos, vec3

    def _set(self, scene, ext, pos) -> None:
        place_positions(self.group, pos, self.vec3)
        self.group.ext = ext
        scene.version += 1

    def do(self, scene) -> None:
        self._set(scene, self.new_ext, self.new_pos)

    def undo(self, scene) -> None:
        self._set(scene, self.old_ext, self.old_pos)


def mesh_positions(mesh) -> list:
    """Vertex positions of a mesh, in the mesh's own order ([] if it has none)."""
    verts = getattr(mesh, "vertices", None)
    if verts is None:
        return []
    out = []
    for v in verts:
        p = v.position
        out.append((p.x(), p.y(), p.z()))
    return out


def make_ext(cage: Cage, levels: int, lines: str, mesh) -> dict:
    """The ``ext`` payload of a SubD group: the cage, its look, and what is
    needed to carry the cage along when the group is moved (see
    :mod:`subdiv.follow`)."""
    data = {"cage": cage.to_dict(), "levels": int(levels), "lines": lines}
    ref = subdiv_follow.make_ref(mesh_positions(mesh))
    if ref is not None:
        data["ref"] = ref
    return {KEY: data}


def make_kept(cage: Cage, levels: int, lines: str, mesh) -> dict:
    """What a finished (no longer SubD) group keeps of its cage: same payload as the SubD
    one, under another key, so the cage survives «Finish» and can be carried along when the
    group is moved (other extensions, e.g. the STEP export, read it from here)."""
    data = make_ext(cage, levels, lines, mesh)[KEY]
    # the surface the cage describes: an exporter trusts the cage only while the mesh still has
    # these counts (moved, turned or scaled is fine, edited is not)
    data["nverts"] = len(getattr(mesh, "vertices", []) or [])
    data["nfaces"] = len(getattr(mesh, "faces", []) or [])
    return data


def read_kept(group):
    """``(cage, levels, lines)`` kept by a finished group, followed along with the group's
    surface (moved, turned, scaled), or ``None``."""
    data = (getattr(group, "ext", None) or {}).get(KEPT_KEY)
    if not data:
        return None
    cage = Cage.from_dict(data["cage"])
    ref = data.get("ref")
    if ref:
        aff = subdiv_follow.fit(ref, mesh_positions(group.mesh))
        if aff is not None:
            cage = cage.copy()
            cage.transform(aff)
    return cage, int(data.get("levels", 2)), data.get("lines") or "cage"


def read(group):
    """``(cage, levels, lines)`` stored in ``group``, or ``None`` if it has none."""
    data = (getattr(group, "ext", None) or {}).get(KEY)
    if not data:
        return None
    lines = data.get("lines") or ("cage" if data.get("soft", True) else "all")
    return Cage.from_dict(data["cage"]), int(data.get("levels", 2)), lines


def is_subdiv(group) -> bool:
    return read(group) is not None


class SwapGroup:
    """Undoable replacement of one group by another in ``scene.groups`` (or an
    addition when ``old`` is None). It deliberately does not inherit from the
    app's ``Command``: it only needs ``do`` and ``undo``, which keeps it
    testable without Qt — the plugin mixes it with ``Command``.

    Unlike a console script, undo puts the OLD group back."""

    def __init__(self, old, new) -> None:
        self.old, self.new = old, new

    def do(self, scene) -> None:
        if self.old is None:
            scene.groups.append(self.new)
        else:
            scene.groups[scene.groups.index(self.old)] = self.new
        scene.version += 1

    def undo(self, scene) -> None:
        if self.old is None:
            scene.groups.remove(self.new)
        else:
            scene.groups[scene.groups.index(self.new)] = self.old
        scene.version += 1


def carry_over(old, new) -> None:
    """Give ``new`` the identity and attributes ``old`` had as a container
    (name, layer, BIM tag, visibility, paint, uid), so a rebuild keeps them."""
    new.name, new.layer, new.ifc = old.name, old.layer, old.ifc
    new.hidden, new.material, new.uid = old.hidden, old.material, old.uid
    o = ((getattr(old, "ext", None) or {}).get(KEY) or {})
    n = ((getattr(new, "ext", None) or {}).get(KEY))
    if n is not None and "zone" in o and "zone" not in n:   # a work zone too
        n["zone"] = dict(o["zone"])
    if n is not None and "link" in o and "link" not in n:   # the curves it was made from
        n["link"] = o["link"]
    if n is not None and "mirror" in o and "mirror" not in n:   # its kept mirror piece
        n["mirror"] = dict(o["mirror"])


def mirror_cage(cage, point, normal):
    """The cage reflected through the plane (``point``, ``normal``): points mirrored, each
    face turned the other way so it still faces out. Point i stays point i, so the two
    pieces can follow each other point for point."""
    import numpy as _np
    c = cage.copy()
    P = _np.asarray(c.verts, dtype=float)
    n = _np.asarray(normal, dtype=float)
    n = n / (_np.linalg.norm(n) or 1.0)
    d = (P - _np.asarray(point, dtype=float)) @ n
    c.verts = [tuple(map(float, q)) for q in (P - 2.0 * _np.outer(d, n))]
    c.faces = [tuple(reversed(tuple(f))) for f in c.faces]
    return c


class StateCache:
    """Reads SubD groups' cages, carried along with the groups.

    ``get(group, stamp)`` returns ``(cage, levels, lines)`` or None. The cage
    is the stored one moved/rotated/scaled the way the group's surface has
    been since it was built. The work is redone only when ``stamp`` (the
    scene's version) or the group's mesh/ext object changes."""

    def __init__(self) -> None:
        self._entries: dict = {}

    def get(self, group, stamp=None):
        ext = getattr(group, "ext", None)
        data = ext.get(KEY) if ext else None
        if not data:
            return None
        e = self._entries.get(group.uid)
        if e is None or e.ext is not ext:
            cage, levels, lines = read(group)
            e = SimpleNamespace(ext=ext, base=cage, levels=levels, lines=lines,
                                ref=data.get("ref"), key=None, cur=cage)
            self._entries[group.uid] = e
        if e.ref:
            key = (id(group.mesh), stamp)
            if stamp is None or key != e.key:
                e.key = key
                aff = subdiv_follow.fit(e.ref, mesh_positions(group.mesh))
                if aff is None:
                    e.cur = e.base
                else:
                    e.cur = e.base.copy()
                    e.cur.transform(aff)
        return e.cur, e.levels, e.lines


class SetExt:
    """Undoable replacement of a group's ``ext`` (no mesh rebuild): used for
    settings such as the symmetry plane. Same do/undo shape as SwapGroup."""

    def __init__(self, group, new_ext) -> None:
        self.group, self.new, self.old = group, new_ext, None

    def do(self, scene) -> None:
        if self.old is None:
            self.old = self.group.ext
        self.group.ext = self.new
        scene.version += 1

    def undo(self, scene) -> None:
        self.group.ext = self.old
        scene.version += 1


class JoinGroups:
    """Undoable merge of two groups into ``new``: ``keep`` is replaced by it
    and ``gone`` is removed; undo puts both back where they were."""

    def __init__(self, keep, gone, new) -> None:
        self.keep, self.gone, self.new = keep, gone, new
        self._at = None

    def do(self, scene) -> None:
        i, j = scene.groups.index(self.keep), scene.groups.index(self.gone)
        self._at = (i, j)
        scene.groups[i] = self.new
        del scene.groups[j]
        scene.version += 1

    def undo(self, scene) -> None:
        i, j = self._at
        scene.groups[scene.groups.index(self.new)] = self.keep
        scene.groups.insert(j, self.gone)
        scene.version += 1


class SplitGroup:
    """Undoable split of one group into several (``news``, in order, taking
    ``old``'s place); undo puts ``old`` back."""

    def __init__(self, old, news) -> None:
        self.old, self.news = old, list(news)
        self._at = None

    def do(self, scene) -> None:
        i = scene.groups.index(self.old)
        self._at = i
        scene.groups[i:i + 1] = self.news
        scene.version += 1

    def undo(self, scene) -> None:
        i = scene.groups.index(self.news[0])
        scene.groups[i:i + len(self.news)] = [self.old]
        scene.version += 1


def join_cages(a: Cage, b: Cage) -> Cage:
    """Two cages as one (kept apart until a Bridge joins them)."""
    out = a.copy()
    out.merge(b)
    return out


class ReplaceGroups:
    """Undoable swap of several groups for others (``olds`` leave, ``news`` take the place
    of the first of them); undo puts ``olds`` back where they were."""

    def __init__(self, olds, news) -> None:
        self.olds, self.news = [g for g in olds if g is not None], list(news)
        self._places = None

    def do(self, scene) -> None:
        groups = scene.groups
        self._places = [(groups.index(g), g) for g in self.olds if g in groups]
        at = min((i for i, _g in self._places), default=len(groups))
        keep = [g for g in groups if all(g is not o for o in self.olds)]
        at = min(at, len(keep))
        keep[at:at] = self.news
        groups[:] = keep
        sel = getattr(scene, "selection", None)
        if sel is not None:
            for g in self.olds:
                sel.discard(g)
        scene.version += 1

    def undo(self, scene) -> None:
        groups = scene.groups
        keep = [g for g in groups if all(g is not n for n in self.news)]
        for i, g in sorted(self._places or [], key=lambda p: p[0]):
            keep.insert(min(i, len(keep)), g)
        groups[:] = keep
        sel = getattr(scene, "selection", None)
        if sel is not None:
            for g in self.news:
                sel.discard(g)
        scene.version += 1
