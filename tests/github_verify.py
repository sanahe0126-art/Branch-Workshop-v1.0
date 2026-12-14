"""推送完成后，用工具再打开一次，验证远程状态。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

REPO_DIR = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"E:\github_workplace\代码仓库v1")
PREFIX = sys.argv[2] if len(sys.argv) > 2 else ""
SHOTS = BASE / "artifacts" / ("thesis" if PREFIX else "github-live") / "shots"


def shot_name(name: str) -> str:
    return f"{PREFIX}{name}" if PREFIX else name

from PyQt5.QtCore import QPoint, Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from app.core import gitcmd  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402


def pump(seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.05)


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    settings = Settings()
    gitcmd.set_proxy(settings.data.get("proxy", ""))

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv[:1])
    theme.apply_theme(app)

    from app.main import MainWindow

    win = MainWindow()
    win.settings = settings
    win.welcome.settings = settings
    win.project_page.settings = settings
    win.resize(1440, 900)
    win.show()
    QApplication.processEvents()

    win.show_project(str(REPO_DIR))
    QApplication.processEvents()
    page = win.project_page

    # 等后台 fetch 出结果
    for _ in range(60):
        pump(0.5)
        if page.remote_label.text() and "…" not in page.remote_label.text():
            break

    print("远程状态:", page.remote_label.text())
    print("版本数:", len(page.commits))
    print("分支:", page.repo.current_branch())

    QTest.mouseClick(page.graph, Qt.LeftButton, Qt.NoModifier, QPoint(90, 14 + 35))
    QApplication.processEvents()
    pump(0.3)
    win.grab().save(str(SHOTS / shot_name("05-推送后.png")))

    # 点一下同步，确认没有新东西
    QTest.mouseClick(page.sync_btn, Qt.LeftButton)
    for _ in range(60):
        pump(0.5)
        if page.sync_btn.isEnabled():
            break
    pump(1.0)
    print("同步后状态:", page.remote_label.text(), "| 待提交:", page.status_label.text())
    win.grab().save(str(SHOTS / shot_name("06-同步完成.png")))

    win.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())