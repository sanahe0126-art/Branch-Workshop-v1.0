"""把真实的毕设工程接入工具（只加配置和文档，不动源码）。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

ROOT = Path(r"E:\deepseek handness workplace\毕设工程")
SHOTS = BASE / "artifacts" / "thesis" / "shots"

from PyQt5.QtCore import QPoint, Qt, QTimer  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app.core import gitcmd  # noqa: E402
from app.core.modules import Module  # noqa: E402
from app.core.project import Project  # noqa: E402
from app.core.scaffold import TEAM_TEMPLATE  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402

MODULES = [
    Module("app", "应用逻辑", "#7C6CFF", ["firmware/app"]),
    Module("bsp", "板级驱动", "#22C3A6", ["firmware/bsp"]),
    Module("test", "测试与自检", "#F5A524", ["firmware/hwtest", "firmware/test"]),
    Module("k230", "视觉模块", "#4EA8FF", ["k230"]),
    Module("project", "工程底层", "#F25F7A", ["Project"]),
    Module("docs", "设计文档", "#C77DFF", ["docs"]),
    Module("meta", "工程配置", "#B0E033", [".gitbranch", ".gitignore", ".gitattributes", "README.md"]),
    Module("other", "其他", "#8A8FA3", ["*"]),
]


def pump(seconds: float) -> None:
    end = time.time() + seconds
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.05)


def wait_until(pred, timeout: float = 40.0, desc: str = "") -> bool:
    end = time.time() + timeout
    while time.time() < end:
        QApplication.processEvents()
        try:
            if pred():
                return True
        except Exception:
            pass
        time.sleep(0.05)
    raise TimeoutError(f"等待超时：{desc}")


def drive_modal(driver, first_delay: int = 150) -> None:
    deadline = time.time() + 60

    def poll():
        if time.time() > deadline:
            print("- 等待对话框超时")
            return
        dlg = QApplication.activeModalWidget()
        if dlg is None:
            QTimer.singleShot(50, poll)
            return
        try:
            driver(dlg)
        except Exception as exc:  # noqa: BLE001
            print(f"- 驱动对话框出错：{exc}")

    QTimer.singleShot(first_delay, poll)


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)

    project = Project.load(ROOT)
    project.name = "茉莉花水培监测系统"
    project.team = "毕业设计"
    project.ide_kind = "keil"
    project.ide_project_file = "Project/Project.uvprojx"
    project.set_modules(MODULES)
    project.save()

    team_doc = ROOT / "docs" / "团队约定.md"
    if not team_doc.exists():
        team_doc.write_text(TEAM_TEMPLATE, encoding="utf-8")

    print("模块配置已写入:", project.config_path)

    settings = Settings()
    gitcmd.set_proxy(settings.data.get("proxy", ""))
    settings.data["auto_open_ide"] = False
    settings.save()

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    theme.apply_theme(app)

    from app.main import MainWindow

    win = MainWindow()
    win.settings = settings
    win.welcome.settings = settings
    win.project_page.settings = settings
    win.resize(1440, 900)
    win.show()
    QApplication.processEvents()

    win.show_project(str(ROOT))
    QApplication.processEvents()
    page = win.project_page
    print("已有版本:", len(page.commits), "| 模块:", [m.name for m in page.project.modules])

    win.grab().save(str(SHOTS / "01-接入前.png"))

    def drive_save(dlg):
        dlg.function_edit.setPlainText("接入树枝工坊：把工程按模块切分，补一份团队约定")
        QApplication.processEvents()
        dlg.grab().save(str(SHOTS / "02-保存对话框.png"))
        QTest.mouseClick(dlg.save_btn, Qt.LeftButton)

    before = len(page.commits)
    drive_modal(drive_save)
    page.save_version()
    wait_until(lambda: len(page.commits) >= before + 1, 40, "保存完成")
    pump(1.0)

    print("保存后版本:", len(page.commits))
    for c in page.commits[:4]:
        print("  ", c.short, c.subject)

    page.refresh()
    QApplication.processEvents()
    QTest.mouseClick(page.graph, Qt.LeftButton, Qt.NoModifier, QPoint(90, 14 + 35))
    pump(0.4)
    win.grab().save(str(SHOTS / "03-时间轴.png"))

    # 按模块筛选一次
    for i in range(page.module_list.count()):
        if page.module_list.item(i).data(Qt.UserRole) == "应用逻辑":
            rect = page.module_list.visualItemRect(page.module_list.item(i))
            QTest.mouseClick(page.module_list.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
            pump(0.3)
            win.grab().save(str(SHOTS / "04-只看应用逻辑.png"))
            print("筛选后节点:", len(page.graph.commits))
            break

    win.close()
    print("截图:", SHOTS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())