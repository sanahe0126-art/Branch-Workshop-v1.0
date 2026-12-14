"""树枝工坊 BranchCraft 启动入口。"""
from __future__ import annotations

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parent
if str(BASE) not in sys.path:
    sys.path.insert(0, str(BASE))

from app.main import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())