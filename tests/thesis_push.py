"""把毕设工程推到 GitHub 的 -v1 仓库（用合并的方式，不覆盖远程历史）。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

ROOT = Path(r"E:\deepseek handness workplace\毕设工程")
URL = "https://github.com/sanahe0126-art/-v1.git"
PROXY = "http://127.0.0.1:7897"

from app.core import gitcmd, reports  # noqa: E402
from app.core.repo import Repo  # noqa: E402


def main() -> int:
    gitcmd.set_proxy(PROXY)
    r = Repo(ROOT, ("sanahe0126-art", "sanahe0126@gmail.com"))

    print("远程地址:", r.remote_url() or "(未设置)")
    r.set_remote(URL)

    r.run("fetch", "origin", check=False)
    remote_head = r.run("rev-parse", "origin/main").stdout.strip()
    print("远程 main:", remote_head[:7])
    tree = r.run("ls-tree", "-r", "--name-only", "origin/main").stdout.strip().splitlines()
    print("远程 main 里的文件:", tree)

    proc = r.run("merge", "--allow-unrelated-histories", "--no-commit", "origin/main", check=False)
    print("merge 返回码:", proc.returncode)
    conflicts = r.conflicted_files()
    print("冲突文件:", conflicts)

    for path in conflicts:
        # 远程那份只是 GitHub 生成的 .gitattributes 模板，保留本地这份（含 GBK 规则）
        r.resolve_take(path, take_theirs=False)
        print(f"  采用本地版本：{path}")

    message = (
        "合并: 与 GitHub 上的初始仓库汇合\n\n"
        "功能: 把本地毕设工程接到远程仓库，保留双方历史\n"
        "模块: 工程配置\n"
        f"时间轴: {reports.Report.now()}\n"
        "成员: sanahe0126-art"
    )
    if r.merge_in_progress():
        r.commit_merge(message)

    print("合并后历史:")
    for c in r.log(limit=6):
        print("  ", c.short, c.subject)

    print("推送中…")
    out = r.push()
    print("推送结果:", out.splitlines()[-1] if out.strip() else "ok")
    print("本地 HEAD:", r.head()[:7], "| 追踪:", r.upstream_branch())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())