"""核心逻辑冒烟测试：不启动界面，直接验证 Git 流程。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core import gitcmd, ide, modules, project, reports, repo, scaffold  # noqa: E402


def make_fake_stm32_project(path: Path) -> None:
    (path / "Core" / "Src").mkdir(parents=True)
    (path / "Core" / "Inc").mkdir(parents=True)
    (path / "Drivers" / "Motor").mkdir(parents=True)
    (path / "Drivers" / "Comm").mkdir(parents=True)
    (path / "MDK-ARM").mkdir(parents=True)
    (path / "Objects").mkdir(parents=True)

    (path / "Core" / "Src" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")
    (path / "Core" / "Inc" / "main.h").write_text("#pragma once\n", encoding="utf-8")
    (path / "Drivers" / "Motor" / "motor.c").write_text("void motor_init(void){}\n", encoding="utf-8")
    (path / "Drivers" / "Comm" / "uart.c").write_text("void uart_init(void){}\n", encoding="utf-8")
    (path / "MDK-ARM" / "car.uvprojx").write_text("<Project/>\n", encoding="utf-8")
    # 编译产物：应该被 ignore
    (path / "Objects" / "main.o").write_text("binary", encoding="utf-8")
    (path / "Objects" / "car.hex").write_text("hex", encoding="utf-8")


def main() -> int:
    if not gitcmd.git_available():
        print("FAIL: 没有 git")
        return 1

    tmp = Path(tempfile.mkdtemp(prefix="branchcraft_test_"))
    try:
        make_fake_stm32_project(tmp)
        print(f"临时工程: {tmp}")

        found = modules.autodetect_modules(tmp)
        print("自动识别模块:", [(m.name, m.patterns) for m in found])

        proj = scaffold.scaffold_project(
            root=tmp,
            name="循迹小车",
            team="STM32 一队",
            modules=found,
            ide_kind="keil",
            ide_label="Keil MDK",
            project_file="MDK-ARM/car.uvprojx",
            identity=("张三", "zhangsan@example.com"),
        )
        r = repo.Repo(tmp, ("张三", "zhangsan@example.com"))
        assert r.is_repo(), "仓库没有初始化"
        print("首次提交:", r.head_short())

        files = r.tracked_files()
        assert not any("Objects/" in f for f in files), f"编译产物被提交了: {files}"
        print("已跟踪文件数:", len(files))

        # 修改两个模块
        (tmp / "Drivers" / "Motor" / "motor.c").write_text(
            "void motor_init(void){ /* PWM enable */ }\n", encoding="utf-8"
        )
        (tmp / "Drivers" / "Comm" / "uart.c").write_text(
            "void uart_init(void){ /* DMA */ }\n", encoding="utf-8"
        )
        (tmp / "Objects" / "main.o").write_text("rebuilt", encoding="utf-8")

        changes = r.status()
        print("待提交:", [(c.label, c.path) for c in changes])
        assert not any("Objects/" in c.path for c in changes), "编译产物混进来了"

        paths = [c.path for c in changes]
        buckets = modules.group_by_module(paths, proj.modules)
        print("按模块分组:", {k: len(v) for k, v in buckets.items()})

        r.stage(paths)
        ts = reports.Report.now()
        rep = reports.Report(
            function="增加 PWM 死区配置与串口 DMA 接收",
            modules=["电机驱动", "通信协议"],
            timestamp=ts,
            member="张三",
        )
        subject = reports.build_subject(rep.function, rep.modules)
        sha = r.commit(rep.to_message(subject))
        print("第二次提交:", sha[:7])

        log = r.log()
        parsed = reports.Report.from_message("\n".join([log[0].subject, "", log[0].body]))
        print("解析报告:", parsed)
        assert "PWM" in parsed.function
        assert "电机驱动" in parsed.modules
        assert parsed.timestamp == ts

        # 再改一次，然后回退到上一版
        (tmp / "Core" / "Src" / "main.c").write_text("int main(void){for(;;);}\n", encoding="utf-8")
        r.stage()
        r.commit(
            reports.Report(
                function="测试回退", modules=["主程序"], timestamp=reports.Report.now(), member="李四"
            ).to_message("主程序: 测试回退")
        )
        head_before = r.head()
        print("回退前 HEAD:", head_before[:7])

        r.restore_to(sha, "回退: 恢复到 增加 PWM 死区配置 那次快照")
        content = (tmp / "Core" / "Src" / "main.c").read_text(encoding="utf-8")
        print("回退后 main.c:", content.strip())
        assert "for(;;)" not in content, "回退没有生效"
        print("回退成功，新提交:", r.head_short())

        # 图标/IDE 探测（不要求一定装）
        print("检测 Keil:", ide.detect_keil() or "未安装（正常，本机没装）")

        print("\n全部通过 ✅")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())