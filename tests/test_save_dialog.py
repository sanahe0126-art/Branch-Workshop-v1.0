"""保存对话框的交互测试。"""
from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))
os.environ["BRANCHCRAFT_HOME"] = str(Path(tempfile.mkdtemp(prefix="bc_dlg_home_")))

from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from app.core import repo as repo_mod  # noqa: E402
from app.core.project import Project  # noqa: E402
from app.ui import theme  # noqa: E402
from app.ui.save_dialog import SaveDialog  # noqa: E402


def main() -> int:
    from tests.shot import add_story, build_demo

    tmp = Path(tempfile.mkdtemp(prefix="bc_dlg_"))
    build_demo(tmp)
    add_story(tmp)

    app = QApplication(sys.argv[:1])
    theme.apply_theme(app)

    project = Project.load(tmp)
    r = repo_mod.Repo(tmp, ("张三", "zhangsan@example.com"))
    changes = r.status()
    print("改动文件:", [(c.label, c.path) for c in changes])

    dlg = SaveDialog(project, changes, "张三", True)
    print("副标题:", dlg.subtitle.text())
    assert len(dlg.selected_files()) == len(changes), dlg.selected_files()
    assert dlg.save_btn.isEnabled() is False, "没写功能说明时不应该能保存"

    dlg.function_edit.setPlainText("增加 PID 闭环控制，解决直道跑偏")
    app.processEvents()
    assert dlg.save_btn.isEnabled() is True

    chips = [
        dlg.chips_layout.itemAt(i).widget()
        for i in range(dlg.chips_layout.count())
        if dlg.chips_layout.itemAt(i).widget()
    ]
    print("识别到的树枝:", [c.text() for c in chips if hasattr(c, "text")])
    assert len(chips) >= 1

    # 取消勾选第一个模块下的第一个文件
    parent = dlg.tree.topLevelItem(0)
    child = parent.child(0)
    before = len(dlg.selected_files())
    child.setCheckState(0, Qt.Unchecked)
    app.processEvents()
    after = len(dlg.selected_files())
    print(f"取消勾选后：{before} -> {after}")
    assert after == before - 1

    # 整个模块取消勾选
    parent.setCheckState(0, Qt.Unchecked)
    app.processEvents()
    print("整组取消后:", len(dlg.selected_files()))
    parent.setCheckState(0, Qt.Checked)
    app.processEvents()
    assert len(dlg.selected_files()) == len(changes)

    message = dlg.message()
    print("\n生成提交信息:\n" + message)
    assert message.startswith(project.modules[0].name) or ":" in message.splitlines()[0]

    # 真正提交一次
    r.stage(dlg.selected_files())
    sha = r.commit(message)
    latest = r.log()[0]
    print("\n提交成功:", latest.short, "|", latest.subject)
    from app.core import reports

    parsed = reports.Report.from_message("\n".join([latest.subject, "", latest.body]))
    assert "PID" in parsed.function
    assert parsed.modules, "模块没解析出来"
    assert parsed.timestamp and parsed.member == "张三"
    print("报告解析 OK:", parsed.function, parsed.modules, parsed.timestamp)
    print("\n全部通过 ✅")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())