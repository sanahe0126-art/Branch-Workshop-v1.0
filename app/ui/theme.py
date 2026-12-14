"""界面配色与全局样式表。"""
from __future__ import annotations

from PyQt5.QtGui import QColor

BG = "#0E1017"
SURFACE = "#161923"
SURFACE_2 = "#1D2130"
SURFACE_3 = "#242938"
BORDER = "#2A3042"
BORDER_LIGHT = "#353C51"
TEXT = "#E8EBF5"
TEXT_MUTED = "#8B92A9"
TEXT_DIM = "#666E85"

ACCENT = "#7C6CFF"
ACCENT_HOVER = "#8F82FF"
ACCENT_PRESS = "#6A5AE8"
TEAL = "#22C3A6"
ORANGE = "#F5A524"
DANGER = "#F25F7A"
BLUE = "#4EA8FF"

FONT_FAMILY = "Microsoft YaHei UI"


def qcolor(hex_str: str, alpha: int | None = None) -> QColor:
    c = QColor(hex_str)
    if alpha is not None:
        c.setAlpha(alpha)
    return c


QSS = f"""
* {{
    font-family: "{FONT_FAMILY}", "Segoe UI", sans-serif;
    outline: none;
}}

QWidget {{
    color: {TEXT};
    font-size: 13px;
}}

QMainWindow, QDialog {{
    background: {BG};
}}

#AppRoot {{
    background: {BG};
}}

/* ---------- 顶栏 ---------- */
#TopBar {{
    background: {SURFACE};
    border-bottom: 1px solid {BORDER};
}}
#Brand {{
    font-size: 15px;
    font-weight: 600;
    color: {TEXT};
}}
#BrandSub {{
    font-size: 11px;
    color: {TEXT_DIM};
}}
#Crumb {{
    color: {TEXT_MUTED};
    font-size: 13px;
}}

/* ---------- 卡片 ---------- */
#Card {{
    background: {SURFACE};
    border: 1px solid {BORDER};
    border-radius: 12px;
}}
#CardHover {{
    background: {SURFACE};
    border: 1px solid {BORDER_LIGHT};
    border-radius: 12px;
}}
#SectionTitle {{
    font-size: 15px;
    font-weight: 600;
    color: {TEXT};
}}
#SectionHint {{
    font-size: 12px;
    color: {TEXT_MUTED};
}}
#Muted {{
    color: {TEXT_MUTED};
    font-size: 12px;
}}
#Dim {{
    color: {TEXT_DIM};
    font-size: 11px;
}}
#ProjectName {{
    font-size: 18px;
    font-weight: 600;
}}
#BigTitle {{
    font-size: 26px;
    font-weight: 700;
}}
#BrandMark {{
    font-size: 22px;
}}

/* ---------- 按钮 ---------- */
QPushButton {{
    background: {SURFACE_2};
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 7px 14px;
    color: {TEXT};
    font-size: 13px;
}}
QPushButton:hover {{
    background: {SURFACE_3};
    border-color: {BORDER_LIGHT};
}}
QPushButton:pressed {{
    background: #1A1E2A;
}}
QPushButton:disabled {{
    color: {TEXT_DIM};
    background: #14171F;
    border-color: #232838;
}}
QPushButton[variant="primary"] {{
    background: {ACCENT};
    border: 1px solid {ACCENT};
    color: #FFFFFF;
    font-weight: 600;
}}
QPushButton[variant="primary"]:hover {{
    background: {ACCENT_HOVER};
    border-color: {ACCENT_HOVER};
}}
QPushButton[variant="primary"]:pressed {{
    background: {ACCENT_PRESS};
}}
QPushButton[variant="primary"]:disabled {{
    background: #3A3556;
    border-color: #3A3556;
    color: #9C96C0;
}}
QPushButton[variant="ghost"] {{
    background: transparent;
    border: 1px solid transparent;
    color: {TEXT_MUTED};
}}
QPushButton[variant="ghost"]:hover {{
    background: {SURFACE_2};
    color: {TEXT};
}}
QPushButton[variant="danger"] {{
    background: transparent;
    border: 1px solid #4A2733;
    color: {DANGER};
}}
QPushButton[variant="danger"]:hover {{
    background: #2A1A20;
}}
QPushButton[variant="link"] {{
    background: transparent;
    border: none;
    color: {ACCENT};
    padding: 2px 4px;
}}
QPushButton[variant="link"]:hover {{
    color: {ACCENT_HOVER};
}}

/* ---------- 输入 ---------- */
QLineEdit, QPlainTextEdit, QTextEdit, QComboBox, QSpinBox {{
    background: #12151E;
    border: 1px solid {BORDER};
    border-radius: 8px;
    padding: 8px 10px;
    color: {TEXT};
    selection-background-color: {ACCENT};
    selection-color: #FFFFFF;
}}
QLineEdit:focus, QPlainTextEdit:focus, QTextEdit:focus, QComboBox:focus {{
    border: 1px solid {ACCENT};
    background: #131722;
}}
QLineEdit:disabled, QPlainTextEdit:disabled {{
    color: {TEXT_DIM};
    background: #12141B;
}}
QLineEdit[readOnly="true"] {{
    color: {TEXT_MUTED};
}}
QComboBox::drop-down {{
    border: none;
    width: 22px;
}}
QComboBox QAbstractItemView {{
    background: {SURFACE_2};
    border: 1px solid {BORDER};
    selection-background-color: {ACCENT};
    color: {TEXT};
    padding: 4px;
}}

/* ---------- 列表 / 表格 ---------- */
QListWidget, QTableWidget, QTreeWidget {{
    background: transparent;
    border: none;
    color: {TEXT};
}}
QListWidget::item {{
    padding: 6px;
    border-radius: 6px;
}}
QListWidget::item:selected {{
    background: {SURFACE_3};
}}
QHeaderView::section {{
    background: transparent;
    color: {TEXT_MUTED};
    border: none;
    border-bottom: 1px solid {BORDER};
    padding: 6px;
    font-size: 12px;
}}
QTableWidget {{
    gridline-color: {BORDER};
    selection-background-color: {SURFACE_3};
}}
QTableWidget::item {{
    padding: 4px;
}}

/* ---------- 滚动条 ---------- */
QScrollBar:vertical {{
    background: transparent;
    width: 10px;
    margin: 0;
}}
QScrollBar::handle:vertical {{
    background: #2E3547;
    border-radius: 5px;
    min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{
    background: #3D465C;
}}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
    height: 0;
}}
QScrollBar:horizontal {{
    background: transparent;
    height: 10px;
}}
QScrollBar::handle:horizontal {{
    background: #2E3547;
    border-radius: 5px;
    min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{
    width: 0;
}}

/* ---------- 其他 ---------- */
QCheckBox {{
    spacing: 8px;
    color: {TEXT};
}}
QCheckBox::indicator {{
    width: 16px;
    height: 16px;
    border-radius: 4px;
    border: 1px solid {BORDER_LIGHT};
    background: #12151E;
}}
QCheckBox::indicator:checked {{
    background: {ACCENT};
    border-color: {ACCENT};
}}
QCheckBox::indicator:disabled {{
    border-color: #2A2F3D;
    background: #15171F;
}}

QToolTip {{
    background: {SURFACE_3};
    color: {TEXT};
    border: 1px solid {BORDER_LIGHT};
    padding: 5px;
    border-radius: 6px;
}}

QMessageBox {{
    background: {SURFACE};
}}
QMessageBox QLabel {{
    color: {TEXT};
}}

QSplitter::handle {{
    background: {BORDER};
    width: 1px;
}}

QProgressBar {{
    background: #12151E;
    border: none;
    border-radius: 3px;
    height: 6px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    background: {ACCENT};
    border-radius: 3px;
}}

QScrollArea {{
    border: none;
    background: transparent;
}}
"""


def apply_theme(app) -> None:
    app.setStyle("Fusion")
    app.setStyleSheet(QSS)