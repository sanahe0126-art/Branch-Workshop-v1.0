"""冲突处理对话框：两边都留着，由人来选。"""
from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor, QFont
from PyQt5.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPlainTextEdit,
    QPushButton,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from ..core.repo import Repo
from . import theme

MAX_PREVIEW = 200_000


def _decode(data: bytes | None, path: str) -> tuple[str, bool]:
    """返回 (文本, 是否二进制)。"""
    if data is None:
        return "（这一边没有这个文件：可能是对方删除了它）", False
    if b"\x00" in data[:8000]:
        return f"（二进制文件，{len(data)} 字节，无法在这里预览；选一边或两份都留即可）", True
    text = data.decode("utf-8", "replace")
    if len(text) > MAX_PREVIEW:
        text = text[:MAX_PREVIEW] + "\n\n……（文件太长，只显示前面一部分）"
    return text, False


class ConflictDialog(QDialog):
    def __init__(self, repo: Repo, conflicts: list[str], member: str = "", parent=None):
        super().__init__(parent)
        self.repo = repo
        self.conflicts = list(conflicts)
        self.resolved: dict[str, str] = {}
        self.member = member
        self.abandoned = False

        self.setWindowTitle("处理冲突")
        self.resize(980, 680)
        self.setStyleSheet(f"QDialog {{ background:{theme.BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 20, 24, 16)
        layout.setSpacing(10)

        title = QLabel("两个人的改动撞在一起了")
        title.setStyleSheet(f"font-size:19px; font-weight:700; color:{theme.TEXT};")
        layout.addWidget(title)

        sub = QLabel(
            "别担心：两边的提交都完整地保存在仓库里，一个都没丢。\n"
            "你只需要决定下面这几个文件怎么处理——拿我的、拿对方的、还是两份都留着。"
        )
        sub.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px; line-height:160%;")
        sub.setWordWrap(True)
        layout.addWidget(sub)

        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)

        # ---- 左：文件列表 ----
        left = QWidget()
        left_layout = QVBoxLayout(left)
        left_layout.setContentsMargins(0, 0, 0, 0)
        left_layout.setSpacing(6)
        left_label = QLabel("冲突文件")
        left_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
        left_layout.addWidget(left_label)
        self.file_list = QListWidget()
        self.file_list.setStyleSheet(
            f"QListWidget {{ background:{theme.SURFACE}; border:1px solid {theme.BORDER};"
            f" border-radius:10px; padding:6px; }}"
            f"QListWidget::item {{ padding:7px; border-radius:6px; }}"
            f"QListWidget::item:selected {{ background:{theme.SURFACE_3}; }}"
        )
        self.file_list.currentRowChanged.connect(self._on_select)
        left_layout.addWidget(self.file_list, 1)
        splitter.addWidget(left)

        # ---- 右：两栏对比 ----
        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(6)

        panes = QHBoxLayout()
        panes.setSpacing(10)
        self.ours_view = self._pane("我的版本（本机当前分支）", theme.ACCENT, panes)
        self.theirs_view = self._pane("对方的版本（远程仓库）", theme.TEAL, panes)
        right_layout.addLayout(panes, 1)

        actions = QHBoxLayout()
        actions.setSpacing(8)
        self.btn_ours = QPushButton("用我的")
        self.btn_ours.clicked.connect(lambda: self._resolve("ours"))
        self.btn_theirs = QPushButton("用对方的")
        self.btn_theirs.clicked.connect(lambda: self._resolve("theirs"))
        self.btn_both = QPushButton("两份都保留")
        self.btn_both.setProperty("variant", "primary")
        self.btn_both.setToolTip("原文件放我的版本，对方的版本另存为「文件名.对方版本.后缀」")
        self.btn_both.clicked.connect(lambda: self._resolve("both"))
        for btn in (self.btn_ours, self.btn_theirs, self.btn_both):
            actions.addWidget(btn)

        self.progress_label = QLabel("")
        self.progress_label.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
        actions.addSpacing(8)
        actions.addWidget(self.progress_label)
        actions.addStretch(1)
        right_layout.addLayout(actions)
        splitter.addWidget(right)

        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([240, 720])
        layout.addWidget(splitter, 1)

        footer = QHBoxLayout()
        hint = QLabel("提示：「两份都保留」会把对方的版本存成单独的文件，谁都不会丢。")
        hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        footer.addWidget(hint)
        footer.addStretch(1)

        self.cancel_btn = QPushButton("放弃这次合并")
        self.cancel_btn.setProperty("variant", "danger")
        self.cancel_btn.setToolTip("回到合并前的状态，两边的改动都还在")
        self.cancel_btn.clicked.connect(self._abandon)
        footer.addWidget(self.cancel_btn)

        self.finish_btn = QPushButton("完成合并并同步")
        self.finish_btn.setProperty("variant", "primary")
        self.finish_btn.setEnabled(False)
        self.finish_btn.clicked.connect(self.accept)
        footer.addWidget(self.finish_btn)
        layout.addLayout(footer)

        self._reload_list()

    # ------------------------------------------------------------------
    def _pane(self, title: str, color: str, parent_layout) -> QPlainTextEdit:
        box = QWidget()
        box_layout = QVBoxLayout(box)
        box_layout.setContentsMargins(0, 0, 0, 0)
        box_layout.setSpacing(4)
        label = QLabel(title)
        label.setStyleSheet(f"color:{color}; font-size:11.5px; font-weight:600;")
        box_layout.addWidget(label)

        view = QPlainTextEdit()
        view.setReadOnly(True)
        view.setLineWrapMode(QPlainTextEdit.NoWrap)
        font = QFont("Consolas", 9)
        view.setFont(font)
        view.setStyleSheet(
            f"QPlainTextEdit {{ background:{theme.SURFACE}; border:1px solid {theme.BORDER};"
            f" border-radius:10px; padding:8px; color:{theme.TEXT}; }}"
        )
        box_layout.addWidget(view, 1)
        parent_layout.addWidget(box, 1)
        return view

    def _reload_list(self) -> None:
        current = self.file_list.currentItem()
        keep = current.text() if current else None
        self.file_list.blockSignals(True)
        self.file_list.clear()
        for path in self.conflicts:
            done = path in self.resolved
            label = f"{'✓' if done else '●'}  {path}"
            item = QListWidgetItem(label)
            item.setData(Qt.UserRole, path)
            item.setForeground(QColor(theme.TEAL if done else theme.TEXT))
            self.file_list.addItem(item)
            if path == keep:
                self.file_list.setCurrentItem(item)
        self.file_list.blockSignals(False)

        remaining = [p for p in self.conflicts if p not in self.resolved]
        total = len(self.conflicts)
        self.progress_label.setText(f"已处理 {total - len(remaining)} / {total}")
        self.finish_btn.setEnabled(not remaining)
        if remaining and self.file_list.currentRow() < 0:
            self.file_list.setCurrentRow(self._first_unresolved_row())
        elif remaining:
            self._on_select(self.file_list.currentRow())

    def _first_unresolved_row(self) -> int:
        for i in range(self.file_list.count()):
            path = self.file_list.item(i).data(Qt.UserRole)
            if path not in self.resolved:
                return i
        return 0

    def _current_path(self) -> str | None:
        item = self.file_list.currentItem()
        return item.data(Qt.UserRole) if item else None

    def _on_select(self, _row: int) -> None:
        path = self._current_path()
        has = path is not None
        for btn in (self.btn_ours, self.btn_theirs, self.btn_both):
            btn.setEnabled(has)
        if not has:
            self.ours_view.setPlainText("")
            self.theirs_view.setPlainText("")
            return
        ours, _ = _decode(self.repo.blob_bytes(path, 2), path)
        theirs, _ = _decode(self.repo.blob_bytes(path, 3), path)
        self.ours_view.setPlainText(ours)
        self.theirs_view.setPlainText(theirs)

    def _resolve(self, how: str) -> None:
        path = self._current_path()
        if not path:
            return
        if how == "both":
            self.repo.resolve_keep_both(path)
        else:
            self.repo.resolve_take(path, take_theirs=(how == "theirs"))
        self.resolved[path] = how
        self._reload_list()

    def _abandon(self) -> None:
        self.repo.abort_merge()
        self.abandoned = True
        self.reject()