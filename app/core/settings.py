"""本机设置：不跟着仓库走的东西放这里（身份、IDE 路径、最近项目）。"""
from __future__ import annotations

import json
import os
from pathlib import Path


def app_dir() -> Path:
    override = os.environ.get("BRANCHCRAFT_HOME")
    if override:
        path = Path(override)
    else:
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        path = Path(base) / "BranchCraft"
    path.mkdir(parents=True, exist_ok=True)
    return path


def system_proxy() -> str:
    """读 Windows 系统代理，给设置界面当默认值。"""
    try:
        import winreg

        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
        ) as key:
            enabled, _ = winreg.QueryValueEx(key, "ProxyEnable")
            server, _ = winreg.QueryValueEx(key, "ProxyServer")
        if enabled and server:
            server = str(server).strip()
            if "=" in server:  # 形如 http=127.0.0.1:7897;https=127.0.0.1:7897
                parts = dict(p.split("=", 1) for p in server.split(";") if "=" in p)
                server = parts.get("http") or parts.get("https") or ""
            if server and not server.startswith("http"):
                server = f"http://{server}"
            return server
    except Exception:
        return ""
    return ""


SETTINGS_PATH = app_dir() / "settings.json"

DEFAULTS = {
    "identity": {"name": "", "email": ""},
    "recent": [],
    "ide_paths": {},
    "last_project": "",
    "theme": "dark",
    "auto_open_ide": True,
    "default_project_root": "",
    "proxy": "",
}


class Settings:
    def __init__(self) -> None:
        self.data = dict(DEFAULTS)
        self.data["identity"] = dict(DEFAULTS["identity"])
        self.data["recent"] = []
        self.data["ide_paths"] = {}
        self.load()

    def load(self) -> None:
        if not SETTINGS_PATH.exists():
            return
        try:
            raw = json.loads(SETTINGS_PATH.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return
        for key, default in DEFAULTS.items():
            self.data[key] = raw.get(key, default)
        if not isinstance(self.data.get("recent"), list):
            self.data["recent"] = []
        if not isinstance(self.data.get("ide_paths"), dict):
            self.data["ide_paths"] = {}
        if not isinstance(self.data.get("identity"), dict):
            self.data["identity"] = dict(DEFAULTS["identity"])

    def save(self) -> None:
        try:
            SETTINGS_PATH.write_text(
                json.dumps(self.data, ensure_ascii=False, indent=2), encoding="utf-8"
            )
        except OSError:
            pass

    # ------------------------------------------------------------ identity
    @property
    def name(self) -> str:
        return str(self.data["identity"].get("name", "")).strip()

    @property
    def email(self) -> str:
        return str(self.data["identity"].get("email", "")).strip()

    def set_identity(self, name: str, email: str) -> None:
        self.data["identity"] = {"name": name.strip(), "email": email.strip()}
        self.save()

    # ------------------------------------------------------------ recent
    def recent(self) -> list[str]:
        return [p for p in self.data["recent"] if Path(p).exists()]

    def touch_recent(self, path: str) -> None:
        path = str(Path(path).resolve())
        items = [p for p in self.data["recent"] if Path(p) != Path(path)]
        items.insert(0, path)
        self.data["recent"] = items[:12]
        self.data["last_project"] = path
        self.save()

    def forget(self, path: str) -> None:
        self.data["recent"] = [p for p in self.data["recent"] if Path(p) != Path(path)]
        self.save()

    # ------------------------------------------------------------ ide
    def ide_path(self, project_root: str) -> str:
        return str(self.data["ide_paths"].get(str(Path(project_root)), ""))

    def set_ide_path(self, project_root: str, exe: str) -> None:
        self.data["ide_paths"][str(Path(project_root))] = exe
        self.save()

    def remap_project(self, old: str, new: str) -> None:
        """工程搬家后，把最近列表和 IDE 路径一起指到新位置。"""
        old_s, new_s = str(Path(old)), str(Path(new))
        if old_s in self.data["ide_paths"]:
            self.data["ide_paths"][new_s] = self.data["ide_paths"].pop(old_s)
        self.data["recent"] = [new_s if Path(p) == Path(old_s) else p for p in self.data.get("recent", [])]
        if str(self.data.get("last_project")) == old_s:
            self.data["last_project"] = new_s
        self.save()

    # ------------------------------------------------------------ 存储位置
    def project_root(self) -> Path:
        """新工程、克隆默认放在这里。"""
        raw = str(self.data.get("default_project_root") or "").strip()
        if raw:
            return Path(raw)
        documents = Path.home() / "Documents"
        base = documents if documents.exists() else Path.home()
        return base / "BranchCraftProjects"

    def set_project_root(self, path: str) -> None:
        self.data["default_project_root"] = str(Path(path))
        self.save()