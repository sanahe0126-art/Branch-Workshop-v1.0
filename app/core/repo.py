"""对本地 Git 仓库的封装。"""
from __future__ import annotations

import os
import re
import tempfile
from dataclasses import dataclass
from pathlib import Path

from . import gitcmd
from .gitcmd import GitError


@dataclass
class Change:
    path: str
    code: str  # "??" 未跟踪 / "M" 修改 / "A" 新增 / "D" 删除 / "R" 重命名
    orig: str = ""  # 重命名 / 复制时的原路径

    @property
    def label(self) -> str:
        return {
            "??": "新增",
            "A": "新增",
            "M": "修改",
            "D": "删除",
            "R": "重命名",
            "C": "复制",
            "U": "冲突",
        }.get(self.code, self.code)


@dataclass
class Commit:
    sha: str
    short: str
    author: str
    email: str
    timestamp: int
    subject: str
    body: str
    tags: list[str]

    @property
    def date_text(self) -> str:
        from datetime import datetime

        return datetime.fromtimestamp(self.timestamp).strftime("%Y-%m-%d %H:%M")


class Repo:
    def __init__(self, path: str | Path, identity: tuple[str, str] | None = None):
        self.path = Path(path).resolve()
        self.identity = identity

    # ------------------------------------------------------------------
    def run(self, *args, check=True, timeout=None):
        extra: list[str] = []
        if self.identity and self.identity[0] and self.identity[1]:
            extra = ["-c", f"user.name={self.identity[0]}", "-c", f"user.email={self.identity[1]}"]
        return gitcmd.run([*extra, *args], cwd=self.path, check=check, timeout=timeout)

    def is_repo(self) -> bool:
        try:
            self.run("rev-parse", "--is-inside-work-tree")
            return True
        except GitError:
            return False

    def toplevel(self) -> Path:
        out = self.run("rev-parse", "--show-toplevel").stdout.strip()
        return Path(out)

    # ------------------------------------------------------------------
    def init(self, branch: str = "main") -> None:
        self.path.mkdir(parents=True, exist_ok=True)
        self.run("init", "-b", branch)

    def status(self) -> list[Change]:
        out = self.run("status", "--porcelain=v1", "-z", "--untracked-files=all").stdout
        tokens = out.split("\0")
        changes: list[Change] = []
        i = 0
        while i < len(tokens):
            entry = tokens[i]
            i += 1
            if not entry or len(entry) < 4:
                continue
            x, y, path = entry[0], entry[1], entry[3:]
            orig = ""
            if x == "R" or y == "R":
                # 下一个 token 是原路径
                if i < len(tokens):
                    orig = tokens[i]
                    i += 1
                code = "R"
            elif x == "C" or y == "C":
                if i < len(tokens):
                    orig = tokens[i]
                    i += 1
                code = "C"
            elif x == "U" or y == "U" or (x == "A" and y == "A"):
                code = "U"
            elif x == "?" and y == "?":
                code = "??"
            elif x == "D" or y == "D":
                code = "D"
            elif x == "A" or y == "A":
                code = "A"
            else:
                code = "M"
            changes.append(Change(path, code, orig))
        return changes

    def stage(self, paths: list[str] | None = None) -> None:
        if paths is None:
            self.run("add", "-A")
            return
        # 分块 add，避免命令行过长
        chunk: list[str] = []
        for p in paths:
            chunk.append(p)
            if len(chunk) >= 40:
                self._add_chunk(chunk)
                chunk = []
        if chunk:
            self._add_chunk(chunk)

    def _add_chunk(self, chunk: list[str]) -> None:
        try:
            self.run("add", "-A", "--", *chunk)
        except GitError as exc:
            if "did not match any files" not in str(exc):
                raise
            # 有些路径可能已经被删除或已暂存（比如重命名的原路径），逐条重试
            for path in chunk:
                try:
                    self.run("add", "-A", "--", path)
                except GitError:
                    continue

    def staged_count(self) -> int:
        out = self.run("diff", "--cached", "--name-only").stdout
        return len([l for l in out.splitlines() if l.strip()])

    def unstage_all(self) -> None:
        self.run("reset", check=False)

    def commit(self, message: str, date: str | None = None) -> str:
        fd, tmp = tempfile.mkstemp(suffix=".txt", prefix="gitbranch_msg_")
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(message)
            args = ["commit", "-F", tmp, "-q"]
            if date:
                args += ["--date", date]
            self.run(*args)
        finally:
            try:
                os.unlink(tmp)
            except OSError:
                pass
        return self.head()

    def head(self) -> str:
        return self.run("rev-parse", "HEAD", check=False).stdout.strip()

    def head_short(self) -> str:
        return self.run("rev-parse", "--short", "HEAD", check=False).stdout.strip()

    def has_commits(self) -> bool:
        proc = self.run("rev-parse", "--verify", "HEAD", check=False)
        return proc.returncode == 0

    def current_branch(self) -> str:
        out = self.run("rev-parse", "--abbrev-ref", "HEAD", check=False).stdout.strip()
        return out or "main"

    def branch_exists(self, name: str) -> bool:
        proc = self.run("rev-parse", "--verify", f"refs/heads/{name}", check=False)
        return proc.returncode == 0

    # ---------------------------------------------------------------- remote
    def remote_url(self) -> str:
        return self.run("remote", "get-url", "origin", check=False).stdout.strip()

    def set_remote(self, url: str) -> None:
        url = (url or "").strip()
        if not url:
            self.run("remote", "remove", "origin", check=False)
            return
        existing = self.remote_url()
        if existing:
            self.run("remote", "set-url", "origin", url)
        else:
            self.run("remote", "add", "origin", url)

    def has_remote(self) -> bool:
        return bool(self.remote_url())

    def upstream_branch(self) -> str:
        out = self.run("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", check=False).stdout.strip()
        return out

    def ahead_behind(self) -> tuple[int, int]:
        proc = self.run("rev-list", "--left-right", "--count", "@{u}...HEAD", check=False)
        if proc.returncode != 0:
            return (0, 0)
        parts = proc.stdout.split()
        if len(parts) != 2:
            return (0, 0)
        return (int(parts[1]), int(parts[0]))  # (ahead, behind)

    def push(self, timeout: int = 180) -> str:
        branch = self.current_branch()
        if not self.upstream_branch():
            proc = self.run("push", "-u", "origin", branch, check=False, timeout=timeout)
        else:
            proc = self.run("push", check=False, timeout=timeout)
        if proc.returncode != 0:
            raise GitError(_friendly_remote_error(proc.stderr or proc.stdout), proc.stderr)
        return proc.stdout.strip() or proc.stderr.strip()

    def pull(self, timeout: int = 180) -> str:
        if not self.has_remote():
            return ""
        proc = self.run("pull", "--rebase", "--autostash", check=False, timeout=timeout)
        if proc.returncode != 0:
            self.run("rebase", "--abort", check=False)
            raise GitError(_friendly_remote_error(proc.stderr or proc.stdout), proc.stderr)
        return proc.stdout.strip()

    def fetch(self, timeout: int = 120) -> None:
        if self.has_remote():
            self.run("fetch", "--prune", check=False, timeout=timeout)

    # ---------------------------------------------------------------- history
    def log(self, limit: int = 300) -> list[Commit]:
        if not self.has_commits():
            return []
        fmt = "%H%x1f%h%x1f%an%x1f%ae%x1f%at%x1f%s%x1f%b%x1e"
        out = self.run("log", f"-{limit}", f"--pretty=format:{fmt}", "--decorate=short").stdout
        tags = self.tags_map()
        commits: list[Commit] = []
        for chunk in out.split("\x1e"):
            chunk = chunk.strip("\n")
            if not chunk:
                continue
            parts = chunk.split("\x1f")
            if len(parts) < 7:
                continue
            sha, short, author, email, ts, subject, body = parts[:7]
            commits.append(
                Commit(
                    sha=sha.strip(),
                    short=short.strip(),
                    author=author.strip(),
                    email=email.strip(),
                    timestamp=int(ts or 0),
                    subject=subject.strip(),
                    body=body.strip(),
                    tags=tags.get(sha.strip(), []),
                )
            )
        return commits

    def tags_map(self) -> dict[str, list[str]]:
        out = self.run("tag", "--points-at", "HEAD", check=False).stdout
        mapping: dict[str, list[str]] = {}
        proc = self.run(
            "for-each-ref", "--format=%(objectname) %(refname:short)", "refs/tags", check=False
        )
        for line in proc.stdout.splitlines():
            bits = line.split(maxsplit=1)
            if len(bits) == 2:
                mapping.setdefault(bits[0], []).append(bits[1])
        del out
        return mapping

    def commit_files(self, sha: str) -> list[Change]:
        proc = self.run("show", "--name-status", "--format=", "-z", sha, check=False)
        tokens = proc.stdout.split("\0")
        changes: list[Change] = []
        i = 0
        while i < len(tokens):
            code = tokens[i].strip()
            i += 1
            if not code or code[0] not in "ACDMRTUX":
                continue
            if i >= len(tokens):
                break
            first = tokens[i]
            i += 1
            if code[0] in "RC":
                if i >= len(tokens):
                    break
                second = tokens[i]
                i += 1
                changes.append(Change(second, code[0], first))
            else:
                changes.append(Change(first, code[0]))
        return changes

    # ---------------------------------------------------------------- restore
    def added_since(self, sha: str) -> list[str]:
        """在 sha 之后才新增、到 HEAD 仍然存在的文件（回退时需要删掉）。"""
        proc = self.run("diff", "--name-only", "--diff-filter=A", sha, "HEAD", check=False)
        return [l for l in proc.stdout.splitlines() if l.strip()]

    def restore_to(self, sha: str, message: str) -> str:
        """把工作区内容恢复成 sha 那次快照，并以一次新的提交记录下来（可逆）。"""
        for path in self.added_since(sha):
            self.run("rm", "-f", "--ignore-unmatch", "--", path, check=False)
        self.run("checkout", sha, "--", ".")
        self.run("add", "-A")
        return self.commit(message)

    def diff_stat(self, sha: str) -> str:
        return self.run("show", "--stat", "--format=", sha, check=False).stdout.strip()

    def diff_text(self, sha: str, path: str) -> str:
        return self.run("show", f"{sha}:{path}", check=False).stdout

    # ---------------------------------------------------------------- misc
    def tracked_files(self) -> list[str]:
        out = self.run("ls-files", check=False).stdout
        return [l for l in out.splitlines() if l.strip()]

    # ---------------------------------------------------------------- 合并 / 冲突
    def remote_ref(self) -> str:
        return self.upstream_branch() or f"origin/{self.current_branch()}"

    def blob_bytes(self, path: str, stage: int) -> bytes | None:
        """取冲突三方文件内容：1=共同祖先 2=我的 3=对方的。取不到返回 None。"""
        proc = gitcmd.run_bytes(["show", f":{stage}:{path}"], cwd=self.path)
        return proc.stdout if proc.returncode == 0 else None

    def merge_in_progress(self) -> bool:
        proc = self.run("rev-parse", "-q", "--verify", "MERGE_HEAD", check=False)
        return proc.returncode == 0

    def conflicted_files(self) -> list[str]:
        out = self.run("diff", "--name-only", "--diff-filter=U", check=False).stdout
        return [line for line in out.splitlines() if line.strip()]

    def backup_branch(self, label: str = "合并前备份") -> str:
        """把当前 HEAD 记在一个分支上，出什么事都能找回来。"""
        from datetime import datetime

        name = f"备份/{label}-{datetime.now().strftime('%Y%m%d-%H%M%S')}"
        self.run("branch", "-f", name, "HEAD", check=False)
        return name

    def start_merge(self) -> list[str]:
        """拉取远程并合并。返回冲突文件列表；空列表表示干净合并。"""
        self.run("fetch", "--prune", check=False)
        ref = self.remote_ref()
        ahead, behind = self.ahead_behind()
        if behind == 0:
            return []
        if ahead == 0:
            # 本地没有新提交，直接快进，不会有冲突
            proc = self.run("merge", "--ff-only", ref, check=False)
            if proc.returncode != 0:
                raise GitError(proc.stderr.strip() or "快进合并失败")
            return []
        proc = self.run("merge", "--no-commit", ref, check=False)
        if proc.returncode != 0:
            conflicts = self.conflicted_files()
            if conflicts:
                return conflicts
            raise GitError(proc.stderr.strip() or "合并失败")
        return []

    def resolve_take(self, path: str, take_theirs: bool) -> None:
        """整个文件采用某一边的内容（对方删除了文件也能正确处理）。"""
        stage = 3 if take_theirs else 2
        content = self.blob_bytes(path, stage)
        target = self.path / path
        if content is None:
            self.run("rm", "-f", "--ignore-unmatch", "--", path, check=False)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content)
            self.run("add", "-A", "--", path, check=False)

    def resolve_keep_both(self, path: str) -> str:
        """两份都保留：原文件放我的版本，对方的版本另存为 xxx.对方版本.ext。"""
        ours = self.blob_bytes(path, 2)
        theirs = self.blob_bytes(path, 3)
        target = self.path / path
        if ours is None:
            self.run("rm", "-f", "--ignore-unmatch", "--", path, check=False)
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(ours)
            self.run("add", "-A", "--", path, check=False)

        if theirs is None:
            return ""

        copy_rel = conflict_copy_name(path)
        copy_path = self.path / copy_rel
        copy_path.parent.mkdir(parents=True, exist_ok=True)
        copy_path.write_bytes(theirs)
        self.run("add", "-f", "--", copy_rel, check=False)
        return copy_rel

    def commit_merge(self, message: str) -> str:
        return self.commit(message)

    def abort_merge(self) -> None:
        self.run("merge", "--abort", check=False)
        self.run("reset", "--hard", check=False)


def conflict_copy_name(path: str) -> str:
    """motor.c -> motor.对方版本.c"""
    p = Path(path)
    if p.suffix:
        return str(p.with_name(f"{p.stem}.对方版本{p.suffix}")).replace("\\", "/")
    return str(p.with_name(f"{p.name}.对方版本")).replace("\\", "/")


def _friendly_remote_error(text: str) -> str:
    text = (text or "").strip()
    if not text:
        return "无法连接远程仓库"
    if "Authentication failed" in text or "could not read Username" in text:
        return "远程仓库认证失败：请检查账号密码 / 访问令牌是否正确。"
    if "Repository not found" in text:
        return "远程仓库不存在，或者你没有访问权限。"
    if "rejected" in text and "non-fast-forward" in text:
        return "远程仓库有你本地没有的新提交，请先点「同步」拉取。"
    if "Could not resolve host" in text or "unable to access" in text:
        return "网络连不上远程仓库，检查一下网络或代理。"
    return text.splitlines()[-1][:300] if len(text.splitlines()) > 1 else text[:300]


def looks_like_repo(path: str | Path) -> bool:
    return (Path(path) / ".git").exists()