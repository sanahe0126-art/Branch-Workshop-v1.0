"""布局自检：打印关键控件几何信息，检查是否有零尺寸 / 越界。"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
DEMO_HOME = Path(tempfile.mkdtemp(prefix="bc_audit_home_"))
os.environ["BRANCHCRAFT_HOME"] = str(DEMO_HOME)

from PyQt5.QtWidgets import QApplication, QLabel  # noqa: E402

from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402


def dump(name: str, widget) -> None:
    rect = widget.geometry()
    print(f"{name:24s} {rect.x():5d},{rect.y():5d} {rect.width():5d}x{rect.height():5d}", end="")
    if rect.width() < 2 or rect.height() < 2:
        print("   <-- 尺寸异常")
    else:
        print()
    text = getattr(widget, "text", None)
    if callable(text):
        try:
            t = text()
            if t:
                print(f"{'':24s} text={t[:46]!r}")
        except TypeError:
            pass


def main() -> int:
    from tests.shot import add_story, build_demo  # noqa: PLC0415

    tmp = Path(tempfile.mkdtemp(prefix="bc_audit_"))
    build_demo(tmp)
    add_story(tmp)

    app = QApplication(sys.argv[:1])
    theme.apply_theme(app)

    settings = Settings()
    settings.set_identity("张三", "zhangsan@example.com")

    from app.main import MainWindow  # noqa: PLC0415

    win = MainWindow()
    win.settings = settings
    win.welcome.settings = settings
    win.project_page.settings = settings
    win.resize(1340, 860)
    win.show()
    app.processEvents()

    print("=== 首页 ===")
    dump("hero", win.welcome.findChild(type(win.welcome.new_card)))
    dump("new_card", win.welcome.new_card)
    dump("join_card", win.welcome.join_card)
    print("recent widgets:", win.welcome.recent_holder.count())

    win.show_project(str(tmp))
    app.processEvents()
    page = win.project_page
    print("\n=== 工程页 ===")
    dump("title", page.title_label)
    dump("branch", page.branch_label)
    dump("status", page.status_label)
    dump("sync_btn", page.sync_btn)
    dump("save_btn", page.save_btn)
    dump("module_list", page.module_list)
    dump("graph", page.graph)
    dump("detail_scroll", page.detail_scroll)
    print("commits:", len(page.commits), "modules:", len(page.project.modules))
    print("graph height:", page.graph.height(), "expect:", 28 + max(1, len(page.commits)) * 70)

    # 越界检查
    problems = []
    for child in page.findChildren(QLabel):
        if child.width() > page.width() or child.height() > page.height():
            problems.append((child.text()[:20], child.geometry()))
    print("\n异常标签:", problems or "无")

    # 溢出检查：标签文字宽度是否超过控件
    overflow = []
    for child in page.findChildren(QLabel):
        t = child.text()
        if not t or child.width() < 10:
            continue
        fm = child.fontMetrics()
        if fm.horizontalAdvance(t) > child.width() + 2 and child.wordWrap() is False:
            overflow.append((t[:30], fm.horizontalAdvance(t), child.width()))
    print("文字溢出:", overflow or "无")

    win.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())