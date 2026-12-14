"""时间轴视图：一条树干（主线）+ 每个模块一条树枝。"""
from __future__ import annotations

from PyQt5.QtCore import QPoint, QRect, QRectF, Qt, pyqtSignal
from PyQt5.QtGui import QBrush, QColor, QFont, QFontMetrics, QPainter, QPen
from PyQt5.QtWidgets import QSizePolicy, QWidget

from . import theme


class CommitGraph(QWidget):
    commitClicked = pyqtSignal(object)

    ROW_H = 70
    PAD_TOP = 14

    def __init__(self, parent=None):
        super().__init__(parent)
        self.commits: list = []
        self.modules: list = []
        self.selected_sha: str | None = None
        self.head_sha: str | None = None
        self._rows: list[list[tuple[int, str]]] = []
        self._lanes: list[tuple[str, str]] = []  # (模块名, 颜色)
        self._hover_row = -1
        self.setMouseTracking(True)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    # ------------------------------------------------------------------
    def set_data(self, commits: list, modules: list) -> None:
        self.commits = commits or []
        self.modules = modules or []
        self.head_sha = commits[0].sha if commits else None
        self._rebuild()
        self.setFixedHeight(self.PAD_TOP * 2 + max(1, len(self.commits)) * self.ROW_H)
        self.update()

    def _rebuild(self) -> None:
        color_map = {m.name: m.color for m in self.modules}
        lane_names: list[str] = []
        for commit in self.commits:
            from ..core.reports import Report

            report = Report.from_message("\n".join([commit.subject, "", commit.body]))
            names = report.modules or ["未标注"]
            for name in names:
                if name not in lane_names:
                    lane_names.append(name)
        self._lanes = [(n, color_map.get(n, "#6B7280")) for n in lane_names]
        lane_index = {n: i for i, (n, _c) in enumerate(self._lanes)}

        self._rows = []
        for commit in self.commits:
            from ..core.reports import Report

            report = Report.from_message("\n".join([commit.subject, "", commit.body]))
            names = report.modules or ["未标注"]
            self._rows.append([(lane_index[n], color_map.get(n, "#6B7280")) for n in names if n in lane_index])

    # ------------------------------------------------------------------
    def _gutter_width(self) -> int:
        return 30 + max(1, len(self._lanes)) * 18

    def _lane_x(self, index: int) -> int:
        return 18 + index * 18

    def _row_rect(self, i: int) -> QRect:
        return QRect(0, self.PAD_TOP + i * self.ROW_H, self.width(), self.ROW_H)

    # ------------------------------------------------------------------
    def paintEvent(self, event):  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        if not self.commits:
            self._paint_empty(painter)
            return

        gutter = self._gutter_width()
        trunk_x = self._lane_x(0) - 6

        # ---- 先画树枝的连续竖线（每模块一条，半透明） ----
        for lane, (_name, color) in enumerate(self._lanes):
            rows = [i for i, r in enumerate(self._rows) if any(l == lane for l, _c in r)]
            if not rows:
                continue
            x = self._lane_x(lane)
            y0 = self.PAD_TOP + rows[0] * self.ROW_H + self.ROW_H // 2
            y1 = self.PAD_TOP + rows[-1] * self.ROW_H + self.ROW_H // 2
            pen = QPen(QColor(color))
            pen.setWidth(2)
            col = QColor(color)
            col.setAlpha(70)
            pen.setColor(col)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.drawLine(x, y0, x, y1)

        # ---- 树干 ----
        trunk_pen = QPen(QColor(theme.BORDER_LIGHT))
        trunk_pen.setWidth(2)
        painter.setPen(trunk_pen)
        painter.drawLine(
            trunk_x,
            self.PAD_TOP + self.ROW_H // 2,
            trunk_x,
            self.PAD_TOP + (len(self.commits) - 1) * self.ROW_H + self.ROW_H // 2,
        )

        # ---- 逐行 ----
        for i, commit in enumerate(self.commits):
            rect = self._row_rect(i)
            cy = rect.center().y()

            if commit.sha == self.selected_sha:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(theme.SURFACE_2))
                painter.drawRoundedRect(QRectF(rect).adjusted(4, 6, -4, -6), 10, 10)
            elif i == self._hover_row:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(theme.SURFACE))
                painter.drawRoundedRect(QRectF(rect).adjusted(4, 6, -4, -6), 10, 10)

            # 模块连接到树干的横线 + 节点
            for lane, color in self._rows[i]:
                x = self._lane_x(lane)
                pen = QPen(QColor(color))
                pen.setWidth(2)
                pen.setColor(QColor(color))
                painter.setPen(pen)
                painter.drawLine(trunk_x, cy, x, cy)

                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(color))
                painter.drawEllipse(QPoint(x, cy), 5, 5)
                painter.setBrush(QColor(theme.BG))
                painter.drawEllipse(QPoint(x, cy), 2, 2)

            # 树干节点
            is_head = commit.sha == self.head_sha
            painter.setPen(QPen(QColor(theme.ACCENT if is_head else theme.BORDER_LIGHT), 2))
            painter.setBrush(QColor(theme.ACCENT if is_head else theme.BG))
            painter.drawEllipse(QPoint(trunk_x, cy), 7, 7)
            if is_head:
                painter.setPen(Qt.NoPen)
                painter.setBrush(QColor(theme.ACCENT))
                painter.drawEllipse(QPoint(trunk_x, cy), 3, 3)

            # 文案
            text_x = gutter + 6
            text_w = self.width() - text_x - 16

            subject_font = QFont(theme.FONT_FAMILY, 10)
            subject_font.setBold(i == 0 or commit.sha == self.selected_sha)
            painter.setFont(subject_font)
            painter.setPen(QColor(theme.TEXT if i < 40 else theme.TEXT_MUTED))
            fm = QFontMetrics(subject_font)
            subject = commit.subject or "（无说明）"
            tag_str = ""
            if commit.tags:
                tag_str = "  "
            painter.drawText(
                QRect(text_x, cy - 20, text_w, 20),
                Qt.AlignLeft | Qt.AlignVCenter,
                fm.elidedText(subject, Qt.ElideRight, text_w - 10),
            )
            del tag_str

            meta_font = QFont(theme.FONT_FAMILY, 8)
            painter.setFont(meta_font)
            painter.setPen(QColor(theme.TEXT_DIM))
            fm2 = QFontMetrics(meta_font)
            meta = f"{commit.short} · {commit.author} · {commit.date_text}"
            if commit.tags:
                meta = f"{' / '.join(commit.tags)} · " + meta
            painter.drawText(
                QRect(text_x, cy + 2, text_w, 16),
                Qt.AlignLeft | Qt.AlignVCenter,
                fm2.elidedText(meta, Qt.ElideRight, text_w - 10),
            )

    def _paint_empty(self, painter: QPainter) -> None:
        painter.setPen(QColor(theme.TEXT_DIM))
        font = QFont(theme.FONT_FAMILY, 10)
        painter.setFont(font)
        painter.drawText(self.rect(), Qt.AlignCenter, "还没有任何版本，点右上角「保存版本」开始记录")

    # ------------------------------------------------------------------
    def _row_at(self, y: int) -> int:
        idx = (y - self.PAD_TOP) // self.ROW_H
        return idx if 0 <= idx < len(self.commits) else -1

    def mouseMoveEvent(self, event):  # noqa: N802
        row = self._row_at(event.pos().y())
        if row != self._hover_row:
            self._hover_row = row
            self.setCursor(Qt.PointingHandCursor if row >= 0 else Qt.ArrowCursor)
            self.update()

    def leaveEvent(self, event):  # noqa: N802
        self._hover_row = -1
        self.update()

    def mousePressEvent(self, event):  # noqa: N802
        row = self._row_at(event.pos().y())
        if row >= 0:
            self.selected_sha = self.commits[row].sha
            self.update()
            self.commitClicked.emit(self.commits[row])