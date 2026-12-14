"""时间轴功能演示：造一个有多模块、多成员、跨天数的工程，然后截图。"""
from __future__ import annotations

import os
import shutil
import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

DEMO = (BASE / "artifacts" / "timeline-demo").resolve()
HOME_DIR = DEMO / ".apphome"
ROOT = DEMO / "TrackCar"
REMOTE = DEMO / "remote.git"
SHOTS = DEMO / "shots"

os.environ["BRANCHCRAFT_HOME"] = str(HOME_DIR)

from PyQt5.QtCore import QPoint, Qt  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from app.core import gitcmd, modules as modules_mod, reports, repo, scaffold  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402

FILES = {
    "Core/Src/main.c": "int main(void)\n{\n    hal_init();\n}\n",
    "Core/Inc/main.h": "#pragma once\n",
    "Drivers/Motor/motor.c": "void motor_init(void)\n{\n}\n",
    "Drivers/Comm/uart.c": "void uart_init(void)\n{\n}\n",
    "Drivers/Sensor/gray.c": "void gray_init(void)\n{\n}\n",
    "Drivers/Display/oled.c": "void oled_init(void)\n{\n}\n",
    "MDK-ARM/car.uvprojx": "<Project/>\n",
}

STORY = [
    (0, 9, "Core/Src/main.c", "主程序", "搭建 10ms 定时调度器，先跑通空主循环", "张三"),
    (0, 11, "Drivers/Motor/motor.c", "电机驱动", "PWM 输出 + 死区配置，解决上电抖动", "张三"),
    (0, 15, "Drivers/Motor/motor.c", "电机驱动", "编码器测速，换算成 mm/s", "李四"),
    (0, 17, "Drivers/Sensor/gray.c", "传感器", "五路灰度传感器采样", "王五"),
    (1, 9, "Drivers/Comm/uart.c", "通信协议", "串口改用 DMA 接收，解决丢包", "李四"),
    (1, 11, "Drivers/Comm/uart.c", "通信协议", "加帧头帧尾校验和超时重发", "李四"),
    (1, 14, "Drivers/Sensor/gray.c", "传感器", "灰度值加中值滤波，去掉抖动", "王五"),
    (1, 16, "Drivers/Display/oled.c", "显示", "OLED 初始化，显示速度与偏差", "王五"),
    (2, 9, "Core/Src/main.c", "主程序", "接入循迹 PID，串起传感器和电机", "张三"),
    (2, 11, "Drivers/Motor/motor.c", "电机驱动", "PID 参数整定，直道不再画龙", "李四"),
    (2, 15, "Core/Src/main.c", "主程序", "加状态机：待机 / 运行 / 急停", "张三"),
    (3, 10, "Drivers/Comm/uart.c", "通信协议", "上位机调参协议，可以在线改 PID", "李四"),
    (3, 14, "Drivers/Display/oled.c", "显示", "显示 PID 参数和实时偏差", "王五"),
]


def force_rmtree(path: Path) -> None:
    import stat as stat_mod

    def onerror(func, p, exc_info):
        try:
            os.chmod(p, stat_mod.S_IWRITE)
            func(p)
        except Exception:
            pass

    if path.exists():
        shutil.rmtree(path, onerror=onerror)
        if path.exists():
            os.system(f'cmd /c rmdir /s /q "{path}"')


def build() -> None:
    force_rmtree(DEMO)
    SHOTS.mkdir(parents=True, exist_ok=True)
    HOME_DIR.mkdir(parents=True, exist_ok=True)
    for rel, content in FILES.items():
        p = ROOT / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8")
    gitcmd.run(["init", "--bare", "-b", "main", str(REMOTE)], cwd=DEMO)

    mods = modules_mod.autodetect_modules(ROOT)
    scaffold.scaffold_project(
        ROOT, "循迹小车", "STM32 一队", mods, "keil", "Keil MDK",
        "MDK-ARM/car.uvprojx", ("张三", "zhangsan@example.com"),
    )
    r = repo.Repo(ROOT, ("张三", "zhangsan@example.com"))
    base_day = datetime.now() - timedelta(days=5)

    for day, hour, rel, mod, text, who in STORY:
        when = (base_day + timedelta(days=day)).replace(hour=hour, minute=(len(text) * 7) % 60)
        target = ROOT / rel
        current = target.read_text(encoding="utf-8")
        marker = f"/* {text} */\n"
        target.write_text(current + marker, encoding="utf-8")
        r.stage()
        stamp = when.strftime("%Y-%m-%d %H:%M:%S")
        rep = reports.Report(text, [mod], stamp, who)
        r.commit(
            rep.to_message(reports.build_subject(text, [mod])),
            date=f"{stamp} +0800",
        )

    # 打个标签，模拟“校赛演示版”
    r.run("tag", "-a", "v1.0-校赛", "-m", "校赛演示版", check=False)
    r.set_remote(str(REMOTE))
    r.push()
    r.run("push", "origin", "v1.0-校赛", check=False)


def main() -> int:
    build()
    print("演示工程:", ROOT)

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv[:1])
    theme.apply_theme(app)

    settings = Settings()
    settings.set_identity("张三", "zhangsan@example.com")
    settings.data["auto_open_ide"] = False
    settings.save()
    settings.touch_recent(str(ROOT))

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
    print("版本数:", len(page.commits), "模块:", [m.name for m in page.project.modules])

    win.grab().save(str(SHOTS / "01-时间轴全貌.png"))

    # 时间轴卡片单独放大
    card = page.scroll.parentWidget()
    card.grab().save(str(SHOTS / "02-时间轴放大.png"))

    # 点第三行，看报告详情
    QTest.mouseClick(page.graph, Qt.LeftButton, Qt.NoModifier, QPoint(90, 14 + 70 * 2 + 35))
    QApplication.processEvents()

    det = page.detail_scroll.parentWidget()
    det.grab().save(str(SHOTS / "03-节点报告.png"))
    win.grab().save(str(SHOTS / "04-点了某个节点.png"))

    # 按模块筛选
    target = None
    for i in range(page.module_list.count()):
        if page.module_list.item(i).data(Qt.UserRole) == "电机驱动":
            target = i
            break
    if target is not None:
        rect = page.module_list.visualItemRect(page.module_list.item(target))
        QTest.mouseClick(page.module_list.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
        QApplication.processEvents()
        win.grab().save(str(SHOTS / "05-只看电机驱动.png"))
        print("筛选后节点数:", len(page.graph.commits))

    # 还原筛选
    rect0 = page.module_list.visualItemRect(page.module_list.item(0))
    QTest.mouseClick(page.module_list.viewport(), Qt.LeftButton, Qt.NoModifier, rect0.center())
    QApplication.processEvents()

    # 设置界面（存储位置）
    from app.ui.settings_dialog import SettingsDialog

    dlg = SettingsDialog(settings, page.project, win)
    dlg.show()
    QApplication.processEvents()
    dlg.grab().save(str(SHOTS / "06-存储位置设置.png"))
    dlg.close()

    win.close()
    print("截图:", SHOTS)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())