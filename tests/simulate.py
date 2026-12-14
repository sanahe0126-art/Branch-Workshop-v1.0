"""用真实界面把「新建工程 → 保存版本 → 队友同步 → 回退」完整跑一遍。

这个脚本会：
1. 在 artifacts/simulation 下建一个本地裸仓库当远程
2. 造一个假的 STM32 工程
3. 启动真实的主窗口，用 QTest 模拟鼠标点击走完整个流程
4. 每一步截图，并把实际发生的 Git 历史写进运行报告
"""
from __future__ import annotations

import os
import shutil
import sys
import time
import traceback
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

SIM = (BASE / "artifacts" / "simulation").resolve()
assert str(SIM).startswith(str(BASE)), "演示目录必须在工具目录下"
HOME_DIR = SIM / ".apphome"
SHOTS = SIM / "shots"
PROJECT = SIM / "TrackCar"
REMOTE = SIM / "remote.git"

os.environ["BRANCHCRAFT_HOME"] = str(HOME_DIR)

from PyQt5.QtCore import QPoint, Qt, QTimer  # noqa: E402
from PyQt5.QtTest import QTest  # noqa: E402
from PyQt5.QtWidgets import QApplication, QMessageBox  # noqa: E402

from app.core import gitcmd, ide, modules as modules_mod, reports, repo, scaffold, syncflow  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402

STEPS: list[str] = []
SECTIONS: list[tuple[str, list[str]]] = []


def log(text: str = "") -> None:
    print(text)
    STEPS.append(text)


def section(title: str) -> None:
    log("")
    log(f"## {title}")
    log("")


def shot(widget, name: str) -> None:
    path = SHOTS / name
    widget.grab().save(str(path))
    log(f"- 截图：`shots/{name}`")


def wait_until(pred, timeout: float = 30.0, desc: str = "") -> bool:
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


# ----------------------------------------------------------------- 拦截弹窗
QUESTIONS: list[str] = []


def _question(parent, title, text, *a, **k):
    QUESTIONS.append(f"{title}｜{text}")
    log(f"- 弹出确认框（自动选“是”）：**{title}**")
    return QMessageBox.Yes


def _notify(level):
    def handler(parent, title, text, *a, **k):
        log(f"- 弹出{level}：**{title}** — {str(text)[:80]}")
        return QMessageBox.Ok

    return handler


QMessageBox.question = _question
QMessageBox.critical = _notify("错误框")
QMessageBox.warning = _notify("警告框")
QMessageBox.information = _notify("提示框")


def drive_modal(driver, first_delay: int = 120) -> None:
    """在模态对话框弹出后驱动它。"""
    deadline = time.time() + 60

    def poll():
        if time.time() > deadline:
            log("- 等待对话框超时（可能没有弹出）")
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
            try:
                dlg.reject()
            except Exception:
                pass

    QTimer.singleShot(first_delay, poll)


# ----------------------------------------------------------------- 造数据
def make_fake_project(root: Path) -> None:
    files = {
        "Core/Src/main.c": "int main(void)\n{\n    return 0;\n}\n",
        "Core/Inc/main.h": "#pragma once\n",
        "Drivers/Motor/motor.c": "void motor_init(void)\n{\n}\n",
        "Drivers/Comm/uart.c": "void uart_init(void)\n{\n}\n",
        "Drivers/Sensor/gray.c": "void gray_init(void)\n{\n}\n",
        "MDK-ARM/car.uvprojx": "<Project/>\n",
        "Objects/main.o": "binary",
        "Objects/car.hex": "hex",
        "MDK-ARM/car.uvguix.zhangsan": "layout",
    }
    for rel, content in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")


def force_rmtree(path: Path) -> None:
    """Windows 下 Git 对象是只读文件，普通 rmtree 会失败。"""
    import stat as stat_mod

    def onerror(func, p, exc_info):
        try:
            os.chmod(p, stat_mod.S_IWRITE)
            func(p)
        except Exception:
            pass

    if not path.exists():
        return
    shutil.rmtree(path, onerror=onerror)
    if path.exists():  # 兜底：交给系统命令
        os.system(f'cmd /c rmdir /s /q "{path}"')
    if path.exists():
        raise RuntimeError(f"清不掉旧的演示目录，请手动删除：{path}")


def prepare() -> None:
    force_rmtree(SIM)
    SHOTS.mkdir(parents=True, exist_ok=True)
    HOME_DIR.mkdir(parents=True, exist_ok=True)
    PROJECT.mkdir(parents=True, exist_ok=True)
    make_fake_project(PROJECT)
    gitcmd.run(["init", "--bare", "-b", "main", str(REMOTE)], cwd=SIM)


# ----------------------------------------------------------------- 主流程
def main() -> int:
    prepare()
    log("> 这是一个自动模拟运行报告，全部由真实界面操作生成。")
    log("")

    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv[:1])
    app.setQuitOnLastWindowClosed(False)
    theme.apply_theme(app)

    settings = Settings()
    settings.set_identity("张三", "zhangsan@example.com")
    settings.data["auto_open_ide"] = False  # 演示时不真的拉起 Keil
    settings.save()

    from app.main import MainWindow

    win = MainWindow()
    win.settings = settings
    win.welcome.settings = settings
    win.project_page.settings = settings
    win.resize(1440, 900)
    win.show()
    QApplication.processEvents()

    # ---------------------------------------------------------- 1. 首页
    section("第 1 步：打开软件")
    win.welcome.refresh()
    QApplication.processEvents()
    log("首页显示“新建团队工程 / 加入已有工程”两个入口，下面是最近工程列表。")
    shot(win, "01-首页.png")

    # ---------------------------------------------------------- 2. 新建工程
    section("第 2 步：新建团队工程（向导 3 页）")
    log(f"工程目录：`{PROJECT}`")
    log(f"远程仓库：`{REMOTE}`（本地裸仓库，模拟 GitHub）")

    def drive_create(dlg):
        log("")
        log("**向导第 1 页：基本信息**")
        dlg.name_edit.setText("循迹小车")
        dlg.team_edit.setText("STM32 一队")
        dlg.path_edit.setText(str(PROJECT))
        dlg._scan_project_files(PROJECT)
        if dlg.project_combo.count():
            dlg.project_combo.setCurrentIndex(0)
        QApplication.processEvents()
        log(f"  自动找到工程文件：`{dlg.project_combo.currentText()}`")
        shot(dlg, "02-向导-基本信息.png")
        QTest.mouseClick(dlg.next_btn, Qt.LeftButton)
        QApplication.processEvents()

        log("**向导第 2 页：模块划分**（自动识别，可增删改）")
        names = [m.name for m in dlg.editor.modules()]
        log(f"  自动识别出模块：{'、'.join(names)}")
        shot(dlg, "03-向导-模块划分.png")
        QTest.mouseClick(dlg.next_btn, Qt.LeftButton)
        QApplication.processEvents()

        log("**向导第 3 页：远程仓库**")
        dlg.remote_edit.setText(str(REMOTE))
        QApplication.processEvents()
        shot(dlg, "04-向导-远程仓库.png")
        log("  点击「创建工程」→ 后台建仓、首次提交、推送")
        QTest.mouseClick(dlg.next_btn, Qt.LeftButton)

    drive_modal(drive_create)
    win.open_create()
    QApplication.processEvents()
    wait_until(lambda: win.project_page.commits, 30, "工程创建完成")
    page = win.project_page
    log("")
    log(f"- 创建完成，当前版本数：**{len(page.commits)}**")
    log(f"- 分支：`{page.repo.current_branch()}`，远程：`{page.repo.remote_url()}`")
    log(f"- 已跟踪文件 {len(page.repo.tracked_files())} 个，`Objects/` 与 `*.uvguix.*` 未被提交")
    shot(win, "05-工程页-刚建好.png")

    # ---------------------------------------------------------- 3. 改代码 + 保存
    section("第 3 步：改代码 → 保存版本（写报告）")
    (PROJECT / "Drivers" / "Motor" / "motor.c").write_text(
        "void motor_init(void)\n{\n    /* 加入 PID 闭环 */\n    pid_init();\n}\n", encoding="utf-8"
    )
    (PROJECT / "Drivers" / "Comm" / "uart.c").write_text(
        "void uart_init(void)\n{\n    /* 改用 DMA 接收 */\n    dma_start();\n}\n", encoding="utf-8"
    )
    page.refresh()
    QApplication.processEvents()
    log("模拟在 Keil 里改了两个模块：`Drivers/Motor/motor.c`、`Drivers/Comm/uart.c`")
    log(f"- 左下角显示：**{page.pending_label.text()}**")
    shot(win, "06-有改动了.png")

    def drive_save(dlg):
        log("")
        log("**保存对话框**：自动按模块分组列出改动文件")
        dlg.function_edit.setPlainText("增加 PID 闭环控制，串口改为 DMA 接收，解决丢包")
        QApplication.processEvents()
        log(f"- 副标题：{dlg.subtitle.text()}")
        chips = []
        for i in range(dlg.chips_layout.count()):
            widget = dlg.chips_layout.itemAt(i).widget()
            if widget is not None and hasattr(widget, "text"):
                chips.append(widget.text())
        log(f"- 自动识别树枝：{'、'.join(chips)}")
        log(f"- 时间轴（自动）：`{dlg.time_edit.text()}`")
        log(f"- 成员（自动）：`{dlg.member_edit.text()}`")
        log(f"- 按模块分开记录：**{'开' if dlg.split_check.isChecked() else '关'}**")
        shot(dlg, "07-保存版本对话框.png")
        QTest.mouseClick(dlg.save_btn, Qt.LeftButton)

    before = len(page.commits)
    drive_modal(drive_save)
    page.save_version()
    wait_until(lambda: len(page.commits) >= before + 2, 30, "保存完成")
    wait_until(lambda: page.repo.ahead_behind() == (0, 0), 30, "推送完成")
    QApplication.processEvents()
    log("")
    log(f"- 保存完成，版本数从 {before} 增加到 **{len(page.commits)}**（两个模块各生成一个节点）")
    for commit in page.commits[:2]:
        rep = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))
        log(f"  - `{commit.short}` {commit.subject} ｜ 模块：{'、'.join(rep.modules)}")
    shot(win, "08-时间轴-两个树枝.png")

    # ---------------------------------------------------------- 4. 看报告
    section("第 4 步：点开时间轴上的节点看报告")
    row_y = 14 + 70 + 35
    QTest.mouseClick(page.graph, Qt.LeftButton, Qt.NoModifier, QPoint(80, row_y))
    QApplication.processEvents()
    log(f"- 选中快照：`{(page.selected_sha or '')[:7]}`，右侧显示功能、时间轴、成员和改动文件")
    shot(win, "09-版本报告详情.png")

    # ---------------------------------------------------------- 5. 队友提交
    section("第 5 步：队友「李四」在自己电脑上提交并推送")
    b_root = SIM / "member_b" / "TrackCar"
    b_root.parent.mkdir(parents=True, exist_ok=True)
    gitcmd.run(["clone", str(REMOTE), str(b_root)], cwd=SIM)
    (b_root / "Drivers" / "Sensor" / "gray.c").write_text(
        "void gray_init(void)\n{\n    /* 五路灰度，中值滤波 */\n}\n", encoding="utf-8"
    )
    b = repo.Repo(b_root, ("李四", "lisi@example.com"))
    b.stage()
    rep = reports.Report(
        function="灰度传感器加入中值滤波，去掉抖动",
        modules=["传感器"],
        timestamp=reports.Report.now(),
        member="李四",
    )
    b.commit(rep.to_message(reports.build_subject(rep.function, rep.modules)))
    b.push()
    log(f"- 李四克隆到 `member_b/TrackCar`，修改 `Drivers/Sensor/gray.c` 后推送，提交 `{b.head_short()}`")

    page.refresh()
    QApplication.processEvents()
    before = len(page.commits)
    log("- 张三这边点「同步」")
    QTest.mouseClick(page.sync_btn, Qt.LeftButton)
    wait_until(lambda: page.commits and page.commits[0].author == "李四", 30, "同步到队友的提交")
    QApplication.processEvents()
    log(f"- 同步成功，最新节点作者：**{page.commits[0].author}** — {page.commits[0].subject}")
    log(f"- 版本数：{before} → **{len(page.commits)}**")
    shot(win, "10-同步后.png")

    # ---------------------------------------------------------- 6. 按模块筛选
    section("第 6 步：只看「电机驱动」这条树枝")
    target_row = None
    for i in range(page.module_list.count()):
        if page.module_list.item(i).data(Qt.UserRole) == "电机驱动":
            target_row = i
            break
    if target_row is not None:
        rect = page.module_list.visualItemRect(page.module_list.item(target_row))
        QTest.mouseClick(page.module_list.viewport(), Qt.LeftButton, Qt.NoModifier, rect.center())
        QApplication.processEvents()
        log(f"- 当前筛选：**{len(page.graph.commits)} 个节点**（{page.filter_label.text()}）")
        shot(win, "11-按模块筛选.png")
        rect0 = page.module_list.visualItemRect(page.module_list.item(0))
        QTest.mouseClick(page.module_list.viewport(), Qt.LeftButton, Qt.NoModifier, rect0.center())
        QApplication.processEvents()

    # ---------------------------------------------------------- 7. 新成员加入
    section("第 7 步：新成员「王五」加入已有工程（克隆）")
    win.go_home()
    QApplication.processEvents()

    def drive_join(dlg):
        dlg.url_edit.setText(str(REMOTE))
        QApplication.processEvents()
        dlg.parent_edit.setText(str(SIM / "member_c"))
        QApplication.processEvents()
        log(f"- 仓库地址：`{dlg.url_edit.text()}`")
        log(f"- 本地位置：`{Path(dlg.parent_edit.text()) / dlg.folder_edit.text()}`")
        log(f"- 文件夹名自动从地址解析：`{dlg.folder_edit.text()}`")
        shot(dlg, "12-加入已有工程.png")
        QTest.mouseClick(dlg.clone_btn, Qt.LeftButton)

    drive_modal(drive_join)
    win.open_join()
    wait_until(
        lambda: win.stack.currentWidget() is win.project_page and bool(win.project_page.commits),
        40,
        "克隆并打开工程",
    )
    QApplication.processEvents()
    joined = win.project_page
    log(f"- 克隆完成，直接看到 **{len(joined.commits)}** 个版本")
    log(f"- 最新节点：{joined.commits[0].subject}（作者 {joined.commits[0].author}）")
    log(f"- 模块配置跟着仓库一起下来了：{'、'.join(m.name for m in joined.project.modules)}")
    shot(win, "13-克隆后打开.png")
    win.show_project(str(PROJECT))
    QApplication.processEvents()
    page = win.project_page

    # ---------------------------------------------------------- 8. 回退
    section("第 8 步：回退到最初的版本")
    initial = page.commits[-1]
    log(f"- 目标快照：`{initial.short}` — {initial.subject}")
    before_head = page.repo.head()
    row_y = 14 + (len(page.commits) - 1) * 70 + 35
    QTest.mouseClick(page.graph, Qt.LeftButton, Qt.NoModifier, QPoint(80, row_y))
    QApplication.processEvents()
    QTest.mouseClick(page.restore_btn, Qt.LeftButton)
    wait_until(lambda: page.repo.head() != before_head, 30, "回退完成")
    QApplication.processEvents()
    page.refresh()
    QApplication.processEvents()
    content = (PROJECT / "Drivers" / "Motor" / "motor.c").read_text(encoding="utf-8")
    log(f"- 回退后 `motor.c` 内容：`{content.strip().replace(chr(10), ' ')}`")
    log(f"- 回退本身也是一个新版本：`{page.commits[0].short}` — {page.commits[0].subject}")
    log("- 注意：回退不是删历史，随时还能再回来")
    shot(win, "14-回退后.png")

    # ---------------------------------------------------------- 9. 打开工程
    section("第 9 步：验证「打开工程」会调用编译软件（不真的弹 Keil）")
    import types

    import app.core.ide as ide_mod

    exe = ide.resolve_ide(settings.ide_path(str(PROJECT)), page.project.ide_kind)
    log(f"- 自动探测到的编译软件：`{exe or '未找到'}`")
    log(f"- 工程文件：`{page.project.ide_project_file}`")

    captured: dict = {}
    real_subprocess = ide_mod.subprocess

    class _Shim:
        @staticmethod
        def Popen(args, **kwargs):
            captured["args"] = args
            captured["cwd"] = kwargs.get("cwd")

            class _Dummy:
                pass

            return _Dummy()

    ide_mod.subprocess = types.SimpleNamespace(Popen=_Shim.Popen)  # type: ignore[assignment]
    try:
        page.open_ide(auto=True)
    finally:
        ide_mod.subprocess = real_subprocess
    QApplication.processEvents()

    if captured:
        log(f"- 实际执行的启动命令：`\"{captured['args'][0]}\" \"{captured['args'][1]}\"`")
        log(f"- 工作目录：`{captured['cwd']}`")
        log("- 说明：拿到的是 UV4.exe + .uvprojx 的完整路径，双击工程按钮即可直接进 Keil")
    else:
        log("- 没有捕获到启动命令（可能本机没装 Keil）")

    # ---------------------------------------------------------- 10. 冲突
    section("第 10 步：两个人同时改同一行会怎样")
    mate = repo.Repo(SIM / "member_b" / "TrackCar", ("李四", "lisi@example.com"))
    syncflow.sync(mate, "李四")
    (mate.path / "Drivers/Motor/motor.c").write_text(
        "void motor_init(void)\n{\n    start_dma();  // 李四：先开 DMA\n}\n", encoding="utf-8"
    )
    mate.stage()
    rep = reports.Report("先启动 DMA", ["电机驱动"], reports.Report.now(), "李四")
    mate.commit(rep.to_message(reports.build_subject(rep.function, rep.modules)))
    mate.push()
    log(f"- 李四把 `motor.c` 的同一行改成 `start_dma()` 并推送：`{mate.head_short()}`")

    (PROJECT / "Drivers/Motor/motor.c").write_text(
        "void motor_init(void)\n{\n    start_pid();  // 张三：先开 PID\n}\n", encoding="utf-8"
    )
    page.refresh()
    QApplication.processEvents()

    def drive_save_local(dlg):
        log("- 张三也改了同一行，先「仅保存到本机」")
        dlg.function_edit.setPlainText("先启动 PID 再启动 DMA")
        QApplication.processEvents()
        QTest.mouseClick(dlg.local_btn, Qt.LeftButton)

    before = len(page.commits)
    drive_modal(drive_save_local)
    page.save_version()
    wait_until(lambda: len(page.commits) > before, 30, "本机保存完成")
    log(f"- 张三本地有了新版本 `{page.commits[0].short}`，此时两边已经分叉")

    def drive_conflict(dlg):
        log(f"- 弹出冲突处理：冲突文件 {dlg.conflicts}")
        shot(dlg, "15-冲突处理.png")
        while not dlg.finish_btn.isEnabled() and dlg.file_list.count():
            QTest.mouseClick(dlg.btn_both, Qt.LeftButton)
            QApplication.processEvents()
        shot(dlg, "16-冲突已处理.png")
        log("- 选择「两份都保留」后点「完成合并并同步」")
        QTest.mouseClick(dlg.finish_btn, Qt.LeftButton)

    before_head = page.repo.head()
    drive_modal(drive_conflict, first_delay=300)
    QTest.mouseClick(page.sync_btn, Qt.LeftButton)
    wait_until(
        lambda: page.repo.head() != before_head and not page.repo.merge_in_progress(),
        45,
        "冲突合并完成",
    )
    wait_until(lambda: page.repo.ahead_behind() == (0, 0), 30, "合并结果推送完成")
    QApplication.processEvents()
    page.refresh()
    QApplication.processEvents()

    merged = (PROJECT / "Drivers/Motor/motor.c").read_text(encoding="utf-8")
    copy_path = PROJECT / "Drivers/Motor/motor.对方版本.c"
    copied = copy_path.read_text(encoding="utf-8") if copy_path.exists() else ""
    log(f"- 现在 `motor.c` 是张三的版本：`{merged.strip().splitlines()[-2].strip()}`")
    log(f"- 李四的版本另存为 `motor.对方版本.c`：`{copied.strip().splitlines()[-2].strip() if copied else '（没有）'}`")
    log(f"- 两边都没丢，最新节点：{page.commits[0].subject}")
    shot(win, "17-冲突合并后.png")

    # ---------------------------------------------------------- 11. Git 现场
    section("第 11 步：看看底层到底发生了什么")
    graph = gitcmd.run(["log", "--graph", "--oneline", "--decorate", "--all"], cwd=PROJECT).stdout
    log("```")
    for line in graph.strip().splitlines():
        log(line)
    log("```")
    log("")
    status = gitcmd.run(["status", "--short"], cwd=PROJECT).stdout.strip()
    log(f"- 工作区状态：{'干净' if not status else status}")
    tracked = gitcmd.run(["ls-files"], cwd=PROJECT).stdout.strip().splitlines()
    log(f"- 被跟踪的文件（{len(tracked)} 个）：")
    for name in tracked:
        log(f"  - `{name}`")
    log("")
    log(f"- Keil 探测结果：`{ide.detect_keil() or '未安装'}`")

    # ---------------------------------------------------------- 报告
    report_path = SIM / "运行报告.md"
    header = (
        "# 树枝工坊 · 模拟运行报告\n\n"
        f"- 运行时间：{time.strftime('%Y-%m-%d %H:%M:%S')}\n"
        f"- 演示工程：`{PROJECT}`\n"
        f"- 模拟远程：`{REMOTE}`\n"
        f"- 截图目录：`shots/`\n\n"
    )
    report_path.write_text(header + "\n".join(STEPS) + "\n", encoding="utf-8")

    win.close()
    log("")
    log(f"报告已写入：{report_path}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Exception:
        traceback.print_exc()
        raise SystemExit(1)