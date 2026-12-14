"""模块识别：把改动文件映射到"树枝"（模块）上。

学生的心智模型是"树干 = 总工程，树枝 = 模块"。
Git 的分支并不擅长表达"模块"（两条分支改同一个 main.c 会天天冲突），
所以我们用「一条主分支 + 给每个提交打模块标签」来实现同样的视觉效果，
历史依然是一条直线，永远不会有分支爆炸，但界面上能看到每个模块各自的树枝。
"""
from __future__ import annotations

import fnmatch
import re
from dataclasses import dataclass, field
from pathlib import Path

PALETTE = [
    "#7C6CFF",  # 紫
    "#22C3A6",  # 青
    "#F5A524",  # 橙
    "#F25F7A",  # 粉红
    "#4EA8FF",  # 蓝
    "#B0E033",  # 黄绿
    "#C77DFF",  # 淡紫
    "#FF8A65",  # 珊瑚
    "#3DDC97",  # 薄荷
]

# 这些目录永远不参与模块划分
IGNORE_DIRS = {
    ".git", ".gitbranch", "Objects", "Listings", "DebugConfig", "RTE",
    "__pycache__", ".venv", "venv", "node_modules", ".vscode", ".idea",
    "docs", "Doc", "Documentation",
}

# 自动识别时跳过的大体积第三方库（默认不单独成模块，归到底层库模块）
LIBRARY_HINTS = ("CMSIS", "HAL_Driver", "STM32F1xx_HAL_Driver", "STM32F4xx_HAL_Driver")


@dataclass
class Module:
    id: str
    name: str
    color: str
    patterns: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {"id": self.id, "name": self.name, "color": self.color, "patterns": list(self.patterns)}

    @staticmethod
    def from_dict(d: dict) -> "Module":
        return Module(
            id=str(d.get("id") or _slug(d.get("name", "module"))),
            name=str(d.get("name") or "未命名模块"),
            color=str(d.get("color") or PALETTE[0]),
            patterns=[str(p) for p in (d.get("patterns") or [])],
        )


def _slug(text: str) -> str:
    text = re.sub(r"[^0-9a-zA-Z\u4e00-\u9fa5]+", "-", text.strip()).strip("-")
    return text or "module"


def normalise(path: str) -> str:
    return path.replace("\\", "/").lstrip("./")


def match_module(path: str, modules: list[Module]) -> Module | None:
    """按顺序匹配，第一个命中的模块生效。"""
    p = normalise(path)
    for module in modules:
        for pattern in module.patterns:
            if _match(p, pattern):
                return module
    return None


def _match(path: str, pattern: str) -> bool:
    pattern = normalise(pattern)
    if not pattern or pattern == "*":
        return True
    if pattern.endswith("/"):
        return path.startswith(pattern)
    if any(ch in pattern for ch in "*?["):
        if fnmatch.fnmatch(path, pattern):
            return True
        # 支持 "Drivers/*/src/*.c" 这类写法作用在目录前缀上
        return fnmatch.fnmatch(path, pattern.rstrip("/") + "/*")
    # 纯目录名 / 纯路径：当作前缀处理
    return path == pattern or path.startswith(pattern + "/")


def group_by_module(paths: list[str], modules: list[Module]) -> dict[str, list[str]]:
    """返回 {module_id: [paths]}；没命中的归到 __other__。"""
    buckets: dict[str, list[str]] = {}
    for p in paths:
        module = match_module(p, modules)
        key = module.id if module else "__other__"
        buckets.setdefault(key, []).append(p)
    return buckets


def modules_for_paths(paths: list[str], modules: list[Module]) -> list[Module]:
    found: list[Module] = []
    seen = set()
    for p in paths:
        m = match_module(p, modules)
        if m and m.id not in seen:
            seen.add(m.id)
            found.append(m)
    return found


# ---------------------------------------------------------------- 自动识别

def autodetect_modules(root: str | Path, max_depth: int = 3) -> list[Module]:
    """扫描工程目录，猜出一组模块。"""
    root = Path(root)
    buckets: dict[str, int] = {}

    for path in root.rglob("*"):
        if not path.is_file():
            continue
        if path.suffix.lower() not in {".c", ".h", ".s", ".cpp", ".hpp", ".py", ".ino"}:
            continue
        rel = normalise(str(path.relative_to(root)))
        parts = rel.split("/")[:-1]
        if not parts:
            key = "根目录"
        else:
            if any(p in IGNORE_DIRS for p in parts):
                continue
            if any(h in parts[:2] for h in LIBRARY_HINTS):
                key = "底层库"
            elif parts[0] == "Drivers" and len(parts) >= 2:
                # Drivers/Motor/src/x.c -> Drivers/Motor
                key = "Drivers/" + parts[1]
            else:
                # Core/Src/x.c -> Core ；App/ui/x.c -> App
                key = parts[0]
        buckets[key] = buckets.get(key, 0) + 1

    if not buckets:
        return [Module("all", "全部代码", PALETTE[0], ["*"])]

    friendly = {
        "Core": "主程序",
        "App": "应用逻辑",
        "Application": "应用逻辑",
        "User": "用户代码",
        "BSP": "板级驱动",
        "Hardware": "硬件驱动",
        "HAL": "底层库",
        "底层库": "底层库",
        "根目录": "主程序",
        # 常见外设目录名 -> 中文模块名
        "Motor": "电机驱动",
        "Comm": "通信协议",
        "Communication": "通信协议",
        "Uart": "串口",
        "UART": "串口",
        "Usart": "串口",
        "CAN": "CAN 通信",
        "I2C": "I2C 设备",
        "SPI": "SPI 设备",
        "Sensor": "传感器",
        "Sensors": "传感器",
        "Gray": "灰度传感器",
        "Encoder": "编码器",
        "Display": "显示",
        "OLED": "显示",
        "LCD": "显示",
        "Key": "按键",
        "Keys": "按键",
        "LED": "指示灯",
        "Timer": "定时器",
        "PWM": "PWM 输出",
        "ADC": "模拟采集",
        "PID": "PID 控制",
        "Servo": "舵机",
        "Buzzer": "蜂鸣器",
        "Ultrasonic": "超声波",
        "Bluetooth": "蓝牙",
        "Wifi": "无线通信",
        "WiFi": "无线通信",
        "Track": "循迹",
        "Line": "循迹",
        "Utils": "工具函数",
        "Common": "公共代码",
    }

    modules: list[Module] = []
    for i, (key, _count) in enumerate(sorted(buckets.items(), key=lambda kv: -kv[1])):
        if key == "根目录":
            name, patterns = "主程序", ["*.c", "*.h", "*.s", "*.cpp"]
        elif key == "底层库":
            name = "底层库"
            patterns = ["Drivers/CMSIS", "Drivers/*HAL_Driver", "Drivers/STM32*"]
        else:
            leaf = key.split("/")[-1]
            name = friendly.get(leaf, friendly.get(key, leaf))
            patterns = [key]
        modules.append(Module(_slug(name), name, PALETTE[i % len(PALETTE)], patterns))

    modules.append(Module("other", "其他", "#8A8FA3", ["*"]))
    return modules


def dedupe_ids(modules: list[Module]) -> list[Module]:
    seen: dict[str, int] = {}
    out = []
    for m in modules:
        base = m.id or _slug(m.name)
        if base in seen:
            seen[base] += 1
            m.id = f"{base}-{seen[base]}"
        else:
            seen[base] = 0
            m.id = base
        out.append(m)
    return out