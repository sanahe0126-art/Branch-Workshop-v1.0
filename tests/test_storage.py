"""存储位置测试：工程搬家后 Git 历史必须完好。"""
from __future__ import annotations

import shutil
import sys
import tempfile
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

from app.core import modules, repo as repo_mod, reports, scaffold, storage  # noqa: E402
from app.core.project import Project  # noqa: E402


def build(root: Path) -> repo_mod.Repo:
    (root / "Core" / "Src").mkdir(parents=True)
    (root / "Core" / "Src" / "main.c").write_text("int main(void){return 0;}\n", encoding="utf-8")
    (root / "Drivers" / "Motor").mkdir(parents=True)
    (root / "Drivers" / "Motor" / "motor.c").write_text("void m(void){}\n", encoding="utf-8")
    scaffold.scaffold_project(
        root, "搬家测试", "队", modules.autodetect_modules(root), identity=("张三", "a@b.c")
    )
    r = repo_mod.Repo(root, ("张三", "a@b.c"))
    (root / "Drivers" / "Motor" / "motor.c").write_text("void m(void){ /* v2 */ }\n", encoding="utf-8")
    r.stage()
    rep = reports.Report("第二版", ["电机驱动"], reports.Report.now(), "张三")
    r.commit(rep.to_message(reports.build_subject(rep.function, rep.modules)))
    return r


def main() -> int:
    tmp = Path(tempfile.mkdtemp(prefix="bc_move_"))
    try:
        src_parent = tmp / "C盘" / "工程"
        src = src_parent / "TrackCar"
        r = build(src)
        before = [c.short for c in r.log()]
        size = storage.folder_size(src)
        print(f"搬家前：{src}  占用 {storage.human_size(size)}  版本 {len(before)}")

        dst_parent = tmp / "D盘" / "STM32"
        new_path = storage.move_project(src, dst_parent)
        print("搬家后：", new_path)

        assert new_path.exists() and (new_path / ".git").exists()
        assert not src.exists(), "旧目录应该没了"

        r2 = repo_mod.Repo(new_path, ("张三", "a@b.c"))
        after = [c.short for c in r2.log()]
        print("版本对比:", before == after, after)
        assert before == after, "Git 历史必须原样保留"

        project = Project.load(new_path)
        print("工程名:", project.name, "模块:", [m.name for m in project.modules])
        assert project.name == "搬家测试"
        assert any(m.name == "电机驱动" for m in project.modules)

        # 搬家后还能继续提交
        (new_path / "Drivers" / "Motor" / "motor.c").write_text("void m(void){ /* v3 */ }\n", encoding="utf-8")
        r2.stage()
        rep = reports.Report("搬家后第三版", ["电机驱动"], reports.Report.now(), "张三")
        r2.commit(rep.to_message(reports.build_subject(rep.function, rep.modules)))
        print("搬家后继续提交 OK:", r2.head_short())

        # 错误场景
        try:
            storage.move_project(new_path, new_path / "sub")
            raise AssertionError("不应该允许移动到自己的子目录")
        except ValueError as exc:
            print("子目录保护 OK:", exc)

        try:
            storage.move_project(new_path, dst_parent)
            raise AssertionError("目标已存在应该报错")
        except ValueError as exc:
            print("重名保护 OK:", exc)

        print("\n存储位置测试通过 ✅")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())