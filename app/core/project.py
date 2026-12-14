"""工程配置：跟着仓库走的 .gitbranch/config.json。"""
from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path

from .modules import Module, autodetect_modules, dedupe_ids

CONFIG_DIR = ".gitbranch"
CONFIG_NAME = "config.json"


@dataclass
class Project:
    root: Path
    name: str = "未命名工程"
    team: str = ""
    created_at: str = ""
    ide_kind: str = "keil"
    ide_project_file: str = ""
    modules: list[Module] = field(default_factory=list)

    # ------------------------------------------------------------- paths
    @property
    def config_dir(self) -> Path:
        return self.root / CONFIG_DIR

    @property
    def config_path(self) -> Path:
        return self.config_dir / CONFIG_NAME

    @property
    def project_file(self) -> Path | None:
        if not self.ide_project_file:
            return None
        p = self.root / self.ide_project_file
        return p if p.exists() else None

    # ------------------------------------------------------------- io
    @classmethod
    def load(cls, root: str | Path) -> "Project":
        root = Path(root).resolve()
        project = cls(root=root)
        cfg = root / CONFIG_DIR / CONFIG_NAME
        if cfg.exists():
            try:
                data = json.loads(cfg.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                data = {}
            project.name = data.get("name") or root.name
            project.team = data.get("team", "")
            project.created_at = data.get("created_at", "")
            project.ide_kind = data.get("ide", {}).get("kind", "keil")
            project.ide_project_file = data.get("ide", {}).get("project_file", "")
            project.modules = [Module.from_dict(m) for m in data.get("modules", [])]
        else:
            project.name = root.name

        if not project.modules:
            project.modules = autodetect_modules(root)

        if not project.ide_project_file:
            found = find_project_file(root)
            if found:
                project.ide_project_file = found.relative_to(root).as_posix()
        return project

    def save(self) -> None:
        self.config_dir.mkdir(parents=True, exist_ok=True)
        data = {
            "version": 1,
            "name": self.name,
            "team": self.team,
            "created_at": self.created_at,
            "ide": {"kind": self.ide_kind, "project_file": self.ide_project_file},
            "modules": [m.to_dict() for m in self.modules],
        }
        self.config_path.write_text(
            json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
        )

    def module_by_name(self, name: str) -> Module | None:
        for m in self.modules:
            if m.name == name:
                return m
        return None

    def set_modules(self, modules: list[Module]) -> None:
        self.modules = dedupe_ids(modules)


PROJECT_GLOBS = ("*.uvprojx", "*.uvproj", "*.ewp", "*.ioc", "*.cproject", "*.dsproject", "*.eww")


def find_project_file(root: Path) -> Path | None:
    """在工程里找 IDE 的工程文件（优先 Keil）。"""
    root = Path(root)
    for pattern in PROJECT_GLOBS:
        hits = [
            p
            for p in root.rglob(pattern)
            if not any(part in {"Objects", "Listings", "DebugConfig", ".git"} for part in p.parts)
        ]
        if hits:
            hits.sort(key=lambda p: (len(p.parts), str(p)))
            return hits[0]
    return None


def is_project(root: str | Path) -> bool:
    root = Path(root)
    return (root / CONFIG_DIR / CONFIG_NAME).exists() or (root / ".git").exists()