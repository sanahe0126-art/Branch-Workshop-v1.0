"""Git 命令行封装。

整个应用不依赖任何 Git Python 库，只调用系统安装的 git 可执行文件。
这样用户机器上装好 Git 就能用，版本升级也不会把应用搞坏。
"""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

_CREATE_NO_WINDOW = 0x08000000 if os.name == "nt" else 0

# 国内访问 GitHub 经常需要代理；软件启动时按设置注入
_PROXY: str = ""


def set_proxy(url: str) -> None:
    """设置 Git 使用的代理，留空表示直连。"""
    global _PROXY
    _PROXY = (url or "").strip()


def get_proxy() -> str:
    return _PROXY


def _proxy_args() -> list[str]:
    if not _PROXY:
        return []
    return ["-c", f"http.proxy={_PROXY}", "-c", f"https.proxy={_PROXY}"]


class GitError(Exception):
    """Git 命令执行失败。"""

    def __init__(self, message: str, stderr: str = "", code: int = 1):
        super().__init__(message)
        self.stderr = stderr or message
        self.code = code


def _decode(data) -> str:
    if isinstance(data, bytes):
        return data.decode("utf-8", "replace")
    return data or ""


def git_available() -> bool:
    return shutil.which("git") is not None


def git_version() -> str:
    try:
        out = subprocess.run(
            ["git", "--version"],
            capture_output=True,
            creationflags=_CREATE_NO_WINDOW,
        ).stdout
        return _decode(out).strip()
    except Exception:
        return ""


def _global_value(key: str) -> str:
    try:
        out = subprocess.run(
            ["git", "config", "--global", key],
            capture_output=True,
            creationflags=_CREATE_NO_WINDOW,
        ).stdout
        return _decode(out).strip()
    except Exception:
        return ""


def global_identity() -> tuple[str, str]:
    """读取系统 Git 里已经配置好的身份。"""
    return (_global_value("user.name"), _global_value("user.email"))


def _env(token: str | None = None) -> dict:
    env = os.environ.copy()
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    env["LC_ALL"] = "C.UTF-8"
    env["GIT_MERGE_AUTOEDIT"] = "no"
    # 中文 Windows 下避免 git 输出被转成 GBK
    env["PYTHONIOENCODING"] = "utf-8"
    if token:
        env["GIT_CONFIG_PARAMETERS"] = env.get("GIT_CONFIG_PARAMETERS", "")
    return env


def run(args, cwd, check: bool = True, timeout: int | None = None) -> subprocess.CompletedProcess:
    """在 cwd 下执行 git 命令，返回 CompletedProcess（stdout/stderr 已解码）。"""
    cmd = [
        "git",
        "-c", "core.quotepath=false",
        "-c", "i18n.logOutputEncoding=UTF-8",
        "-c", "i18n.commitEncoding=UTF-8",
        "-c", "color.ui=false",
        *_proxy_args(),
        *args,
    ]
    try:
        proc = subprocess.run(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=_env(),
            timeout=timeout,
            creationflags=_CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as exc:
        raise GitError(f"Git 命令超时：{' '.join(args)}") from exc
    except FileNotFoundError as exc:
        raise GitError("没有找到 git，请先安装 Git for Windows。") from exc

    proc.stdout = _decode(proc.stdout)
    proc.stderr = _decode(proc.stderr)

    if check and proc.returncode != 0:
        msg = (proc.stderr or proc.stdout or "").strip()
        raise GitError(msg or f"git {' '.join(args)} 执行失败", msg, proc.returncode)
    return proc


def run_bytes(args, cwd, timeout: int | None = None) -> subprocess.CompletedProcess:
    """执行 git 命令并保留原始字节，用于取回二进制文件内容（不经过 UTF-8 解码）。"""
    cmd = ["git", "-c", "core.quotepath=false", *_proxy_args(), *args]
    try:
        return subprocess.run(
            cmd,
            cwd=str(cwd),
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            env=_env(),
            timeout=timeout,
            creationflags=_CREATE_NO_WINDOW,
            stdin=subprocess.DEVNULL,
        )
    except subprocess.TimeoutExpired as exc:
        raise GitError(f"Git 命令超时：{' '.join(args)}") from exc
    except FileNotFoundError as exc:
        raise GitError("没有找到 git，请先安装 Git for Windows。") from exc