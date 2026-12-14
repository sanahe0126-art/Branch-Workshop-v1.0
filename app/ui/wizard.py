"""新建工程 / 加入工程 的向导。"""
from __future__ import annotations

import re
from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ..core import gitcmd, ide, repo, scaffold
from ..core.modules import autodetect_modules
from ..core.project import Project, find_project_file
from . import theme
from .module_editor import ModuleEditor
from .widgets import Card, Worker, toast


def _field(label: str, widget: QWidget, hint: str = "") -> QWidget:
    box = QWidget()
    layout = QVBoxLayout(box)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(5)
    lab = QLabel(label)
    lab.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
    layout.addWidget(lab)
    layout.addWidget(widget)
    if hint:
        h = QLabel(hint)
        h.setWordWrap(True)
        h.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        layout.addWidget(h)
    return box


class _StepHeader(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.labels: list[QLabel] = []
        titles = ["1  基本信息", "2  模块划分", "3  远程仓库"]
        for i, title in enumerate(titles):
            lab = QLabel(title)
            lab.setStyleSheet("font-size:12px;")
            layout.addWidget(lab)
            self.labels.append(lab)
            if i < len(titles) - 1:
                sep = QLabel("›")
                sep.setStyleSheet(f"color:{theme.TEXT_DIM};")
                layout.addWidget(sep)
        layout.addStretch(1)
        self.set_step(0)

    def set_step(self, index: int) -> None:
        for i, lab in enumerate(self.labels):
            if i == index:
                lab.setStyleSheet(f"color:{theme.ACCENT}; font-size:12px; font-weight:600;")
            elif i < index:
                lab.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
            else:
                lab.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px;")


class CreateProjectDialog(QDialog):
    """把"建树干 + 切树枝 + 连仓库"三件事放在一个向导里。"""

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.project_path: str = ""
        self.setWindowTitle("新建团队工程")
        self.resize(780, 640)
        self.setStyleSheet(f"QDialog {{ background:{theme.BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 18)
        layout.setSpacing(14)

        title = QLabel("新建团队工程")
        title.setStyleSheet(f"font-size:19px; font-weight:700; color:{theme.TEXT};")
        layout.addWidget(title)
        subtitle = QLabel("选好工程目录，剩下的（仓库、规则、模块、远程）交给我。")
        subtitle.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        layout.addWidget(subtitle)

        self.header = _StepHeader()
        layout.addWidget(self.header)

        self.stack = QStackedWidget()
        self.stack.addWidget(self._build_basic_page())
        self.stack.addWidget(self._build_module_page())
        self.stack.addWidget(self._build_remote_page())
        layout.addWidget(self.stack, 1)

        self.status = QLabel("")
        self.status.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.hide()
        layout.addWidget(self.progress)

        footer = QHBoxLayout()
        self.back_btn = QPushButton("上一步")
        self.back_btn.clicked.connect(self._back)
        footer.addWidget(self.back_btn)
        footer.addStretch(1)
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        footer.addWidget(self.cancel_btn)
        self.next_btn = QPushButton("下一步")
        self.next_btn.setProperty("variant", "primary")
        self.next_btn.setCursor(Qt.PointingHandCursor)
        self.next_btn.clicked.connect(self._next)
        footer.addWidget(self.next_btn)
        layout.addLayout(footer)

        self._update_buttons()

    # ------------------------------------------------------------ page 1
    def _build_basic_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(14)

        self.name_edit = QLineEdit()
        self.name_edit.setPlaceholderText("例如：循迹小车")
        self.name_edit.textChanged.connect(self._on_name_changed)

        self.team_edit = QLineEdit()
        self.team_edit.setPlaceholderText("例如：STM32 一队")
        self.team_edit.setText("")

        self.path_edit = QLineEdit()
        self.path_edit.setPlaceholderText("选择或直接输入工程文件夹路径，例如 D:\\STM32\\循迹小车")
        self._path_touched = False
        self.path_edit.textEdited.connect(self._mark_path_touched)
        browse = QPushButton("浏览…")
        browse.clicked.connect(self._pick_folder)
        path_row = QWidget()
        row_layout = QHBoxLayout(path_row)
        row_layout.setContentsMargins(0, 0, 0, 0)
        row_layout.setSpacing(8)
        row_layout.addWidget(self.path_edit, 1)
        row_layout.addWidget(browse)

        self.ide_combo = QComboBox()
        for key, info in ide.IDE_INFO.items():
            self.ide_combo.addItem(info["label"], key)
        self.ide_combo.currentIndexChanged.connect(self._on_ide_changed)

        self.ide_path_edit = QLineEdit()
        self.ide_path_edit.setPlaceholderText("留空则自动查找（Keil: UV4.exe）")
        detect_btn = QPushButton("自动检测")
        detect_btn.clicked.connect(self._detect_ide)
        ide_row = QWidget()
        ide_layout = QHBoxLayout(ide_row)
        ide_layout.setContentsMargins(0, 0, 0, 0)
        ide_layout.setSpacing(8)
        ide_layout.addWidget(self.ide_path_edit, 1)
        ide_layout.addWidget(detect_btn)

        self.project_combo = QComboBox()
        self.project_combo.setEditable(True)
        self.project_combo.setPlaceholderText("选择 .uvprojx 工程文件")

        layout.addWidget(_field("工程名称", self.name_edit, "显示在软件里的名字，之后也能改"))
        layout.addWidget(_field("团队名称", self.team_edit, "会写进 README，方便老师和其他同学认领"))
        default_root = self.settings.project_root()
        layout.addWidget(
            _field(
                "工程目录（可以直接填别的盘）",
                path_row,
                f"默认放在 {default_root}，也可以直接改成 D:\\STM32\\循迹小车 这种路径；大工程建议放空间大的盘",
            )
        )
        layout.addWidget(_field("编译软件", self.ide_combo))
        layout.addWidget(_field("软件路径", ide_row))
        layout.addWidget(_field("工程文件", self.project_combo, "点「打开工程」时用它启动编译软件"))
        layout.addStretch(1)

        auto = ide.detect_keil()
        if auto:
            self.ide_path_edit.setText(auto)
        return page

    def _pick_folder(self) -> None:
        start = (
            self.settings.data.get("last_dir")
            or str(self.settings.project_root())
            or str(Path.home())
        )
        folder = QFileDialog.getExistingDirectory(self, "选择工程目录", start)
        if not folder:
            return
        self._path_touched = True
        self.path_edit.setText(folder)
        self.settings.data["last_dir"] = folder
        self.settings.save()
        if not self.name_edit.text().strip():
            self.name_edit.setText(Path(folder).name)
        self.editor.root = Path(folder)
        self._scan_project_files(Path(folder))
        self._refresh_detection(Path(folder))

    def _mark_path_touched(self, _text: str) -> None:
        self._path_touched = True

    def _on_name_changed(self, text: str) -> None:
        name = text.strip()
        if name and not self._path_touched:
            self.path_edit.setText(str(self.settings.project_root() / name))
        self._update_buttons()

    def _on_ide_changed(self) -> None:
        kind = self.ide_combo.currentData()
        info = ide.IDE_INFO.get(kind, {})
        if kind == "custom":
            self.project_combo.setPlaceholderText(
                "可选：填工程文件相对路径（如 proj/.cproject）；留空则直接打开工程文件夹"
            )
        elif info.get("pattern"):
            self.project_combo.setPlaceholderText(f"选择 {info['pattern']} 文件")
        if kind == "keil":
            path = ide.detect_keil()
            if path and not self.ide_path_edit.text().strip():
                self.ide_path_edit.setText(path)
        self._update_buttons()

    def _detect_ide(self) -> None:
        kind = self.ide_combo.currentData()
        found = ide.resolve_ide("", kind)
        if found:
            self.ide_path_edit.setText(found)
            self.status.setText(f"已找到：{found}")
        else:
            self.status.setText("没检测到，请手动选择编译软件的主程序（Keil 是 UV4.exe）。")
            path, _ = QFileDialog.getOpenFileName(self, "选择编译软件主程序", "C:\\", "程序 (*.exe)")
            if path:
                self.ide_path_edit.setText(path)

    def _scan_project_files(self, root: Path) -> None:
        self.project_combo.clear()
        kind = self.ide_combo.currentData()
        pattern = ide.IDE_INFO.get(kind, {}).get("pattern", "*.uvprojx")
        if not pattern:
            return
        hits = sorted(
            [
                p
                for p in root.rglob(pattern)
                if not any(part in {"Objects", "Listings", "DebugConfig", ".git"} for part in p.parts)
            ],
            key=lambda p: (len(p.parts), str(p)),
        )
        for hit in hits:
            self.project_combo.addItem(hit.relative_to(root).as_posix())
        if not hits:
            found = find_project_file(root)
            if found:
                self.project_combo.addItem(found.relative_to(root).as_posix())

    def _refresh_detection(self, root: Path) -> None:
        self.editor.root = root
        sources = len(
            [p for p in root.rglob("*") if p.suffix.lower() in {".c", ".h", ".s"} and "Objects" not in p.parts]
        )
        self.status.setText(f"检测到 {sources} 个源码文件，{self.project_combo.count()} 个工程文件。")
        if self.stack.currentIndex() == 1 and sources:
            self.editor.autodetect()

    # ------------------------------------------------------------ page 2
    def _build_module_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(10)
        self.editor = ModuleEditor([], Path.cwd())
        layout.addWidget(self.editor, 1)
        return page

    # ------------------------------------------------------------ page 3
    def _build_remote_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 6, 0, 0)
        layout.setSpacing(14)

        self.remote_edit = QLineEdit()
        self.remote_edit.setPlaceholderText("https://github.com/你的账号/工程名.git")

        info = Card(padding=14)
        info.setStyleSheet(
            f"#Card {{ background:{theme.SURFACE_2}; border:1px dashed {theme.BORDER_LIGHT}; border-radius:10px; }}"
        )
        tip = QLabel(
            "还没建远程仓库？\n"
            "1. 打开 GitHub 或 Gitee，新建一个空仓库（不要勾选自动生成 README）\n"
            "2. 复制仓库地址，粘贴到上面\n"
            "3. 点「创建工程」，会自动推送第一版代码\n\n"
            "暂时不填也可以，之后在「设置」里补上。"
        )
        tip.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px; line-height:160%;")
        tip.setWordWrap(True)
        info.body().addWidget(tip)
        layout.addWidget(_field("远程仓库地址（可留空）", self.remote_edit))
        layout.addWidget(info)
        layout.addStretch(1)
        return page

    # ------------------------------------------------------------ flow
    def _update_buttons(self) -> None:
        step = self.stack.currentIndex()
        self.back_btn.setEnabled(step > 0)
        self.next_btn.setText("创建工程" if step == 2 else "下一步")
        self.next_btn.setProperty("variant", "primary")
        self.next_btn.style().unpolish(self.next_btn)
        self.next_btn.style().polish(self.next_btn)

    def _back(self) -> None:
        step = max(0, self.stack.currentIndex() - 1)
        self.stack.setCurrentIndex(step)
        self.header.set_step(step)
        self._update_buttons()

    def _next(self) -> None:
        step = self.stack.currentIndex()
        if step == 0:
            if not self._validate_basic():
                return
            # 模块识别必须基于用户选中的工程目录，而不是软件自己的目录
            self.editor.root = Path(self.path_edit.text())
            self.editor.autodetect()
            self.stack.setCurrentIndex(1)
            self.header.set_step(1)
        elif step == 1:
            modules = self.editor.modules()
            if not modules:
                QMessageBox.warning(self, "还没有模块", "至少留一个模块，不然改动没法归类。")
                return
            empty = [m.name for m in modules if not m.patterns]
            if empty:
                QMessageBox.warning(
                    self,
                    "模块缺少匹配路径",
                    "这些模块还没填匹配路径：\n" + "、".join(empty) + "\n\n填上路径，软件才知道哪些文件算它的。",
                )
                return
            self.stack.setCurrentIndex(2)
            self.header.set_step(2)
        else:
            self._create()
        self._update_buttons()

    def _validate_basic(self) -> bool:
        if not self.name_edit.text().strip():
            QMessageBox.warning(self, "缺少工程名称", "先给工程起个名字。")
            return False
        if not self.path_edit.text().strip():
            QMessageBox.warning(self, "没选目录", "点「浏览」选一个工程文件夹。")
            return False
        root = Path(self.path_edit.text())
        if not root.exists():
            answer = QMessageBox.question(
                self,
                "目录还不存在",
                f"{root}\n\n这个文件夹还没有，现在创建它吗？",
            )
            if answer != QMessageBox.Yes:
                return False
            try:
                root.mkdir(parents=True, exist_ok=True)
            except OSError as exc:
                QMessageBox.critical(self, "创建目录失败", str(exc))
                return False
        if (root / ".git").exists() and not (root / ".gitbranch" / "config.json").exists():
            answer = QMessageBox.question(
                self,
                "这个目录已经是 Git 仓库",
                "检测到这个目录已经在用 Git 了。要继续把它接入树枝工坊吗？\n（只会补上配置文件和 .gitignore，不会动已有历史）",
            )
            if answer != QMessageBox.Yes:
                return False
        return True

    def _create(self) -> None:
        root = Path(self.path_edit.text())
        name = self.name_edit.text().strip()
        team = self.team_edit.text().strip()
        modules = self.editor.modules()
        kind = self.ide_combo.currentData()
        label = self.ide_combo.currentText()
        project_file = self.project_combo.currentText().strip()
        remote = self.remote_edit.text().strip()
        exe = self.ide_path_edit.text().strip()

        self.next_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.progress.show()
        self.status.setText("正在建立仓库、写入规则、做第一次提交…")

        identity = (self.settings.name, self.settings.email) if (self.settings.name and self.settings.email) else None
        if identity is None:
            gname, gemail = gitcmd.global_identity()
            if gname and gemail:
                identity = (gname, gemail)
        if identity is None:
            QMessageBox.warning(
                self,
                "还没有成员身份",
                "先去「设置」里填上你的名字和邮箱，报告里才认得出是谁提交的。",
            )
            return

        self._exe = exe
        self.next_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.progress.show()
        self.status.setText("正在建立仓库、写入规则、做第一次提交…")

        def work():
            project = scaffold.scaffold_project(
                root=root,
                name=name,
                team=team,
                modules=modules,
                ide_kind=kind,
                ide_label=label,
                project_file=project_file,
                identity=identity,
            )
            warning = ""
            if remote:
                r = repo.Repo(root, identity)
                try:
                    r.set_remote(remote)
                    r.push()
                except Exception as exc:  # noqa: BLE001
                    warning = str(exc)
            return project, warning

        self.worker = Worker(work, self)
        self.worker.done.connect(self._on_created)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _on_created(self, result) -> None:
        project, warning = result
        self.progress.hide()
        self.project_path = str(project.root)
        self.settings.touch_recent(str(project.root))
        exe = getattr(self, "_exe", "")
        if exe:
            self.settings.set_ide_path(str(project.root), exe)
        if warning:
            QMessageBox.warning(
                self,
                "本地工程已建好，但推送失败",
                f"{warning}\n\n"
                "本地仓库和第一次提交都已经完成，代码没有丢。\n"
                "之后可以在「设置」里重新填远程地址，再点「同步」。",
            )
        self.accept()

    def _on_failed(self, message: str) -> None:
        self.progress.hide()
        self.next_btn.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        self.status.setText("")
        QMessageBox.critical(self, "创建失败", message)


class JoinProjectDialog(QDialog):
    """加入已有工程：克隆下来就能用。"""

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.project_path = ""
        self.setWindowTitle("加入已有工程")
        self.resize(640, 420)
        self.setStyleSheet(f"QDialog {{ background:{theme.BG}; }}")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(26, 22, 26, 18)
        layout.setSpacing(14)

        title = QLabel("加入已有工程")
        title.setStyleSheet(f"font-size:19px; font-weight:700; color:{theme.TEXT};")
        layout.addWidget(title)
        sub = QLabel("粘贴组长给你的仓库地址，克隆到本地后就能直接打开。")
        sub.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        layout.addWidget(sub)

        self.url_edit = QLineEdit()
        self.url_edit.setPlaceholderText("https://github.com/账号/工程名.git")
        self.url_edit.textChanged.connect(self._on_url_changed)

        self.parent_edit = QLineEdit()
        self.parent_edit.setText(str(self.settings.project_root()))
        browse = QPushButton("浏览…")
        browse.clicked.connect(self._pick_parent)
        parent_row = QWidget()
        row = QHBoxLayout(parent_row)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(8)
        row.addWidget(self.parent_edit, 1)
        row.addWidget(browse)

        self.folder_edit = QLineEdit()
        self.folder_edit.setPlaceholderText("本地文件夹名")
        self._folder_touched = False
        self.folder_edit.textEdited.connect(self._mark_folder_touched)

        layout.addWidget(_field("仓库地址", self.url_edit))
        layout.addWidget(_field("放到哪个文件夹下", parent_row))
        layout.addWidget(_field("文件夹名称", self.folder_edit))

        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11.5px;")
        layout.addWidget(self.status)

        self.progress = QProgressBar()
        self.progress.setRange(0, 0)
        self.progress.setFixedHeight(4)
        self.progress.hide()
        layout.addWidget(self.progress)
        layout.addStretch(1)

        footer = QHBoxLayout()
        footer.addStretch(1)
        cancel = QPushButton("取消")
        cancel.clicked.connect(self.reject)
        footer.addWidget(cancel)
        self.clone_btn = QPushButton("克隆并打开")
        self.clone_btn.setProperty("variant", "primary")
        self.clone_btn.clicked.connect(self._clone)
        footer.addWidget(self.clone_btn)
        layout.addLayout(footer)

    def _mark_folder_touched(self, _text: str) -> None:
        self._folder_touched = True

    def _on_url_changed(self, text: str) -> None:
        # 用户自己改过文件夹名，就不要再覆盖
        if self._folder_touched and self.folder_edit.text().strip():
            return
        raw = text.strip().rstrip("/\\")
        name = re.split(r"[/\\:]", raw)[-1]
        name = re.sub(r"\.git$", "", name)
        if name:
            self.folder_edit.setText(name)

    def _pick_parent(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "选择存放位置", self.parent_edit.text())
        if folder:
            self.parent_edit.setText(folder)

    def _clone(self) -> None:
        url = self.url_edit.text().strip()
        folder = self.folder_edit.text().strip()
        if not url:
            QMessageBox.warning(self, "缺少仓库地址", "把组长给你的仓库地址粘进来。")
            return
        if not folder:
            QMessageBox.warning(self, "缺少文件夹名", "给本地文件夹起个名字。")
            return
        # 只取最后一段，避免用户粘进来一整个路径
        folder = re.split(r"[/\\]", folder)[-1].strip() or "工程"
        self.folder_edit.setText(folder)
        dest = Path(self.parent_edit.text()) / folder
        if dest.exists() and any(dest.iterdir()):
            QMessageBox.warning(self, "文件夹不是空的", f"{dest} 里已经有东西了，换一个名字或位置。")
            return

        self.clone_btn.setEnabled(False)
        self.progress.show()
        self.status.setText("正在克隆，第一次可能要等十几秒…")

        def work():
            dest.parent.mkdir(parents=True, exist_ok=True)
            gitcmd.run(["clone", url, str(dest)], cwd=dest.parent, timeout=600)
            project = Project.load(dest)
            if not project.config_path.exists():
                project.set_modules(autodetect_modules(dest))
                project.save()
            return dest

        self.worker = Worker(work, self)
        self.worker.done.connect(self._on_done)
        self.worker.failed.connect(self._on_failed)
        self.worker.start()

    def _on_done(self, dest) -> None:
        self.progress.hide()
        self.project_path = str(dest)
        self.settings.touch_recent(str(dest))
        self.accept()

    def _on_failed(self, message: str) -> None:
        self.progress.hide()
        self.clone_btn.setEnabled(True)
        self.status.setText("")
        QMessageBox.critical(self, "克隆失败", message)