"""Small independent tool palettes ("ribbons") that float over the application, AutoCAD style:
drag them by their grip, flip them horizontal / vertical, close them, and call them back from
the check boxes in the SubD column. They hold the very same tool buttons the column used to
carry (the buttons are moved, not copied, so every connection and state keeps working)."""
from __future__ import annotations

from PySide6.QtCore import QPoint, QRect, QSettings, QSize, QTimer, Qt, Signal
from PySide6.QtGui import QGuiApplication
from PySide6.QtWidgets import (QBoxLayout, QFrame, QGridLayout, QHBoxLayout, QLabel, QLayout,
                               QToolButton, QVBoxLayout, QWidget)

from .lang import T

try:
    from shiboken6 import isValid as shiboken_valid
except ImportError:                                         # pragma: no cover
    def shiboken_valid(_o) -> bool:
        return True

DOCKING = False                # palettes stay floating: docking in the host's toolbars was too fragile
GRIP_PX = 14
BTN_PX = 35                    # a 34 px button and its spacing


def _settings() -> QSettings:
    return QSettings()


class _Grip(QWidget):
    """The strip that drags the palette."""

    def __init__(self, ribbon) -> None:
        super().__init__(ribbon)
        self.ribbon = ribbon
        self._origin = None
        self.setCursor(Qt.SizeAllCursor)
        self.setToolTip(T("Drag to move the palette"))

    def mousePressEvent(self, ev) -> None:                     # noqa: N802
        if ev.button() == Qt.LeftButton:
            self._origin = ev.globalPosition().toPoint() - self.ribbon.pos()
            ev.accept()

    def mouseMoveEvent(self, ev) -> None:                      # noqa: N802
        if self._origin is not None:
            self.ribbon.move(self.ribbon.clamped(ev.globalPosition().toPoint() - self._origin))
            ev.accept()

    def mouseReleaseEvent(self, ev) -> None:                   # noqa: N802
        if self._origin is not None:
            self._origin = None
            area = self.ribbon.area_near() if DOCKING else None
            if area is not None:                       # dropped on a window edge: dock there
                self.ribbon.dock(area)
            else:
                self.ribbon.save_state()
            ev.accept()

    def paintEvent(self, ev) -> None:                          # noqa: N802
        from PySide6.QtGui import QColor, QPainter
        p = QPainter(self)
        p.setPen(Qt.NoPen)
        p.setBrush(QColor(120, 120, 120, 170))
        w, h = self.width(), self.height()
        if self.ribbon.orient == "h":                 # a vertical strip: dots one above the other
            for k in range(3):
                p.drawEllipse(w // 2 - 4, 6 + k * 6, 3, 3)
                p.drawEllipse(w // 2 + 1, 6 + k * 6, 3, 3)
        else:                                          # a horizontal strip: dots side by side
            for k in range(3):
                p.drawEllipse(w // 2 - 11 + k * 8, h // 2 - 4, 3, 3)
                p.drawEllipse(w // 2 - 11 + k * 8, h // 2 + 1, 3, 3)
        p.end()


class _SizeHandle(QWidget):
    """The strip at the far end of a ribbon: drag to spread the icons over more lines (or
    back over one), double-click for the original size."""

    def __init__(self, ribbon) -> None:
        super().__init__(ribbon)
        self.ribbon = ribbon
        self._start = None
        self.setToolTip(T("Drag to change the number of lines, double-click: original size"))

    def mousePressEvent(self, ev) -> None:                     # noqa: N802
        if ev.button() == Qt.LeftButton:
            self._start = (ev.globalPosition().toPoint(),
                           self.ribbon.width() if self.ribbon.orient == "h" else self.ribbon.height())
            ev.accept()

    def mouseMoveEvent(self, ev) -> None:                      # noqa: N802
        if self._start is not None:
            d = ev.globalPosition().toPoint() - self._start[0]
            self.ribbon.set_length(self._start[1] + (d.x() if self.ribbon.orient == "h" else d.y()))
            ev.accept()

    def mouseReleaseEvent(self, ev) -> None:                   # noqa: N802
        if self._start is not None:
            self._start = None
            self.ribbon.save_state()
            ev.accept()

    def mouseDoubleClickEvent(self, ev) -> None:               # noqa: N802
        self.ribbon.original_size()
        ev.accept()

    def paintEvent(self, ev) -> None:                          # noqa: N802
        from PySide6.QtGui import QColor, QPainter
        p = QPainter(self)
        p.setPen(QColor(130, 130, 130))
        w, h = self.width(), self.height()
        if self.ribbon.orient == "h":
            for x in (w // 2 - 1, w // 2 + 1):
                p.drawLine(x, 6, x, h - 6)
        else:
            for y in (h // 2 - 1, h // 2 + 1):
                p.drawLine(6, y, w - 6, y)
        p.end()


class Ribbon(QFrame):
    """One floating palette. ``groups`` is a list of lists of tool buttons; a thin separator
    stands between groups. ``lines`` is how many rows (horizontal) or columns (vertical) the
    buttons of a group are spread over."""

    visibility_changed = Signal(bool)

    def __init__(self, parent, key: str, title: str, groups, lines: int = 1, order: int = 0) -> None:
        super().__init__(parent, Qt.Tool | Qt.FramelessWindowHint | Qt.WindowDoesNotAcceptFocus)
        self.setAttribute(Qt.WA_ShowWithoutActivating, True)
        self.key = key
        self.title = title
        self.groups = [list(g) for g in groups]
        self.lines0 = max(1, int(lines))              # the original number of lines
        self.lines = self.lines0
        self.order = order
        st = _settings()
        self.orient = str(st.value(f"subdiv/ribbon/{key}/orient", "h"))
        if self.orient not in ("h", "v"):
            self.orient = "h"
        try:
            self.lines = max(1, min(4, int(st.value(f"subdiv/ribbon/{key}/lines", self.lines0))))
        except (TypeError, ValueError):
            self.lines = self.lines0
        self.setFrameShape(QFrame.StyledPanel)
        self.setFrameShadow(QFrame.Raised)
        self.setToolTip("")
        self._grip = _Grip(self)
        self._flip = QToolButton(self)
        self._flip.setText("⇄")
        self._flip.setAutoRaise(True)
        self._flip.setFixedSize(GRIP_PX, GRIP_PX)
        self._flip.setStyleSheet('padding:0;')
        self._flip.setToolTip(T("Horizontal / vertical"))
        self._flip.clicked.connect(self.toggle_orientation)
        self._close = QToolButton(self)
        self._close.setText("✕")
        self._close.setAutoRaise(True)
        self._close.setFixedSize(GRIP_PX, GRIP_PX)
        self._close.setStyleSheet('padding:0;')
        self._close.setToolTip(T("Close the palette (call it back from the SubD column)"))
        self._close.clicked.connect(lambda: self.set_shown(False))
        self.bar = None                                   # the native toolbar while docked
        self._act = None                                  # the toolbar's action holding the strip
        self._size = _SizeHandle(self)
        self._head = QWidget(self)                        # close, flip, grip
        self._head_lay = QBoxLayout(QBoxLayout.TopToBottom, self._head)
        self._head_lay.setContentsMargins(0, 0, 0, 0)
        self._head_lay.setSpacing(0)
        self._head_lay.addWidget(self._close)
        self._head_lay.addWidget(self._flip)
        self._head_lay.addWidget(self._grip, 1)
        # the strip holds every icon and lives either here or in a native toolbar; it is never
        # deleted with the toolbar (a toolbar deletes the widgets it holds)
        self._strip = QWidget(self)
        self._strip_lay = QBoxLayout(QBoxLayout.LeftToRight, self._strip)
        self._strip_lay.setContentsMargins(0, 0, 0, 0)
        self._strip_lay.setSpacing(3)
        self._outer = QBoxLayout(QBoxLayout.LeftToRight, self)
        self._outer.setContentsMargins(2, 2, 2, 2)
        self._outer.setSpacing(2)
        self._outer.setSizeConstraint(QLayout.SetFixedSize)   # the palette is exactly as big as its icons
        self._outer.addWidget(self._head)
        self._outer.addWidget(self._strip)
        self._outer.addWidget(self._size)
        self.rebuild()

    # ---- layout --------------------------------------------------------------------------
    def rebuild(self) -> None:
        horiz = self.orient == "h"
        strip = self._strip
        for b in (b for g in self.groups for b in g):
            b.setParent(strip)                     # keep the buttons alive across the rebuild
        lay = self._strip_lay
        while lay.count():
            item = lay.takeAt(0)
            w = item.widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        lay.setDirection(QBoxLayout.LeftToRight if horiz else QBoxLayout.TopToBottom)
        self._outer.setDirection(QBoxLayout.LeftToRight if horiz else QBoxLayout.TopToBottom)
        self._head_lay.setDirection(QBoxLayout.TopToBottom if horiz else QBoxLayout.LeftToRight)
        self._grip.setMinimumSize(GRIP_PX if horiz else 10, 10 if horiz else GRIP_PX)
        self._size.setCursor(Qt.SizeHorCursor if horiz else Qt.SizeVerCursor)
        self._size.setMinimumSize(5 if horiz else 10, 10 if horiz else 5)
        lines = 1 if self.bar is not None else self.lines
        for gi, group in enumerate(self.groups):
            if gi:
                sep = QFrame(strip)
                sep.setFrameShape(QFrame.VLine if horiz else QFrame.HLine)
                sep.setFrameShadow(QFrame.Sunken)
                lay.addWidget(sep)
            cell = QWidget(strip)
            grid = QGridLayout(cell)
            grid.setContentsMargins(0, 0, 0, 0)
            grid.setSpacing(1)
            per = -(-len(group) // lines)                  # buttons along one line
            for i, b in enumerate(group):
                b.setParent(cell)
                line, pos = divmod(i, per)
                grid.addWidget(b, line if horiz else pos, pos if horiz else line)
                b.show()
            lay.addWidget(cell)
        if self.bar is None:
            strip.setMinimumSize(0, 0)
            strip.setMaximumSize(16777215, 16777215)
            self._outer.invalidate()
            self._outer.activate()
            self.resize(self._outer.sizeHint())
            self.updateGeometry()
        else:
            # in a toolbar the strip keeps exactly its own size: a toolbar stretched the old
            # one across the whole window when it was dropped on another side
            main = sum(len(g) for g in self.groups) * BTN_PX + 6 * (len(self.groups) - 1)
            strip.setFixedSize(QSize(main, BTN_PX) if horiz else QSize(BTN_PX, main))
            strip.updateGeometry()
            self.bar.updateGeometry()
            self.bar.adjustSize()
            QTimer.singleShot(0, lambda: self.bar is not None and self.bar.adjustSize())

    def length_for(self, lines: int) -> int:
        """Length along the ribbon (px) when each group is spread over ``lines`` lines."""
        n = sum(-(-len(g) // lines) * BTN_PX for g in self.groups)
        return n + 6 * (len(self.groups) - 1) + GRIP_PX + 14

    def set_length(self, length: int) -> None:
        """The user stretched or shrank the ribbon: choose the number of lines that fits."""
        best = 4
        for k in (1, 2, 3, 4):
            if self.length_for(k) <= length:
                best = k
                break
        if best != self.lines:
            self.lines = best
            self.rebuild()

    def original_size(self) -> None:
        self.lines = self.lines0
        self.rebuild()
        self.move(self.clamped(self.pos()))
        self.save_state()

    def contextMenuEvent(self, ev) -> None:                      # noqa: N802
        from PySide6.QtWidgets import QMenu
        m = QMenu(self)
        m.addAction(T("Horizontal / vertical"), self.toggle_orientation)
        m.addAction(T("Original size"), self.original_size)
        if DOCKING:
            m.addAction(T("Dock in the toolbars"), lambda: self.dock(self.area_near() or (
                Qt.LeftToolBarArea if self.orient == "v" else Qt.TopToolBarArea)))
        m.addAction(T("Close the palette (call it back from the SubD column)"),
                    lambda: self.set_shown(False))
        m.exec(ev.globalPos())

    # ---- docking in the application's own toolbar areas ----------------------------------
    def _window(self):
        win = self.parentWidget()
        from PySide6.QtWidgets import QMainWindow
        return win if isinstance(win, QMainWindow) else None

    def area_near(self):
        """The window edge a dropped ribbon belongs to (a Qt.ToolBarArea) or None: the ribbon's
        centre is beyond the work area (over the toolbars, the left strip, the panels) or
        its edge touches the work area's border."""
        win = self._window()
        if win is None:
            return None
        cw = win.centralWidget()
        base = cw if cw is not None else win
        tl = base.mapToGlobal(QPoint(0, 0))
        rect = QRect(tl, base.size())
        r = QRect(self.pos(), self.size())
        c = r.center()
        near = 22
        if c.y() < rect.top() or abs(r.top() - rect.top()) <= near:
            return Qt.TopToolBarArea
        if c.x() < rect.left() or abs(r.left() - rect.left()) <= near:
            return Qt.LeftToolBarArea
        if c.x() > rect.right() or abs(r.right() - rect.right()) <= near:
            return Qt.RightToolBarArea
        if c.y() > rect.bottom() or abs(r.bottom() - rect.bottom()) <= near:
            return Qt.BottomToolBarArea
        return None

    def is_docked(self) -> bool:
        return self.bar is not None

    def dock(self, area=None) -> None:
        win = self._window()
        if win is None or self.bar is not None:
            return
        from PySide6.QtWidgets import QToolBar
        area = area or (Qt.LeftToolBarArea if self.orient == "v" else Qt.TopToolBarArea)
        bar = QToolBar(self.title, win)
        bar.setObjectName("subdiv_ribbon_" + self.key)
        bar.setFloatable(False)
        bar.setIconSize(QSize(26, 26))
        bar.setContextMenuPolicy(Qt.CustomContextMenu)
        bar.customContextMenuRequested.connect(lambda pos, b=bar: self._bar_menu(b.mapToGlobal(pos)))
        self._outer.removeWidget(self._strip)
        if self._act is None:
            self._act = bar.addWidget(self._strip)
        else:
            bar.addAction(self._act)
        self.bar = bar
        self.orient = "v" if area in (Qt.LeftToolBarArea, Qt.RightToolBarArea) else "h"
        self.rebuild()
        win.addToolBar(area, bar)
        win.insertToolBarBreak(bar)             # its own row / column, beside the native ones
        bar.orientationChanged.connect(self._bar_orient)
        # should the host ever float the bar, turn it into our own floating ribbon
        bar.topLevelChanged.connect(lambda fl, b=bar: fl and QTimer.singleShot(
            80, lambda: self.undock(b.pos()) if self.bar is b else None))
        self.hide()
        self._strip.show()
        bar.show()
        # the host re-applies its saved layout (visibility included) as extensions arrive:
        # what the Palettes check box says wins
        for ms in (300, 1200, 3000):
            QTimer.singleShot(ms, self._settle)
        name = {Qt.TopToolBarArea: "top", Qt.BottomToolBarArea: "bottom",
                Qt.LeftToolBarArea: "left", Qt.RightToolBarArea: "right"}.get(area, "top")
        _settings().setValue(f"subdiv/ribbon/{self.key}/docked", name)
        _settings().setValue(f"subdiv/ribbon/{self.key}/shown", True)
        self.visibility_changed.emit(True)

    def _settle(self) -> None:
        if self.bar is not None and shiboken_valid(self.bar):
            self.bar.setVisible(self.wanted())

    def _bar_orient(self, o) -> None:
        """The user dragged the toolbar to another side: lay the icons out along it."""
        self.orient = "h" if o == Qt.Horizontal else "v"
        self.rebuild()

    def _bar_menu(self, gpos) -> None:
        from PySide6.QtWidgets import QMenu
        m = QMenu(self.bar)
        m.addAction(T("Float the palette"), self.undock)
        m.addAction(T("Close the palette (call it back from the SubD column)"),
                    lambda: self.set_shown(False))
        m.exec(gpos)

    def undock(self, at=None) -> None:
        bar = self.bar
        if bar is None:
            return
        pos = at or bar.mapToGlobal(QPoint(0, 0)) + QPoint(30, 30)
        self.bar = None
        # take the strip back before the toolbar goes: a toolbar deletes what it holds
        bar.removeAction(self._act)
        self._act.setParent(None)
        self._strip.setParent(self)
        self._outer.insertWidget(1, self._strip)
        self._strip.show()
        win = self._window()
        if win is not None:
            win.removeToolBarBreak(bar)
            win.removeToolBar(bar)
        bar.deleteLater()
        self.rebuild()
        _settings().setValue(f"subdiv/ribbon/{self.key}/docked", "")
        self.move(self.clamped(pos))
        self.show()
        self.raise_()
        self.save_state()
        self.visibility_changed.emit(True)

    def toggle_orientation(self) -> None:
        self.orient = "v" if self.orient == "h" else "h"
        self.lines = self.lines0
        self.fit_lines()
        self.rebuild()
        self.move(self.clamped(self.pos()))
        self.save_state()

    # ---- place, show, remember -----------------------------------------------------------
    def _anchor(self) -> QPoint:
        win = self.parentWidget()
        return win.mapToGlobal(QPoint(0, 0)) if win is not None else QPoint(0, 0)

    def work_rect(self) -> QRect:
        """The area a palette may live in: the window's work area (never over the menus and
        toolbars), else the screen."""
        win = self.parentWidget()
        cw = win.centralWidget() if win is not None and hasattr(win, "centralWidget") else None
        if cw is not None and cw.isVisible():
            return QRect(cw.mapToGlobal(QPoint(0, 0)), cw.size())
        screen = QGuiApplication.primaryScreen()
        return screen.availableGeometry() if screen is not None else QRect(0, 0, 1920, 1080)

    def clamped(self, p: QPoint) -> QPoint:
        """Keep the palette inside the work area (its grip must always stay reachable)."""
        area = self.work_rect()
        x = min(max(p.x(), area.left()), max(area.left(), area.right() - self.width()))
        y = min(max(p.y(), area.top()), max(area.top(), area.bottom() - self.height()))
        return QPoint(x, y)

    def fit_lines(self) -> None:
        """More lines when the palette is longer than the work area."""
        area = self.work_rect()
        room = (area.width() if self.orient == "h" else area.height()) - 12
        for k in (self.lines, self.lines + 1, self.lines + 2, 4):
            if k <= 4 and self.length_for(k) <= room:
                self.lines = k
                break
        else:
            self.lines = 4

    def restore_position(self) -> None:
        st = _settings()
        base = f"subdiv/ribbon/{self.key}"
        win = self.parentWidget()
        if st.contains(base + "/x"):
            rel = QPoint(int(st.value(base + "/x", 0)), int(st.value(base + "/y", 0)))
        else:                                              # first time: stacked at the top left
            rel = QPoint(70, 80 + self.order * 120)
        if win is not None and win.isVisible():
            p = self._anchor() + rel
            cw = win.centralWidget()
            if cw is not None:                      # start inside the work area, not over the bars
                tl = cw.mapToGlobal(QPoint(0, 0))
                p = QPoint(min(max(p.x(), tl.x() + 4), max(tl.x() + 4, tl.x() + cw.width() - self.width())),
                           min(max(p.y(), tl.y() + 4), max(tl.y() + 4, tl.y() + cw.height() - self.height())))
            self.move(self.clamped(p))
        else:
            self.move(rel)

    def save_state(self) -> None:
        st = _settings()
        base = f"subdiv/ribbon/{self.key}"
        rel = self.pos() - self._anchor()
        st.setValue(base + "/x", rel.x())
        st.setValue(base + "/y", rel.y())
        st.setValue(base + "/orient", self.orient)
        st.setValue(base + "/lines", self.lines)
        st.setValue(base + "/shown", self.isVisible())

    def wanted(self) -> bool:
        return str(_settings().value(f"subdiv/ribbon/{self.key}/shown", "true")).lower() \
            in ("true", "1")

    def set_shown(self, on: bool) -> None:
        if self.bar is not None:
            self.bar.setVisible(bool(on))
        elif on:
            saved = str(_settings().value(f"subdiv/ribbon/{self.key}/docked", "")) if DOCKING else ""
            if not DOCKING:
                _settings().setValue(f"subdiv/ribbon/{self.key}/docked", "")
            area = {"top": Qt.TopToolBarArea, "bottom": Qt.BottomToolBarArea,
                    "left": Qt.LeftToolBarArea, "right": Qt.RightToolBarArea}.get(saved)
            if area is not None and self._window() is not None:
                self.dock(area)
            else:
                self.restore_position()
                self.show()
                self.raise_()
        else:
            self.hide()
        _settings().setValue(f"subdiv/ribbon/{self.key}/shown", bool(on))
        self.visibility_changed.emit(bool(on))

    def reset_position(self) -> None:
        if self.bar is not None:
            self.undock()
        st = _settings()
        base = f"subdiv/ribbon/{self.key}"
        for k in ("x", "y"):
            st.remove(f"{base}/{k}")
        self.orient = "h"
        self.lines = self.lines0
        self.rebuild()
        self.restore_position()
        self.save_state()

    def showEvent(self, ev) -> None:                            # noqa: N802
        """A docked ribbon stays hidden: its icons live in the toolbar (the host may show
        its tool windows again, e.g. when the window is restored)."""
        super().showEvent(ev)
        if self.bar is not None:
            QTimer.singleShot(0, self.hide)

    def sizeHint(self) -> QSize:                                # noqa: N802
        return self._outer.sizeHint()
