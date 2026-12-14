"""用真实 GitHub 仓库跑一遍工具（分支隔离，不动 main）。"""
from __future__ import annotations

import sys
import time
import traceback
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

REPO_DIR = Path(r"E:\github_workplace\代码仓库v1")
REMOTE_URL = "https://github.com/sanahe0126-art/-v1.git"
PROXY = "http://127.0.0.1:7897"
BRANCH = "demo/tool-test"
SHOTS = BASE / "artifacts" / "github-live" / "shots"

from PyQt5.QtCore import QPoint, Qt, QTimer  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app.core import gitcmd, modules as modules_mod, reports, repo, scaffold  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402

LOG: list[str] = []


def log(text: str = "") -> None:
    print(text, flush=True)
    LOG.append(text)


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


QMessageBox.question = lambda parent, title, text, *a, **k: (
    log(f"- 确认框（自动选是）：{title}") or QMessageBox.Yes
)
QMessageBox.critical = lambda parent, title, text, *a, **k: (
    log(f"- 错误框：{title} — {str(text)[:200]}") or QMessageBox.Ok
)
QMessageBox.warning = lambda parent, title, text, *a, **k: (
    log(f"- 警告框：{title} — {str(text)[:200]}") or QMessageBox.Ok
)
QMessageBox.information = lambda parent, title, text, *a, **k: (
    log(f"- 提示框：{title}") or QMessageBox.Ok
)


def drive_modal(driver, first_delay: int = 150) -> None:
    deadline = time.time() + 60

    def poll():
        if time.time() > deadline:
            log("- 等待对话框超时")
            return
        dlg = QApplication.activeModalWidget()
        if dlg is None:
            QTimer.singleShot(50, poll)
            return
        try:
            driver(dlg)
        except Exception as exc:  # noqa: BLE001
            log(f"- 驱动对话框出错：{exc}")
            traceback.print_exc()

    QTimer.singleShot(first_delay, poll)


DEMO_FILES = {
    "Core/Src/main.c": "int main(void)\n{\n    hal_init();\n    while (1) {\n    }\n}\n",
    "Core/Inc/main.h": "#pragma once\n",
    "Drivers/Motor/motor.c": "void motor_init(void)\n{\n    pwm_start();\n}\n",
    "Drivers/Comm/uart.c": "void uart_init(void)\n{\n    uart_start();\n}\n",
    "MDK-ARM/car.uvprojx": '<?xml version="1.0" encoding="UTF-8"?>\n<Project/>\n',
}


def prepare() -> repo.Repo:
    gitcmd.set_proxy(PROXY)
    r = repo.Repo(REPO_DIR, ("sanahe0126-art", "sanahe0126@gmail.com"))
    branches = r.run("branch", "--list", BRANCH, check=False).stdout
    if branches.strip():
        r.run("checkout", BRANCH, check=False)
    else:
        r.run("checkout", "-b", BRANCH, check=False)
    log(f"- 当前分支：{r.current_branch()}")

    for rel, content in DEMO_FILES.items():
        p = REPO_DIR / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_text(content, encoding="utf-8")
    return r


def main() -> int:
    SHOTS.mkdir(parents=True, exist_ok=True)
    r = prepare()

    settings = Settings()
    settings.set_identity("sanahe0126-art", "sanahe0126@gmail.com")
    settings.data["proxy"] = PROXY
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

    log(f"## 1. 把 {REPO_DIR.name} 接入工具")
    log(f"- 仓库：{REMOTE_URL}")
    log(f"- 分支：{BRANCH}（main 保持不动，测完可以整条删掉）")

    def drive_create(dlg):
        dlg.name_edit.setText("代码仓库v1")
        dlg.team_edit.setText("STM32 一队")
        dlg._path_touched = True
        dlg.path_edit.setText(str(REPO_DIR))
        dlg._scan_project_files(REPO_DIR)
        if dlg.project_combo.count():
            dlg.project_combo.setCurrentIndex(0)
        QApplication.processEvents()
        dlg.grab().save(str(SHOTS / "01-接入向导.png"))
        QTest.mouseClick(dlg.next_btn, Qt.LeftButton)
        QApplication.processEvents()
        names = [m.name for m in dlg.editor.modules()]
        log(f"- 自动识别模块：{'、'.join(names)}")
        dlg.grab().save(str(SHOTS / "02-模块划分.png"))
        QTest.mouseClick(dlg.next_btn, Qt.LeftButton)
        QApplication.processEvents()
        # 先不放远程地址，等下单独触发授权
        dlg.remote_edit.setText("")
        dlg.grab().save(str(SHOTS / "03-远程仓库.png"))
        QTest.mouseClick(dlg.next_btn, Qt.LeftButton)

    drive_modal(drive_create)
    win.open_create()
    QApplication.processEvents()
    wait_until(lambda: win.project_page.commits, 40, "接入完成")
    page = win.project_page
    log(f"- 接入完成，已有版本 {len(page.commits)} 个")

    log("")
    log("## 2. 改两个模块 → 保存版本（按模块拆分）")
    (REPO_DIR / "Drivers" / "Motor" / "motor.c").write_text(
        "void motor_init(void)\n{\n    /* PID 闭环 */\n    pid_init();\n    pwm_start();\n}\n",
        encoding="utf-8",
    )
    (REPO_DIR / "Drivers" / "Comm" / "uart.c").write_text(
        "void uart_init(void)\n{\n    /* DMA 接收 */\n    dma_receive();\n    uart_start();\n}\n",
        encoding="utf-8",
    )
    page.refresh()
    QApplication.processEvents()

    def drive_save(dlg):
        dlg.function_edit.setPlainText("增加 PID 闭环与串口 DMA 接收")
        QApplication.processEvents()
        dlg.grab().save(str(SHOTS / "04-保存版本.png"))
        QTest.mouseClick(dlg.save_btn, Qt.LeftButton)

    before = len(page.commits)
    drive_modal(drive_save)
    page.save_version()
    wait_until(lambda: len(page.commits) >= before + 2, 40, "保存完成")
    QApplication.processEvents()
    log(f"- 保存完成，版本数 {before} → {len(page.commits)}")
    for c in page.commits[:2]:
        rep = reports.Report.from_message("\n".join([c.subject, "", c.body]))
        log(f"  - `{c.short}` {c.subject} | 模块 {'、'.join(rep.modules)}")

    page.graph.selected_sha = page.commits[0].sha
    page._show_commit(page.commits[0])
    page.graph.update()
    QApplication.processEvents()
    win.grab().save(str(SHOTS / "05-时间轴.png"))
    log("- 截图：时间轴")

    log("")
    log("## 3. 配置远程并推送（会弹浏览器授权）")
    r.set_remote(REMOTE_URL)
    try:
        out = r.push(timeout=900)
        log("- 推送成功")
        log(f"- {out.splitlines()[-1] if out.strip() else 'ok'}")
    except Exception as exc:  # noqa: BLE001
        log(f"- 推送失败：{exc}")

    QApplication.processEvents()
    page.refresh()
    QApplication.processEvents()
    win.grab().save(str(SHOTS / "06-推送后.png"))

    (BASE / "artifacts" / "github-live" / "运行记录.md").write_text(
        "# 真实 GitHub 仓库测试记录\n\n" + "\n".join(LOG) + "\n", encoding="utf-8"
    )
    win.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())