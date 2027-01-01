"""Issue #5: on macOS the copy key of a drag is Option (as IngeTrazo's Move tool),
the Ctrl key (Qt's Meta there) or Command; elsewhere only Ctrl."""
import pytest

pytest.importorskip("PySide6")
from PySide6.QtCore import Qt

from subdiv import host


@pytest.mark.parametrize("plat,mods,want", [
    ("darwin", Qt.AltModifier, True), ("darwin", Qt.MetaModifier, True),
    ("darwin", Qt.ControlModifier, True), ("darwin", Qt.NoModifier, False),
    ("win32", Qt.AltModifier, False), ("win32", Qt.MetaModifier, False),
    ("win32", Qt.ControlModifier, True), ("linux", Qt.AltModifier, False),
])
def test_copy_key(monkeypatch, plat, mods, want):
    monkeypatch.setattr("sys.platform", plat)
    assert host.copy_held(mods) is want
