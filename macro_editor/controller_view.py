# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Interactive Gamepad & 2D Stick Compass Widget
"""

import math
from typing import Set, Tuple, Optional
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QTimer
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QPainterPath,
    QRadialGradient, QLinearGradient, QMouseEvent
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QGroupBox, QDoubleSpinBox, QComboBox, QGridLayout, QFrame
)

from .config import BUTTON_LABELS, BUTTON_SHORT_LABELS, BUTTON_COLORS


class StickCompassWidget(QWidget):
    """
    2D 交互式摇杆罗盘组件
    提供直观的可视化圆盘拖拽、极坐标角度/力度显示及 8 方向快速吸附。
    """
    stick_changed = Signal(float, float)  # (h, v)

    def __init__(self, title="摇杆罗盘", parent=None):
        super().__init__(parent)
        self.title = title
        self.setMinimumSize(140, 140)
        self.setMouseTracking(True)

        self.h = 0.0  # 水平 (-1.0 ~ +1.0)
        self.v = 0.0  # 垂直 (-1.0 ~ +1.0)
        self.is_dragging = False

    def set_stick(self, h: float, v: float):
        """设置坐标并刷新重绘"""
        self.h = max(-1.0, min(1.0, float(h)))
        self.v = max(-1.0, min(1.0, float(v)))
        self.update()
        self.stick_changed.emit(self.h, self.v)

    def reset_center(self):
        self.set_stick(0.0, 0.0)

    def get_angle_degrees(self) -> float:
        if abs(self.h) < 0.001 and abs(self.v) < 0.001:
            return 0.0
        rad = math.atan2(self.h, self.v)
        deg = math.degrees(rad)
        return deg if deg >= 0 else deg + 360.0

    def get_magnitude(self) -> float:
        return min(1.0, math.sqrt(self.h * self.h + self.v * self.v))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        width = self.width()
        height = self.height()
        radius = min(width, height) / 2.0 - 12.0
        center = QPointF(width / 2.0, height / 2.0)

        # 1. 绘制底盘背景圆
        grad = QRadialGradient(center, radius)
        grad.setColorAt(0, QColor("#1E2028"))
        grad.setColorAt(0.85, QColor("#18191E"))
        grad.setColorAt(1, QColor("#121316"))

        painter.setBrush(QBrush(grad))
        painter.setPen(QPen(QColor("#333846"), 1.5))
        painter.drawEllipse(center, radius, radius)

        # 2. 绘制十字十字准星与 8 方向导向线
        painter.setPen(QPen(QColor(60, 68, 85, 120), 1, Qt.DashLine))
        painter.drawLine(int(center.x() - radius), int(center.y()), int(center.x() + radius), int(center.y()))
        painter.drawLine(int(center.x()), int(center.y() - radius), int(center.x()), int(center.y() + radius))

        # 3. 绘制中心死区圆 (10%)
        painter.setPen(QPen(QColor(50, 56, 70, 180), 1))
        painter.drawEllipse(center, radius * 0.1, radius * 0.1)

        # 4. 绘制推杆方向矢量线
        knob_pos = QPointF(center.x() + self.h * radius, center.y() - self.v * radius)
        if abs(self.h) > 0.01 or abs(self.v) > 0.01:
            painter.setPen(QPen(QColor(56, 189, 248, 160), 2))
            painter.drawLine(center, knob_pos)

        # 5. 绘制可拖拽把手小球 (Knob)
        knob_radius = 14.0
        knob_grad = QRadialGradient(knob_pos, knob_radius)
        if abs(self.h) > 0.05 or abs(self.v) > 0.05:
            knob_grad.setColorAt(0, QColor("#38BDF8"))
            knob_grad.setColorAt(1, QColor("#0284C7"))
        else:
            knob_grad.setColorAt(0, QColor("#64748B"))
            knob_grad.setColorAt(1, QColor("#334155"))

        painter.setBrush(QBrush(knob_grad))
        painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
        painter.drawEllipse(knob_pos, knob_radius, knob_radius)

        # 6. 绘制坐标与角度文字
        painter.setPen(QPen(QColor("#94A3B8"), 1))
        font = QFont("Segoe UI", 8)
        painter.setFont(font)
        mag_pct = int(self.get_magnitude() * 100)
        deg = self.get_angle_degrees()
        info_str = f"({self.h:+.2f}, {self.v:+.2f}) {deg:.0f}° [{mag_pct}%]"
        painter.drawText(QRectF(0, height - 16, width, 14), Qt.AlignCenter, info_str)

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.is_dragging = True
            self._update_from_mouse(event.position())

    def mouseMoveEvent(self, event: QMouseEvent):
        if self.is_dragging:
            self._update_from_mouse(event.position())

    def mouseReleaseEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            self.is_dragging = False

    def _update_from_mouse(self, pos: QPointF):
        width = self.width()
        height = self.height()
        radius = min(width, height) / 2.0 - 12.0
        center = QPointF(width / 2.0, height / 2.0)

        dx = pos.x() - center.x()
        dy = -(pos.y() - center.y())  # 向上为正

        dist = math.sqrt(dx * dx + dy * dy)
        if dist > radius:
            dx = (dx / dist) * radius
            dy = (dy / dist) * radius

        nh = round(dx / radius, 3)
        nv = round(dy / radius, 3)
        if abs(nh) < 0.03: nh = 0.0
        if abs(nv) < 0.03: nv = 0.0

        self.set_stick(nh, nv)


class SwitchGamepadWidget(QWidget):
    """
    Nintendo Switch 虚拟手柄交互与实时状态模拟器
    - 交互模式：点击按键直接插入到宏当前游标处。
    - 回放模式：实时点亮被按下的按键并动态偏转摇杆。
    """
    button_clicked = Signal(str)  # 按键被点击信号 (button_name)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumSize(270, 180)
        self.setMouseTracking(True)

        # 实时状态缓存
        self.active_buttons: Set[str] = set()
        self.left_stick_pos: Tuple[float, float] = (0.0, 0.0)
        self.right_stick_pos: Tuple[float, float] = (0.0, 0.0)

        # 鼠标悬浮按键
        self.hovered_btn: Optional[str] = None

    def update_live_state(self, buttons: Set[str], l_stick: Tuple[float, float], r_stick: Tuple[float, float]):
        """更新实时模拟器状态"""
        self.active_buttons = buttons
        self.left_stick_pos = l_stick
        self.right_stick_pos = r_stick
        self.update()

    def get_button_rects(self) -> dict:
        """计算手柄各按键在控件中的相对位置矩形"""
        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0 + 8.0

        # 按键尺寸
        abxy_r = 13.0
        dpad_w = 20.0
        dpad_h = 20.0
        sys_w = 16.0
        sys_h = 16.0
        shoulder_w = 44.0
        shoulder_h = 16.0

        rects = {
            # 肩键与扳机 (顶部)
            'zl': QRectF(cx - 130, cy - 88, shoulder_w, shoulder_h),
            'l': QRectF(cx - 78, cy - 88, shoulder_w, shoulder_h),
            'r': QRectF(cx + 34, cy - 88, shoulder_w, shoulder_h),
            'zr': QRectF(cx + 86, cy - 88, shoulder_w, shoulder_h),

            # 左侧摇杆 L3 (左上)
            'l_stick': QRectF(cx - 96 - 18, cy - 40 - 18, 36, 36),

            # 十字方向键 D-Pad (左下)
            'up': QRectF(cx - 96 - dpad_w/2, cy + 18 - dpad_h - 2, dpad_w, dpad_h),
            'down': QRectF(cx - 96 - dpad_w/2, cy + 18 + 2, dpad_w, dpad_h),
            'left': QRectF(cx - 96 - dpad_w - 2, cy + 18 - dpad_h/2, dpad_w, dpad_h),
            'right': QRectF(cx - 96 + 2, cy + 18 - dpad_h/2, dpad_w, dpad_h),

            # 右侧动作键 ABXY (右上)
            'x': QRectF(cx + 96 - abxy_r, cy - 40 - abxy_r*2 - 2, abxy_r*2, abxy_r*2),
            'b': QRectF(cx + 96 - abxy_r, cy - 40 + 2, abxy_r*2, abxy_r*2),
            'y': QRectF(cx + 96 - abxy_r*2 - 2, cy - 40 - abxy_r, abxy_r*2, abxy_r*2),
            'a': QRectF(cx + 96 + 2, cy - 40 - abxy_r, abxy_r*2, abxy_r*2),

            # 右侧摇杆 R3 (右下)
            'r_stick': QRectF(cx + 96 - 18, cy + 18 - 18, 36, 36),

            # 中间系统键
            'minus': QRectF(cx - 40, cy - 44, sys_w, sys_h),
            'capture': QRectF(cx - 24, cy - 14, sys_w, sys_h),
            'plus': QRectF(cx + 24, cy - 44, sys_w, sys_h),
            'home': QRectF(cx + 8, cy - 14, sys_w, sys_h),
        }
        return rects

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        w = self.width()
        h = self.height()
        cx = w / 2.0
        cy = h / 2.0 + 8.0

        # 1. 绘制手柄流线型外壳轮廓
        body_path = QPainterPath()
        body_rect = QRectF(cx - 145, cy - 70, 290, 140)
        body_path.addRoundedRect(body_rect, 40, 40)
        # 左右握把延伸
        body_path.addRoundedRect(QRectF(cx - 150, cy - 30, 70, 100), 30, 30)
        body_path.addRoundedRect(QRectF(cx + 80, cy - 30, 70, 100), 30, 30)

        # 手柄外壳渐变
        grad = QLinearGradient(0, cy - 70, 0, cy + 70)
        grad.setColorAt(0, QColor("#22252F"))
        grad.setColorAt(1, QColor("#16181F"))

        painter.fillPath(body_path, QBrush(grad))
        painter.setPen(QPen(QColor("#333846"), 1.5))
        painter.drawPath(body_path)

        rects = self.get_button_rects()
        font = QFont("Segoe UI", 9)
        font.setBold(True)
        painter.setFont(font)

        # 2. 绘制各个按键
        for name, rect in rects.items():
            is_active = (name in self.active_buttons)
            is_hover = (name == self.hovered_btn)
            base_col_hex = BUTTON_COLORS.get(name, '#64748B')
            base_col = QColor(base_col_hex)

            # 填充色
            if is_active:
                btn_brush = QBrush(QColor("#22C55E"))  # 激活时高亮亮绿色
                border_pen = QPen(QColor("#86EFAC"), 2)
            elif is_hover:
                btn_brush = QBrush(base_col.lighter(130))
                border_pen = QPen(QColor("#38BDF8"), 1.5)
            else:
                btn_brush = QBrush(QColor("#2A2D39"))
                border_pen = QPen(QColor("#3E4456"), 1)

            painter.setBrush(btn_brush)
            painter.setPen(border_pen)

            # 摇杆单独绘制带偏转效果
            if name in ('l_stick', 'r_stick'):
                # 外底座
                painter.drawEllipse(rect)
                # 内部活动蘑菇头
                sh, sv = self.left_stick_pos if name == 'l_stick' else self.right_stick_pos
                knob_center = rect.center() + QPointF(sh * 8.0, -sv * 8.0)
                knob_rect = QRectF(knob_center.x() - 12, knob_center.y() - 12, 24, 24)

                knob_brush = QBrush(QColor("#38BDF8") if is_active else QColor("#3D4253"))
                painter.setBrush(knob_brush)
                painter.drawEllipse(knob_rect)
                painter.setPen(QPen(QColor("#FFFFFF"), 1))
                painter.drawText(knob_rect, Qt.AlignCenter, "L3" if name == 'l_stick' else "R3")
                continue

            # 圆形按键 (ABXY)
            if name in ('a', 'b', 'x', 'y'):
                painter.drawEllipse(rect)
            # 方形/圆角按键
            else:
                painter.drawRoundedRect(rect, 4, 4)

            # 按键文字
            painter.setPen(QPen(QColor("#FFFFFF") if is_active else QColor("#E2E8F0"), 1))
            lbl = BUTTON_SHORT_LABELS.get(name, name)
            painter.drawText(rect, Qt.AlignCenter, lbl)

    def mouseMoveEvent(self, event: QMouseEvent):
        pos = event.position()
        rects = self.get_button_rects()
        new_hover = None
        for name, rect in rects.items():
            if rect.contains(pos):
                new_hover = name
                break
        if new_hover != self.hovered_btn:
            self.hovered_btn = new_hover
            self.setCursor(Qt.PointingHandCursor if new_hover else Qt.ArrowCursor)
            self.update()

    def mousePressEvent(self, event: QMouseEvent):
        if event.button() == Qt.LeftButton:
            pos = event.position()
            rects = self.get_button_rects()
            clicked_name = None
            for name, rect in rects.items():
                if rect.contains(pos):
                    clicked_name = name
                    break
            if clicked_name:
                self.button_clicked.emit(clicked_name)
                # 即时高亮闪烁反馈
                self.active_buttons.add(clicked_name)
                self.update()
                QTimer.singleShot(140, lambda btn=clicked_name: self._clear_temp_active(btn))

    def _clear_temp_active(self, name: str):
        if name in self.active_buttons:
            self.active_buttons.remove(name)
            self.update()


class GamepadPanel(QWidget):
    """
    左侧综合控制板
    集成：Switch 手柄快捷点击板 + 左右摇杆 2D 罗盘 + 常用方向快捷按钮
    """
    insert_button_action = Signal(str)  # (button_name)
    insert_stick_action = Signal(str, float, float, float)  # (side, h, v, duration_ms)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(8)

        # 1. 虚拟手柄快捷面板
        gp_group = QGroupBox("🎮 虚拟手柄 (点击按键在游标处插入)")
        gp_layout = QVBoxLayout(gp_group)
        gp_layout.setContentsMargins(6, 12, 6, 6)

        self.gamepad = SwitchGamepadWidget()
        self.gamepad.button_clicked.connect(self.insert_button_action)
        gp_layout.addWidget(self.gamepad)
        layout.addWidget(gp_group)

        # 2. 摇杆控制罗盘面板
        stick_group = QGroupBox("🕹️ 2D 摇杆罗盘设置")
        stick_layout = QVBoxLayout(stick_group)
        stick_layout.setContentsMargins(6, 12, 6, 6)
        stick_layout.setSpacing(6)

        # 左右摇杆选择与保持时间
        cfg_row = QHBoxLayout()
        cfg_row.addWidget(QLabel("选择摇杆:"))
        self.stick_side_combo = QComboBox()
        self.stick_side_combo.addItems(["左摇杆 (移动/L)", "右摇杆 (视角/R)"])
        cfg_row.addWidget(self.stick_side_combo)

        cfg_row.addWidget(QLabel("时长(s):"))
        self.stick_dur_spin = QDoubleSpinBox()
        self.stick_dur_spin.setRange(0.05, 60.0)
        self.stick_dur_spin.setValue(0.5)
        self.stick_dur_spin.setSingleStep(0.1)
        cfg_row.addWidget(self.stick_dur_spin)
        stick_layout.addLayout(cfg_row)

        # 2D 罗盘组件
        compass_row = QHBoxLayout()
        self.compass = StickCompassWidget()
        compass_row.addWidget(self.compass, alignment=Qt.AlignCenter)

        # 8 方向快捷按钮九宫格
        snap_grid = QGridLayout()
        snap_grid.setSpacing(2)
        dirs = [
            ("↖", -0.707, 0.707), ("↑", 0.0, 1.0), ("↗", 0.707, 0.707),
            ("←", -1.0, 0.0),     ("●", 0.0, 0.0), ("→", 1.0, 0.0),
            ("↙", -0.707, -0.707),("↓", 0.0, -1.0),("↘", 0.707, -0.707)
        ]
        for idx, (lbl, h, v) in enumerate(dirs):
            r = idx // 3
            c = idx % 3
            btn = QPushButton(lbl)
            btn.setFixedSize(30, 28)
            btn.clicked.connect(lambda chk=False, sh=h, sv=v: self.compass.set_stick(sh, sv))
            snap_grid.addWidget(btn, r, c)
        compass_row.addLayout(snap_grid)
        stick_layout.addLayout(compass_row)

        # 插入摇杆动作按钮
        self.btn_insert_stick = QPushButton("➕ 插入当前摇杆动作")
        self.btn_insert_stick.setProperty("class", "btn-primary")
        self.btn_insert_stick.clicked.connect(self._on_insert_stick_clicked)
        stick_layout.addWidget(self.btn_insert_stick)

        layout.addWidget(stick_group)
        layout.addStretch()

    def _on_insert_stick_clicked(self):
        side = 'left' if self.stick_side_combo.currentIndex() == 0 else 'right'
        h = self.compass.h
        v = self.compass.v
        dur_ms = self.stick_dur_spin.value() * 1000.0
        self.insert_stick_action.emit(side, h, v, dur_ms)
