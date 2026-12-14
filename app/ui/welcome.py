"""首页：欢迎、两种入口、最近的工程。"""
from __future__ import annotations

from pathlib import Path

from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from ..core import settings as settings_mod
from ..core.project import Project
from . import theme
from .widgets import BranchGlyph, Card, Divider, icon_button


class _ActionCard(Card):
    clicked = pyqtSignal()

    def __init__(self, glyph: str, title: str, desc: str, accent: str, badge: str = "", parent=None):
        super().__init__(parent, padding=20, hoverable=True)
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(178)
        self.setMinimumWidth(300)

        top = QHBoxLayout()
        circle = QLabel(glyph)
        circle.setFixedSize(42, 42)
        circle.setAlignment(Qt.AlignCenter)
        circle.setStyleSheet(
            f"background:{accent}22; color:{accent}; border-radius:21px; font-size:19px;"
        )
        top.addWidget(circle)
        top.addStretch(1)
        if badge:
            b = QLabel(badge)
            b.setStyleSheet(
                f"color:{accent}; background:{accent}18; border-radius:9px; padding:2px 9px; font-size:11px;"
            )
            top.addWidget(b)
        self.body().addLayout(top)

        t = QLabel(title)
        t.setStyleSheet(f"font-size:16px; font-weight:600; color:{theme.TEXT};")
        self.body().addWidget(t)

        d = QLabel(desc)
        d.setWordWrap(True)
        d.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12px; line-height:150%;")
        self.body().addWidget(d)
        self.body().addStretch(1)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(event)


class _RecentCard(QFrame):
    clicked = pyqtSignal(str)

    def __init__(self, path: str, parent=None):
        super().__init__(parent)
        self.path = path
        self.setObjectName("Card")
        self.setCursor(Qt.PointingHandCursor)
        self.setFixedHeight(78)

        root = Path(path)
        project = Project.load(root) if root.exists() else None

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(14)

        dot = QLabel("⑂")
        dot.setFixedSize(38, 38)
        dot.setAlignment(Qt.AlignCenter)
        dot.setStyleSheet(
            f"background:{theme.SURFACE_2}; color:{theme.ACCENT}; border-radius:10px; font-size:16px;"
        )
        layout.addWidget(dot)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        name = QLabel(project.name if project else root.name)
        name.setStyleSheet(f"font-size:14px; font-weight:600; color:{theme.TEXT};")
        text_col.addWidget(name)

        sub_text = str(root)
        if project and project.team:
            sub_text = f"{project.team} · {root}"
        sub = QLabel(sub_text)
        sub.setStyleSheet(f"font-size:11px; color:{theme.TEXT_DIM};")
        text_col.addWidget(sub)
        layout.addLayout(text_col, 1)

        if project:
            count = QLabel(f"{len(project.modules)} 个模块")
            count.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:11px;")
            layout.addWidget(count)

        arrow = QLabel("›")
        arrow.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:18px;")
        layout.addWidget(arrow)

    def mouseReleaseEvent(self, event):  # noqa: N802
        if event.button() == Qt.LeftButton:
            self.clicked.emit(self.path)
        super().mouseReleaseEvent(event)

    def enterEvent(self, event):  # noqa: N802
        self.setStyleSheet(
            f"#Card {{ background:{theme.SURFACE_2}; border:1px solid {theme.BORDER_LIGHT}; border-radius:12px; }}"
        )
        super().enterEvent(event)

    def leaveEvent(self, event):  # noqa: N802
        self.setStyleSheet("")
        super().leaveEvent(event)


class WelcomePage(QWidget):
    createRequested = pyqtSignal()
    joinRequested = pyqtSignal()
    openRequested = pyqtSignal(str)
    settingsRequested = pyqtSignal()

    def __init__(self, settings: settings_mod.Settings, parent=None):
        super().__init__(parent)
        self.settings = settings
        self.setObjectName("AppRoot")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_topbar())

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        holder = QWidget()
        holder.setObjectName("AppRoot")
        scroll.setWidget(holder)
        outer.addWidget(scroll, 1)

        content = QVBoxLayout(holder)
        content.setContentsMargins(48, 34, 48, 40)
        content.setSpacing(26)

        # ---- Hero ----
        hero = Card(padding=0)
        hero.setStyleSheet(
            f"#Card {{ background: qlineargradient(x1:0, y1:0, x2:1, y2:1,"
            f" stop:0 #1B1A2E, stop:0.55 #171A24, stop:1 #141821);"
            f" border:1px solid {theme.BORDER}; border-radius:14px; }}"
        )
        hero_layout = hero.body()
        hero_layout.setContentsMargins(34, 30, 34, 30)
        hero_layout.setSpacing(10)
        left = QVBoxLayout()
        left.setSpacing(10)
        title = QLabel("让 Git 变成一棵看得懂的树")
        f = QFont(theme.FONT_FAMILY, 19)
        f.setBold(True)
        title.setFont(f)
        left.addWidget(title)
        sub = QLabel(
            "树干是你的整个工程，树枝是各个模块。\n"
            "每次保存都会在树上留下一个节点，附带一份谁都能看懂的报告。"
        )
        sub.setStyleSheet(f"color:{theme.TEXT_MUTED}; font-size:12.5px; line-height:170%;")
        left.addWidget(sub)
        left.addSpacing(6)
        tip = QLabel("不需要记任何 Git 命令，选好目录点两下就能开始。")
        tip.setStyleSheet(f"color:{theme.TEAL}; font-size:12px;")
        left.addWidget(tip)
        left.addStretch(1)
        hero_layout.addLayout(left, 1)
        hero_layout.addWidget(BranchGlyph(width=110, height=120), 0, Qt.AlignVCenter)
        content.addWidget(hero)

        # ---- 两个动作 ----
        actions = QHBoxLayout()
        actions.setSpacing(16)
        self.new_card = _ActionCard(
            "＋",
            "新建团队工程",
            "选一个工程目录，自动建好仓库、写好 .gitignore 和团队约定，\n再把代码按模块切成树枝。",
            theme.ACCENT,
            "推荐",
        )
        self.new_card.clicked.connect(self.createRequested.emit)
        actions.addWidget(self.new_card, 1)

        self.join_card = _ActionCard(
            "⇣",
            "加入已有工程",
            "粘贴组长给你的仓库地址，一键克隆到本地，\n打开就能用 Keil 编译。",
            theme.TEAL,
        )
        self.join_card.clicked.connect(self.joinRequested.emit)
        actions.addWidget(self.join_card, 1)
        content.addLayout(actions)

        # ---- 最近 ----
        recent_header = QHBoxLayout()
        rt = QLabel("最近的工程")
        rt.setStyleSheet(f"font-size:14px; font-weight:600; color:{theme.TEXT};")
        recent_header.addWidget(rt)
        recent_header.addStretch(1)
        content.addLayout(recent_header)

        self.recent_holder = QVBoxLayout()
        self.recent_holder.setSpacing(10)
        content.addLayout(self.recent_holder)
        content.addStretch(1)

        self.refresh()

    # ------------------------------------------------------------------
    def _build_topbar(self) -> QWidget:
        bar = QWidget()
        bar.setObjectName("TopBar")
        bar.setFixedHeight(58)
        layout = QHBoxLayout(bar)
        layout.setContentsMargins(22, 0, 18, 0)
        layout.setSpacing(10)

        mark = QLabel("⑂")
        mark.setStyleSheet(f"color:{theme.ACCENT}; font-size:20px;")
        layout.addWidget(mark)

        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        brand = QLabel("树枝工坊")
        brand.setObjectName("Brand")
        brand_sub = QLabel("BranchCraft · STM32 团队版本管理")
        brand_sub.setObjectName("BrandSub")
        brand_col.addWidget(brand)
        brand_col.addWidget(brand_sub)
        layout.addLayout(brand_col)

        layout.addStretch(1)

        self.identity_label = QLabel("")
        self.identity_label.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:11px; margin-right:6px;")
        layout.addWidget(self.identity_label)

        gear = QPushButton("设置")
        gear.setProperty("variant", "ghost")
        gear.setCursor(Qt.PointingHandCursor)
        gear.clicked.connect(self.settingsRequested.emit)
        layout.addWidget(gear)
        return bar

    def refresh(self) -> None:
        name = self.settings.name
        self.identity_label.setText(f"当前成员：{name}" if name else "还没有设置成员身份")

        while self.recent_holder.count():
            item = self.recent_holder.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

        recent = self.settings.recent()
        if not recent:
            empty = QLabel("还没有工程。点上面的卡片开始第一个吧。")
            empty.setStyleSheet(f"color:{theme.TEXT_DIM}; font-size:12px; padding:14px 0;")
            self.recent_holder.addWidget(empty)
            return

        for path in recent:
            card = _RecentCard(path)
            card.clicked.connect(self.openRequested.emit)
            self.recent_holder.addWidget(card)