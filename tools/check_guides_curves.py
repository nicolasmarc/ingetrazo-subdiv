"""Real-window check: the move-handle guides act on chosen sketch curves."""
import os, sys, shutil, tempfile, gc, math, json
tmp = tempfile.mkdtemp()
os.environ["XDG_DATA_HOME"] = tmp; os.environ["XDG_CONFIG_HOME"] = tmp + "/cfg"
os.environ["HOME"] = tmp
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
SRC = os.environ.get("INGETRAZO_SRC", "../ingetrazo-666")
EXT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "subdiv")
SRC = os.path.abspath(SRC); EXT = os.path.abspath(EXT)
shutil.copytree(EXT, f"{tmp}/ingetrazo/plugins/subdiv")
sys.path.insert(0, SRC); os.chdir(SRC)
import numpy as np
from PySide6.QtCore import QEvent, QPointF, Qt
from PySide6.QtGui import QMouseEvent
from PySide6.QtWidgets import QApplication
app = QApplication(sys.argv)
from main import MainWindow
win = MainWindow(); win.resize(1400, 900); win.show()
for _ in range(50): app.processEvents()
win._is_dirty = lambda: False
pn = next(o for o in gc.get_objects() if type(o).__name__ == "SubdPanel")
sk = pn.sketch_panel; vp = pn.app.viewport
sketch = sys.modules[type(pn).__module__.rsplit(".",1)[0] + ".sketch"]
win._on_standard_view("iso") if hasattr(win, "_on_standard_view") else None
sk.curves = [sketch.new_curve(1, "line", "top", 0.0, [[0, 0, 0], [1, 0, 0], [1, 1, 0]], False),
             sketch.new_curve(2, "line", "top", 0.0, [[0, 2, 0], [1, 2, 0]], False),
             sketch.new_curve(3, "line", "top", 0.5, [[2, 2, 0.5], [3, 3, 0.5]], False),
             sketch.new_curve(4, "point", "top", 2.0, [[0.2, 0.3, 2.0]], False)]
sk._save(); sk.sel = 1; sk.picked = [1, 2]
try: win._on_zoom_extents()
except Exception: pass
for _ in range(30): app.processEvents()
ok = True
def check(name, cond, extra=""):
    global ok
    print(("OK  " if cond else "FAIL"), name, extra); ok &= bool(cond)
info = pn._curve_set(); check("curve handle shows", info is not None)
from PySide6.QtGui import QImage, QPainter
calls = []
_orig = type(pn).draw
def spy(self, *a, **k):
    calls.append(1); return _orig(self, *a, **k)
type(pn).draw = spy
vp.repaint()
for _ in range(10): app.processEvents()
print("overlay draw calls:", len(calls))
if not calls:                           # offscreen GL: draw the overlay by hand
    img = QImage(vp.width(), vp.height(), QImage.Format_ARGB32); p = QPainter(img)
    try: _orig(pn, vp, p)
    except TypeError: _orig(pn, p)
    p.end()
for _ in range(10): app.processEvents()
gd = pn.guides
check("guides column shown with curves", gd.isVisible())
h = pn._curve_handles()
mean = np.vstack([np.array(c["pts"]) for c in sk.curves[:2]]).mean(0)
check("centre = middle of curves", np.allclose(h["c"], mean), h["c"])
tip = h["tips"][0]; check("arrow_under finds curve X arrow", pn.arrow_under(tip) == "x")
def px(p):
    xs, ys, f = pn.app.world_to_pixels(np.array([p], float)); return QPointF(float(xs[0]), float(ys[0]))
def click(p):
    q = px(p)
    ev = QMouseEvent(QEvent.MouseButtonPress, q, vp.mapToGlobal(q.toPoint()), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
    mv = QMouseEvent(QEvent.MouseMove, q, vp.mapToGlobal(q.toPoint()), Qt.NoButton, Qt.NoButton, Qt.NoModifier)
    gd.handle(mv, QEvent.MouseMove)
    return gd.handle(ev, QEvent.MouseButtonPress)
# Place the handle on the end of curve 3
gd.pick("anchor"); click([3, 3, 0.5])
h = pn._curve_handles(); check("Place: handle on clicked point", np.allclose(h["c"], [3, 3, 0.5]), h["c"])
# Orient on curve 3's edge (middle)
gd.pick("orient"); click([2.5, 2.5, 0.5])
h = pn._curve_handles(); u = h["unit"][0]
check("Orient: red arrow along the edge", np.allclose(abs(u @ np.array([1, 1, 0]) / math.sqrt(2)), 1.0, atol=1e-6), u)
check("frame() orthonormal", abs(h["unit"][0] @ h["unit"][1]) < 1e-9 and abs(h["unit"][0] @ h["unit"][2]) < 1e-9)
# a drag along the oriented X moves along that direction
before = json.loads(json.dumps(sk.curves))
d = {"curves": True, "ckind": "move", "axis_i": 0, "dir": tuple(h["unit"][0]), "delta": (0, 0, 0)}
mv = pn._curve_transformed(sk.curves[0], {"ckind": "move", "dir": tuple(h["unit"][0])}, 0.5)
check("move along oriented axis", np.allclose(np.array(mv["pts"]) - np.array(sk.curves[0]["pts"]), 0.5 * h["unit"][0]))
# Up to: free (no arrow), to the sketch point (0.2, 0.3, 2)
gd.pick("upto"); click([0.2, 0.3, 2.0])
for _ in range(5): app.processEvents()
after = sk.curves
shift = np.array(after[0]["pts"][0]) - np.array(before[0]["pts"][0])
check("Up to: curves travelled anchor -> target", np.allclose(shift, np.array([0.2, 0.3, 2.0]) - [3, 3, 0.5]), shift)
check("Up to: curve 3 and point stayed", after[2]["pts"] == before[2]["pts"] and after[3]["pts"] == before[3]["pts"])
h = pn._curve_handles(); check("placed handle travelled with the curves", np.allclose(h["c"], [0.2, 0.3, 2.0]), h["c"])
check("offset follows the move", abs(after[0]["offset"] - (0.0 + 1.5)) < 1e-9, after[0]["offset"])
check("value tag kept", pn._tag is not None and pn._tag["drag"].get("curves"))
# undo
vp.history.undo()
for _ in range(5): app.processEvents()
sk.load()
check("undo restores curves", np.allclose(np.array(sk.curves[0]["pts"]), np.array(before[0]["pts"])))
# Up to along an arrow (Z of the world after reset)
gd.pick("reset"); h = pn._curve_handles()
check("reset: world axes", np.allclose(h["unit"][0], [1, 0, 0]))
check("reset: middle of curves", np.allclose(h["c"], np.vstack([np.array(c["pts"]) for c in sk.curves[:2]]).mean(0)))
c0 = h["c"].copy()
gd.pick("upto"); tipz = h["tips"][2]
ev = QMouseEvent(QEvent.MouseButtonPress, tipz, vp.mapToGlobal(tipz.toPoint()), Qt.LeftButton, Qt.LeftButton, Qt.NoModifier)
gd.handle(ev, QEvent.MouseButtonPress)
check("Up to: first click on curve Z arrow", gd.upto_dir is not None and np.allclose(gd.upto_dir, [0, 0, 1]), gd.upto_dir)
vp.repaint()
click([0.2, 0.3, 2.0])
sk.load(); h = pn._curve_handles()
check("Up to along Z: level with target", abs(h["c"][2] - 2.0) < 1e-9 and np.allclose(h["c"][:2], c0[:2]), h["c"])
# cage handle untouched by curve guide key
check("cage frame unchanged (no piece)", pn._hkey() != pn._guide_key())
print("ALL OK" if ok else "SOME FAILED")
win.close()
os._exit(0 if ok else 1)
