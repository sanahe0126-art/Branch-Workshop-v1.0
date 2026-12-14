"""为说明书补几张界面截图。"""
from __future__ import annotations

import sys
import time
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BASE))

OUT = BASE / "artifacts" / "manual" / "shots"
THESIS = Path(r"E:\deepseek handness workplace\毕设工程")

from PyQt5.QtCore import Qt  # noqa: E402
from PyQt5.QtWidgets import QApplication  # noqa: E402

from app.core.project import Project  # noqa: E402
from app.core.settings import Settings  # noqa: E402
from app.ui import theme  # noqa: E402


def pump(seconds: float = 0.3) -> None:
    end = time.time() + seconds
    while time.time() < end:
        QApplication.processEvents()
        time.sleep(0.03)


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    app = QApplication(sys.argv[:1])
    theme.apply_theme(app)

    settings = Settings()

    # 1) 首次启动：填写身份
    from app.ui.settings_dialog import OnboardingDialog, SettingsDialog

    blank = Settings()
    blank.data["identity"] = {"name": "", "email": ""}
    dlg = OnboardingDialog(blank)
    dlg.resize(520, 420)
    dlg.show()
    pump(0.4)
    dlg.grab().save(str(OUT / "10-首次启动-身份.png"))
    dlg.close()

    # 2) 模块编辑
    project = Project.load(THESIS)
    from app.ui.module_editor import ModuleEditorDialog

    med = ModuleEditorDialog(project.modules, project.root)
    med.resize(700, 520)
    med.show()
    pump(0.4)
    med.grab().save(str(OUT / "11-模块编辑.png"))
    med.close()

    # 3) 设置面板（带当前工程）
    sd = SettingsDialog(settings, project)
    sd.resize(660, 760)
    sd.show()
    pump(0.5)
    sd.grab().save(str(OUT / "12-设置面板.png"))
    sd.close()

    print("截图输出:", OUT)
    for f in sorted(OUT.iterdir()):
        print("  ", f.name, f.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())