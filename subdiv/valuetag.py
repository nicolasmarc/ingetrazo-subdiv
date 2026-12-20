# SPDX-License-Identifier: GPL-3.0-or-later
# Copyright (C) 2026 IngeTrazo contributors.
"""The value tag of a drag: the distance or angle written beside the handle.

While a handle is dragged, the tag shows how far the selection went (in the
document's units) or how far it turned. After the release it stays, and the
value can be typed: a digit, a sign or ``=`` opens a field in place, Enter
replaces the drag by exactly that value (one undo step), Esc leaves it.

Reading and writing the values is pure (no Qt) and tested on its own; the
small field itself (:class:`TagEditor`) is made only inside IngeTrazo.
"""
from __future__ import annotations

import math

#: Keys that start typing a value into the tag (besides the digits).
START_CHARS = set("0123456789-+.,=")


def _units():
    try:
        from core import units
        return units
    except Exception:                                    # noqa: BLE001
        return None


def format_length(metres: float) -> str:
    """A signed distance in the document's units (mm when IngeTrazo has no units module)."""
    u = _units()
    sign = "-" if metres < 0 else ""
    try:
        return sign + u.fmt_len(abs(float(metres)))
    except Exception:                                    # noqa: BLE001
        return f"{float(metres) * 1000.0:.2f} mm"


def format_angle(radians: float) -> str:
    u = _units()
    try:
        return u.format_angle(float(radians), u.unit_setting("angle"),
                              int(u.unit_setting("angle_precision")))
    except Exception:                                    # noqa: BLE001
        return f"{math.degrees(float(radians)):.1f}°"


def edit_text(kind: str, value: float) -> str:
    """The text the field opens with: the value as the user would type it back."""
    if kind == "angle":
        return f"{math.degrees(value):.4g}".replace("e+", "e")
    if kind == "scale":
        return f"{float(value):.4g}"
    u = _units()
    try:
        number = u.length_number(float(value), u.model_unit())
        unit = u.model_unit()
        if unit in ("ft-in", "in-frac", "ft-in-frac"):
            return u.fmt_len(float(value))
        return u.localized(f"{number:.6g}")
    except Exception:                                    # noqa: BLE001
        return f"{value * 1000.0:.6g}"


def parse(kind: str, text: str):
    """A typed value → metres (``kind="length"``) or radians (``"angle"``); None if unreadable.

    A bare number is in the document's unit (degrees for an angle); a unit
    typed with it wins (``25mm``, ``1'6"``, ``0.5 rad``)."""
    u = _units()
    text = (text or "").strip()
    if not text:
        return None
    if u is not None and hasattr(u, "parse"):
        try:
            if kind == "angle":
                with u.unitless_numbers():
                    r = u.parse(text, "angle")
            else:
                r = u.parse(text, "length")
            if r.value is not None and math.isfinite(r.value):
                return float(r.value)
            return None
        except Exception:                                # noqa: BLE001
            pass
    try:
        number = float(text.replace(",", "."))
    except ValueError:
        return None
    return math.radians(number) if kind == "angle" else number / 1000.0


def format_scale(factor: float) -> str:
    """A scale factor as shown in the tag: ×1.25."""
    u = _units()
    text = f"{float(factor):.4g}"
    try:
        text = u.localized(text)
    except Exception:                                    # noqa: BLE001
        pass
    return "×" + text


def parse_scale(text: str, size: float):
    """A typed scale → a factor, or None. A bare number is the factor (``1.5``, ``x2``,
    ``150%``); a length with its unit (``500mm``, ``2'``) is the size wanted, read
    against the current ``size`` (metres)."""
    text = (text or "").strip().lstrip("×xX*").strip()
    if not text:
        return None
    if text.endswith("%"):
        try:
            f = float(text[:-1].strip().replace(",", ".")) / 100.0
        except ValueError:
            return None
        return f if f > 1e-6 else None
    try:
        f = float(text.replace(",", "."))
        return f if f > 1e-6 else None
    except ValueError:
        pass
    if size <= 1e-12:
        return None
    m = parse("length", text)
    if m is None or m <= 1e-12:
        return None
    return float(m) / float(size)


def text_of(kind: str, value: float) -> str:
    if kind == "scale":
        return format_scale(value)
    return format_angle(value) if kind == "angle" else format_length(value)


def make_editor(parent, kind: str, value: float, first: str | None, on_done, parser=None,
                on_tab=None):
    """A small field over ``parent`` (the viewport). ``on_done(value or None)``
    is called once: with the typed value on Enter, None on Esc or when the
    field loses the focus. ``first``: the key that opened it (replaces the text).
    ``parser(text)``: reads the text instead of :func:`parse` (None = unreadable)."""
    from PySide6.QtCore import QEvent, Qt
    from PySide6.QtWidgets import QLineEdit

    class TagEditor(QLineEdit):
        finished = False

        def _end(self, val):
            if self.finished:
                return
            self.finished = True
            self.hide()
            self.deleteLater()
            on_done(val)

        def event(self, ev):                                       # noqa: N802
            if ev.type() == QEvent.ShortcutOverride:
                ev.accept()                    # the model's shortcuts must not take the keys
                return True
            if (on_tab is not None and ev.type() == QEvent.KeyPress
                    and ev.key() in (Qt.Key_Tab, Qt.Key_Backtab)):
                text = self.text().strip()     # Tab: keep this value, go to the next one
                val = (parser(text) if parser is not None else parse(kind, text)) if text else None
                if text and val is None:
                    self.setStyleSheet(self.styleSheet() + "QLineEdit { color: #b00000; }")
                    return True
                if not self.finished:
                    self.finished = True
                    self.hide()
                    self.deleteLater()
                    on_tab(val, ev.key() == Qt.Key_Backtab
                           or bool(ev.modifiers() & Qt.ShiftModifier))
                return True
            return super().event(ev)

        def keyPressEvent(self, ev):                               # noqa: N802
            if ev.key() in (Qt.Key_Return, Qt.Key_Enter):
                val = parser(self.text()) if parser is not None else parse(kind, self.text())
                if val is None:
                    self.setStyleSheet(self.styleSheet() + "QLineEdit { color: #b00000; }")
                    return
                self._end(val)
            elif ev.key() == Qt.Key_Escape:
                self._end(None)
            else:
                super().keyPressEvent(ev)

        def focusOutEvent(self, ev):                               # noqa: N802
            super().focusOutEvent(ev)
            self._end(None)

    ed = TagEditor(parent)
    ed.setStyleSheet("QLineEdit { background: #1f6fd1; color: white; border: 1px solid #0d3f80;"
                     " padding: 1px 4px; selection-background-color: #0d3f80; }")
    ed.setText(first if first is not None else
               ("" if parser is not None else edit_text(kind, value)))
    if first is None:
        ed.selectAll()
    fm = ed.fontMetrics()
    ed.setFixedWidth(max(84, fm.horizontalAdvance(ed.text() + "0000") + 14))
    ed.textChanged.connect(lambda t: ed.setFixedWidth(
        max(84, fm.horizontalAdvance(t + "0000") + 14)))
    return ed
