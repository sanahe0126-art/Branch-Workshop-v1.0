"""把「一次保存」落成一个或多个提交。"""
from __future__ import annotations

from . import modules as modules_mod
from .reports import Report, build_subject
from .project import Project
from .repo import Change, Repo


def save_version(
    repo: Repo,
    project: Project,
    changes: list[Change],
    report: Report,
    split: bool = True,
    push: bool = False,
) -> list[str]:
    """执行保存，返回新建的提交 sha 列表。

    split=True 时，按模块拆成多个提交（每个模块一个节点）；
    否则合成一个提交，提交信息里标注所有涉及的模块。
    """
    shas: list[str] = []
    if not changes:
        raise RuntimeError("没有选中任何文件")

    if split:
        buckets = modules_mod.group_by_module([c.path for c in changes], project.modules)
        order = [m.id for m in project.modules if m.id in buckets]
        if "__other__" in buckets:
            order.append("__other__")
        by_id = {m.id: m for m in project.modules}

        for key in order:
            paths = buckets[key]
            module = by_id.get(key)
            names = [module.name] if module else ["未归类"]
            sub_report = Report(
                function=report.function,
                modules=names,
                timestamp=report.timestamp,
                member=report.member,
            )
            stage_paths = list(paths)
            for change in changes:
                if change.path in paths and change.orig:
                    stage_paths.append(change.orig)
            repo.stage(stage_paths)
            if repo.staged_count() == 0:
                continue
            shas.append(repo.commit(sub_report.to_message(build_subject(report.function, names))))
        if not shas:
            raise RuntimeError("选中的文件没有实际改动")
    else:
        if not report.modules:
            report.modules = [
                m.name for m in modules_mod.modules_for_paths([c.path for c in changes], project.modules)
            ]
        stage_paths = [c.path for c in changes]
        stage_paths += [c.orig for c in changes if c.orig]
        repo.stage(stage_paths)
        if repo.staged_count() == 0:
            raise RuntimeError("选中的文件没有实际改动")
        message = report.to_message(build_subject(report.function, report.modules))
        shas.append(repo.commit(message))

    if push:
        repo.pull()
        repo.push()
    return shas