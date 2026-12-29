"""Reading and writing polygon meshes as SubD cages: Wavefront OBJ, PLY (text and binary) and OFF.

Written for cage modelling: polygons are kept as they are (a quad stays a quad), so a mesh
exported by a surface modeller arrives as a cage ready to edit, instead of being cut into
triangles. Pure numpy and the standard library (no Qt); the dialog lives in meshimport.py.

Reading gives a :class:`Mesh` (points, polygons, optional parts by object / group name).
:func:`place` applies the unit, the up axis, a turn about Z, a mirror and the placement;
:func:`to_cage` welds the points and builds the cage.
"""
from __future__ import annotations

import math
import struct
from dataclasses import dataclass, field

import numpy as np

FORMATS = (("OBJ", ".obj"), ("PLY", ".ply"), ("OFF", ".off"))
UNITS = {"m": 1.0, "cm": 0.01, "mm": 0.001, "in": 0.0254, "ft": 0.3048}
UP_AXES = ("z", "y", "x")                 # which file axis points up
PLACEMENTS = ("keep", "centre", "ground")


@dataclass
class Mesh:
    verts: np.ndarray                                   # (n, 3) floats, in the file's units
    faces: list                                         # polygons: tuples of point indices
    parts: list = field(default_factory=list)           # [(name, [face indices])]
    name: str = ""


# ---- reading -----------------------------------------------------------------------------
def read(path) -> Mesh:
    """Read a mesh; the format comes from the file's extension (then from its first bytes)."""
    path = str(path)
    low = path.lower()
    with open(path, "rb") as fh:
        raw = fh.read()
    if low.endswith(".ply") or raw[:3] == b"ply":
        m = read_ply(raw)
    elif low.endswith(".off") or raw[:3] in (b"OFF", b"COF"):
        m = read_off(raw)
    else:
        m = read_obj(raw)
    if not m.faces:
        raise ValueError("The file holds no polygons")
    m.name = path.replace("\\", "/").rsplit("/", 1)[-1].rsplit(".", 1)[0]
    return m


def read_obj(raw) -> Mesh:
    text = raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else raw
    text = text.replace("\\\n", " ")
    verts: list = []
    faces: list = []
    parts: dict = {}
    cur = "default"
    for line in text.splitlines():
        line = line.strip()
        if not line or line[0] == "#":
            continue
        tok = line.split()
        key = tok[0]
        if key == "v" and len(tok) >= 4:
            try:
                verts.append((float(tok[1]), float(tok[2]), float(tok[3])))
            except ValueError:
                continue
        elif key == "f" and len(tok) >= 4:
            ids = []
            for t in tok[1:]:
                try:
                    i = int(t.split("/")[0])
                except ValueError:
                    ids = []
                    break
                ids.append(i - 1 if i > 0 else len(verts) + i)
            if len(ids) >= 3 and all(0 <= i < len(verts) for i in ids):
                parts.setdefault(cur, []).append(len(faces))
                faces.append(tuple(ids))
        elif key in ("o", "g") and len(tok) >= 2:
            cur = " ".join(tok[1:])
    return _compact(Mesh(np.array(verts, dtype=float).reshape(-1, 3), faces,
                         [(k, v) for k, v in parts.items()]))


def read_off(raw) -> Mesh:
    text = raw.decode("utf-8", errors="ignore") if isinstance(raw, (bytes, bytearray)) else raw
    lines = [ln.split("#")[0].strip() for ln in text.splitlines()]
    lines = [ln for ln in lines if ln]
    if not lines or not lines[0].upper().endswith("OFF"):
        raise ValueError("Not an OFF file")
    head = lines[0].split()
    if len(head) >= 3:                         # "OFF nv nf ne" on one line
        counts, rest = head[1:3], lines[1:]
    else:
        counts, rest = lines[1].split()[:2], lines[2:]
    nv, nf = int(counts[0]), int(counts[1])
    verts = np.array([[float(x) for x in ln.split()[:3]] for ln in rest[:nv]],
                     dtype=float).reshape(-1, 3)
    faces = []
    for ln in rest[nv:nv + nf]:
        t = ln.split()
        n = int(t[0])                          # any colour after the indices is ignored
        ids = tuple(int(x) for x in t[1:1 + n])
        if n >= 3 and all(0 <= i < nv for i in ids):
            faces.append(ids)
    return _compact(Mesh(verts, faces, [("default", list(range(len(faces))))]))


_PLY_TYPES = {"char": "b", "int8": "b", "uchar": "B", "uint8": "B", "short": "h", "int16": "h",
              "ushort": "H", "uint16": "H", "int": "i", "int32": "i", "uint": "I", "uint32": "I",
              "float": "f", "float32": "f", "double": "d", "float64": "d"}


def read_ply(raw) -> Mesh:
    head_end = raw.find(b"end_header")
    if head_end < 0:
        raise ValueError("Not a PLY file")
    nl = raw.find(b"\n", head_end)
    header = raw[:head_end].decode("ascii", errors="ignore").splitlines()
    body = raw[nl + 1:]
    fmt = "ascii"
    elements: list = []                     # [name, count, [(prop name, kind, types)]]
    for ln in header:
        t = ln.split()
        if not t:
            continue
        if t[0] == "format":
            fmt = t[1]
        elif t[0] == "element":
            elements.append([t[1], int(t[2]), []])
        elif t[0] == "property" and elements:
            if t[1] == "list":
                elements[-1][2].append((t[4], "list", (t[2], t[3])))
            else:
                elements[-1][2].append((t[2], "scalar", (t[1],)))
    verts = np.zeros((0, 3))
    faces: list = []
    if fmt == "ascii":
        vals = body.decode("ascii", errors="ignore").split()
        k = 0
        for name, count, props in elements:
            rows = []
            for _ in range(count):
                row = {}
                for pname, kind, _ty in props:
                    if kind == "scalar":
                        row[pname] = float(vals[k])
                        k += 1
                    else:
                        n = int(vals[k])
                        row[pname] = [int(x) for x in vals[k + 1:k + 1 + n]]
                        k += 1 + n
                rows.append(row)
            if name == "vertex":
                verts = np.array([[r.get("x", 0.0), r.get("y", 0.0), r.get("z", 0.0)]
                                  for r in rows], dtype=float).reshape(-1, 3)
            elif name == "face":
                faces = [tuple(r.get("vertex_indices") or r.get("vertex_index") or ())
                         for r in rows]
    else:
        end = "<" if "little" in fmt else ">"
        k = 0
        for name, count, props in elements:
            rows = []
            for _ in range(count):
                row = {}
                for pname, kind, ty in props:
                    if kind == "scalar":
                        c = _PLY_TYPES[ty[0]]
                        (v,) = struct.unpack_from(end + c, body, k)
                        k += struct.calcsize(c)
                        row[pname] = float(v)
                    else:
                        cc, ci = _PLY_TYPES[ty[0]], _PLY_TYPES[ty[1]]
                        (n,) = struct.unpack_from(end + cc, body, k)
                        k += struct.calcsize(cc)
                        lst = struct.unpack_from(end + str(n) + ci, body, k)
                        k += n * struct.calcsize(ci)
                        row[pname] = list(lst)
                rows.append(row)
            if name == "vertex":
                verts = np.array([[r.get("x", 0.0), r.get("y", 0.0), r.get("z", 0.0)]
                                  for r in rows], dtype=float).reshape(-1, 3)
            elif name == "face":
                faces = [tuple(r.get("vertex_indices") or r.get("vertex_index") or ())
                         for r in rows]
    n = len(verts)
    faces = [tuple(int(i) for i in f) for f in faces if len(f) >= 3 and all(0 <= i < n for i in f)]
    return _compact(Mesh(verts, faces, [("default", list(range(len(faces))))]))


def _compact(m: Mesh) -> Mesh:
    """Drop the points no polygon uses."""
    if not m.faces:
        return m
    used = np.unique(np.fromiter((i for f in m.faces for i in f), dtype=np.int64))
    if len(used) == len(m.verts):
        return m
    remap = np.full(len(m.verts), -1, dtype=np.int64)
    remap[used] = np.arange(len(used))
    return Mesh(m.verts[used], [tuple(int(remap[i]) for i in f) for f in m.faces], m.parts, m.name)


# ---- placing -----------------------------------------------------------------------------
def up_matrix(up: str) -> np.ndarray:
    """Rotation taking the file's up axis to world Z (a proper rotation: no mirror)."""
    if up == "y":
        return np.array([[1, 0, 0], [0, 0, -1], [0, 1, 0]], dtype=float)     # Y up -> Z up
    if up == "x":
        return np.array([[0, 0, -1], [0, 1, 0], [1, 0, 0]], dtype=float)     # X up -> Z up
    return np.eye(3)


def rotation_z(deg: float) -> np.ndarray:
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s, 0], [s, c, 0], [0, 0, 1]], dtype=float)


def place(verts, unit="m", up="z", turn=0.0, mirror_x=False, placement="keep",
          scale=1.0) -> np.ndarray:
    """File points -> world points (metres): unit and extra scale, up axis, a turn about Z
    in degrees, an optional mirror across X = 0, then the placement: ``keep`` (as is),
    ``centre`` (middle of the bounding box on the origin) or ``ground`` (centred sideways
    and lengthways, lowest point at Z = 0)."""
    v = np.asarray(verts, dtype=float) * (UNITS.get(unit, 1.0) * float(scale))
    v = v @ (rotation_z(turn) @ up_matrix(up)).T
    if mirror_x:
        v = v * np.array([-1.0, 1.0, 1.0])
    if placement in ("centre", "ground") and len(v):
        lo, hi = v.min(axis=0), v.max(axis=0)
        mid = 0.5 * (lo + hi)
        d = -mid if placement == "centre" else np.array([-mid[0], -mid[1], -lo[2]])
        v = v + d
    return v


def guess_unit(verts) -> str:
    """A guess from the size: large numbers are millimetres, middling ones centimetres."""
    if len(verts) == 0:
        return "m"
    size = float(np.ptp(np.asarray(verts, dtype=float), axis=0).max())
    return "mm" if size > 200 else "cm" if size > 20 else "m"


# ---- cages -------------------------------------------------------------------------------
def to_cages(mesh: Mesh, world, split=False, flip=False, weld=1e-6):
    """Build ``[(name, Cage)]`` from the placed points. ``split`` makes one cage per object /
    group name of the file, else one cage for everything. Points closer than ``weld`` metres
    are joined. A mirrored placement would turn the faces inside out: ``flip`` reverses them."""
    from .edit import Cage
    groups = ([(n, idx) for n, idx in mesh.parts if idx] if split and len(mesh.parts) > 1
              else [(mesh.name or "mesh", list(range(len(mesh.faces))))])
    out = []
    step = max(float(weld), 1e-9)
    for name, idx in groups:
        index: dict = {}
        verts: list = []
        faces: list = []
        for fi in idx:
            ids = []
            for i in mesh.faces[fi]:
                p = world[i]
                key = (round(p[0] / step), round(p[1] / step), round(p[2] / step))
                k = index.get(key)
                if k is None:
                    k = index[key] = len(verts)
                    verts.append((float(p[0]), float(p[1]), float(p[2])))
                if not ids or ids[-1] != k:
                    ids.append(k)
            if len(ids) > 1 and ids[0] == ids[-1]:
                ids.pop()
            if len(set(ids)) >= 3:
                faces.append(tuple(reversed(ids)) if flip else tuple(ids))
        if faces:
            cage = Cage(verts, faces)
            cage.orient()
            out.append((name, cage))
    if not out:
        raise ValueError("The file holds no usable polygons")
    return out


# ---- writing -----------------------------------------------------------------------------
def write_obj(path, verts, faces, unit="m", name="cage") -> None:
    k = 1.0 / UNITS.get(unit, 1.0)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write(f"# {name}\no {name}\n")
        for v in verts:
            fh.write(f"v {v[0] * k:.6f} {v[1] * k:.6f} {v[2] * k:.6f}\n")
        for f in faces:
            fh.write("f " + " ".join(str(i + 1) for i in f) + "\n")


def write_ply(path, verts, faces, unit="m", name="cage") -> None:
    k = 1.0 / UNITS.get(unit, 1.0)
    with open(path, "w", encoding="utf-8", newline="\n") as fh:
        fh.write("ply\nformat ascii 1.0\ncomment " + name + "\n")
        fh.write(f"element vertex {len(verts)}\nproperty float x\nproperty float y\n"
                 "property float z\n")
        fh.write(f"element face {len(faces)}\nproperty list uchar int vertex_indices\nend_header\n")
        for v in verts:
            fh.write(f"{v[0] * k:.6f} {v[1] * k:.6f} {v[2] * k:.6f}\n")
        for f in faces:
            fh.write(f"{len(f)} " + " ".join(str(i) for i in f) + "\n")
