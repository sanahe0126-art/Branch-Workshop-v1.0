"""应用入口与主窗口。"""
from __future__ import annotations

import sys
import traceback
from pathlib import Path

from PyQt5.QtCore import QThread, Qt, QTimer
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PyQt5.QtWidgets import QApplication, QDialog, QLabel, QMainWindow, QMessageBox, QStackedWidget

from . import __app_name__, __app_name_en__, __version__
from .core import gitcmd
from .core.project import Project
from .core.repo import Repo
from .core.settings import Settings
from .ui import theme
from .ui.project_page import ProjectPage
from .ui.settings_dialog import OnboardingDialog, SettingsDialog
from .ui.wizard import CreateProjectDialog, JoinProjectDialog
from .ui.welcome import WelcomePage


def make_app_icon() -> QIcon:
    pm = QPixmap(64, 64)
    pm.fill(Qt.transparent)
    painter = QPainter(pm)
    painter.setRenderHint(QPainter.Antialiasing)
    painter.setBrush(QColor(theme.ACCENT))
    painter.setPen(Qt.NoPen)
    painter.drawRoundedRect(2, 2, 60, 60, 16, 16)
    painter.setPen(QColor("#FFFFFF"))
    font = QFont(theme.FONT_FAMILY, 30)
    font.setBold(True)
    painter.setFont(font)
    painter.drawText(pm.rect(), Qt.AlignCenter, "⑂")
    painter.end()
    return QIcon(pm)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{__app_name__} · {__app_name_en__}")
        self.resize(1340, 860)
        self.setMinimumSize(1100, 720)
        self.setWindowIcon(make_app_icon())

        self.settings = Settings()
        gitcmd.set_proxy(self.settings.data.get("proxy", ""))
        if not (self.settings.name and self.settings.email):
            gname, gemail = gitcmd.global_identity()
            if gname and gemail:
                self.settings.set_identity(gname, gemail)

        self.stack = QStackedWidget()
        self.stack.setObjectName("AppRoot")
        self.setCentralWidget(self.stack)

        self.welcome = WelcomePage(self.settings)
        self.project_page = ProjectPage(self.settings)
        self.stack.addWidget(self.welcome)
        self.stack.addWidget(self.project_page)

        self.welcome.createRequested.connect(self.open_create)
        self.welcome.joinRequested.connect(self.open_join)
        self.welcome.openRequested.connect(self.open_project)
        self.welcome.settingsRequested.connect(self.open_settings)

        self.project_page.backRequested.connect(self.go_home)
        self.project_page.settingsRequested.connect(self.open_settings)

        self.center_on_screen()

    # ------------------------------------------------------------------
    def center_on_screen(self) -> None:
        frame = self.frameGeometry()
        screen = QApplication.desktop().availableGeometry().center()
        frame.moveCenter(screen)
        self.move(frame.topLeft())

    def ensure_identity(self) -> None:
        if self.settings.name and self.settings.email:
            return
        dlg = OnboardingDialog(self.settings, self)
        dlg.exec_()
        self.welcome.refresh()

    # ------------------------------------------------------------------
    def open_create(self) -> None:
        dlg = CreateProjectDialog(self.settings, self)
        if dlg.exec_() == QDialog.Accepted and dlg.project_path:
            self.show_project(dlg.project_path)

    def open_join(self) -> None:
        dlg = JoinProjectDialog(self.settings, self)
        if dlg.exec_() == QDialog.Accepted and dlg.project_path:
            self.show_project(dlg.project_path)

    def open_project(self, path: str) -> None:
        root = Path(path)
        if not root.exists():
            QMessageBox.warning(self, "找不到工程", f"这个文件夹不存在了：\n{path}")
            self.settings.forget(path)
            self.welcome.refresh()
            return
        if not Repo(root).is_repo():
            QMessageBox.warning(
                self,
                "不是 Git 工程",
                "这个文件夹还没有被树枝工坊接管。\n用「新建团队工程」选它，就能补上配置。",
            )
            return
        self.show_project(path)

    def show_project(self, path: str) -> None:
        try:
            self.project_page.load(path)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.critical(self, "打开工程失败", str(exc))
            return
        self.stack.setCurrentWidget(self.project_page)
        self.project_page.refresh()

        # 打开工程时自动拉起 Keil（可在设置里关掉）
        if self.settings.data.get("auto_open_ide", True):
            project = self.project_page.project
            if project and project.project_file:
                QTimer.singleShot(500, lambda: self.project_page.open_ide(auto=True))

    def go_home(self) -> None:
        self.settings.save()
        self.welcome.refresh()
        self.stack.setCurrentWidget(self.welcome)

    def open_settings(self) -> None:
        current = self.project_page.project if self.stack.currentWidget() is self.project_page else None
        dlg = SettingsDialog(self.settings, current, self)
        dlg.exec_()
        if dlg.moved_to:
            # 工程被搬走了，直接切到新位置
            self.show_project(dlg.moved_to)
            self.welcome.refresh()
            return
        self.welcome.refresh()
        if self.stack.currentWidget() is self.project_page:
            self.project_page.refresh()

    def closeEvent(self, event):  # noqa: N802
        # 等后台的 git 线程收尾，避免 "QThread: Destroyed while thread is still running"
        for worker in self.findChildren(QThread):
            try:
                if worker.isRunning():
                    worker.wait(3000)
            except RuntimeError:
                continue
        self.settings.save()
        super().closeEvent(event)


def _install_excepthook(app: QApplication) -> None:
    def hook(exc_type, exc_value, exc_tb):
        text = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        print(text, file=sys.stderr)
        box = QMessageBox()
        box.setIcon(QMessageBox.Critical)
        box.setWindowTitle("出错了")
        box.setText("程序遇到一个没想到的问题：")
        box.setDetailedText(text)
        box.exec_()

    sys.excepthook = hook


def main() -> int:
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName(__app_name_en__)
    app.setApplicationDisplayName(__app_name__)
    font = QFont(theme.FONT_FAMILY, 9)
    app.setFont(font)
    theme.apply_theme(app)
    _install_excepthook(app)

    if not gitcmd.git_available():
        QMessageBox.critical(
            None,
            "没有找到 Git",
            "树枝工坊需要先安装 Git for Windows。\n\n"
            "下载地址：https://git-scm.com/download/win\n"
            "安装完重新打开本软件即可。",
        )
        return 1

    window = MainWindow()
    window.show()
    window.ensure_identity()
    return app.exec_()


if __name__ == "__main__":
    raise SystemExit(main())