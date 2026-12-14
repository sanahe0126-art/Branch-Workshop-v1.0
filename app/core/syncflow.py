"""同步（拉取 + 合并 + 推送）的流程控制。

设计取舍：
- 用 merge 而不是 rebase。rebase 会改写本地提交，新手一旦出错很难救；
  merge 只做加法，冲突时两边的提交都还在，随时能退。
- 发生冲突时不抛错、不丢弃任何一方，而是把冲突交给界面，
  让用户对每个文件选「用我的 / 用对方的 / 两份都保留」。
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .repo import Repo
from .reports import Report


@dataclass
class SyncOutcome:
    status: str  # ok | conflict | noremote
    conflicts: list[str] = field(default_factory=list)
    detail: str = ""

    @property
    def ok(self) -> bool:
        return self.status == "ok"


def merge_message(member: str = "", note: str = "与队友的改动合并（冲突已逐个处理）") -> str:
    return (
        "合并: 把远程版本并进来\n\n"
        f"功能: {note}\n"
        "模块: 工程总览\n"
        f"时间轴: {Report.now()}\n"
        f"成员: {member or '未设置'}"
    )


def sync(repo: Repo, member: str = "") -> SyncOutcome:
    """把本地和远程对齐：能快进就快进，分叉就合并，冲突就交给界面。"""
    if not repo.has_remote():
        return SyncOutcome("noremote", [], "这个工程还没有设置远程仓库")

    repo.run("fetch", "--prune", check=False)
    ahead, behind = repo.ahead_behind()

    if behind:
        conflicts = repo.start_merge()
        if conflicts:
            return SyncOutcome("conflict", conflicts, "")
        if repo.merge_in_progress():
            repo.commit_merge(merge_message(member))

    ahead, behind = repo.ahead_behind()
    if ahead:
        repo.push()
    return SyncOutcome("ok", [], "已和远程仓库对齐")


def finish_merge(repo: Repo, member: str = "") -> SyncOutcome:
    """冲突全部处理完之后：提交合并记录并推送。"""
    if repo.merge_in_progress():
        repo.commit_merge(merge_message(member))
    ahead, _behind = repo.ahead_behind()
    if ahead:
        repo.push()
    return SyncOutcome("ok", [], "合并完成并已推送")