"""通用界面组件。"""
from __future__ import annotations

import traceback

from PyQt5.QtCore import QObject, QPoint, QRect, QSize, Qt, QThread, QTimer, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPen, QPixmap
from PyQt5.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from . import theme


def make_icon(char: str, color: str = theme.TEXT, size: int = 20) -> QIcon:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setPen(QColor(color))
    font = QFont(theme.FONT_FAMILY, int(size * 0.62))
    painter.setFont(font)
    painter.drawText(pm.rect(), Qt.AlignCenter, char)
    painter.end()
    return QIcon(pm)


def dot_pixmap(color: str, size: int = 10) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor(color))
    p.setPen(Qt.NoPen)
    p.drawEllipse(0, 0, size, size)
    p.end()
    return pm


class Card(QFrame):
    def __init__(self, parent=None, padding: int = 18, hoverable: bool = False):
        super().__init__(parent)
        self.setObjectName("Card")
        self._layout = QVBoxLayout(self)
        self._layout.setContentsMargins(padding, padding, padding, padding)
        self._layout.setSpacing(10)
        self.set_hoverable(hoverable)

    def set_hoverable(self, on: bool) -> None:
        self.setObjectName("CardHover" if on else "Card")
        if on:
            effect = QGraphicsDropShadowEffect(self)
            effect.setBlurRadius(28)
            effect.setOffset(0, 6)
            effect.setColor(QColor(0, 0, 0, 90))
            self.setGraphicsEffect(effect)
        else:
            self.setGraphicsEffect(None)
        self.style().unpolish(self)
        self.style().polish(self)

    def body(self) -> QVBoxLayout:
        return self._layout


class Chip(QWidget):
    """彩色小标签：● 电机驱动"""

    def __init__(self, text: str, color: str, parent=None):
        super().__init__(parent)
        self.color = color
        self.setFixedHeight(22)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 0, 8, 0)
        layout.setSpacing(5)
        self._dot = QLabel()
        self._dot.setFixedSize(7, 7)
        self._dot.setStyleSheet(f"background:{color}; border-radius:3px;")
        self._label = QLabel(text)
        self._label.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11px;")
        layout.addWidget(self._dot)
        layout.addWidget(self._label)
        self.setStyleSheet(f"background:{theme.SURFACE_2}; border-radius:11px;")
        self.setSizePolicy(QSizePolicy.Maximum, QSizePolicy.Fixed)

    def text(self) -> str:
        return self._label.text()


class SectionHeader(QWidget):
    def __init__(self, title: str, hint: str = "", parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)
        t = QLabel(title)
        t.setObjectName("SectionTitle")
        layout.addWidget(t)
        if hint:
            h = QLabel(hint)
            h.setObjectName("SectionHint")
            layout.addWidget(h)
        layout.addStretch(1)


class Divider(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(1)
        self.setStyleSheet(f"background:{theme.BORDER};")


class Toast(QLabel):
    """浮在窗口底部的提示条。"""

    _current: "Toast | None" = None

    def __init__(self, parent: QWidget, text: str, kind: str = "info"):
        super().__init__(text, parent)
        colors = {
            "info": (theme.SURFACE_3, theme.TEXT),
            "ok": ("#12362F", "#7BF3D4"),
            "error": ("#3A1A22", "#FF9DB0"),
        }
        bg, fg = colors.get(kind, colors["info"])
        self.setStyleSheet(
            f"background:{bg}; color:{fg}; border-radius:9px; padding:10px 18px;"
            f"border:1px solid {theme.BORDER_LIGHT}; font-size:13px;"
        )
        self.setAlignment(Qt.AlignCenter)
        self.adjustSize()
        self.setFixedWidth(min(max(self.width() + 24, 220), parent.width() - 80))
        self.adjustSize()
        self.show()
        self.raise_()
        Toast._current = self
        QTimer.singleShot(2600, self._fade)

    def _fade(self):
        if Toast._current is self:
            Toast._current = None
        self.deleteLater()

    def reposition(self) -> None:
        parent = self.parentWidget()
        if not parent:
            return
        x = (parent.width() - self.width()) // 2
        y = parent.height() - self.height() - 26
        self.move(QPoint(x, y))

    def showEvent(self, event):
        super().showEvent(event)
        self.reposition()


def toast(parent: QWidget, text: str, kind: str = "info") -> Toast:
    # 关掉上一条，避免叠在一起
    if Toast._current is not None:
        try:
            Toast._current.deleteLater()
        except RuntimeError:
            pass
        Toast._current = None
    return Toast(parent, text, kind)


class Worker(QThread):
    """把耗时的 git 操作（网络）放到后台线程。"""

    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self._fn = fn

    def run(self):
        try:
            self.done.emit(self._fn())
        except Exception as exc:  # noqa: BLE001
            detail = str(exc) or exc.__class__.__name__
            traceback.print_exc()
            self.failed.emit(detail)


def run_async(owner: QObject, fn, on_done=None, on_error=None) -> Worker:
    worker = Worker(fn, owner)
    if on_done:
        worker.done.connect(on_done)
    if on_error:
        worker.failed.connect(on_error)
    worker.finished.connect(worker.deleteLater)
    if not hasattr(owner, "_workers"):
        owner._workers = []
    owner._workers = [w for w in owner._workers if w.isRunning()]
    owner._workers.append(worker)
    worker.start()
    return worker


class Avatar(QLabel):
    def __init__(self, name: str, color: str = theme.ACCENT, size: int = 30, parent=None):
        super().__init__(parent)
        text = (name or "?").strip()[:1].upper()
        self.setFixedSize(size, size)
        self.setAlignment(Qt.AlignCenter)
        self.setText(text)
        self.setStyleSheet(
            f"background:{color}; color:white; border-radius:{size // 2}px;"
            f"font-size:{int(size * 0.45)}px; font-weight:600;"
        )


class ElidedLabel(QLabel):
    def __init__(self, text: str, parent=None):
        super().__init__(text, parent)
        self._full = text

    def setText(self, text: str):
        self._full = text
        super().setText(text)

    def paintEvent(self, event):
        painter = QPainter(self)
        metrics = painter.fontMetrics()
        elided = metrics.elidedText(self._full, Qt.ElideRight, self.width())
        painter.setPen(self.palette().color(self.foregroundRole()))
        painter.drawText(self.rect(), int(self.alignment()), elided)


def icon_button(char: str, tip: str = "", color: str = theme.TEXT_MUTED, size: int = 30) -> QPushButton:
    btn = QPushButton(char)
    btn.setFixedSize(size, size)
    btn.setToolTip(tip)
    btn.setCursor(Qt.PointingHandCursor)
    btn.setStyleSheet(f"color:{color}; font-size:14px; padding:0; background:transparent; border:none;")
    return btn


class BranchGlyph(QWidget):
    """首页/空状态用的装饰图：一根树干 + 几条树枝。"""

    def __init__(self, parent=None, width: int = 96, height: int = 110):
        super().__init__(parent)
        self.setFixedSize(width, height)

    def paintEvent(self, event):  # noqa: N802
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()
        trunk_x = 22

        pen = QPen(QColor(theme.BORDER_LIGHT))
        pen.setWidth(2)
        p.setPen(pen)
        p.drawLine(trunk_x, 6, trunk_x, h - 6)

        branches = [
            (0.20, 44, theme.ACCENT),
            (0.42, 68, theme.TEAL),
            (0.64, 52, theme.ORANGE),
        ]
        for ratio, tx, color in branches:
            y = int(h * ratio)
            col = QColor(color)
            col.setAlpha(110)
            pen = QPen(col)
            pen.setWidth(2)
            p.setPen(pen)
            path_y = y
            p.drawLine(trunk_x, path_y, tx, path_y)
            p.setPen(Qt.NoPen)
            p.setBrush(QColor(color))
            p.drawEllipse(QPoint(tx, path_y), 4, 4)

        # 主干节点
        for ratio in (0.14, 0.36, 0.58, 0.80):
            y = int(h * ratio)
            p.setPen(QPen(QColor(theme.BORDER_LIGHT), 2))
            p.setBrush(QColor(theme.BG))
            p.drawEllipse(QPoint(trunk_x, y), 5, 5)