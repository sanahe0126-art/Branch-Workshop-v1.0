"""保存版本对话框：挑改动 → 写报告 → 存进仓库。"""
from __future__ import annotations

from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QTreeWidget,
    QTreeWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..core import modules as modules_mod
from ..core.reports import Report, build_subject
from . import theme
from .widgets import Chip

STATUS_COLOR = {
    "??": theme.TEAL,
    "A": theme.TEAL,
    "M": theme.ORANGE,
    "D": theme.DANGER,
    "R": theme.BLUE,
    "U": theme.DANGER,
}


class SaveDialog(QDialog):
    def __init__(self, project, changes, member: str, has_remote: bool, parent=None):
        super().__init__(parent)
        self.project = project
        self.changes = changes
        self.has_remote = has_remote
        self.push_requested = False
        self._guard = False

        self.setWindowTitle("保存版本")
        self.resize(740, 700)
        self.setStyleSheet(f"QDialog {{ background:{theme.BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 18)
        layout.setSpacing(12)

        title = QLabel("保存这个版本")
        title.setStyleSheet(f"font-size:19px; font-weight:700; color:{theme.TEXT};")
        layout.addWidget(title)
        self.subtitle = QLabel("")
        self.subtitle.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        layout.addWidget(self.subtitle)

        # ---------------- 改动 ----------------
        files_label = QLabel("这次改动的文件")
        files_label.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
        layout.addWidget(files_label)

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setRootIsDecorated(True)
        self.tree.setIndentation(16)
        self.tree.setStyleSheet(
            f"QTreeWidget {{ background:{theme.SURFACE}; border:1px solid {theme.BORDER};"
            f" border-radius:10px; padding:6px; }}"
            f"QTreeWidget::item {{ height:24px; }}"
        )
        self.tree.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.tree, 1)

        # ---------------- 报告 ----------------
        report_label = QLabel("版本报告（必填）")
        report_label.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
        layout.addWidget(report_label)

        self.function_edit = QPlainTextEdit()
        self.function_edit.setPlaceholderText(
            "用一句话说清这次做了什么，以及为什么。\n例如：增加串口 DMA 接收，解决大数据量时丢包的问题"
        )
        self.function_edit.setFixedHeight(84)
        self.function_edit.textChanged.connect(self._validate)
        layout.addWidget(self.function_edit)

        meta = QWidget()
        meta_layout = QVBoxLayout(meta)
        meta_layout.setContentsMargins(0, 0, 0, 0)
        meta_layout.setSpacing(8)

        modules_row = QHBoxLayout()
        modules_row.setSpacing(8)
        mlab = QLabel("树枝")
        mlab.setFixedWidth(52)
        mlab.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
        modules_row.addWidget(mlab)
        self.chips_holder = QWidget()
        self.chips_layout = QHBoxLayout(self.chips_holder)
        self.chips_layout.setContentsMargins(0, 0, 0, 0)
        self.chips_layout.setSpacing(6)
        modules_row.addWidget(self.chips_holder, 1)
        meta_layout.addLayout(modules_row)

        time_row = QHBoxLayout()
        time_row.setSpacing(8)
        tlab = QLabel("时间轴")
        tlab.setFixedWidth(52)
        tlab.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
        time_row.addWidget(tlab)
        self.time_edit = QLineEdit(Report.now())
        self.time_edit.setReadOnly(True)
        self.time_edit.setFixedHeight(32)
        time_row.addWidget(self.time_edit, 1)
        meta_layout.addLayout(time_row)

        member_row = QHBoxLayout()
        member_row.setSpacing(8)
        nlab = QLabel("成员")
        nlab.setFixedWidth(52)
        nlab.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
        member_row.addWidget(nlab)
        self.member_edit = QLineEdit(member or "未设置")
        self.member_edit.setReadOnly(True)
        self.member_edit.setFixedHeight(32)
        member_row.addWidget(self.member_edit, 1)
        meta_layout.addLayout(member_row)

        layout.addWidget(meta)

        self._populate()

        self.hint = QLabel("")
        self.hint.setStyleSheet(f"color:{theme.DANGER}; font-size:11.5px;")
        layout.addWidget(self.hint)

        # ---------------- 底部 ----------------
        footer = QHBoxLayout()
        footer.setSpacing(8)
        self.auto_push = QCheckBox("保存后自动同步")
        self.auto_push.setChecked(has_remote)
        self.auto_push.setEnabled(has_remote)
        footer.addWidget(self.auto_push)

        self.split_check = QCheckBox("按模块分开记录")
        self.split_check.setToolTip(
            "勾选后，这次改动里有几个模块，就会分成几个节点，各自挂在自己的树枝上。\n"
            "不勾选则合成一个节点，同时标注多个模块。"
        )
        self.split_check.setChecked(self._module_count() > 1)
        self.split_check.setEnabled(self._module_count() > 1)
        footer.addWidget(self.split_check)
        footer.addStretch(1)

        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)

        self.local_btn = QPushButton("仅保存到本机")
        self.local_btn.clicked.connect(lambda: self._accept(False))
        footer.addWidget(self.local_btn)

        self.save_btn = QPushButton("保存并同步")
        self.save_btn.setProperty("variant", "primary")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(lambda: self._accept(True))
        footer.addWidget(self.save_btn)
        layout.addLayout(footer)

        if not has_remote:
            self.save_btn.setText("保存到本机")
            self.save_btn.clicked.disconnect()
            self.save_btn.clicked.connect(lambda: self._accept(False))
            self.auto_push.setChecked(False)

        self._validate()

    # ------------------------------------------------------------------
    def _populate(self) -> None:
        self._guard = True
        self.tree.clear()
        self._change_map = {c.path: c for c in self.changes}
        buckets = modules_mod.group_by_module([c.path for c in self.changes], self.project.modules)
        by_id = {m.id: m for m in self.project.modules}
        order = [m.id for m in self.project.modules if m.id in buckets]
        if "__other__" in buckets:
            order.append("__other__")

        total = 0
        for key in order:
            files = sorted(buckets[key])
            if key == "__other__":
                name, color = "未归类", theme.TEXT_DIM
            else:
                module = by_id.get(key)
                name, color = (module.name, module.color) if module else (key, theme.TEXT_DIM)

            parent = QTreeWidgetItem(self.tree)
            parent.setText(0, f"{name}   ·   {len(files)} 个文件")
            parent.setFlags(parent.flags() | Qt.ItemIsUserCheckable | Qt.ItemIsAutoTristate)
            parent.setCheckState(0, Qt.Checked)
            font = QFont(theme.FONT_FAMILY, 9)
            font.setBold(True)
            parent.setFont(0, font)
            from PyQt5.QtGui import QBrush, QColor

            parent.setForeground(0, QBrush(QColor(color)))

            change_map = self._change_map
            for path in files:
                change = change_map.get(path)
                child = QTreeWidgetItem(parent)
                label = change.label if change else "修改"
                text = f"{path}    [{label}]"
                if change and change.orig:
                    text = f"{change.orig} → {path}    [{label}]"
                child.setText(0, text)
                child.setData(0, Qt.UserRole, path)
                child.setForeground(0, QBrush(QColor(STATUS_COLOR.get(change.code if change else "M", theme.TEXT_MUTED))))
                child.setFlags(child.flags() | Qt.ItemIsUserCheckable)
                child.setCheckState(0, Qt.Checked)
                total += 1

        self._guard = False
        self.subtitle.setText(f"共 {total} 个文件、{len(order)} 个模块有改动。取消勾选可以排除这次不想提交的文件。")
        self._refresh_modules()

    def _on_item_changed(self, item, column) -> None:
        if self._guard:
            return
        self._guard = True
        state = item.checkState(0)
        if item.childCount():  # 父节点：同步给子节点
            for i in range(item.childCount()):
                item.child(i).setCheckState(0, state)
        else:  # 子节点：同步给父节点
            parent = item.parent()
            if parent:
                states = [parent.child(i).checkState(0) for i in range(parent.childCount())]
                if all(s == Qt.Checked for s in states):
                    parent.setCheckState(0, Qt.Checked)
                elif all(s == Qt.Unchecked for s in states):
                    parent.setCheckState(0, Qt.Unchecked)
                else:
                    parent.setCheckState(0, Qt.PartiallyChecked)
        self._guard = False
        self._refresh_modules()
        self._validate()

    def selected_files(self) -> list[str]:
        files: list[str] = []
        for i in range(self.tree.topLevelItemCount()):
            parent = self.tree.topLevelItem(i)
            for j in range(parent.childCount()):
                child = parent.child(j)
                if child.checkState(0) == Qt.Checked:
                    path = child.data(0, Qt.UserRole)
                    files.append(path if path else child.text(0).split("    [")[0])
        return files

    def selected_changes(self) -> list:
        paths = set(self.selected_files())
        return [c for c in self.changes if c.path in paths]

    def _module_count(self) -> int:
        paths = self.selected_files() if hasattr(self, "tree") else [c.path for c in self.changes]
        return len(modules_mod.modules_for_paths(paths, self.project.modules))

    def split_by_module(self) -> bool:
        return self.split_check.isChecked() and self._module_count() > 1

    def _refresh_modules(self) -> None:
        while self.chips_layout.count():
            item = self.chips_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        modules = modules_mod.modules_for_paths(self.selected_files(), self.project.modules)
        if not modules:
            label = QLabel("（没有匹配到模块，会记在「未归类」下）")
            label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
            self.chips_layout.addWidget(label)
        else:
            for module in modules:
                self.chips_layout.addWidget(Chip(module.name, module.color))
        self.chips_layout.addStretch(1)

    def _validate(self) -> None:
        ok = bool(self.function_edit.toPlainText().strip()) and bool(self.selected_files())
        self.save_btn.setEnabled(ok)
        self.local_btn.setEnabled(ok)
        if not self.function_edit.toPlainText().strip():
            self.hint.setText("写一句这次的功能说明，队友才知道你改了什么。")
        elif not self.selected_files():
            self.hint.setText("至少要勾选一个文件。")
        else:
            self.hint.setText("")

    # ------------------------------------------------------------------
    def report(self) -> Report:
        modules = modules_mod.modules_for_paths(self.selected_files(), self.project.modules)
        return Report(
            function=self.function_edit.toPlainText().strip(),
            modules=[m.name for m in modules],
            timestamp=self.time_edit.text().strip() or Report.now(),
            member=self.member_edit.text().strip(),
        )

    def _accept(self, push: bool) -> None:
        if not self.selected_files():
            return
        if not self.function_edit.toPlainText().strip():
            return
        self.push_requested = bool(push) and self.has_remote
        self.accept()

    def message(self) -> str:
        report = self.report()
        subject = build_subject(report.function, report.modules)
        return report.to_message(subject)