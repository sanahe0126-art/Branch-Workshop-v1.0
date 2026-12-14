"""建仓脚手架：一键把"总工程 + 团队规则 + 模块划分"搭好。"""
from __future__ import annotations

import shutil
from datetime import datetime
from pathlib import Path

from .modules import Module
from .project import Project
from .repo import Repo

GITIGNORE = """\
# ===== Keil MDK 编译产物 =====
Objects/
Listings/
DebugConfig/
RTE/_*/
*.o
*.d
*.crf
*.axf
*.hex
*.bin
*.map
*.lst
*.lnp
*.dep
*.htm
*.build_log.htm
*.iex
*.sct
*.scvd
*.uvguix.*
JLinkLog.txt
*.uvoptx

# ===== 调试器 / 仿真器 =====
*.ini

# ===== 系统垃圾 =====
Thumbs.db
desktop.ini
.DS_Store
*~

# ===== IDE 个人配置 =====
.vscode/
.idea/

# ===== Python / 工具 =====
__pycache__/
*.pyc
.venv/
venv/

# ===== 临时文件 =====
*.bak
*.tmp
*.log
"""

GITATTRIBUTES = """\
# 文本文件统一 CRLF，避免 Windows / Linux 换行符打架
* text=auto eol=crlf

*.c    text eol=crlf
*.h    text eol=crlf
*.s    text eol=crlf
*.uvprojx text eol=crlf

# 二进制文件禁止做任何转换和 diff
*.hex  binary
*.bin  binary
*.axf  binary
*.lib  binary
*.a    binary
*.png  binary
*.jpg  binary
*.pdf  binary
"""

README_TEMPLATE = """\
# {name}

> {team}

本项目由 **树枝工坊（BranchCraft）** 创建，用 Git 管理 STM32 工程版本。

## 一、环境要求

- 编译软件：{ide_label}
- 工程文件：`{project_file}`
- 源码编码：UTF-8（Keil: Edit → Configuration → Encoding）
- 全组需统一 Keil 版本与 Device Pack 版本

## 二、成员怎么开始

1. 用树枝工坊「加入已有工程」，粘贴仓库地址克隆下来
2. 点「打开工程」，软件会自动用 {ide_label} 打开 `{project_file}`
3. 改完代码点「保存版本」，**必须填写本次的功能说明**
4. 点「同步」把版本推给全组

## 三、模块（树枝）划分

{modules}

## 四、团队规则

- `main` 分支永远保持可编译、可烧录
- 每次保存必须写报告：功能 + 时间轴（时间轴自动生成）
- 保存前先「同步」，拉取别人的最新改动
- 不要提交 `Objects/`、`.uvguix.*`、`*.hex` 等编译产物
- 大文件（PCB、原理图、固件）走 Release 或网盘，不要塞仓库

## 五、版本报告怎么来的

每次保存都会生成一条形如：

```
功能: 增加 PWM 死区配置，解决上电抖动
模块: 电机驱动
时间轴: 2026-12-11 18:05:21
成员: 张三
```

用 `git log` 或打开树枝工坊都能看到完整历史。
"""

TEAM_TEMPLATE = """\
# 团队约定

## 成员

| 姓名 | 负责模块 |
|---|---|
|  |  |
|  |  |

## 分工原则

按**文件 / 模块**分工，不要按功能切片分工，
这样每个人有自己的地盘，冲突最少。

## 保存节奏

- 每天开工前：同步一次
- 每完成一个小功能：保存一次（不要攒一天）
- 每天收工前：同步一次
"""


def _module_lines(modules: list[Module]) -> str:
    if not modules:
        return "- （未划分）"
    return "\n".join(f"- **{m.name}**：`{'`, `'.join(m.patterns) or '*'}`" for m in modules)


def scaffold_project(
    root: Path,
    name: str,
    team: str,
    modules: list[Module],
    ide_kind: str = "keil",
    ide_label: str = "Keil MDK",
    project_file: str = "",
    identity: tuple[str, str] | None = None,
) -> Project:
    """在 root 目录下搭好工程结构并完成首次提交。"""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)

    project = Project(
        root=root,
        name=name,
        team=team,
        created_at=datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        ide_kind=ide_kind,
        ide_project_file=project_file,
    )
    project.set_modules(modules)
    project.save()

    _write_if_missing(root / ".gitignore", GITIGNORE)
    _write_if_missing(root / ".gitattributes", GITATTRIBUTES)
    _write_if_missing(
        root / "README.md",
        README_TEMPLATE.format(
            name=name,
            team=team or "团队工程",
            ide_label=ide_label,
            project_file=project_file or "（未设置）",
            modules=_module_lines(project.modules),
        ),
    )
    _write_if_missing(root / "docs" / "团队约定.md", TEAM_TEMPLATE)

    repo = Repo(root, identity)
    if not repo.is_repo():
        repo.init("main")

    repo.stage()
    if repo.staged_count() > 0:
        message = (
            "初始化: 创建工程仓库与团队规则\n\n"
            f"功能: 建立「{name}」总工程，写入 .gitignore、团队约定和模块划分\n"
            "模块: 工程总览\n"
            f"时间轴: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n"
            f"成员: {project.team or '组长'}"
        )
        repo.commit(message)
    return project


def _write_if_missing(path: Path, content: str) -> None:
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8", newline="\n")


def import_existing(root: Path, name: str, team: str, modules: list[Module], ide_kind: str, ide_label: str, project_file: str) -> Project:
    """把已有工程接入管理：写配置 + 补 gitignore + 首次提交。"""
    return scaffold_project(root, name, team, modules, ide_kind, ide_label, project_file)


def copy_into(dest: Path, src: Path) -> None:
    shutil.copytree(src, dest, dirs_exist_ok=True)