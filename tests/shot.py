"""生成演示工程并截图，用于检查界面效果。"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

DEMO_HOME = Path(tempfile.mkdtemp(prefix="bc_home_"))
os.environ["BRANCHCRAFT_HOME"] = str(DEMO_HOME)

from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from app.core import modules as modules_mod, reports, repo, scaffold  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402

OUT = BASE / "artifacts"
OUT.mkdir(exist_ok=True)


def build_demo(root: Path) -> list:
    (root / "Core" / "Src").mkdir(parents=True)
    (root / "Core" / "Inc").mkdir(parents=True)
    (root / "Drivers" / "Motor").mkdir(parents=True)
    (root / "Drivers" / "Comm").mkdir(parents=True)
    (root / "Drivers" / "Sensor").mkdir(parents=True)
    (root / "MDK-ARM").mkdir(parents=True)

    (root / "Core" / "Src" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")
    (root / "Core" / "Inc" / "main.h").write_text("#pragma once\n", encoding="utf-8")
    (root / "Drivers" / "Motor" / "motor.c").write_text("void motor_init(void){}\n", encoding="utf-8")
    (root / "Drivers" / "Comm" / "uart.c").write_text("void uart_init(void){}\n", encoding="utf-8")
    (root / "Drivers" / "Sensor" / "gray.c").write_text("void gray_init(void){}\n", encoding="utf-8")
    (root / "MDK-ARM" / "car.uvprojx").write_text("<Project/>\n", encoding="utf-8")

    mods = modules_mod.autodetect_modules(root)
    scaffold.scaffold_project(
        root=root,
        name="循迹小车",
        team="STM32 一队",
        modules=mods,
        ide_kind="keil",
        ide_label="Keil MDK",
        project_file="MDK-ARM/car.uvprojx",
        identity=("张三", "zhangsan@example.com"),
    )
    return mods


STORY = [
    ("motor.c", "增加 PWM 死区配置，解决上电瞬间电机抖动", ["电机驱动"]),
    ("gray.c", "五路灰度传感器读取，加入中值滤波", ["Sensor"]),
    ("uart.c", "串口 DMA 接收 + 帧头帧尾校验，解决丢包", ["Comm"]),
    ("main.c", "主循环加入 10ms 调度器", ["主程序"]),
    ("motor.c", "编码器测速换算成 mm/s", ["电机驱动"]),
    ("gray.c", "灰度阈值改成可配置参数", ["Sensor"]),
]


def add_story(root: Path) -> None:
    r = repo.Repo(root, ("张三", "zhangsan@example.com"))
    mtime = datetime.now() - timedelta(hours=len(STORY) * 5)
    for filename, text, mods in STORY:
        target = next(root.rglob(filename))
        target.write_text(f"/* {text} */\n" + target.read_text(encoding="utf-8"), encoding="utf-8")
        r.stage()
        ts = (mtime + timedelta(hours=5)).strftime("%Y-%m-%d %H:%M:%S")
        mtime = mtime + timedelta(hours=5)
        report = reports.Report(function=text, modules=mods, timestamp=ts, member="张三")
        r.commit(report.to_message(reports.build_subject(text, mods)))
    # 留一点未提交的改动
    (root / "Drivers" / "Motor" / "motor.c").write_text(
        "/* 正在调试 PID */\n" + (root / "Drivers" / "Motor" / "motor.c").read_text(encoding="utf-8"),
        encoding="utf-8",
    )
    (root / "Core" / "Src" / "main.c").write_text(
        "/* 调度器调参 */\n" + (root / "Core" / "Src" / "main.c").read_text(encoding="utf-8"),
        encoding="utf-8",
    )


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="bc_demo_"))
    build_demo(tmp)
    add_story(tmp)
    print("演示工程:", tmp)

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv[:1])
    theme.apply_theme(app)

    settings = Settings()
    settings.set_identity("张三", "zhangsan@example.com")
    settings.touch_recent(str(tmp))

    from app.main import MainWindow

    win = MainWindow()
    win.settings = settings
    win.welcome.settings = settings
    win.project_page.settings = settings
    win.resize(1340, 860)
    win.show()
    app.processEvents()

    win.welcome.refresh()
    app.processEvents()
    win.grab().save(str(OUT / "shot-welcome.png"))

    win.show_project(str(tmp))
    app.processEvents()
    win.project_page.graph.selected_sha = win.project_page.commits[1].sha
    win.project_page._show_commit(win.project_page.commits[1])
    win.project_page.graph.update()
    app.processEvents()
    win.grab().save(str(OUT / "shot-project.png"))

    # 保存对话框
    from app.ui.save_dialog import SaveDialog

    changes = repo.Repo(tmp, ("张三", "zhangsan@example.com")).status()
    dlg = SaveDialog(win.project_page.project, changes, "张三", True, win)
    dlg.function_edit.setPlainText("增加 PID 闭环控制，解决直道跑偏")
    dlg.show()
    app.processEvents()
    dlg.grab().save(str(OUT / "shot-save.png"))
    dlg.close()

    print("截图输出:", OUT)
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.rmtree(DEMO_HOME, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())