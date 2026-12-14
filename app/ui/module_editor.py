"""模块（树枝）编辑器。"""
from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QColor
from PyQt5.QtWidgets import (
    QAbstractItemView,
    QColorDialog,
    QDialog,
    QDialogButtonBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core.modules import PALETTE, Module, autodetect_modules, dedupe_ids
from . import theme


class ModuleEditor(QWidget):
    """模块表格：名称 / 颜色 / 匹配路径。"""

    def __init__(self, modules: list[Module], root: Path | str = "", parent=None):
        super().__init__(parent)
        self.root = Path(root) if root else Path.cwd()
        self.setStyleSheet("background: transparent;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        hint = QLabel(
            "每个模块就是一条树枝。填「匹配路径」告诉软件：改了这些文件，就算这个模块的改动。\n"
            "路径可以写目录（Drivers/Motor）也可以写通配符（Drivers/*/src/*.c）。"
        )
        hint.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px; line-height:150%;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        self.table = QTableWidget(0, 3)
        self.table.setHorizontalHeaderLabels(["模块名称", "颜色", "匹配路径（多个用逗号分隔）"])
        self.table.verticalHeader().setVisible(False)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.DoubleClicked | QAbstractItemView.EditKeyPressed)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.Fixed)
        header.setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.setColumnWidth(1, 64)
        self.table.setMinimumHeight(240)
        layout.addWidget(self.table, 1)

        buttons = QHBoxLayout()
        buttons.setSpacing(8)
        add_btn = QPushButton("＋ 添加模块")
        add_btn.clicked.connect(self.add_row)
        buttons.addWidget(add_btn)

        detect_btn = QPushButton("↻ 自动识别")
        detect_btn.clicked.connect(self.autodetect)
        buttons.addWidget(detect_btn)

        del_btn = QPushButton("删除选中")
        del_btn.setProperty("variant", "danger")
        del_btn.clicked.connect(self.remove_selected)
        buttons.addWidget(del_btn)
        buttons.addStretch(1)
        layout.addLayout(buttons)

        for module in modules:
            self.add_row(module)

    # ------------------------------------------------------------------
    def add_row(self, module: Module | None = None) -> None:
        if module is None:
            index = self.table.rowCount()
            module = Module(
                id=f"module-{index + 1}",
                name=f"模块 {index + 1}",
                color=PALETTE[index % len(PALETTE)],
                patterns=[],
            )
        row = self.table.rowCount()
        self.table.insertRow(row)

        name_item = QTableWidgetItem(module.name)
        self.table.setItem(row, 0, name_item)

        color_btn = QPushButton()
        color_btn.setFixedSize(38, 22)
        color_btn.setCursor(Qt.PointingHandCursor)
        color_btn.setStyleSheet(
            f"background:{module.color}; border-radius:6px; border:1px solid {theme.BORDER_LIGHT};"
        )
        color_btn.clicked.connect(lambda _=False, b=color_btn: self._pick_color(b))
        holder = QWidget()
        hl = QHBoxLayout(holder)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.addWidget(color_btn)
        self.table.setCellWidget(row, 1, holder)

        path_item = QTableWidgetItem(", ".join(module.patterns))
        self.table.setItem(row, 2, path_item)

    def _pick_color(self, button: QPushButton) -> None:
        initial = QColor(button.styleSheet().split("background:")[1].split(";")[0].strip())
        color = QColorDialog.getColor(initial, self, "选择模块颜色")
        if color.isValid():
            button.setStyleSheet(
                f"background:{color.name()}; border-radius:6px; border:1px solid {theme.BORDER_LIGHT};"
            )

    def remove_selected(self) -> None:
        rows = sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True)
        for row in rows:
            self.table.removeRow(row)

    def autodetect(self) -> None:
        modules = autodetect_modules(self.root)
        self.table.setRowCount(0)
        for module in modules:
            self.add_row(module)

    # ------------------------------------------------------------------
    def modules(self) -> list[Module]:
        result: list[Module] = []
        for row in range(self.table.rowCount()):
            name_item = self.table.item(row, 0)
            name = (name_item.text() if name_item else "").strip() or f"模块 {row + 1}"
            color = PALETTE[row % len(PALETTE)]
            holder = self.table.cellWidget(row, 1)
            if holder:
                btn = holder.findChild(QPushButton)
                if btn:
                    sheet = btn.styleSheet()
                    if "background:" in sheet:
                        color = sheet.split("background:")[1].split(";")[0].strip()
            path_item = self.table.item(row, 2)
            raw = path_item.text() if path_item else ""
            patterns = [p.strip() for p in raw.replace("，", ",").split(",") if p.strip()]
            result.append(Module(id=f"m{row + 1}", name=name, color=color, patterns=patterns))
        return dedupe_ids(result)


class ModuleEditorDialog(QDialog):
    def __init__(self, modules: list[Module], root: Path | str = "", parent=None):
        super().__init__(parent)
        self.setWindowTitle("编辑模块（树枝）")
        self.resize(680, 480)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(20, 18, 20, 16)
        layout.setSpacing(12)

        self.editor = ModuleEditor(modules, root, self)
        layout.addWidget(self.editor, 1)

        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.button(QDialogButtonBox.Ok).setText("保存")
        box.button(QDialogButtonBox.Ok).setProperty("variant", "primary")
        box.button(QDialogButtonBox.Cancel).setText("取消")
        box.accepted.connect(self.accept)
        box.rejected.connect(self.reject)
        layout.addWidget(box)

    def result_modules(self) -> list[Module]:
        return self.editor.modules()