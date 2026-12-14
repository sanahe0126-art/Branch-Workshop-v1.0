"""调用编译/开发软件（Keil 等）打开工程。"""
from __future__ import annotations

import os
import shutil
import subprocess
import winreg
from pathlib import Path

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

KEIL_CANDIDATES = [
    r"C:\Keil_v5\UV4\UV4.exe",
    r"C:\Keil\UV4\UV4.exe",
    r"D:\Keil_v5\UV4\UV4.exe",
    r"D:\Keil\UV4\UV4.exe",
    r"E:\Keil_v5\UV4\UV4.exe",
]

IDE_INFO = {
    "keil": {"label": "Keil MDK (uVision)", "exe": "UV4.exe", "pattern": "*.uvprojx"},
    "iar": {"label": "IAR EWARM", "exe": "IarIdePm.exe", "pattern": "*.ewp"},
    "cubemx": {"label": "STM32CubeMX", "exe": "STM32CubeMX.exe", "pattern": "*.ioc"},
    "vscode": {"label": "VS Code", "exe": "Code.exe", "pattern": "*.code-workspace"},
    "custom": {"label": "其他 IDE（ADS / CLion / Eclipse…，手动指定）", "exe": "", "pattern": ""},
    "none": {"label": "不自动打开", "exe": "", "pattern": ""},
}

# 自动探测时额外认得的工程文件（用于“导入已有工程”时猜主工程）
EXTRA_PROJECT_GLOBS = ("*.cproject", "*.project", "*.dsproject", "*.eww")


def detect_keil() -> str:
    """返回 UV4.exe 路径，找不到返回空字符串。"""
    env = os.environ.get("KEIL_ROOT") or os.environ.get("KEIL_PATH")
    if env:
        for name in ("UV4.exe", "UV4/UV4.exe"):
            candidate = Path(env) / name
            if candidate.exists():
                return str(candidate)

    for candidate in KEIL_CANDIDATES:
        if Path(candidate).exists():
            return candidate

    # 注册表：Keil 安装时会写 uninstall 信息
    for hive in (winreg.HKEY_LOCAL_MACHINE, winreg.HKEY_CURRENT_USER):
        for view in (winreg.KEY_WOW64_32KEY, winreg.KEY_WOW64_64KEY):
            try:
                with winreg.OpenKey(hive, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall\Keil", 0, winreg.KEY_READ | view) as key:
                    location, _ = winreg.QueryValueEx(key, "InstallLocation")
                    candidate = Path(location) / "UV4" / "UV4.exe"
                    if candidate.exists():
                        return str(candidate)
            except OSError:
                continue

    found = shutil.which("UV4.exe") or shutil.which("UV4")
    if found:
        return found

    for base in (r"C:\Program Files", r"C:\Program Files (x86)"):
        for path in Path(base).glob("Keil*/UV4/UV4.exe"):
            return str(path)
    return ""


def detect_vscode() -> str:
    for found in (shutil.which("code.cmd"), shutil.which("Code.exe")):
        if found:
            return found
    local = Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Microsoft VS Code" / "Code.exe"
    return str(local) if local.exists() else ""


def resolve_ide(exe: str, kind: str) -> str:
    """用户在设置里填的路径优先，否则自动探测。"""
    exe = (exe or "").strip()
    if exe and Path(exe).exists():
        return exe
    if kind == "keil":
        return detect_keil()
    if kind == "vscode":
        return detect_vscode()
    return ""


def launch(exe: str, project_file: Path | None, folder: Path | None = None) -> None:
    """打开 IDE 并载入工程文件。"""
    if not exe or not Path(exe).exists():
        raise FileNotFoundError("没有找到编译软件的启动程序")

    args: list[str] = [exe]
    if project_file and project_file.exists():
        args.append(str(project_file))
    elif folder:
        args.append(str(folder))

    subprocess.Popen(
        args,
        cwd=str(project_file.parent if project_file else (folder or Path.cwd())),
        creationflags=_CREATE_NO_WINDOW,
        close_fds=True,
    )


def open_in_explorer(path: Path) -> None:
    subprocess.Popen(["explorer", str(path)], creationflags=_CREATE_NO_WINDOW)