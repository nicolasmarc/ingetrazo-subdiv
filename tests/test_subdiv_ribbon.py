import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
import pytest

pytest.importorskip("PySide6")


def test_ribbon_flip_close_reopen():
    from PySide6.QtWidgets import QApplication, QToolButton, QWidget
    from subdiv.ribbon import Ribbon
    app = QApplication.instance() or QApplication([])
    host = QWidget()
    btns = [QToolButton() for _ in range(6)]
    r = Ribbon(host, "test_ribbon", "T", [btns[:3], btns[3:]], lines=1)
    r.orient = "h"
    r.rebuild()
    wh, hh = r.width(), r.height()
    r.toggle_orientation()
    assert r.orient == "v" and r.height() > hh and r.width() < wh
    assert all(b.parent() is not None for b in btns)
    r.set_shown(False)
    assert not r.isVisible() and not r.wanted()
    r.set_shown(True)
    assert r.wanted()
    del app
