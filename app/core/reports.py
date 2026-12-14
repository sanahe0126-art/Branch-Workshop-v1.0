"""版本报告：每次保存都必须写的说明，分「功能」和「时间轴」两部分。

报告最终会变成 Git 提交信息的一部分，所以永远跟着代码走，
换电脑、换人、离线都查得到，不需要额外的数据库。
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime

FIELDS = ("功能", "模块", "时间轴", "成员")
_FIELD_RE = re.compile(r"^(功能|模块|时间轴|成员)\s*[：:]\s*(.*)$")


@dataclass
class Report:
    function: str = ""
    modules: list[str] = field(default_factory=list)
    timestamp: str = ""
    member: str = ""
    message: str = ""

    # -- 序列化 ------------------------------------------------------
    def to_message(self, subject: str) -> str:
        lines = [subject, ""]
        lines.append(f"功能: {self.function.strip()}")
        modules = "、".join(self.modules) if self.modules else "未标注"
        lines.append(f"模块: {modules}")
        lines.append(f"时间轴: {self.timestamp}")
        lines.append(f"成员: {self.member}")
        return "\n".join(lines)

    @staticmethod
    def now() -> str:
        return datetime.now().strftime("%Y-%m-%d %H:%M:%S")

    # -- 反序列化 ----------------------------------------------------
    @staticmethod
    def from_message(message: str) -> "Report":
        report = Report()
        lines = (message or "").splitlines()
        if not lines:
            return report
        report.message = message

        current = None
        buffer: list[str] = []
        for line in lines[1:]:
            m = _FIELD_RE.match(line.strip())
            if m:
                if current:
                    _assign(report, current, "\n".join(buffer).strip())
                current = m.group(1)
                buffer = [m.group(2).strip()]
            elif current:
                if line.strip() == "":
                    buffer.append("")
                else:
                    buffer.append(line.strip())
        if current:
            _assign(report, current, "\n".join(buffer).strip())
        return report


def _assign(report: Report, key: str, value: str) -> None:
    value = value.strip()
    if key == "功能":
        report.function = value
    elif key == "模块":
        report.modules = [x for x in re.split(r"[、,，/]", value) if x.strip()]
    elif key == "时间轴":
        report.timestamp = value
    elif key == "成员":
        report.member = value


def build_subject(function: str, modules: list[str], limit: int = 48) -> str:
    text = (function or "").strip().splitlines()[0] if (function or "").strip() else "更新代码"
    text = re.sub(r"\s+", " ", text)
    if len(text) > limit:
        text = text[: limit - 1] + "…"
    prefix = modules[0] if modules else "工程"
    return f"{prefix}: {text}"