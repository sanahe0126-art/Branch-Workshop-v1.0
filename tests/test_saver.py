"""保存逻辑测试：按模块拆分 / 合并成一个提交。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.core import modules, repo as repo_mod, reports, saver, scaffold  # noqa: E402
from app.core.project import Project  # noqa: E402


def prepare(root: Path) -> tuple[Project, repo_mod.Repo]:
    (root / "Core" / "Src").mkdir(parents=True)
    (root / "Drivers" / "Motor").mkdir(parents=True)
    (root / "Drivers" / "Comm").mkdir(parents=True)
    (root / "Core" / "Src" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")
    (root / "Drivers" / "Motor" / "motor.c").write_text("void m(void){}\n", encoding="utf-8")
    (root / "Drivers" / "Comm" / "uart.c").write_text("void u(void){}\n", encoding="utf-8")
    project = scaffold.scaffold_project(
        root, "测试工程", "测试队", modules.autodetect_modules(root),
        identity=("张三", "a@example.com"),
    )
    return project, repo_mod.Repo(root, ("张三", "a@example.com"))


def touch_both(root: Path, mark: str = "") -> None:
    (root / "Drivers" / "Motor" / "motor.c").write_text(
        f"void m(void){{ /* pid {mark} */ }}\n", encoding="utf-8"
    )
    (root / "Drivers" / "Comm" / "uart.c").write_text(
        f"void u(void){{ /* dma {mark} */ }}\n", encoding="utf-8"
    )


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="bc_saver_"))
    try:
        project, r = prepare(tmp)

        # ---- 拆分模式 ----
        touch_both(tmp)
        changes = r.status()
        report = reports.Report("加入 PID 与 DMA", [], reports.Report.now(), "张三")
        shas = saver.save_version(r, project, changes, report, split=True)
        print("拆分模式产生提交数:", len(shas))
        assert len(shas) == 2, shas
        for commit in r.log()[:2]:
            parsed = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))
            print("  ", commit.short, "|", commit.subject, "| 模块:", parsed.modules)
            assert len(parsed.modules) == 1, "拆分后每个提交应该只属于一个模块"
            assert parsed.function == "加入 PID 与 DMA"

        # ---- 合并模式 ----
        touch_both(tmp, "round2")
        changes = r.status()
        report = reports.Report("再次调整", [], reports.Report.now(), "李四")
        shas = saver.save_version(r, project, changes, report, split=False)
        print("合并模式产生提交数:", len(shas))
        assert len(shas) == 1
        commit = r.log()[0]
        parsed = reports.Report.from_message("\n".join([commit.subject, "", commit.body]))
        print("  ", commit.short, "|", commit.subject, "| 模块:", parsed.modules)
        assert len(parsed.modules) == 2
        assert parsed.member == "李四"

        status = r.status()
        assert status == [], f"保存后工作区应该干净，但还有：{status}"

        # ---- 空改动保护 ----
        try:
            saver.save_version(r, project, [], report, split=False)
            raise AssertionError("空改动应该报错")
        except RuntimeError as exc:
            print("空改动保护 OK:", exc)

        print("\n保存逻辑全部通过 ✅")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())