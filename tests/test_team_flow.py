"""两名成员的完整协作流程测试（用本地裸仓库当远程）。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.core import gitcmd, modules, reports, repo, scaffold  # noqa: E402


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="bc_team_"))
    try:
        remote = tmp / "remote.git"
        gitcmd.run(["init", "--bare", "-b", "main", str(remote)], cwd=tmp)
        print("远程仓库:", remote)

        # ---------------- 成员 A：建工程 ----------------
        a_root = tmp / "member_a" / "car"
        (a_root / "Core" / "Src").mkdir(parents=True)
        (a_root / "Drivers" / "Motor").mkdir(parents=True)
        (a_root / "Drivers" / "Comm").mkdir(parents=True)
        (a_root / "MDK-ARM").mkdir(parents=True)
        (a_root / "Core" / "Src" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")
        (a_root / "Drivers" / "Motor" / "motor.c").write_text("void motor_init(void){}\n", encoding="utf-8")
        (a_root / "Drivers" / "Comm" / "uart.c").write_text("void uart_init(void){}\n", encoding="utf-8")
        (a_root / "MDK-ARM" / "car.uvprojx").write_text("<Project/>\n", encoding="utf-8")

        proj = scaffold.scaffold_project(
            a_root, "循迹小车", "STM32一队", modules.autodetect_modules(a_root),
            "keil", "Keil MDK", "MDK-ARM/car.uvprojx", ("张三", "a@example.com"),
        )
        a = repo.Repo(a_root, ("张三", "a@example.com"))
        a.set_remote(str(remote))
        a.push()
        print("A 推送成功，提交:", a.head_short())

        # ---------------- 成员 B：克隆 ----------------
        b_root = tmp / "member_b" / "car"
        b_root.parent.mkdir(parents=True)
        gitcmd.run(["clone", str(remote), str(b_root)], cwd=tmp)
        b = repo.Repo(b_root, ("李四", "b@example.com"))
        cfg = b_root / ".gitbranch" / "config.json"
        assert cfg.exists(), "克隆后没有拿到模块配置"
        from app.core.project import Project

        b_project = Project.load(b_root)
        print("B 拿到的模块:", [m.name for m in b_project.modules])
        assert any(m.name == "电机驱动" for m in b_project.modules)

        # ---------------- B 改电机模块并保存 ----------------
        (b_root / "Drivers" / "Motor" / "motor.c").write_text(
            "void motor_init(void){ /* PID */ }\n", encoding="utf-8"
        )
        b.stage()
        report = reports.Report(
            function="加入 PID 闭环", modules=["电机驱动"],
            timestamp=reports.Report.now(), member="李四",
        )
        b.commit(report.to_message(reports.build_subject(report.function, report.modules)))
        b.pull()
        b.push()
        print("B 推送成功:", b.head_short())

        # ---------------- A 同步 ----------------
        a.pull()
        latest = a.log()[0]
        print("A 拉到的最新版本:", latest.subject, "| 作者:", latest.author)
        assert latest.author == "李四"
        parsed = reports.Report.from_message("\n".join([latest.subject, "", latest.body]))
        assert parsed.function == "加入 PID 闭环"
        assert "电机驱动" in parsed.modules
        assert a.ahead_behind() == (0, 0)

        # ---------------- A、B 同时改不同文件 ----------------
        (a_root / "Drivers" / "Comm" / "uart.c").write_text(
            "void uart_init(void){ /* DMA */ }\n", encoding="utf-8"
        )
        a.stage()
        ra = reports.Report("串口改 DMA", ["通信协议"], reports.Report.now(), "张三")
        a.commit(ra.to_message(reports.build_subject(ra.function, ra.modules)))

        (b_root / "Core" / "Src" / "main.c").write_text(
            "int main(void){ while(1); }\n", encoding="utf-8"
        )
        b.stage()
        rb = reports.Report("主循环加调度", ["主程序"], reports.Report.now(), "李四")
        b.commit(rb.to_message(reports.build_subject(rb.function, rb.modules)))

        b.pull()   # B 先拉 A 的
        b.push()
        a.pull()   # A 再拉 B 的
        print("交叉修改后 A 的历史:")
        for c in a.log()[:4]:
            print("   ", c.short, c.author, c.subject)

        assert a.ahead_behind() == (1, 0), a.ahead_behind()  # A 自己那次还没推
        a.push()
        assert a.ahead_behind() == (0, 0)
        files = (a_root / "Drivers" / "Comm" / "uart.c").read_text(encoding="utf-8")
        assert "DMA" in files
        files = (a_root / "Core" / "Src" / "main.c").read_text(encoding="utf-8")
        assert "while(1)" in files
        print("\n双人协作流程全部通过 ✅")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())