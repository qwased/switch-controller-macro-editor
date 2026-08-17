# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Dark Theme Stylesheet (QSS) & Color Palettes
"""

DARK_THEME_QSS = """
/* 全局基础设置 */
QWidget {
    background-color: #121316;
    color: #E2E8F0;
    font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", "Microsoft YaHei", "PingFang SC", sans-serif;
    font-size: 13px;
    selection-background-color: #3B82F6;
    selection-color: #FFFFFF;
}

QMainWindow, QDialog {
    background-color: #121316;
}

/* 顶部菜单栏 */
QMenuBar {
    background-color: #18191E;
    color: #CBD5E1;
    border-bottom: 1px solid #23262F;
    padding: 2px 6px;
    font-size: 13px;
}
QMenuBar::item {
    background: transparent;
    padding: 6px 10px;
    border-radius: 4px;
}
QMenuBar::item:selected {
    background-color: #23262F;
    color: #38BDF8;
}
QMenu {
    background-color: #1E2028;
    color: #F1F5F9;
    border: 1px solid #333846;
    border-radius: 6px;
    padding: 4px;
}
QMenu::item {
    padding: 6px 24px 6px 12px;
    border-radius: 4px;
}
QMenu::item:selected {
    background-color: #2563EB;
    color: #FFFFFF;
}
QMenu::separator {
    height: 1px;
    background-color: #333846;
    margin: 4px 6px;
}

/* 工具栏 */
QToolBar {
    background-color: #18191E;
    border-bottom: 1px solid #23262F;
    spacing: 6px;
    padding: 4px 8px;
}
QToolButton {
    background-color: #1E2028;
    color: #E2E8F0;
    border: 1px solid #2D313E;
    border-radius: 4px;
    padding: 5px 10px;
    font-weight: 500;
}
QToolButton:hover {
    background-color: #2D313E;
    border-color: #475569;
    color: #38BDF8;
}
QToolButton:pressed {
    background-color: #1E40AF;
    border-color: #3B82F6;
    color: #FFFFFF;
}
QToolButton:disabled {
    color: #64748B;
    background-color: #15171C;
    border-color: #23262F;
}

/* 按钮通用 */
QPushButton {
    background-color: #242732;
    color: #E2E8F0;
    border: 1px solid #333846;
    border-radius: 4px;
    padding: 6px 14px;
    font-size: 13px;
    font-weight: 500;
    min-height: 18px;
}
QPushButton:hover {
    background-color: #2F3342;
    border-color: #4F566B;
    color: #38BDF8;
}
QPushButton:pressed {
    background-color: #1D4ED8;
    border-color: #3B82F6;
    color: #FFFFFF;
}
QPushButton:disabled {
    background-color: #18191E;
    border-color: #23262F;
    color: #64748B;
}

/* 强调主要按钮 (Primary / Green / Blue / Red) */
QPushButton.btn-primary {
    background-color: #2563EB;
    border-color: #3B82F6;
    color: #FFFFFF;
}
QPushButton.btn-primary:hover {
    background-color: #1D4ED8;
    border-color: #60A5FA;
}
QPushButton.btn-success {
    background-color: #059669;
    border-color: #10B981;
    color: #FFFFFF;
}
QPushButton.btn-success:hover {
    background-color: #047857;
    border-color: #34D399;
}
QPushButton.btn-danger {
    background-color: #DC2626;
    border-color: #EF4444;
    color: #FFFFFF;
}
QPushButton.btn-danger:hover {
    background-color: #B91C1C;
}

/* 输入框与数字调节器 */
QLineEdit, QTextEdit, QPlainTextEdit, QSpinBox, QDoubleSpinBox, QComboBox {
    background-color: #18191E;
    color: #F8FAFC;
    border: 1px solid #333846;
    border-radius: 4px;
    padding: 5px 8px;
    selection-background-color: #2563EB;
}
QLineEdit:focus, QTextEdit:focus, QPlainTextEdit:focus, QSpinBox:focus, QDoubleSpinBox:focus, QComboBox:focus {
    border: 1px solid #38BDF8;
    background-color: #1E2028;
}
QComboBox::drop-down {
    subcontrol-origin: padding;
    subcontrol-position: top right;
    width: 20px;
    border-left: 1px solid #333846;
}
QComboBox QAbstractItemView {
    background-color: #1E2028;
    border: 1px solid #333846;
    selection-background-color: #2563EB;
    color: #F8FAFC;
}

/* 表格与树形视图 */
QTableWidget, QTableView {
    background-color: #18191E;
    alternate-background-color: #141519;
    gridline-color: #23262F;
    border: 1px solid #282B36;
    border-radius: 4px;
    color: #E2E8F0;
    selection-background-color: #1E3A8A;
    selection-color: #93C5FD;
}
QHeaderView::section {
    background-color: #1E2028;
    color: #94A3B8;
    padding: 6px;
    border: none;
    border-right: 1px solid #282B36;
    border-bottom: 1px solid #282B36;
    font-weight: 600;
}

/* 标签页 (QTabWidget) */
QTabWidget::pane {
    border: 1px solid #282B36;
    background-color: #141519;
    border-radius: 4px;
    top: -1px;
}
QTabBar::tab {
    background-color: #18191E;
    color: #94A3B8;
    border: 1px solid #282B36;
    border-bottom: none;
    padding: 8px 16px;
    margin-right: 2px;
    border-top-left-radius: 4px;
    border-top-right-radius: 4px;
    font-weight: 500;
}
QTabBar::tab:selected {
    background-color: #141519;
    color: #38BDF8;
    border-top: 2px solid #38BDF8;
}
QTabBar::tab:hover:!selected {
    background-color: #23262F;
    color: #E2E8F0;
}

/* 分组框 (QGroupBox) */
QGroupBox {
    border: 1px solid #282B36;
    border-radius: 6px;
    margin-top: 14px;
    padding-top: 12px;
    font-weight: 600;
    color: #94A3B8;
}
QGroupBox::title {
    subcontrol-origin: margin;
    subcontrol-position: top left;
    left: 10px;
    padding: 0 4px;
    color: #38BDF8;
}

/* 滚动条 */
QScrollBar:horizontal {
    background-color: #141519;
    height: 12px;
    margin: 0px;
}
QScrollBar::handle:horizontal {
    background-color: #2D313E;
    min-width: 24px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::handle:horizontal:hover {
    background-color: #475569;
}
QScrollBar:vertical {
    background-color: #141519;
    width: 12px;
    margin: 0px;
}
QScrollBar::handle:vertical {
    background-color: #2D313E;
    min-height: 24px;
    border-radius: 4px;
    margin: 2px;
}
QScrollBar::handle:vertical:hover {
    background-color: #475569;
}
QScrollBar::add-line, QScrollBar::sub-line {
    background: none;
    border: none;
}

/* 底部状态栏 */
QStatusBar {
    background-color: #18191E;
    color: #94A3B8;
    border-top: 1px solid #23262F;
    font-size: 12px;
}

/* 分割线 */
QSplitter::handle {
    background-color: #23262F;
}
QSplitter::handle:hover {
    background-color: #38BDF8;
}

/* 滑块 Slider */
QSlider::groove:horizontal {
    border: 1px solid #282B36;
    height: 4px;
    background: #1E2028;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #2563EB;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    background: #38BDF8;
    border: 1px solid #0284C7;
    width: 14px;
    margin-top: -5px;
    margin-bottom: -5px;
    border-radius: 7px;
}
QSlider::handle:horizontal:hover {
    background: #7DD3FC;
}
"""
