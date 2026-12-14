"""工程主界面：时间轴 + 模块树枝 + 报告详情。"""
from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtGui import QColor, QFont, QIcon
from PyQt5.QtWidgets import (
    QDialog,
    QFileDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from ..core import ide, modules as modules_mod, reports, repo as repo_mod, saver, syncflow
from ..core.project import Project
from . import theme
from .conflict_dialog import ConflictDialog
from .save_dialog import SaveDialog
from .timeline import CommitGraph
from .widgets import Card, Chip, Divider, Worker, dot_pixmap, icon_button, toast


def _clear(layout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget:
            widget.deleteLater()
        elif item.layout():
            _clear(item.layout())


class ProjectPage(QWidget):
    backRequested = pyqtSignal()
    settingsRequested = pyqtSignal()

    def __init__(self, settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.project: Project | None = None
        self.repo: repo_mod.Repo | None = None
        self.commits: list = []
        self.filter_module: str | None = None
        self.selected_sha: str | None = None
        self.setObjectName("AppRoot")

        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_topbar())

        body = QHBoxLayout()
        body.setContentsMargins(18, 16, 18, 16)
        body.setSpacing(14)
        body.addWidget(self._build_left(), 0)
        body.addWidget(self._build_center(), 1)
        body.addWidget(self._build_right(), 0)
        root.addLayout(body, 1)

    # ------------------------------------------------------------ 顶栏
    def _build_topbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(62)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(14, 0, 18, 0)
        layout.setSpacing(10)

        back = icon_button("‹", "返回工程列表", theme.TEXT_MUTED, 32)
        back.setStyleSheet(
            f"color:{theme.TEXT_MUTED}; font-size:20px; padding:0; background:transparent;"
            f"border:none; border-radius:8px;"
        )
        back.clicked.connect(self.backRequested.emit)
        layout.addWidget(back)

        self.title_label = QLabel("工程")
        self.title_label.setObjectName("ProjectName")
        layout.addWidget(self.title_label)

        self.branch_label = QLabel("")
        self.branch_label.setStyleSheet(
            f"color:{theme.TEXT_MUTED}; font-size:11px; background:{theme.SURFACE_2};"
            f"border-radius:9px; padding:2px 9px;"
        )
        layout.addWidget(self.branch_label)

        self.status_label = QLabel("")
        self.status_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px; margin-left:8px;")
        layout.addWidget(self.status_label)

        self.remote_label = QLabel("")
        self.remote_label.setStyleSheet(f"color:{theme.BLUE}; font-size:11.5px; margin-left:8px;")
        layout.addWidget(self.remote_label)

        layout.addStretch(1)

        self.user_label = QLabel("")
        self.user_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
        layout.addWidget(self.user_label)

        self.sync_btn = QPushButton("同步")
        self.sync_btn.setToolTip("先拉取别人的版本，再推送自己的版本")
        self.sync_btn.clicked.connect(self.sync)
        layout.addWidget(self.sync_btn)

        self.open_btn = QPushButton("打开工程")
        self.open_btn.setToolTip("用 Keil 打开这个工程")
        self.open_btn.clicked.connect(self.open_ide)
        layout.addWidget(self.open_btn)

        self.save_btn = QPushButton("保存版本")
        self.save_btn.setProperty("variant", "primary")
        self.save_btn.setCursor(Qt.PointingHandCursor)
        self.save_btn.clicked.connect(self.save_version)
        layout.addWidget(self.save_btn)

        gear = icon_button("⚙", "设置", theme.TEXT_MUTED, 30)
        gear.clicked.connect(self.settingsRequested.emit)
        layout.addWidget(gear)
        return bar

    # ------------------------------------------------------------ 左侧
    def _build_left(self) -> QWidget:
        panel = QWidget()
        panel.setFixedWidth(236)
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        tree_card = Card(padding=14)
        head = QHBoxLayout()
        t = QLabel("树枝")
        t.setStyleSheet(f"font-size:12.5px; font-weight:600; color:{theme.TEXT};")
        head.addWidget(t)
        head.addStretch(1)
        self.module_count = QLabel("")
        self.module_count.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        head.addWidget(self.module_count)
        tree_card.body().addLayout(head)

        self.module_list = QListWidget()
        self.module_list.setFrameShape(QFrame.NoFrame)
        self.module_list.setSpacing(2)
        self.module_list.itemClicked.connect(self._on_module_clicked)
        self.module_list.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)
        tree_card.body().addWidget(self.module_list, 1)
        layout.addWidget(tree_card, 1)

        pending_card = Card(padding=14)
        self.pending_label = QLabel("正在读取…")
        self.pending_label.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px;")
        self.pending_label.setWordWrap(True)
        pending_card.body().addWidget(self.pending_label)

        self.pending_btn = QPushButton("保存这次改动")
        self.pending_btn.setProperty("variant", "ghost")
        self.pending_btn.clicked.connect(self.save_version)
        pending_card.body().addWidget(self.pending_btn)

        folder_btn = QPushButton("打开工程文件夹")
        folder_btn.setProperty("variant", "ghost")
        folder_btn.clicked.connect(self.open_folder)
        pending_card.body().addWidget(folder_btn)
        layout.addWidget(pending_card)
        return panel

    # ------------------------------------------------------------ 中间
    def _build_center(self) -> QWidget:
        card = Card(padding=0)
        layout = card.body()
        layout.setContentsMargins(18, 14, 18, 10)
        layout.setSpacing(8)

        head = QHBoxLayout()
        t = QLabel("时间轴")
        t.setStyleSheet(f"font-size:15px; font-weight:600; color:{theme.TEXT};")
        head.addWidget(t)
        self.filter_label = QLabel("")
        self.filter_label.setStyleSheet(f"color:{theme.ACCENT}; font-size:11.5px;")
        head.addWidget(self.filter_label)
        head.addStretch(1)
        refresh = icon_button("↻", "刷新", theme.TEXT_MUTED, 28)
        refresh.clicked.connect(self.refresh)
        head.addWidget(refresh)
        layout.addLayout(head)

        self.legend = QWidget()
        self.legend_layout = QHBoxLayout(self.legend)
        self.legend_layout.setContentsMargins(0, 0, 0, 0)
        self.legend_layout.setSpacing(6)
        layout.addWidget(self.legend)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.graph = CommitGraph()
        self.graph.commitClicked.connect(self._on_commit_clicked)
        holder = QWidget()
        holder.setObjectName("AppRoot")
        holder_layout = QVBoxLayout(holder)
        holder_layout.setContentsMargins(0, 0, 0, 0)
        holder_layout.addWidget(self.graph)
        holder_layout.addStretch(1)
        self.scroll.setWidget(holder)
        layout.addWidget(self.scroll, 1)
        return card

    # ------------------------------------------------------------ 右侧
    def _build_right(self) -> QWidget:
        card = Card(padding=0)
        card.setFixedWidth(348)
        layout = card.body()
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(10)

        head = QHBoxLayout()
        t = QLabel("版本报告")
        t.setStyleSheet(f"font-size:13px; font-weight:600; color:{theme.TEXT};")
        head.addWidget(t)
        head.addStretch(1)
        self.copy_btn = QPushButton("复制")
        self.copy_btn.setProperty("variant", "link")
        self.copy_btn.clicked.connect(self._copy_report)
        self.copy_btn.hide()
        head.addWidget(self.copy_btn)
        layout.addLayout(head)

        self.detail_scroll = QScrollArea()
        self.detail_scroll.setWidgetResizable(True)
        self.detail_scroll.setFrameShape(QFrame.NoFrame)
        self.detail_holder = QWidget()
        self.detail_holder.setObjectName("AppRoot")
        self.detail_layout = QVBoxLayout(self.detail_holder)
        self.detail_layout.setContentsMargins(0, 0, 0, 0)
        self.detail_layout.setSpacing(10)
        self.detail_scroll.setWidget(self.detail_holder)
        layout.addWidget(self.detail_scroll, 1)

        self.restore_btn = QPushButton("回退到这个版本")
        self.restore_btn.setProperty("variant", "danger")
        self.restore_btn.clicked.connect(self.restore_selected)
        self.restore_btn.hide()
        layout.addWidget(self.restore_btn)
        return card

    # ================================================================ 加载
    def load(self, root: str) -> None:
        self.project = Project.load(root)
        self.repo = repo_mod.Repo(root, self._identity())
        self.settings.touch_recent(root)
        self.filter_module = None
        self.selected_sha = None
        self.refresh()
        self._check_remote()

    def _check_remote(self) -> None:
        """后台看一眼远程有没有新版本，让成员知道该同步了。"""
        if not self.repo:
            return
        repo = self.repo
        self.remote_label.setText("")
        if not repo.has_remote():
            self.remote_label.setText("未连接远程仓库")
            self.remote_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")
            return

        def work():
            repo.fetch()
            return repo.ahead_behind()

        def done(pair):
            ahead, behind = pair
            if behind:
                self.remote_label.setText(f"↓ {behind} 个新版本可同步")
                self.remote_label.setStyleSheet(f"color:{theme.BLUE}; font-size:11.5px;")
            elif ahead:
                self.remote_label.setText(f"↑ {ahead} 个版本未推送")
                self.remote_label.setStyleSheet(f"color:{theme.ORANGE}; font-size:11.5px;")
            else:
                self.remote_label.setText("已是最新")
                self.remote_label.setStyleSheet(f"color:{theme.TEAL}; font-size:11.5px;")

        def failed(_msg):
            self.remote_label.setText("远程连不上")
            self.remote_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px;")

        self._remote_worker = Worker(work, self)
        self._remote_worker.done.connect(done)
        self._remote_worker.failed.connect(failed)
        self._remote_worker.start()

    def _identity(self) -> tuple[str, str] | None:
        if self.settings.name and self.settings.email:
            return (self.settings.name, self.settings.email)
        return None

    def refresh(self) -> None:
        if not self.project or not self.repo:
            return
        project = self.project
        repo = self.repo
        self.title_label.setText(project.name)
        self.branch_label.setText(repo.current_branch())
        self.user_label.setText(self.settings.name or "未设置成员")

        try:
            self.commits = repo.log()
        except Exception as exc:  # noqa: BLE001
            toast(self.window(), f"读取历史失败：{exc}", "error")
            self.commits = []

        self._update_status()
        self._update_module_list()
        self._apply_filter()
        if self.selected_sha:
            match = [c for c in self.commits if c.sha == self.selected_sha]
            if match:
                self._show_commit(match[0])
            else:
                self._show_empty_detail()
        else:
            self._show_empty_detail()

    def _update_status(self) -> None:
        assert self.repo
        try:
            changes = self.repo.status()
        except Exception:
            changes = []

        if changes:
            self.status_label.setText(f"● {len(changes)} 个文件待保存")
            self.status_label.setStyleSheet(f"color:{theme.ORANGE}; font-size:11.5px;")
        else:
            self.status_label.setText("● 工作区干净")
            self.status_label.setStyleSheet(f"color:{theme.TEAL}; font-size:11.5px;")

        self.pending_label.setText(
            f"{len(changes)} 个文件有改动，等待保存。" if changes else "没有未保存的改动。"
        )
        self.pending_btn.setEnabled(bool(changes))
        self.save_btn.setEnabled(bool(changes))

    def _update_module_list(self) -> None:
        assert self.project
        self.module_list.clear()

        counts: dict[str, int] = {}
        for commit in self.commits:
            report = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))
            for name in report.modules:
                counts[name] = counts.get(name, 0) + 1

        total_item = QListWidgetItem(f"全部版本    {len(self.commits)}")
        total_item.setData(Qt.UserRole, None)
        total_item.setForeground(QColor(theme.TEXT))
        self.module_list.addItem(total_item)

        for module in self.project.modules:
            count = counts.get(module.name, 0)
            item = QListWidgetItem(f"  {module.name}    {count}")
            item.setIcon(QIcon(dot_pixmap(module.color)))
            item.setData(Qt.UserRole, module.name)
            item.setForeground(QColor(theme.TEXT_MUTED if count == 0 else theme.TEXT))
            self.module_list.addItem(item)

        self.module_count.setText(f"{len(self.project.modules)} 条")
        self.module_list.setCurrentRow(
            self._index_of_filter()
        )

    def _index_of_filter(self) -> int:
        if self.filter_module is None:
            return 0
        for i in range(self.module_list.count()):
            if self.module_list.item(i).data(Qt.UserRole) == self.filter_module:
                return i
        return 0

    def _on_module_clicked(self, item: QListWidgetItem) -> None:
        self.filter_module = item.data(Qt.UserRole)
        self._apply_filter()

    def _apply_filter(self) -> None:
        if self.filter_module is None:
            shown = self.commits
            self.filter_label.setText("")
        else:
            shown = []
            for commit in self.commits:
                report = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))
                if self.filter_module in report.modules:
                    shown.append(commit)
            self.filter_label.setText(f"只看「{self.filter_module}」")

        self.graph.set_data(shown, self.project.modules if self.project else [])
        self.graph.selected_sha = self.selected_sha
        self._rebuild_legend()

    def _rebuild_legend(self) -> None:
        _clear(self.legend_layout)
        if not self.project:
            return
        shown_modules = self.project.modules[:8]
        for module in shown_modules:
            self.legend_layout.addWidget(Chip(module.name, module.color))
        self.legend_layout.addStretch(1)

    # ================================================================ 详情
    def _show_empty_detail(self) -> None:
        _clear(self.detail_layout)
        self.copy_btn.hide()
        self.restore_btn.hide()

        box = QWidget()
        layout = QVBoxLayout(box)
        layout.setContentsMargins(0, 60, 0, 0)
        layout.setSpacing(10)
        icon = QLabel("◷")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:26px;")
        layout.addWidget(icon)
        hint = QLabel("点时间轴上的任意一个节点\n就能看到那次改动做了什么")
        hint.setAlignment(Qt.AlignCenter)
        hint.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px; line-height:160%;")
        layout.addWidget(hint)
        layout.addStretch(1)
        self.detail_layout.addWidget(box)

    def _on_commit_clicked(self, commit) -> None:
        self.selected_sha = commit.sha
        self._show_commit(commit)

    def _show_commit(self, commit) -> None:
        _clear(self.detail_layout)
        report = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))

        subject = QLabel(commit.subject)
        subject.setWordWrap(True)
        subject.setStyleSheet(f"font-size:14px; font-weight:600; color:{theme.TEXT};")
        self.detail_layout.addWidget(subject)

        chips = QWidget()
        chips_layout = QHBoxLayout(chips)
        chips_layout.setContentsMargins(0, 0, 0, 0)
        chips_layout.setSpacing(6)
        names = report.modules or ["未标注"]
        for name in names:
            color = "#6B7280"
            if self.project:
                module = self.project.module_by_name(name)
                if module:
                    color = module.color
            chips_layout.addWidget(Chip(name, color))
        chips_layout.addStretch(1)
        self.detail_layout.addWidget(chips)

        meta = QLabel(f"{commit.author}   ·   {commit.date_text}\n快照编号 {commit.short}")
        meta.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11.5px; line-height:160%;")
        self.detail_layout.addWidget(meta)

        if commit.tags:
            tag = QLabel("🏷  " + " / ".join(commit.tags))
            tag.setStyleSheet(f"color:{theme.ORANGE}; font-size:11.5px;")
            self.detail_layout.addWidget(tag)

        self.detail_layout.addWidget(Divider())

        fn_title = QLabel("功能")
        fn_title.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        self.detail_layout.addWidget(fn_title)
        fn_text = QLabel(report.function or "（这次没有写功能说明）")
        fn_text.setWordWrap(True)
        fn_text.setStyleSheet(f"color:{theme.TEXT}; font-size:12.5px; line-height:165%;")
        self.detail_layout.addWidget(fn_text)

        time_title = QLabel("时间轴")
        time_title.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px; margin-top:4px;")
        self.detail_layout.addWidget(time_title)
        time_text = QLabel(report.timestamp or commit.date_text)
        time_text.setStyleSheet(f"color:{theme.TEXT}; font-size:12.5px;")
        self.detail_layout.addWidget(time_text)

        self.detail_layout.addWidget(Divider())

        assert self.repo
        try:
            files = self.repo.commit_files(commit.sha)
        except Exception:
            files = []
        files_title = QLabel(f"改动文件（{len(files)}）")
        files_title.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px;")
        self.detail_layout.addWidget(files_title)

        for change in files[:60]:
            row = QLabel(f"<span style='color:{theme.TEXT_MUTED}'>{change.path}</span>")
            row.setTextFormat(Qt.RichText)
            row.setWordWrap(True)
            row.setStyleSheet("font-size:11.5px;")
            self.detail_layout.addWidget(row)

        self.detail_layout.addStretch(1)
        self.copy_btn.show()
        self.restore_btn.show()
        self.restore_btn.setEnabled(commit.sha != self.commits[0].sha if self.commits else True)

    def _copy_report(self) -> None:
        commit = next((c for c in self.commits if c.sha == self.selected_sha), None)
        if not commit:
            return
        from PyQt5.QtWidgets import QApplication

        QApplication.clipboard().setText(commit.subject + "\n\n" + commit.body)
        toast(self.window(), "报告已复制到剪贴板", "ok")

    # ================================================================ 动作
    def save_version(self) -> None:
        if not self.repo or not self.project:
            return
        try:
            changes = self.repo.status()
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "读取改动失败", str(exc))
            return

        if not changes:
            toast(self.window(), "没有需要保存的改动", "info")
            return

        dlg = SaveDialog(
            self.project, changes, self.settings.name, self.repo.has_remote(), self
        )
        if dlg.exec_() != QDialog.Accepted:
            return

        files = list(dlg.selected_files())
        # 重命名的文件要连同原路径一起 stage，否则旧文件删不掉
        for change in dlg.selected_changes():
            if change.orig and change.orig not in files:
                files.append(change.orig)
        message = dlg.message()
        push = dlg.push_requested
        split = dlg.split_by_module()
        report = dlg.report()
        selected_changes = dlg.selected_changes()
        repo = self.repo
        project = self.project
        del files, message

        def work():
            return saver.save_version(
                repo, project, selected_changes, report, split=split, push=False
            )

        self.save_btn.setEnabled(False)
        self.save_btn.setText("保存中…")

        def done(shas):
            self.save_btn.setText("保存版本")
            self.save_btn.setEnabled(True)
            self.refresh()
            shas = shas or []
            if len(shas) == 1:
                text = f"已保存快照 {shas[0][:7]}"
            else:
                text = f"已保存 {len(shas)} 个节点"
            toast(self.window(), text, "ok")
            if push:
                self.sync()

        def failed(msg):
            self.save_btn.setText("保存版本")
            self.save_btn.setEnabled(True)
            self.refresh()
            QMessageBox.critical(self, "保存失败", msg)

        self._worker = Worker(work, self)
        self._worker.done.connect(done)
        self._worker.failed.connect(failed)
        self._worker.start()

    def sync(self) -> None:
        if not self.repo:
            return
        if not self.repo.has_remote():
            QMessageBox.information(
                self,
                "还没有远程仓库",
                "这个工程还没设置远程仓库地址。\n到「设置」里填上 GitHub 或 Gitee 的地址，团队才能互相看到版本。",
            )
            return
        repo = self.repo
        self.sync_btn.setEnabled(False)
        self.sync_btn.setText("同步中…")

        def work():
            return syncflow.sync(repo, self.settings.name)

        def done(outcome):
            self.sync_btn.setText("同步")
            self.sync_btn.setEnabled(True)
            self.refresh()
            if outcome.status == "conflict":
                self._handle_conflict(outcome.conflicts)
            elif outcome.status == "noremote":
                toast(self.window(), outcome.detail, "info")
            else:
                toast(self.window(), outcome.detail or "已和远程仓库对齐", "ok")

        def failed(msg):
            self.sync_btn.setText("同步")
            self.sync_btn.setEnabled(True)
            self.refresh()
            QMessageBox.critical(self, "同步失败", msg)

        self._worker = Worker(work, self)
        self._worker.done.connect(done)
        self._worker.failed.connect(failed)
        self._worker.start()

    def _handle_conflict(self, conflicts: list[str]) -> None:
        """两个人的改动撞上了：不丢任何一边，交给用户逐文件决定。"""
        if not self.repo:
            return
        dlg = ConflictDialog(self.repo, conflicts, self.settings.name, self)
        if dlg.exec_() != QDialog.Accepted:
            self.refresh()
            toast(self.window(), "已放弃这次合并，两边的改动都还在", "info")
            return

        repo = self.repo

        def work():
            return syncflow.finish_merge(repo, self.settings.name)

        def done(_outcome):
            self.refresh()
            toast(self.window(), "冲突处理完，已合并并同步", "ok")

        def failed(msg):
            self.refresh()
            QMessageBox.critical(self, "合并失败", msg)

        self._worker = Worker(work, self)
        self._worker.done.connect(done)
        self._worker.failed.connect(failed)
        self._worker.start()

    def open_ide(self, auto: bool = False) -> None:
        if not self.project:
            return
        project = self.project
        exe = ide.resolve_ide(self.settings.ide_path(project.root), project.ide_kind)
        if not exe:
            if auto:
                return
            answer = QMessageBox.question(
                self,
                "没找到编译软件",
                "没有自动找到 Keil，要手动指定 UV4.exe 的位置吗？",
            )
            if answer != QMessageBox.Yes:
                return
            path, _ = QFileDialog.getOpenFileName(self, "选择 UV4.exe", "C:\\", "程序 (*.exe)")
            if not path:
                return
            self.settings.set_ide_path(str(project.root), path)
            exe = path

        if auto and not project.project_file:
            return

        try:
            ide.launch(exe, project.project_file, project.root)
            toast(self.window(), f"已用 {Path(exe).name} 打开工程", "ok")
        except Exception as exc:  # noqa: BLE001
            if not auto:
                QMessageBox.critical(self, "打开失败", str(exc))

    def open_folder(self) -> None:
        if self.project:
            ide.open_in_explorer(self.project.root)

    def restore_selected(self) -> None:
        if not self.repo or not self.selected_sha:
            return
        commit = next((c for c in self.commits if c.sha == self.selected_sha), None)
        if not commit:
            return
        answer = QMessageBox.question(
            self,
            "回退到这个版本",
            f"把工作区恢复成「{commit.subject}」这个快照的内容吗？\n\n"
            "注意：\n"
            "· 会用这次快照的文件覆盖当前文件\n"
            "· 之后新增的文件会被删掉\n"
            "· 回退本身会作为一个新版本记录下来，随时还能再回来\n\n"
            "有未保存的改动会一起丢失，确定继续吗？",
        )
        if answer != QMessageBox.Yes:
            return

        repo = self.repo
        sha = self.selected_sha
        old_report = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))
        message = (
            f"回退: 恢复到「{commit.subject}」\n\n"
            f"功能: 回退到快照 {commit.short}（{commit.date_text}）\n"
            f"模块: {'、'.join(old_report.modules) or '未标注'}\n"
            f"时间轴: {reports.Report.now()}\n"
            f"成员: {self.settings.name or '未设置'}"
        )

        def work():
            return repo.restore_to(sha, message)

        def done(new_sha):
            self.refresh()
            toast(self.window(), f"已回退，新快照 {new_sha[:7]}", "ok")

        def failed(msg):
            QMessageBox.critical(self, "回退失败", msg)

        self._worker = Worker(work, self)
        self._worker.done.connect(done)
        self._worker.failed.connect(failed)
        self._worker.start()