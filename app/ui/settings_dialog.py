"""设置与首次使用引导。"""
from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ..core import gitcmd, ide, storage
from ..core.project import Project
from ..core.settings import Settings, system_proxy
from . import theme
from .module_editor import ModuleEditorDialog
from .widgets import Card


class OnboardingDialog(QDialog):
    """第一次打开软件：填名字和邮箱，写进 Git。"""

    def __init__(self, settings: Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setWindowTitle("欢迎使用树枝工坊")
        self.resize(520, 400)
        self.setStyleSheet(f"QDialog {{ background:{theme.BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 26, 30, 22)
        layout.setSpacing(12)

        mark = QLabel("⑂")
        mark.setStyleSheet(f"color:{theme.ACCENT}; font-size:32px;")
        layout.addWidget(mark)

        title = QLabel("先认识一下")
        title.setStyleSheet(f"font-size:21px; font-weight:700; color:{theme.TEXT};")
        layout.addWidget(title)

        sub = QLabel(
            "这两个信息会写进每一次保存记录里，队友才知道是谁改的。\n"
            "用的是你电脑上 Git 的全局配置，填一次就够了。"
        )
        sub.setWordWrap(True)
        sub.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px; line-height:160%;")
        layout.addWidget(sub)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如：张三")
        self.email_edit = QLineEdit()
        self.email_edit.setPlaceholderText("例如：zhangsan@example.com")

        form = QFormLayout()
        form.setSpacing(10)
        form.setLabelAlignment(Qt.AlignLeft)
        form.addRow(self._label("你的名字"), self.name_edit)
        form.addRow(self._label("邮箱"), self.email_edit)
        layout.addLayout(form)
        layout.addStretch(1)

        self.error = QLabel("")
        self.error.setStyleSheet(f"color:{theme.DANGER}; font-size:11.5px;")
        layout.addWidget(self.error)

        start = QPushButton("开始使用")
        start.setProperty("variant", "primary")
        start.setFixedHeight(38)
        start.clicked.connect(self._accept)
        layout.addWidget(start)

    def _label(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        return lab

    def _accept(self) -> None:
        name = self.name_edit.text().strip()
        email = self.email_edit.text().strip()
        if not name:
            self.error.setText("名字不能空着。")
            return
        if "@" not in email:
            self.error.setText("邮箱格式看起来不对。")
            return
        try:
            gitcmd.run(["config", "--global", "user.name", name], cwd=Path.home())
            gitcmd.run(["config", "--global", "user.email", email], cwd=Path.home())
        except Exception as exc:  # noqa: BLE001
            self.error.setText(f"写入 Git 配置失败：{exc}")
            return
        self.settings.set_identity(name, email)
        self.accept()


class SettingsDialog(QDialog):
    def __init__(self, settings: Settings, project: Project | None = None, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.project = project
        self.moved_to: str | None = None
        self.setWindowTitle("设置")
        self.resize(640, 680)
        self.setStyleSheet(f"QDialog {{ background:{theme.BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 18)
        layout.setSpacing(14)

        title = QLabel("设置")
        title.setStyleSheet(f"font-size:19px; font-weight:700; color:{theme.TEXT};")
        layout.addWidget(title)

        # ---- 身份 ----
        id_card = Card(padding=16)
        id_title = QLabel("我的身份")
        id_title.setStyleSheet(f"font-size:13px; font-weight:600; color:{theme.TEXT};")
        id_card.body().addWidget(id_title)
        self.name_edit = QLineEdit(settings.name)
        self.email_edit = QLineEdit(settings.email)
        form = QFormLayout()
        form.setSpacing(9)
        form.addRow(self._label("名字"), self.name_edit)
        form.addRow(self._label("邮箱"), self.email_edit)
        id_card.body().addLayout(form)
        layout.addWidget(id_card)

        # ---- 工程 ----
        if project is not None:
            pj_card = Card(padding=16)
            pj_title = QLabel("当前工程")
            pj_title.setStyleSheet(f"font-size:13px; font-weight:600; color:{theme.TEXT};")
            pj_card.body().addWidget(pj_title)

            self.ide_edit = QLineEdit(settings.ide_path(str(project.root)) or ide.detect_keil())
            detect = QPushButton("自动检测")
            detect.clicked.connect(self._detect)
            browse = QPushButton("浏览…")
            browse.clicked.connect(self._browse_ide)
            ide_row = QWidget()
            row = QHBoxLayout(ide_row)
            row.setContentsMargins(0, 0, 0, 0)
            row.setSpacing(6)
            row.addWidget(self.ide_edit, 1)
            row.addWidget(detect)
            row.addWidget(browse)

            self.file_edit = QLineEdit(project.ide_project_file)
            self.remote_edit = QLineEdit(_project_remote(project))

            pj_form = QFormLayout()
            pj_form.setSpacing(9)
            pj_form.addRow(self._label("编译软件"), ide_row)
            pj_form.addRow(self._label("工程文件"), self.file_edit)
            pj_form.addRow(self._label("远程仓库"), self.remote_edit)
            pj_card.body().addLayout(pj_form)

            modules_btn = QPushButton("编辑模块（树枝）…")
            modules_btn.clicked.connect(self._edit_modules)
            pj_card.body().addWidget(modules_btn)
            layout.addWidget(pj_card)
        else:
            self.ide_edit = self.file_edit = self.remote_edit = None

        # ---- 存储位置 ----
        store_card = Card(padding=16)
        st_title = QLabel("存储位置")
        st_title.setStyleSheet(f"font-size:13px; font-weight:600; color:{theme.TEXT};")
        store_card.body().addWidget(st_title)

        self.root_edit = QLineEdit(str(settings.project_root()))
        self.root_edit.setPlaceholderText("新工程默认放这里，建议放到空间大的盘")
        root_browse = QPushButton("浏览…")
        root_browse.clicked.connect(self._browse_root)
        root_row = QWidget()
        root_layout = QHBoxLayout(root_row)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(6)
        root_layout.addWidget(self.root_edit, 1)
        root_layout.addWidget(root_browse)

        root_form = QFormLayout()
        root_form.setSpacing(9)
        root_form.addRow(self._label("默认工程目录"), root_row)
        store_card.body().addLayout(root_form)

        st_hint = QLabel("新建工程、克隆队友的工程都会默认放到这个目录；工程目录本身也可以随便填到别的盘。")
        st_hint.setWordWrap(True)
        st_hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px; line-height:150%;")
        store_card.body().addWidget(st_hint)

        if project is not None:
            size_text = "计算中…"
            try:
                size_text = storage.human_size(storage.folder_size(project.root))
            except Exception:
                pass
            self.location_label = QLabel(f"当前工程：{project.root}    占用 {size_text}")
            self.location_label.setWordWrap(True)
            self.location_label.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
            store_card.body().addWidget(self.location_label)

            move_row = QHBoxLayout()
            self.move_btn = QPushButton("移动到新位置…")
            self.move_btn.setToolTip("把整个工程（含 .git 历史）搬到另一个盘或目录")
            self.move_btn.clicked.connect(self._move_project)
            move_row.addWidget(self.move_btn)
            move_row.addStretch(1)
            store_card.body().addLayout(move_row)
        else:
            self.location_label = None
            self.move_btn = None

        layout.addWidget(store_card)

        # ---- 行为 ----
        behavior = Card(padding=16)
        bt = QLabel("使用习惯与网络")
        bt.setStyleSheet(f"font-size:13px; font-weight:600; color:{theme.TEXT};")
        behavior.body().addWidget(bt)
        self.auto_ide = QCheckBox("打开工程时自动启动编译软件")
        self.auto_ide.setChecked(bool(settings.data.get("auto_open_ide", True)))
        behavior.body().addWidget(self.auto_ide)

        self.proxy_edit = QLineEdit(str(settings.data.get("proxy", "")))
        detected = system_proxy()
        self.proxy_edit.setPlaceholderText(
            f"留空表示直连；检测到系统代理：{detected}" if detected else "留空表示直连，例如 http://127.0.0.1:7897"
        )
        use_sys = QPushButton("用系统代理")
        use_sys.clicked.connect(lambda: self.proxy_edit.setText(system_proxy()))
        proxy_row = QWidget()
        proxy_layout = QHBoxLayout(proxy_row)
        proxy_layout.setContentsMargins(0, 0, 0, 0)
        proxy_layout.setSpacing(6)
        proxy_layout.addWidget(self.proxy_edit, 1)
        proxy_layout.addWidget(use_sys)
        proxy_form = QFormLayout()
        proxy_form.setSpacing(8)
        proxy_form.addRow(self._label("网络代理"), proxy_row)
        behavior.body().addLayout(proxy_form)
        proxy_hint = QLabel("国内网络下 git 连 GitHub 常常被重置，填上代理（如 http://127.0.0.1:7897）就能克隆和推送。")
        proxy_hint.setWordWrap(True)
        proxy_hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        behavior.body().addWidget(proxy_hint)

        layout.addWidget(behavior)

        layout.addStretch(1)

        self.hint = QLabel(gitcmd.git_version() or "未检测到 Git")
        self.hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        layout.addWidget(self.hint)

        box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        box.button(QDialogButtonBox.Ok).setText("保存")
        box.button(QDialogButtonBox.Ok).setProperty("variant", "primary")
        box.button(QDialogButtonBox.Cancel).setText("取消")
        box.accepted.connect(self._save)
        box.rejected.connect(self.reject)
        layout.addWidget(box)

    def _label(self, text: str) -> QLabel:
        lab = QLabel(text)
        lab.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        return lab

    def _detect(self) -> None:
        found = ide.detect_keil()
        if found:
            self.ide_edit.setText(found)
        else:
            QMessageBox.information(self, "没找到 Keil", "自动检测失败，请点「浏览」手动指定 UV4.exe。")

    def _browse_ide(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "选择编译软件主程序", "C:\\", "程序 (*.exe)")
        if path:
            self.ide_edit.setText(path)

    # ------------------------------------------------------------ 存储位置
    def _browse_root(self) -> None:
        start = self.root_edit.text().strip() or str(Path.home())
        folder = QFileDialog.getExistingDirectory(self, "选择默认工程目录", start)
        if folder:
            self.root_edit.setText(folder)

    def _move_project(self) -> None:
        if not self.project:
            return
        old = Path(self.project.root)
        parent = QFileDialog.getExistingDirectory(self, "选择新的存放位置", str(old.parent))
        if not parent:
            return
        target = Path(parent) / old.name
        answer = QMessageBox.question(
            self,
            "把工程搬过去？",
            f"从：{old}\n到：{target}\n\n"
            "整个工程（含 .git 历史、模块配置）都会搬过去，Git 记录不会丢。\n"
            "搬完之后软件会自动打开新位置的工程。",
        )
        if answer != QMessageBox.Yes:
            return

        QApplication.setOverrideCursor(Qt.WaitCursor)
        try:
            new_path = storage.move_project(old, parent)
        except Exception as exc:  # noqa: BLE001
            QApplication.restoreOverrideCursor()
            QMessageBox.critical(self, "移动失败", str(exc))
            return
        QApplication.restoreOverrideCursor()

        self.settings.remap_project(str(old), str(new_path))
        self.moved_to = str(new_path)
        self.project.root = new_path
        if self.location_label is not None:
            size = storage.human_size(storage.folder_size(new_path))
            self.location_label.setText(f"当前工程：{new_path}    占用 {size}")
        QMessageBox.information(
            self,
            "搬好了",
            f"工程已经在：\n{new_path}\n\n点「保存」后软件会切到新位置。",
        )

    def _edit_modules(self) -> None:
        if not self.project:
            return
        dlg = ModuleEditorDialog(self.project.modules, self.project.root, self)
        if dlg.exec_() == QDialog.Accepted:
            self.project.set_modules(dlg.result_modules())
            self.project.save()

    def _save(self) -> None:
        self.settings.data["auto_open_ide"] = self.auto_ide.isChecked()
        self.settings.data["proxy"] = self.proxy_edit.text().strip()
        gitcmd.set_proxy(self.settings.data["proxy"])
        root_text = self.root_edit.text().strip()
        if root_text:
            self.settings.data["default_project_root"] = root_text
        self.settings.save()

        name = self.name_edit.text().strip()
        email = self.email_edit.text().strip()
        if name and email:
            try:
                gitcmd.run(["config", "--global", "user.name", name], cwd=Path.home())
                gitcmd.run(["config", "--global", "user.email", email], cwd=Path.home())
            except Exception:
                pass
            self.settings.set_identity(name, email)

        if self.project is not None:
            self.settings.set_ide_path(str(self.project.root), self.ide_edit.text().strip())
            self.project.ide_project_file = self.file_edit.text().strip()
            self.project.save()

            url = self.remote_edit.text().strip()
            from ..core.repo import Repo

            try:
                Repo(self.project.root).set_remote(url)
            except Exception as exc:  # noqa: BLE001
                QMessageBox.warning(self, "远程仓库设置失败", str(exc))
        self.accept()


def _project_remote(project: Project) -> str:
    from ..core.repo import Repo

    try:
        return Repo(project.root).remote_url()
    except Exception:
        return ""