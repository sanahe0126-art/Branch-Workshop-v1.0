"""冲突处理测试：两个人改同一行时，两边都要留下来。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.core import gitcmd, modules, reports, repo as repo_mod, scaffold, syncflow  # noqa: E402
from app.core.project import Project  # noqa: E402

MOTOR = "Drivers/Motor/motor.c"


def build(root: Path, identity) -> repo_mod.Repo:
    (root / "Drivers" / "Motor").mkdir(parents=True)
    (root / "Drivers" / "Comm").mkdir(parents=True)
    (root / "Core" / "Src").mkdir(parents=True)
    (root / "Core" / "Src" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")
    (root / "Drivers" / "Motor" / "motor.c").write_text(
        "void motor_init(void)\n{\n    start();\n}\n", encoding="utf-8"
    )
    (root / "Drivers" / "Comm" / "uart.c").write_text("void u(void){}\n", encoding="utf-8")
    scaffold.scaffold_project(
        root, "小车", "队", modules.autodetect_modules(root), identity=identity
    )
    return repo_mod.Repo(root, identity)


def commit_change(r: repo_mod.Repo, path: str, content: str, who: str, func: str) -> None:
    (r.path / path).write_text(content, encoding="utf-8")
    r.stage()
    report = reports.Report(func, ["电机驱动"], reports.Report.now(), who)
    r.commit(report.to_message(reports.build_subject(func, report.modules)))


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="bc_conflict_"))
    try:
        remote = tmp / "remote.git"
        gitcmd.run(["init", "--bare", "-b", "main", str(remote)], cwd=tmp)

        a = build(tmp / "a", ("张三", "a@example.com"))
        a.set_remote(str(remote))
        a.push()

        b_root = tmp / "b"
        b_root.parent.mkdir(parents=True, exist_ok=True)
        gitcmd.run(["clone", str(remote), str(b_root)], cwd=tmp)
        b = repo_mod.Repo(b_root, ("李四", "b@example.com"))

        # 两个人都改同一行
        commit_change(a, MOTOR, "void motor_init(void)\n{\n    start_pid();   // 张三：先启动 PID\n}\n", "张三", "加 PID 启动")
        a.push()

        commit_change(b, MOTOR, "void motor_init(void)\n{\n    start_dma();   // 李四：先启动 DMA\n}\n", "李四", "加 DMA 启动")

        outcome = syncflow.sync(b, "李四")
        print("同步结果:", outcome.status, outcome.conflicts)
        assert outcome.status == "conflict", outcome
        assert MOTOR in outcome.conflicts

        # 冲突时两边的提交都还在
        parents_before = [c.short for c in b.log()[:3]]
        print("冲突后本地历史:", parents_before)
        assert b.merge_in_progress()

        ours = b.blob_bytes(MOTOR, 2).decode("utf-8")
        theirs = b.blob_bytes(MOTOR, 3).decode("utf-8")
        print("我的版本:", ours.strip().splitlines()[2])
        print("对方版本:", theirs.strip().splitlines()[2])
        assert "李四" in ours and "张三" in theirs

        # 两份都保留
        copy_rel = b.resolve_keep_both(MOTOR)
        print("另存为:", copy_rel)
        assert copy_rel == "Drivers/Motor/motor.对方版本.c"

        result = syncflow.finish_merge(b, "李四")
        print("合并完成:", result.detail)

        merged_motor = (b_root / MOTOR).read_text(encoding="utf-8")
        merged_copy = (b_root / copy_rel).read_text(encoding="utf-8")
        print("合并后 motor.c:", merged_motor.strip().splitlines()[2])
        print("对方版本文件:", merged_copy.strip().splitlines()[2])
        assert "李四" in merged_motor
        assert "张三" in merged_copy

        head = b.log()[0]
        parents = b.run("rev-list", "--parents", "-n", "1", "HEAD").stdout.split()
        print("合并提交:", head.short, "父提交数:", len(parents) - 1)
        assert len(parents) - 1 == 2, "应该是合并提交"

        # 张三那边同步下来，能看到两份
        syncflow.sync(a, "张三")
        names = a.run("ls-files", "Drivers/Motor").stdout.split()
        print("张三看到的电机目录:", names)
        assert "Drivers/Motor/motor.c" in names
        assert "Drivers/Motor/motor.对方版本.c" in names

        # ---- 另一条路：直接用对方的版本 ----
        commit_change(a, MOTOR, "void motor_init(void)\n{\n    start_all();  // 张三改\n}\n", "张三", "统一启动")
        a.push()
        commit_change(b, MOTOR, "void motor_init(void){ /* 李四改 */ }\n", "李四", "李四改")
        outcome = syncflow.sync(b, "李四")
        assert outcome.status == "conflict"
        b.resolve_take(MOTOR, take_theirs=True)
        syncflow.finish_merge(b, "李四")
        final = (b_root / MOTOR).read_text(encoding="utf-8")
        print("采用对方版本后:", final.strip().replace("\n", " "))
        assert "start_all" in final
        print("\n冲突处理全部通过 ✅")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())