"""Cutting and boolean operations on SubD cages (own code, numpy only).

How it works, in short:

* The cages (refined ``refine`` times first, when asked: the surface stays the same, the
  cage gets denser so the cut follows the surface closer) are kept as polygons.
* Every face of one cage that meets a triangle of the other is split by that triangle's
  plane (a plane cut: by the plane). The cut edges remember the triangle that made them,
  so the edges that really lie on the other surface (the seam) are known.
* The points where the two surfaces cross are welded and put on every edge they lie on,
  so both sides of the seam share the very same points and the result is one closed cage.
* The pieces between seams are sorted inside / outside the other body (winding number of
  one point per region), then kept or dropped as the operation asks.
* The seam is made a crease (sharp, or softened), and its points are moved onto where the
  smooth surfaces really cross, so the finished surface meets the cut where it should.
"""
from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

from .edit import Cage, ekey

SHARP = 10.0          # crease of a sharp seam (in subdivision levels: never smoothed)
SOFT = 1.5            # crease of a softened seam


# ---- small geometry -----------------------------------------------------------------
def _tris_of(P, faces):
    """Fan triangles of the polygons: (T, 3) point ids and the face of each."""
    tri, own = [], []
    for fi, f in enumerate(faces):
        for k in range(1, len(f) - 1):
            tri.append((f[0], f[k], f[k + 1]))
            own.append(fi)
    return np.asarray(tri, dtype=np.int64).reshape(-1, 3), np.asarray(own, dtype=np.int64)


def _tri_tri(a, b):
    """The segment where triangles ``a`` and ``b`` (3x3 arrays) cross, or None (also for
    triangles lying in the same plane)."""
    def plane(t):
        n = np.cross(t[1] - t[0], t[2] - t[0])
        L = np.linalg.norm(n)
        if L < 1e-300:
            return None, None
        n = n / L
        return n, float(n @ t[0])

    na, da = plane(a)
    nb, db = plane(b)
    if na is None or nb is None:
        return None
    sa = b @ na - da                       # b's corners against a's plane
    sb = a @ nb - db
    scale = max(np.ptp(a, axis=0).max(), np.ptp(b, axis=0).max(), 1e-300)
    eps = 1e-12 * scale
    sa = np.where(np.abs(sa) < eps, 0.0, sa)
    sb = np.where(np.abs(sb) < eps, 0.0, sb)
    if (sa > 0).all() or (sa < 0).all() or (sb > 0).all() or (sb < 0).all():
        return None
    if not sa.any() or not sb.any():
        return None                        # same plane: left alone
    d = np.cross(na, nb)
    if np.linalg.norm(d) < 1e-14:
        return None

    def span(t, s):
        """The part of the line (along d) where triangle t crosses the other plane."""
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if s[i] == 0.0:
                pts.append(t[i])
            if s[i] * s[j] < 0:
                w = s[i] / (s[i] - s[j])
                pts.append(t[i] + w * (t[j] - t[i]))
        if len(pts) < 2:
            return None
        pts = np.asarray(pts)
        tt = pts @ d
        return pts[np.argmin(tt)], pts[np.argmax(tt)], tt.min(), tt.max()

    ra = span(a, sb)
    rb = span(b, sa)
    if ra is None or rb is None:
        return None
    lo = max(ra[2], rb[2])
    hi = min(ra[3], rb[3])
    if hi - lo <= eps:
        return None
    p = ra[0] if ra[2] >= rb[2] else rb[0]
    q = ra[1] if ra[3] <= rb[3] else rb[1]
    return p, q


def _winding(p, V, T):
    """Generalised winding number of the point about the triangles (1 inside a closed
    outward body, 0 outside; about ±0.5 next to an open sheet)."""
    a = V[T[:, 0]] - p
    b = V[T[:, 1]] - p
    c = V[T[:, 2]] - p
    la, lb, lc = (np.linalg.norm(x, axis=1) for x in (a, b, c))
    det = np.einsum("ij,ij->i", a, np.cross(b, c))
    div = (la * lb * lc + np.einsum("ij,ij->i", a, b) * lc
           + np.einsum("ij,ij->i", b, c) * la + np.einsum("ij,ij->i", c, a) * lb)
    return float(np.sum(np.arctan2(det, div)) / (2.0 * math.pi))


def _closed(faces) -> bool:
    count = defaultdict(int)
    for f in faces:
        for i in range(len(f)):
            count[ekey(f[i], f[(i + 1) % len(f)])] += 1
    return bool(count) and all(n == 2 for n in count.values())


# ---- polygons with remembered edges ---------------------------------------------------
class _Poly:
    """A face being cut: its point ids, and for each edge (i -> i+1) where it comes from:
    ("o", (a, b)) a piece of the original cage edge a-b, ("c", ref) made by a cut."""
    __slots__ = ("ids", "tags", "src")

    def __init__(self, ids, tags, src):
        self.ids, self.tags, self.src = list(ids), list(tags), src


class _Points:
    """The growing table of points, with the crossing points of an edge and a plane made
    once (so two faces cut by the same plane share them)."""

    def __init__(self, V):
        self.P = [tuple(map(float, v)) for v in V]
        self.cross = {}

    def add(self, p) -> int:
        self.P.append(tuple(map(float, p)))
        return len(self.P) - 1

    def on_edge(self, a, b, plane_key, w) -> int:
        k = (min(a, b), max(a, b), plane_key)
        got = self.cross.get(k)
        if got is None:
            pa, pb = np.asarray(self.P[a]), np.asarray(self.P[b])
            got = self.cross[k] = self.add(pa + w * (pb - pa))
        return got


def _split(poly, pts, n, d0, ref, eps):
    """Split a polygon by the plane n.x = d0: the pieces, each a _Poly (the new edge
    along the plane tagged ("c", ref)). A face crossed more than twice (not convex) is
    split as its fan triangles."""
    P = np.asarray([pts.P[i] for i in poly.ids])
    s = P @ n - d0
    s = np.where(np.abs(s) < eps, 0.0, s)
    if (s >= 0).all() or (s <= 0).all():
        return [poly]
    m = len(poly.ids)
    key = (round(float(d0), 12), tuple(np.round(n, 12)))
    ring, tags, side = [], [], []
    for i in range(m):
        j = (i + 1) % m
        ring.append(poly.ids[i])
        side.append(s[i])
        tags.append(poly.tags[i])
        if s[i] * s[j] < 0:
            w = s[i] / (s[i] - s[j])
            ring.append(pts.on_edge(poly.ids[i], poly.ids[j], key, w))
            side.append(0.0)
            tags.append(poly.tags[i])
    L = len(ring)
    zeros = [k for k in range(L) if side[k] == 0.0]
    # a zero is a real cut point only where the sides change across it
    cuts = []
    for k in zeros:
        a = next(side[(k - t) % L] for t in range(1, L) if side[(k - t) % L] != 0.0)
        b = next(side[(k + t) % L] for t in range(1, L) if side[(k + t) % L] != 0.0)
        if a * b < 0:
            cuts.append(k)
    if len(cuts) < 2:
        return [poly]
    if len(cuts) > 2:
        if m <= 3:
            return [poly]
        out = []
        for k in range(1, m - 1):               # not convex: its triangles one by one
            ids = [poly.ids[0], poly.ids[k], poly.ids[k + 1]]
            tg = [poly.tags[0] if k == 1 else ("x", None), poly.tags[k],
                  poly.tags[k + 1] if k + 1 == m - 1 else ("x", None)]
            out.extend(_split(_Poly(ids, tg, poly.src), pts, n, d0, ref, eps))
        return out
    z1, z2 = cuts
    if (z2 - z1) % L in (1, L - 1):
        return [poly]

    def run(u, v):
        ids, tg = [], []
        k = u
        while True:
            ids.append(ring[k])
            if k == v:
                break
            tg.append(tags[k])
            k = (k + 1) % L
        tg.append(("c", ref))                   # back along the plane
        return _Poly(ids, tg, poly.src)

    first, second = run(z1, z2), run(z2, z1)
    return [q for q in (first, second) if len(set(q.ids)) >= 3]


# ---- preparing a cage -----------------------------------------------------------------
def refined(cage: Cage, levels: int) -> Cage:
    """The same surface with a denser cage (Catmull-Clark steps, creases carried)."""
    from .subdivide import _step
    c = cage
    for _ in range(max(0, int(levels))):
        v, f, cr, _eidx, parents, vc = _step(c.verts, c.faces, c.creases, c.vcreases)
        cols = [c.colors[p] if p is not None and p < len(c.colors) else None
                for p in parents] if any(x is not None for x in c.colors) else None
        c = Cage(v, f, cr, cols, c.sym, vc)
    return c


def _polys(cage: Cage, base: int, src_tag: str):
    out = []
    for fi, f in enumerate(cage.faces):
        ids = [base + i for i in f]
        tags = [("o", (src_tag, ekey(f[i], f[(i + 1) % len(f)]))) for i in range(len(f))]
        out.append(_Poly(ids, tags, (src_tag, fi)))
    return out


# ---- welding and making the pieces meet -----------------------------------------------
def _weld(pts, polys_lists, tol):
    P = np.asarray(pts.P)
    cell = max(tol * 4.0, 1e-300)
    grid = {}
    rep = np.arange(len(P))
    for i, p in enumerate(P):
        key = tuple(np.floor(p / cell).astype(np.int64))
        found = None
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in grid.get((key[0] + dx, key[1] + dy, key[2] + dz), ()):
                        if np.linalg.norm(P[j] - p) <= tol:
                            found = j
                            break
                    if found is not None:
                        break
                if found is not None:
                    break
            if found is not None:
                break
        if found is None:
            grid.setdefault(key, []).append(i)
        else:
            rep[i] = found
    for polys in polys_lists:
        for q in polys:
            ids, tags = [], []
            for k, i in enumerate(q.ids):
                r = int(rep[i])
                if ids and ids[-1] == r:
                    continue
                ids.append(r)
                tags.append(q.tags[k])
            while len(ids) > 1 and ids[0] == ids[-1]:
                ids.pop()
                tags.pop()
            q.ids, q.tags = ids, tags
    return rep


def _insert_on_edges(pts, polys_lists, cand, tol):
    """Put each candidate point on every polygon edge it lies on (inside the edge), so
    neighbouring faces share it: no cracks."""
    if not cand:
        return
    P = np.asarray(pts.P)
    C = np.asarray(sorted(set(cand)), dtype=np.int64)
    CP = P[C]
    cell = None
    lens = []
    for polys in polys_lists:
        for q in polys:
            for k in range(len(q.ids)):
                a, b = q.ids[k], q.ids[(k + 1) % len(q.ids)]
                lens.append(np.linalg.norm(P[a] - P[b]))
    cell = max(float(np.median(lens)) if lens else 1.0, tol * 10)
    grid = defaultdict(list)
    for n, p in enumerate(CP):
        grid[tuple(np.floor(p / cell).astype(np.int64))].append(n)
    for polys in polys_lists:
        for q in polys:
            new_ids, new_tags = [], []
            m = len(q.ids)
            for k in range(m):
                a, b = q.ids[k], q.ids[(k + 1) % m]
                new_ids.append(a)
                new_tags.append(q.tags[k])
                pa, pb = P[a], P[b]
                lo = np.floor(np.minimum(pa, pb) / cell).astype(np.int64) - 1
                hi = np.floor(np.maximum(pa, pb) / cell).astype(np.int64) + 1
                if np.prod(hi - lo + 1) > 4096:
                    near = range(len(C))
                else:
                    near = []
                    for x in range(lo[0], hi[0] + 1):
                        for y in range(lo[1], hi[1] + 1):
                            for z in range(lo[2], hi[2] + 1):
                                near.extend(grid.get((x, y, z), ()))
                e = pb - pa
                L2 = float(e @ e)
                if L2 <= tol * tol:
                    continue
                on = []
                for n in near:
                    i = int(C[n])
                    if i == a or i == b:
                        continue
                    t = float((CP[n] - pa) @ e) / L2
                    if t <= 1e-9 or t >= 1 - 1e-9:
                        continue
                    if np.linalg.norm(pa + t * e - CP[n]) <= tol:
                        on.append((t, i))
                for _t, i in sorted(set(on)):
                    new_ids.append(i)
                    new_tags.append(q.tags[k])
            q.ids, q.tags = new_ids, new_tags


# ---- sorting the pieces ---------------------------------------------------------------
def _regions(polys, is_seam):
    """Groups of polygons joined by edges that are not seam edges."""
    by_edge = defaultdict(list)
    for n, q in enumerate(polys):
        m = len(q.ids)
        for k in range(m):
            by_edge[ekey(q.ids[k], q.ids[(k + 1) % m])].append((n, k))
    reg = [-1] * len(polys)
    r = 0
    for s in range(len(polys)):
        if reg[s] >= 0:
            continue
        stack = [s]
        reg[s] = r
        while stack:
            n = stack.pop()
            q = polys[n]
            m = len(q.ids)
            for k in range(m):
                if is_seam(q, k):
                    continue
                for (o, _k2) in by_edge[ekey(q.ids[k], q.ids[(k + 1) % m])]:
                    if reg[o] < 0:
                        reg[o] = r
                        stack.append(o)
        r += 1
    return reg, r


def _inner_point(P, q):
    """A point inside the polygon (centre of its largest fan triangle)."""
    best, out = -1.0, None
    for k in range(1, len(q.ids) - 1):
        a, b, c = P[q.ids[0]], P[q.ids[k]], P[q.ids[k + 1]]
        area = np.linalg.norm(np.cross(b - a, c - a))
        if area > best:
            best, out = area, (a + b + c) / 3.0
    return out if out is not None else P[q.ids[0]]


# ---- the result -----------------------------------------------------------------------
def _assemble(pts, parts, cages, seam_s, tol):
    """``parts``: list of (polys, flip). Returns a Cage, with the seam creased."""
    P = np.asarray(pts.P)
    used = {}
    faces, cols, seam_edges, crease = [], [], set(), {}
    vcre = {}
    for polys, flip in parts:
        for q in polys:
            ids = list(q.ids)
            tags = list(q.tags)
            if len(set(ids)) < 3:
                continue
            if flip:
                ids = ids[::-1]
                tags = [tags[(len(tags) - 2 - k) % len(tags)] for k in range(len(tags))]
            f = []
            for i in ids:
                if i not in used:
                    used[i] = len(used)
                f.append(used[i])
            faces.append(tuple(f))
            src_tag, fi = q.src
            cg = cages[src_tag]
            cols.append(cg["cage"].colors[fi] if fi < len(cg["cage"].colors) else None)
            for k in range(len(f)):
                e = ekey(f[k], f[(k + 1) % len(f)])
                t = tags[k]
                if t[0] == "c" and t[1] is not None:
                    seam_edges.add(e)
                elif t[0] == "o":
                    s = cg["cage"].creases.get(t[1][1], 0.0)
                    if s > 0:
                        crease[e] = max(crease.get(e, 0.0), s)
    V = [None] * len(used)
    for i, j in used.items():
        V[j] = tuple(map(float, P[i]))
    for tag, cg in cages.items():
        base = cg["base"]
        for v, s in cg["cage"].vcreases.items():
            j = used.get(base + v)
            if j is not None:
                vcre[j] = s
    for e in seam_edges:
        crease[e] = max(crease.get(e, 0.0), seam_s) if seam_s > 0 else crease.get(e, 0.0)
    crease = {e: s for e, s in crease.items() if s > 0}
    out = Cage(V, faces, crease, cols, None, vcre)
    return out, seam_edges


def _clean(cage: Cage, tol) -> Cage:
    """Drop faces that collapsed (fewer than 3 distinct points or no area)."""
    P = np.asarray(cage.verts)
    keep = []
    for n, f in enumerate(cage.faces):
        if len(set(f)) < 3:
            continue
        keep.append(n)
    if len(keep) == len(cage.faces):
        return cage
    c = Cage(cage.verts, [cage.faces[n] for n in keep], cage.creases,
             [cage.colors[n] for n in keep], cage.sym, cage.vcreases)
    c.prune()
    return c


def _size(*Ps):
    allp = np.vstack([np.asarray(p, float).reshape(-1, 3) for p in Ps])
    return float(np.linalg.norm(np.ptp(allp, axis=0))) or 1.0


# ---- moving the seam onto the real crossing of the smooth surfaces ----------------------
def _nearest_on_segments(Q, S0, S1):
    """For each point of Q the nearest point on the segments S0-S1."""
    out = np.empty_like(Q)
    E = S1 - S0
    L2 = np.maximum(np.einsum("ij,ij->i", E, E), 1e-300)
    for n, q in enumerate(Q):
        t = np.clip(np.einsum("ij,j->i", E, q) - np.einsum("ij,ij->i", E, S0), 0, None) / L2
        t = np.clip(t, 0.0, 1.0)
        C = S0 + E * t[:, None]
        d = np.einsum("ij,ij->i", C - q, C - q)
        out[n] = C[int(np.argmin(d))]
    return out


def _snap_seam(cage: Cage, seam_edges, S0, S1, reach):
    """Move the seam points onto the crossing of the smooth surfaces (segments S0-S1),
    each by at most ``reach``."""
    if not seam_edges or len(S0) == 0:
        return cage, 0
    ids = sorted({i for e in seam_edges for i in e})
    P = np.asarray(cage.verts, float)
    Q = P[ids]
    N = _nearest_on_segments(Q, np.asarray(S0), np.asarray(S1))
    moved = 0
    c = cage.copy()
    for i, q, n in zip(ids, Q, N):
        if np.linalg.norm(n - q) <= reach:
            c.verts[i] = tuple(map(float, n))
            moved += 1
    return c, moved


def _skin_tris(cage: Cage, levels: int):
    from .ops import build_skin
    sk = build_skin(cage, levels)
    return np.asarray(sk.verts, float), np.asarray(sk.tris, np.int64)


def _plane_section(V, T, n, d0):
    """Segments where the triangles cross the plane."""
    s = V @ n - d0
    S0, S1 = [], []
    for t in T:
        st = s[t]
        if (st > 0).all() or (st < 0).all():
            continue
        pts = []
        for i in range(3):
            j = (i + 1) % 3
            if st[i] == 0:
                pts.append(V[t[i]])
            elif st[i] * st[j] < 0:
                w = st[i] / (st[i] - st[j])
                pts.append(V[t[i]] + w * (V[t[j]] - V[t[i]]))
        if len(pts) >= 2:
            S0.append(pts[0])
            S1.append(pts[1])
    return np.asarray(S0).reshape(-1, 3), np.asarray(S1).reshape(-1, 3)


def _pairs(VA, TA, VB, TB):
    """Triangle pairs whose boxes overlap (grid over the smaller set)."""
    def boxes(V, T):
        X = V[T]
        return X.min(axis=1), X.max(axis=1)
    alo, ahi = boxes(VA, TA)
    blo, bhi = boxes(VB, TB)
    lo = np.maximum(alo.min(axis=0), blo.min(axis=0))
    hi = np.minimum(ahi.max(axis=0), bhi.max(axis=0))
    if (hi < lo).any():
        return []
    sizes = np.concatenate([ahi - alo, bhi - blo]).max(axis=1)
    cell = max(float(np.median(sizes)) * 1.5, 1e-12)
    grid = defaultdict(list)
    for j in range(len(TB)):
        if (bhi[j] < lo).any() or (blo[j] > hi).any():
            continue
        g0 = np.floor(blo[j] / cell).astype(np.int64)
        g1 = np.floor(bhi[j] / cell).astype(np.int64)
        for x in range(g0[0], g1[0] + 1):
            for y in range(g0[1], g1[1] + 1):
                for z in range(g0[2], g1[2] + 1):
                    grid[(x, y, z)].append(j)
    out = set()
    for i in range(len(TA)):
        if (ahi[i] < lo).any() or (alo[i] > hi).any():
            continue
        g0 = np.floor(alo[i] / cell).astype(np.int64)
        g1 = np.floor(ahi[i] / cell).astype(np.int64)
        cand = set()
        for x in range(g0[0], g1[0] + 1):
            for y in range(g0[1], g1[1] + 1):
                for z in range(g0[2], g1[2] + 1):
                    cand.update(grid.get((x, y, z), ()))
        for j in cand:
            if (ahi[i] >= blo[j]).all() and (bhi[j] >= alo[i]).all():
                out.add((i, j))
    return sorted(out)


def _crossing(VA, TA, VB, TB):
    S0, S1 = [], []
    for i, j in _pairs(VA, TA, VB, TB):
        seg = _tri_tri(VA[TA[i]], VB[TB[j]])
        if seg is not None:
            S0.append(seg[0])
            S1.append(seg[1])
    return np.asarray(S0).reshape(-1, 3), np.asarray(S1).reshape(-1, 3)


# ---- public: cut by a plane -----------------------------------------------------------
def cut_plane(cage: Cage, point, normal, keep="both", cap=True, seam="sharp",
              refine=0, snap=True):
    """Cut the cage by the plane. ``keep``: "both", "front" (the side the normal points
    to) or "back". ``cap``: close each cut with a flat face. ``seam``: "sharp", "soft"
    or "none". Returns ``(pieces, info)``: a list of Cages (front first) and a dict with
    what was done (``cut`` False when the plane misses the cage)."""
    n = np.asarray(normal, float)
    n = n / (np.linalg.norm(n) or 1.0)
    d0 = float(n @ np.asarray(point, float))
    src = refined(cage, refine)
    P0 = np.asarray(src.verts, float)
    size = _size(P0)
    tol = 1e-7 * size
    eps = 1e-9 * size
    s = P0 @ n - d0
    if (s >= -eps).all() or (s <= eps).all():
        return [cage], {"cut": False}
    pts = _Points(src.verts)
    polys = []
    for q in _polys(src, 0, "A"):
        polys.extend(_split(q, pts, n, d0, "P", eps))
    _weld(pts, [polys], tol)
    P = np.asarray(pts.P)
    seam_s = {"sharp": SHARP, "soft": SOFT}.get(seam, 0.0)
    cages = {"A": {"cage": src, "base": 0}}
    out, info = [], {"cut": True, "snapped": 0}
    if snap:
        VS, TS = _skin_tris(cage, 3 if len(cage.faces) <= 1000 else 2)
        S0, S1 = _plane_section(VS, TS, n, d0)
    for side in (("front", 1.0), ("back", -1.0)):
        if keep not in ("both", side[0]):
            continue
        mine = [q for q in polys if float(_inner_point(P, q) @ n - d0) * side[1] > 0]
        if not mine:
            continue
        c, seam_edges = _assemble(pts, [(mine, False)], cages, seam_s, tol)
        if cap:
            c, capped = _cap(c, seam_edges, n, d0, tol, seam_s)
            info["caps"] = info.get("caps", 0) + capped
        c = _clean(c, tol)
        if snap and len(S0):
            seam_edges = {e for e in _edges(c) if _on_plane(c, e, n, d0, tol * 10)}
            reach = 0.25 * _mean_edge(c, seam_edges)
            c, moved = _snap_seam(c, seam_edges, S0, S1, reach)
            info["snapped"] += moved
        out.append(c)
    info["pieces"] = len(out)
    return out, info


def _edges(c):
    return {ekey(f[k], f[(k + 1) % len(f)]) for f in c.faces for k in range(len(f))}


def _on_plane(c, e, n, d0, tol):
    return all(abs(float(np.asarray(c.verts[i]) @ n - d0)) <= tol for i in e)


def _mean_edge(c, edges):
    P = np.asarray(c.verts, float)
    if not edges:
        return 0.0
    return float(np.mean([np.linalg.norm(P[a] - P[b]) for a, b in edges]))


def _cap(c: Cage, seam_edges, n, d0, tol, seam_s):
    """Close the openings left on the plane with one flat face each."""
    count = defaultdict(int)
    for f in c.faces:
        for k in range(len(f)):
            count[ekey(f[k], f[(k + 1) % len(f)])] += 1
    nxt = {}
    for f in c.faces:
        for k in range(len(f)):
            a, b = f[k], f[(k + 1) % len(f)]
            if count[ekey(a, b)] == 1 and _on_plane(c, (a, b), n, d0, tol * 10):
                nxt[b] = a                      # the cap goes the other way round
    added = 0
    seen = set()
    faces = list(c.faces)
    cols = list(c.colors)
    for s in list(nxt):
        if s in seen:
            continue
        loop, v = [], s
        while v not in seen and v in nxt:
            seen.add(v)
            loop.append(v)
            v = nxt[v]
        if len(loop) >= 3 and v == s:
            faces.append(tuple(loop))
            cols.append(None)
            added += 1
    if not added:
        return c, 0
    cr = dict(c.creases)
    for f in faces[len(c.faces):]:
        for k in range(len(f)):
            e = ekey(f[k], f[(k + 1) % len(f)])
            if seam_s > 0:
                cr[e] = max(cr.get(e, 0.0), seam_s)
    return Cage(c.verts, faces, cr, cols, c.sym, c.vcreases), added


# ---- public: booleans and cutting with a surface ----------------------------------------
class _Index:
    """Points, with a new point within ``tol`` of one already there taken as that one."""

    def __init__(self, V, tol):
        self.P = [tuple(map(float, v)) for v in V]
        self.tol = tol
        self.cell = max(tol * 4.0, 1e-300)
        self.grid = defaultdict(list)
        for i, p in enumerate(self.P):           # a crossing on a cage point is that point
            self.grid[self._key(p)].append(i)
        self.first_new = len(self.P)

    def _key(self, p):
        return tuple(int(math.floor(c / self.cell)) for c in p)

    def add(self, p) -> int:
        p = tuple(map(float, p))
        k = self._key(p)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                for dz in (-1, 0, 1):
                    for j in self.grid.get((k[0] + dx, k[1] + dy, k[2] + dz), ()):
                        if math.dist(self.P[j], p) <= self.tol:
                            return j
        self.P.append(p)
        self.grid[k].append(len(self.P) - 1)
        return len(self.P) - 1


def _chains(segs):
    """Join segments (pairs of point ids) into chains: lists of ids, open or closed."""
    nb = defaultdict(list)
    for a, b in segs:
        if a != b and b not in nb[a]:
            nb[a].append(b)
            nb[b].append(a)
    seen_e = set()
    out = []
    starts = [v for v in nb if len(nb[v]) != 2] + list(nb)
    for s in starts:
        for t in nb[s]:
            if ekey(s, t) in seen_e:
                continue
            chain = [s]
            prev, cur = s, t
            seen_e.add(ekey(s, t))
            while True:
                chain.append(cur)
                if len(nb[cur]) != 2 or cur == s:
                    break
                nxt = nb[cur][0] if nb[cur][0] != prev else nb[cur][1]
                if ekey(cur, nxt) in seen_e:
                    break
                seen_e.add(ekey(cur, nxt))
                prev, cur = cur, nxt
            out.append(chain)
    return out


def _put_on_ring(q, pid, P, tol) -> int | None:
    """Position of point ``pid`` on the polygon's ring, put onto the edge it lies on if
    it is not a corner yet; None when it is not on the outline."""
    if pid in q.ids:
        return q.ids.index(pid)
    p = P[pid]
    best = None
    m = len(q.ids)
    for k in range(m):
        a, b = P[q.ids[k]], P[q.ids[(k + 1) % m]]
        e = b - a
        L2 = float(e @ e)
        if L2 <= 0:
            continue
        t = float((p - a) @ e) / L2
        if t <= 0 or t >= 1:
            continue
        d = float(np.linalg.norm(a + t * e - p))
        if d <= tol and (best is None or d < best[0]):
            best = (d, k)
    if best is None:
        return None
    k = best[1]
    q.ids.insert(k + 1, pid)
    q.tags.insert(k + 1, q.tags[k])
    return k + 1


def _inside_poly(p, pts, tol):
    """Is p on the (flat) polygon?"""
    pts = np.asarray(pts, float)
    for k in range(1, len(pts) - 1):
        if _in_tri(np.asarray(p, float), pts[[0, k, k + 1]], tol):
            return True
    return False


def _merge_fans(polys):
    """Join again the pieces of one face that were only cut apart by its fan diagonals
    (edges tagged "x"): a quad cut by a curve comes back as two polygons, not a heap of
    triangles (triangles make the smooth surface ripple)."""
    polys = list(polys)
    changed = True
    while changed:
        changed = False
        where = {}
        for n, q in enumerate(polys):
            if q is None:
                continue
            m = len(q.ids)
            for k in range(m):
                if q.tags[k][0] != "x":
                    continue
                a, b = q.ids[k], q.ids[(k + 1) % m]
                key = (q.src, ekey(a, b))
                other = where.get(key)
                if other is None:
                    where[key] = (n, k)
                    continue
                o, ko = other
                if o == n or polys[o] is None:
                    continue
                merged = _join(polys[o], ko, q, k)
                if merged is not None:
                    polys[o] = merged
                    polys[n] = None
                    changed = True
                    break
            if changed:
                break
    return [q for q in polys if q is not None]


def _join(p, kp, q, kq):
    """``p`` and ``q`` share the edge p[kp]->p[kp+1] (= q[kq+1]->q[kq]): one polygon."""
    mp, mq = len(p.ids), len(q.ids)
    a, b = p.ids[kp], p.ids[(kp + 1) % mp]
    if q.ids[kq] != b or q.ids[(kq + 1) % mq] != a:
        return None
    if len(set(p.ids) & set(q.ids)) != 2:
        return None                               # they touch elsewhere too: leave them
    ids = [p.ids[(kp + 1 + i) % mp] for i in range(mp)]          # b ... a
    tags = [p.tags[(kp + 1 + i) % mp] for i in range(mp - 1)]
    ids += [q.ids[(kq + 2 + i) % mq] for i in range(mq - 2)]     # after a ... before b
    tags += [q.tags[(kq + 1 + i) % mq] for i in range(mq - 1)]
    if len(ids) != len(tags) or len(set(ids)) != len(ids):
        return None
    return _Poly(ids, tags, p.src)


def _split_by_chain(pieces, chain, P, tol):
    """Cut the piece whose outline holds both ends of ``chain`` along it."""
    for n, q in enumerate(pieces):
        e1, e2 = chain[0], chain[-1]
        inner = chain[1:-1]
        if any(v in q.ids for v in inner):
            continue
        save = (list(q.ids), list(q.tags))
        k1 = _put_on_ring(q, e1, P, tol)
        k2 = _put_on_ring(q, e2, P, tol)
        if k1 is None or k2 is None:
            # the curve stops inside this face (the end of a knife): carry it on to the
            # nearest corner, so the cut still reaches across the face
            ring = [P[i] for i in q.ids]
            loose = [e for e, k in ((e1, k1), (e2, k2)) if k is None]
            if not all(_inside_poly(P[e], ring, tol * 1e3) for e in loose):
                q.ids, q.tags = save
                continue
            used = {e for e, k in ((e1, k1), (e2, k2)) if k is not None}
            ext = {}
            for e in loose:
                order = sorted(q.ids, key=lambda i: float(np.linalg.norm(P[i] - P[e])))
                ext[e] = next((i for i in order if i not in used), None)
                if ext[e] is not None:
                    used.add(ext[e])
            if any(v is None for v in ext.values()):
                q.ids, q.tags = save
                continue
            chain = list(chain)
            if k1 is None:
                chain = [ext[e1]] + chain
            if k2 is None:
                chain = chain + [ext[e2]]
            e1, e2 = chain[0], chain[-1]
            inner = chain[1:-1]
            if e1 == e2:
                q.ids, q.tags = save
                continue
        k1 = q.ids.index(e1)
        k2 = q.ids.index(e2)
        m = len(q.ids)
        if not inner:
            if (k2 - k1) % m == 1:
                q.tags[k1] = ("c", "s")            # the seam runs along this edge
                return True
            if (k1 - k2) % m == 1:
                q.tags[k2] = ("c", "s")
                return True

        def run(u, v, middle):
            ids, tg = [], []
            k = u
            while True:
                ids.append(q.ids[k])
                if k == v:
                    break
                tg.append(q.tags[k])
                k = (k + 1) % m
            for x in middle:
                ids.append(x)
                tg.append(("c", "s"))
            tg.append(("c", "s"))
            return _Poly(ids, tg, q.src)

        one = run(k1, k2, inner[::-1])
        two = run(k2, k1, inner)
        pieces[n:n + 1] = [x for x in (one, two) if len(set(x.ids)) >= 3]
        return True
    return False


def boolean(a: Cage, b: Cage, op: str, seam="sharp", refine=1, snap=True, refine_b=None):
    """``op``: "union", "subtract" (a minus b), "intersect", or "split" (a cut by the
    surface b, closed or open: two pieces, each closed with the part of b inside a when b
    goes right through). Returns ``(pieces, info)``; ``pieces`` is None when the two do
    not cross."""
    A = refined(a, refine)
    B = refined(b, refine if refine_b is None else refine_b)
    VA0, VB0 = np.asarray(A.verts, float), np.asarray(B.verts, float)
    size = _size(VA0, VB0)
    tol = 1e-9 * size
    tol_on = 1e-7 * size
    nA = len(A.verts)
    pts = _Index(list(A.verts) + list(B.verts), tol)
    pa = _polys(A, 0, "A")
    pb = _polys(B, nA, "B")
    V = np.asarray(pts.P)
    TA, oa = _tris_of(V, [q.ids for q in pa])
    TB, ob = _tris_of(V, [q.ids for q in pb])
    segs_a, segs_b = defaultdict(list), defaultdict(list)
    for i, j in _pairs(V, TA, V, TB):
        seg = _tri_tri(V[TA[i]], V[TB[j]])
        if seg is None:
            continue
        p, q = pts.add(seg[0]), pts.add(seg[1])
        if p != q:
            segs_a[i].append((p, q))
            segs_b[j].append((p, q))
    if not segs_a:
        return None, {"cut": False}
    P = np.asarray(pts.P)
    lost = 0

    def cut_side(polys, T, own, segs):
        nonlocal lost
        out = []
        first = {}
        for k, f in enumerate(own):
            first.setdefault(int(f), k)
        for fi, q in enumerate(polys):
            m = len(q.ids)
            t0 = first.get(fi)
            hit = t0 is not None and any(segs.get(t0 + k) for k in range(m - 2))
            if not hit:
                out.append(q)
                continue
            for k in range(1, m - 1):              # the face as its fan triangles
                ids = [q.ids[0], q.ids[k], q.ids[k + 1]]
                tg = [q.tags[0] if k == 1 else ("x", None), q.tags[k],
                      q.tags[m - 1] if k + 1 == m - 1 else ("x", None)]
                pieces = [_Poly(ids, tg, q.src)]
                for chain in _chains(segs.get(t0 + k - 1, ())):
                    if chain[0] == chain[-1]:
                        lost += 1                   # a ring inside one triangle
                        continue
                    if not _split_by_chain(pieces, chain, P, tol_on):
                        lost += 1
                out.extend(pieces)
        return out

    qa = cut_side(pa, TA, oa, segs_a)
    qb = cut_side(pb, TB, ob, segs_b)
    cand = list(range(pts.first_new, len(pts.P)))
    _insert_on_edges(pts, [qa, qb], cand, tol_on)
    P = np.asarray(pts.P)
    seam_any = lambda q, k: q.tags[k][0] == "c"   # noqa: E731
    ra, na = _regions(qa, seam_any)
    rb, nb = _regions(qb, seam_any)
    TBw, _ = _tris_of(P, [q.ids for q in qb])
    TAw, _ = _tris_of(P, [q.ids for q in qa])
    closed_a, closed_b = _closed(a.faces), _closed(b.faces)

    def inside(p, T, closed):
        w = _winding(p, P, T)
        return w > 0.5 if closed else w > 0.0

    in_a, in_b = {}, {}
    for n, r in enumerate(ra):
        if r not in in_a:
            in_a[r] = inside(_inner_point(P, qa[n]), TBw, closed_b)
    for n, r in enumerate(rb):
        if r not in in_b:
            in_b[r] = inside(_inner_point(P, qb[n]), TAw, closed_a)
    A_in = _merge_fans([q for n, q in enumerate(qa) if in_a[ra[n]]])
    A_out = _merge_fans([q for n, q in enumerate(qa) if not in_a[ra[n]]])
    B_in = _merge_fans([q for n, q in enumerate(qb) if in_b[rb[n]]])
    seam_s = {"sharp": SHARP, "soft": SOFT}.get(seam, 0.0)
    cages = {"A": {"cage": A, "base": 0}, "B": {"cage": B, "base": nA}}
    B_out = _merge_fans([q for n, q in enumerate(qb) if not in_b[rb[n]]])
    if op == "union":
        plans = [[(A_out, False), (B_out, False)]]
    elif op == "subtract":
        plans = [[(A_out, False), (B_in, True)]]
    elif op == "intersect":
        plans = [[(A_in, False), (B_in, False)]]
    elif op == "split":
        if not A_in or not A_out:
            return None, {"cut": False}
        plans = [[(A_out, False), (B_in, True)], [(A_in, False), (B_in, False)]]
    elif op == "knife":                          # new edges along the crossing, one piece
        plans = [[(A_out, False), (A_in, False)]]
    else:
        raise ValueError(op)
    info = {"cut": True, "regions": (na, nb), "snapped": 0, "lost": lost}
    S0 = S1 = None
    if snap and refine > 0:
        VSa, TSa = _skin_tris(a, 2)
        VSb, TSb = (_skin_tris(b, 2) if (refine_b is None or refine_b > 0) else
                    (np.asarray(b.verts, float), _tris_of(np.asarray(b.verts, float),
                                                          b.faces)[0]))
        S0, S1 = _crossing(VSa, TSa, VSb, TSb)
    out = []
    for plan in plans:
        if not any(p for p, _f in plan):
            continue
        c, seam_edges = _assemble(pts, plan, cages, seam_s, tol)
        if S0 is not None and len(S0):
            reach = 0.5 * _mean_edge(c, seam_edges)
            c, moved = _snap_seam(c, seam_edges, S0, S1, reach)
            info["snapped"] += moved
        out.append(_clean(c, tol))
    info["pieces"] = len(out)
    info["open"] = [not _closed(c.faces) for c in out]
    return out, info


def _in_tri(p, tri, tol):
    """Is p on the triangle (within tol of its plane, inside its edges)?"""
    a, b, c = tri
    n = np.cross(b - a, c - a)
    L = np.linalg.norm(n)
    if L < 1e-300:
        return False
    n = n / L
    if abs(float((p - a) @ n)) > tol:
        return False
    for u, v in ((a, b), (b, c), (c, a)):
        e = v - u
        side = float(np.cross(e, p - u) @ n)
        if side < -tol * np.linalg.norm(e):
            return False
    return True


# ---- cutting along a curve -------------------------------------------------------------
def ends_to_edges(cage: Cage, P, dirs, reach, limit=None):
    """How far each open end of the curve ``P`` must be carried on straight to reach the
    first cage edge, so a short line drawn inside a face still cuts it from side to side.
    ``(start, end)``; 0 where the end needs nothing (or no edge is met within ``limit``)."""
    P = np.asarray(P, float).reshape(-1, 3)
    V = np.asarray(cage.verts, float)
    if len(P) < 2 or not len(V):
        return 0.0, 0.0
    D = np.asarray(dirs, float)
    if D.ndim == 1:
        D = np.repeat(D[None, :], len(P), axis=0)
    elif len(D) != len(P):
        D = np.repeat(np.mean(D, axis=0)[None, :], len(P), axis=0)
    E = np.asarray(sorted({ekey(f[k], f[(k + 1) % len(f)])
                           for f in cage.faces for k in range(len(f))}), int)
    if not len(E):
        return 0.0, 0.0
    A, B = V[E[:, 0]], V[E[:, 1]]
    size = float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0
    limit = size if limit is None else limit

    def one(p, q, d):
        d = d / (np.linalg.norm(d) or 1.0)
        t = p - q
        t = t - (t @ d) * d
        L = float(np.linalg.norm(t))
        if L < 1e-12:
            return 0.0
        t /= L
        n = np.cross(t, d)
        sa, sb = (A - p) @ n, (B - p) @ n
        cross = (sa * sb) <= 0
        den = sa - sb
        ok = cross & (np.abs(den) > 1e-15)
        if not ok.any():
            return 0.0
        k = np.where(ok)[0]
        X = A[k] + (B[k] - A[k]) * (sa[k] / den[k])[:, None]
        u = (X - p) @ t
        w = (X - p) @ d
        good = (u > 1e-9 * size) & (np.abs(w) <= reach)
        if not good.any():
            return 0.0
        first = float(u[good].min())
        return first * 1.02 + 1e-6 * size if first <= limit else 0.0

    return one(P[0], P[1], D[0]), one(P[-1], P[-2], D[-1])


def curve_sheet(P, dirs, reach, closed=False, extend=0.0, n=96):
    """The surface swept by the curve ``P`` along ``dirs`` (one direction, or one per
    point), ``reach`` each way: what cuts a body along a curve drawn on it or seen
    through it. ``extend``: open ends carried on straight that far (so the cut goes
    right across the body); a pair gives the start and the end their own length."""
    P = np.asarray(P, float).reshape(-1, 3)
    if len(P) < 2:
        return None
    from .sketch import resample
    P = np.asarray(resample(P, max(3, min(n, len(P))), closed), float)
    D = np.asarray(dirs, float)
    if D.ndim == 1:
        D = np.repeat(D[None, :], len(P), axis=0)
    elif len(D) != len(P):
        D = np.repeat(np.mean(D, axis=0)[None, :], len(P), axis=0)
    D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-12)
    ext0, ext1 = (extend, extend) if np.isscalar(extend) else extend
    if (ext0 > 0 or ext1 > 0) and not closed:
        def carry(p, q, d, far):
            t = p - q
            t = t - (t @ d) * d
            L = np.linalg.norm(t)
            return p + t / L * far if L > 1e-12 else p
        if ext0 > 0:
            P = np.vstack([carry(P[0], P[1], D[0], ext0), P])
            D = np.vstack([D[:1], D])
        if ext1 > 0:
            P = np.vstack([P, carry(P[-1], P[-2], D[-1], ext1)])
            D = np.vstack([D, D[-1:]])
    m = len(P)
    V = [tuple(p - d * reach) for p, d in zip(P, D)] + \
        [tuple(p + d * reach) for p, d in zip(P, D)]
    F = []
    for i in range(m if closed else m - 1):
        j = (i + 1) % m
        F.append((i, j, m + j, m + i))
    return Cage(V, F)


def _seg_tris(p, q, V, T):
    """Where the segment p-q first crosses the triangles: (t along p-q) or None."""
    d = q - p
    a = V[T[:, 0]]
    e1 = V[T[:, 1]] - a
    e2 = V[T[:, 2]] - a
    h = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = p - a
    u = np.einsum("ij,ij->i", s, h) * inv
    w = np.cross(s, e1)
    v = (w @ d) * inv
    t = np.einsum("ij,ij->i", e2, w) * inv
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > 1e-9) & (t < 1 - 1e-9)
    if not hit.any():
        return None
    tt = np.where(hit, t, np.inf)
    k = int(np.argmin(tt))
    return float(tt[k]), k


def _seg_tris_all(p, q, V, T, gap=1e-6, ends=False):
    """Every place the segment crosses the triangles: sorted [(t, triangle)], one per
    crossing (the two triangles of a quad meeting there count once)."""
    d = q - p
    a = V[T[:, 0]]
    e1 = V[T[:, 1]] - a
    e2 = V[T[:, 2]] - a
    h = np.cross(d, e2)
    det = np.einsum("ij,ij->i", e1, h)
    ok = np.abs(det) > 1e-14
    inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
    s = p - a
    u = np.einsum("ij,ij->i", s, h) * inv
    w = np.cross(s, e1)
    v = (w @ d) * inv
    t = np.einsum("ij,ij->i", e2, w) * inv
    lo, hi = (-1e-9, 1 + 1e-9) if ends else (1e-9, 1 - 1e-9)
    hit = ok & (u >= -1e-9) & (v >= -1e-9) & (u + v <= 1 + 1e-9) & (t > lo) & (t < hi)
    out = []
    for k in np.flatnonzero(hit)[np.argsort(t[hit])]:
        if out and t[k] - out[-1][0] < gap:
            continue
        out.append((float(t[k]), int(k)))
    return out


def knife(cage: Cage, sheet: Cage, seam="none", snap_end=0.15, path_tol=None):
    """New edges where the surface ``sheet`` crosses the cage, the way a knife tool
    does: one new point on each cage edge it crosses (a crossing right next to a corner
    takes the corner, so no sliver of a face is left), each crossed face cut by straight
    edges between its points, paired in their order along the sheet (a face the curve
    crosses twice gets two edges). ``path_tol``: a cut that would stray from the curve
    by more than that inside a face gets points of its own inside the face, on the
    curve, so it bends with it (None: straight cuts). Returns ``(cage, info)``."""
    V = np.asarray(cage.verts, float)
    SV = np.asarray(sheet.verts, float)
    ST, own = _tris_of(SV, sheet.faces)
    lo, hi = SV.min(axis=0), SV.max(axis=0)

    def along(x, tri):
        """Where along the sheet's curve the point lies (sheet face index + share)."""
        f = sheet.faces[int(own[tri])]
        a, b = SV[f[0]], SV[f[1]]
        e = b - a
        L2 = float(e @ e) or 1.0
        return int(own[tri]) + min(1.0, max(0.0, float((x - a) @ e) / L2))

    m2 = len(SV) // 2
    CP = (SV[:m2] + SV[m2:]) / 2.0                # the curve, and its way through
    CD = SV[m2:] - SV[:m2]
    CD = CD / np.maximum(np.linalg.norm(CD, axis=1, keepdims=True), 1e-12)

    ring_sheet = len(sheet.faces) == m2           # a closed curve: places wrap round

    def on_curve(place):
        i = min(int(place), len(sheet.faces) - 1)
        f = sheet.faces[i]
        a, b = int(f[0]), int(f[1])
        t = min(1.0, max(0.0, place - i))
        d = CD[a] * (1 - t) + CD[b] * t
        return CP[a] * (1 - t) + CP[b] * t, d / (np.linalg.norm(d) or 1.0)

    def bend(fpts, pu, pv, xu, xv):
        """Points inside the face, on the curve, from ``xu`` to ``xv`` (ends left out)."""
        if path_tol is None or abs(pv - pu) < 1e-9 or (ring_sheet and
                                                      abs(pv - pu) > len(sheet.faces) / 2):
            return []
        F = np.asarray(fpts, float)
        c = F.mean(axis=0)
        n = np.zeros(3)
        for k in range(len(F)):
            n += np.cross(F[k], F[(k + 1) % len(F)])
        if np.linalg.norm(n) < 1e-12:
            return []
        n /= np.linalg.norm(n)
        lo, hi = sorted((pu, pv))
        places = [lo] + [float(k) for k in range(int(math.floor(lo)) + 1,
                                               int(math.ceil(hi)))] + [hi]
        if pu > pv:
            places = places[::-1]
        path = []
        for pl in places[1:-1]:
            q, d = on_curve(pl)
            dn = float(d @ n)
            if abs(dn) < 0.2:
                return []
            path.append(q + d * float((c - q) @ n) / dn)
        if not path:
            return []
        full = np.vstack([xu, np.asarray(path), xv])

        def simplify(lo_i, hi_i, out):
            a, b = full[lo_i], full[hi_i]
            e = b - a
            L2 = float(e @ e) or 1e-24
            best, at = 0.0, None
            for k in range(lo_i + 1, hi_i):
                w = full[k] - a
                t = min(1.0, max(0.0, float(w @ e) / L2))
                dd = float(np.linalg.norm(w - t * e))
                if dd > best:
                    best, at = dd, k
            if at is not None and best > path_tol:
                simplify(lo_i, at, out)
                out.append(at)
                simplify(at, hi_i, out)
        keep = []
        simplify(0, len(full) - 1, keep)
        return [full[k] for k in keep[:8]]

    pts = [tuple(v) for v in cage.verts]
    on_edge = {}                                  # cage edge -> (new point, place)
    corners = {}                                  # cage point -> place along the sheet
    for e in cage.edge_faces():
        p, q = V[e[0]], V[e[1]]
        if (np.maximum(p, q) < lo).any() or (np.minimum(p, q) > hi).any():
            continue
        hits = _seg_tris_all(p, q, SV, ST, ends=snap_end > 0)
        if not hits:
            continue
        if len(hits) == 1:
            t, tri = hits[0]
            place = along(p + t * (q - p), tri)
            if t < snap_end:
                corners.setdefault(e[0], place)
                continue
            if t > 1 - snap_end:
                corners.setdefault(e[1], place)
                continue
        row = []                                  # along e[0] -> e[1]
        for t, tri in hits:
            x = p + t * (q - p)
            if len(hits) > 1 and (t < snap_end or t > 1 - snap_end):
                corners.setdefault(e[0] if t < 0.5 else e[1], along(x, tri))
                continue
            pts.append(tuple(map(float, x)))
            row.append((len(pts) - 1, along(x, tri)))
        if row:
            on_edge[e] = row
    if not on_edge and not corners:
        return cage, {"cut": False}
    faces, cols, new_edges = [], [], set()
    cut_faces = 0
    for fi, f in enumerate(cage.faces):
        ring, cuts = [], []                       # cuts: (place, ring position, real?)
        m = len(f)
        for k in range(m):
            a, b = f[k], f[(k + 1) % m]
            ring.append(a)
            if a in corners:
                cuts.append((corners[a], len(ring) - 1, False))
            row = on_edge.get(ekey(a, b))
            if row is not None:
                for pid, place in (row if a < b else row[::-1]):
                    ring.append(pid)
                    cuts.append((place, len(ring) - 1, True))
        col = cage.colors[fi] if fi < len(cage.colors) else None
        real = [c for c in cuts if c[2]]
        if len(cuts) % 2 and len(real) % 2 == 0 and real:
            cuts = real                           # a corner left over: the real ones
        cuts.sort()
        chords = []
        for i in range(0, len(cuts) - 1, 2):
            chords.append((ring[cuts[i][1]], ring[cuts[i + 1][1]], cuts[i][0], cuts[i + 1][0]))
        pieces = [list(ring)]
        made = 0
        fpts = [pts[x] for x in f]
        for u, v, pu, pv in chords:
            for n, pc in enumerate(pieces):
                if u in pc and v in pc:
                    i, j = sorted((pc.index(u), pc.index(v)))
                    if j - i in (1, len(pc) - 1):
                        new_edges.add(ekey(u, v))   # the knife runs along this edge
                        made += 1
                        break
                    ids = []
                    for q in bend(fpts, pu, pv, np.asarray(pts[u]), np.asarray(pts[v])):
                        pts.append(tuple(map(float, q)))
                        ids.append(len(pts) - 1)
                    if pc[i] != u:                  # the path runs pc[i] -> pc[j]
                        ids = ids[::-1]
                    one = pc[i:j + 1] + ids[::-1]
                    two = pc[j:] + pc[:i + 1] + ids
                    pieces[n:n + 1] = [x for x in (one, two) if len(x) >= 3]
                    chain = [pc[i]] + ids + [pc[j]]
                    for a2, b2 in zip(chain, chain[1:]):
                        new_edges.add(ekey(a2, b2))
                    made += 1
                    break
        cut_faces += 1 if made else 0
        for pc in pieces:
            faces.append(tuple(pc))
            cols.append(col)
    cr = {}
    for (a, b), sh in cage.creases.items():         # a crease cut stays a crease
        row = on_edge.get(ekey(a, b))
        if row is None:
            cr[(a, b)] = sh
        else:
            chain = [a] + [pid for pid, _pl in row] + [b]   # a < b: row runs a -> b
            for u, v in zip(chain, chain[1:]):
                cr[ekey(u, v)] = sh
    sh = {"sharp": SHARP, "soft": SOFT}.get(seam, 0.0)
    if sh > 0:
        for e in new_edges:
            cr[e] = sh
    out = Cage(pts, faces, cr, cols, cage.sym, cage.vcreases)
    return out, {"cut": cut_faces > 0, "faces": cut_faces,
                 "points": sum(len(r) for r in on_edge.values()), "edges": new_edges}


def _off_sheet(Q, sheet: Cage) -> np.ndarray:
    """How far each point of ``Q`` lies from a sheet made by :func:`curve_sheet`: its
    distance to the curve, seen along the sheet's direction."""
    SV = np.asarray(sheet.verts, float)
    m = len(SV) // 2
    lo, hi = SV[:m], SV[m:]
    P = (lo + hi) / 2.0
    D = hi - lo
    D = D / np.maximum(np.linalg.norm(D, axis=1, keepdims=True), 1e-12)
    Q = np.asarray(Q, float).reshape(-1, 3)
    best = np.full(len(Q), np.inf)
    for f in sheet.faces:
        i, j = int(f[0]), int(f[1])
        d = D[i] + D[j]
        n = np.linalg.norm(d)
        d = d / n if n > 1e-12 else D[i]
        a, e = P[i], P[j] - P[i]
        e = e - (e @ d) * d
        w = Q - a
        w = w - np.outer(w @ d, d)
        L2 = float(e @ e)
        t = np.clip(w @ e / L2, 0.0, 1.0) if L2 > 1e-24 else np.zeros(len(Q))
        best = np.minimum(best, np.linalg.norm(w - np.outer(t, e), axis=1))
    return best


def knife_follow(cage: Cage, sheet: Cage, seam="none", tol=None, max_levels=3,
                 max_faces=4000):
    """:func:`knife`, on a cage made denser first (Catmull-Clark steps: the smooth surface
    does not change) as long as the new edges, straight across each face, stray from the
    curve by more than ``tol`` (default 1.5 % of the piece): a cage face is cut by one
    straight edge, so a wavy curve over a big face needs smaller faces to be followed.
    Returns ``(cage, info)``; ``info["levels"]``: how many steps were taken."""
    V = np.asarray(cage.verts, float)
    if tol is None:
        tol = 0.015 * (float(np.linalg.norm(np.ptp(V, axis=0))) or 1.0)
    work, best = cage, None
    for lev in range(max_levels + 1):
        k, inf = knife(work, sheet, seam, snap_end=0.05, path_tol=0.5 * tol)
        if not inf.get("cut"):
            return (best if best is not None else (k, inf))
        K = np.asarray(k.verts, float)
        E = list(inf.get("edges") or ())
        if E:
            Q = np.vstack([K[a] + (K[b] - K[a]) * s for a, b in E for s in (0.25, 0.5, 0.75)])
            dev = float(_off_sheet(Q, sheet).max())
        else:
            dev = 0.0
        inf["levels"], inf["stray"] = lev, dev
        best = (k, inf)
        if dev <= tol or lev == max_levels or len(work.faces) * 4 > max_faces:
            break
        work = refined(work, 1)
    return best


def split_along(cage: Cage, sheet: Cage, seam="sharp", cap=True):
    """Cut the cage in pieces along the surface ``sheet``, the knife way (new edges on
    the cage where the sheet crosses it, no triangles), then part the faces on each side
    and close each opening with one face. Returns ``(pieces, info)``; ``pieces`` is None
    when the new edges do not go right round the piece."""
    k, info = knife(cage, sheet, "none", snap_end=1e-7)  # every crossing: a closed loop
    if not info.get("cut"):
        return None, {"cut": False}
    cut = set(info["edges"])
    ef = k.edge_faces()
    reg = [-1] * len(k.faces)
    n = 0
    for s0 in range(len(k.faces)):
        if reg[s0] >= 0:
            continue
        stack = [s0]
        reg[s0] = n
        while stack:
            fi = stack.pop()
            f = k.faces[fi]
            for i in range(len(f)):
                e = ekey(f[i], f[(i + 1) % len(f)])
                if e in cut:
                    continue
                for o in ef.get(e, ()):
                    if reg[o] < 0:
                        reg[o] = n
                        stack.append(o)
        n += 1
    if n < 2:
        return None, {"cut": False, "open": True}
    sh = {"sharp": SHARP, "soft": SOFT}.get(seam, 0.0)
    pieces = []
    for r in range(n):
        fs = [fi for fi in range(len(k.faces)) if reg[fi] == r]
        faces = [k.faces[fi] for fi in fs]
        cols = [k.colors[fi] if fi < len(k.colors) else None for fi in fs]
        cr = dict(k.creases)
        if cap:
            nxt = {}
            count = defaultdict(int)
            for f in faces:
                for i in range(len(f)):
                    count[ekey(f[i], f[(i + 1) % len(f)])] += 1
            for f in faces:
                for i in range(len(f)):
                    a, b = f[i], f[(i + 1) % len(f)]
                    if count[ekey(a, b)] == 1 and ekey(a, b) in cut:
                        nxt[b] = a                  # the cap goes the other way round
            seen = set()
            for v0 in list(nxt):
                if v0 in seen:
                    continue
                loop, v = [], v0
                while v not in seen and v in nxt:
                    seen.add(v)
                    loop.append(v)
                    v = nxt[v]
                if len(loop) >= 3 and v == v0:
                    faces.append(tuple(loop))
                    cols.append(None)
                    if sh > 0:
                        for i in range(len(loop)):
                            e = ekey(loop[i], loop[(i + 1) % len(loop)])
                            cr[e] = max(cr.get(e, 0.0), sh)
        c = Cage(k.verts, faces, cr, cols, None, k.vcreases)
        c.prune()
        pieces.append(c)
    return pieces, {"cut": True, "pieces": len(pieces), "lost": 0,
                    "open": [not _closed(c.faces) for c in pieces]}


# ---- keeping the shape after new edges ---------------------------------------------------
def _weights(cage: Cage, levels: int):
    """The (samples x points) matrix: smoothed points (``levels`` steps) from the cage
    points. Smoothing is linear in the points, so three columns per pass."""
    from .ops import build_skin
    n = len(cage.verts)
    cols = []
    for k in range(0, n, 3):
        V = np.zeros((n, 3))
        for j in range(3):
            if k + j < n:
                V[k + j, j] = 1.0
        c = Cage(V, cage.faces, cage.creases, None, None, cage.vcreases)
        S = np.asarray(build_skin(c, levels).verts, float)
        for j in range(3):
            if k + j < n:
                cols.append(S[:, j])
    return np.stack(cols, axis=1)


def refit(new: Cage, old: Cage, levels=3, iters=4, keep=0.02, limit=1200):
    """Move the points of ``new`` (the same piece with more edges) so its smooth surface
    lies back on the surface of ``old``: new edges should not swell or dent the shape.
    ``keep``: how much the points hold to where they are. Skipped on big cages (returns
    ``new`` unchanged)."""
    if len(new.verts) > limit:
        return new
    from .ops import build_skin
    M = _weights(new, levels)
    ref = np.asarray(build_skin(old, levels + 1).verts, float)
    V0 = np.asarray(new.verts, float)
    V = V0.copy()
    size = _size(ref)
    lam = keep * float(np.mean(np.einsum("ij,ij->j", M, M)))
    A = M.T @ M + lam * np.eye(len(V))
    for _ in range(iters):
        L = M @ V
        T = np.empty_like(L)
        for i in range(0, len(L), 256):
            d = ((L[i:i + 256, None, :] - ref[None, :, :]) ** 2).sum(-1)
            T[i:i + 256] = ref[np.argmin(d, axis=1)]
        V = np.linalg.solve(A, M.T @ T + lam * V0)
    if not np.isfinite(V).all() or np.abs(V - V0).max() > 0.25 * size:
        return new
    c = new.copy()
    c.verts = [tuple(map(float, v)) for v in V]
    return c
