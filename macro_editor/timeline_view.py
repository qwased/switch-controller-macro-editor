# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - High Performance Interactive Multi-Track Timeline Canvas
"""

import math
from typing import List, Dict, Optional, Set, Tuple
from PySide6.QtCore import Qt, QRectF, QPointF, Signal, QTimer
from PySide6.QtGui import (
    QPainter, QColor, QPen, QBrush, QFont, QFontMetrics,
    QCursor, QMouseEvent, QWheelEvent, QKeyEvent, QPaintEvent,
    QPainterPath, QLinearGradient
)
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QScrollBar, QMenu, QToolTip, QInputDialog, QMessageBox
)

from .config import (
    TRACK_CATEGORIES, BUTTON_COLORS, BUTTON_LABELS, BUTTON_SHORT_LABELS,
    FRAME_MS, BUTTON_NAMES
)
from .model import MacroModel, ActionBlock


class TimelineCanvas(QWidget):
    """
    时间轴核心绘图与交互组件
    支持多轨渲染、时间刻度尺、动作块拖拽移动、边缘拉伸、框选、播放游标联动与快捷键操作。
    """
    playhead_moved = Signal(float)  # 游标移动信号 (ms)
    selection_changed = Signal(list)  # 选中块变化信号 [block_ids]
    block_double_clicked = Signal(int)  # 双击编辑块信号 (block_id)

    def __init__(self, model: MacroModel, parent=None):
        super().__init__(parent)
        self.model = model
        self.scroll_parent = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        # 尺寸与排版常量
        self.header_width = 140        # 左侧轨道名称栏宽度
        self.ruler_height = 34         # 顶部时间刻度尺高度
        self.track_height = 42         # 每个主轨道高度
        self.track_spacing = 3         # 轨道间隙
        self.block_height = 34         # 动作块高度

        # 时间缩放与视图参数
        self.px_per_sec = 120.0        # 初始缩放比例：120像素/秒
        self.min_px_per_sec = 10.0     # 最小缩放 (全局宏大视角)
        self.max_px_per_sec = 1500.0   # 最大缩放 (毫秒级超精细视角)
        self.scroll_x = 0.0            # 水平滚动偏移量 (px)

        # 播放状态与游标
        self.playhead_ms = 0.0         # 当前游标时间戳 (ms)
        self.snap_to_grid = True       # 是否开启帧/网格吸附
        self.snap_grid_ms = FRAME_MS   # 默认吸附粒度 (60 FPS = 16.667ms)

        # 交互状态
        self.drag_mode = None          # None | 'scrub' | 'move_blocks' | 'resize_left' | 'resize_right' | 'box_select'
        self.drag_start_pos = QPointF(0, 0)
        self.drag_start_ms = 0.0
        self.dragged_block_id = None
        self.initial_block_states = {} # {block_id: (start_ms, duration_ms)}
        self.box_select_rect = None    # QRectF 框选矩形
        self.hovered_block_id = None
        self.hover_resize_edge = None  # None | 'left' | 'right'

        # 轨道映射
        self.tracks = TRACK_CATEGORIES
        self.setMinimumSize(300, int(self.ruler_height + len(self.tracks) * (self.track_height + self.track_spacing) + 10))

        self.model.macro_changed.connect(self.update_canvas)

    def set_zoom(self, px_per_sec: float):
        """设置时间轴缩放比例"""
        self.px_per_sec = max(self.min_px_per_sec, min(self.max_px_per_sec, px_per_sec))
        self.update_canvas()

    def zoom_in(self):
        self.set_zoom(self.px_per_sec * 1.25)

    def zoom_out(self):
        self.set_zoom(self.px_per_sec / 1.25)

    def zoom_fit(self):
        """缩放以适应当前窗口宽度"""
        total_ms = self.model.get_total_duration_ms()
        if total_ms <= 0:
            total_ms = 10000.0  # 默认10s
        avail_width = max(300, self.width() - self.header_width - 80)
        new_px_per_sec = (avail_width / (total_ms / 1000.0))
        self.set_zoom(new_px_per_sec)
        self.scroll_x = 0
        self.update_canvas()

    def set_playhead(self, time_ms: float, auto_scroll: bool = True):
        """设置当前播放游标位置，并在播放时智能平滑跟随视野"""
        self.playhead_ms = max(0.0, time_ms)
        if auto_scroll and self.width() > self.header_width + 100:
            playhead_x = self.ms_to_x(self.playhead_ms)
            vis_w = self.width()
            # 如果游标快要走出右侧可视区 (留出 60px 边距)，自动平滑向右滚动
            if playhead_x > vis_w - 60:
                self.scroll_x = (self.playhead_ms / 1000.0) * self.px_per_sec - (vis_w - 200)
                if self.scroll_parent and hasattr(self.scroll_parent, 'update_scrollbar'):
                    self.scroll_parent.update_scrollbar()
            # 如果游标在左侧看不到，自动向左滚动
            elif playhead_x < self.header_width:
                self.scroll_x = max(0.0, (self.playhead_ms / 1000.0) * self.px_per_sec - 50)
                if self.scroll_parent and hasattr(self.scroll_parent, 'update_scrollbar'):
                    self.scroll_parent.update_scrollbar()
        self.update()

    def ms_to_x(self, ms: float) -> float:
        """时间戳 (ms) 转为 画布 X 坐标"""
        return self.header_width + (ms / 1000.0) * self.px_per_sec - self.scroll_x

    def x_to_ms(self, x: float) -> float:
        """画布 X 坐标 转为 时间戳 (ms)"""
        rel_x = x - self.header_width + self.scroll_x
        return max(0.0, (rel_x / self.px_per_sec) * 1000.0)

    def get_track_y(self, track_index: int) -> float:
        """获取指定轨道顶部的 Y 坐标"""
        return self.ruler_height + track_index * (self.track_height + self.track_spacing)

    def get_track_index_by_category(self, category_id: str) -> int:
        for idx, t in enumerate(self.tracks):
            if t['id'] == category_id:
                return idx
        return 0

    def get_track_index_at_y(self, y: float) -> int:
        rel_y = y - self.ruler_height
        if rel_y < 0:
            return -1
        idx = int(rel_y // (self.track_height + self.track_spacing))
        if 0 <= idx < len(self.tracks):
            return idx
        return -1

    def get_block_rect(self, block: ActionBlock) -> QRectF:
        """计算动作块在画布中的矩形区域（短按键自动保持最小清晰可见宽度）"""
        cat = block.get_track_category()
        track_idx = self.get_track_index_by_category(cat)
        x = self.ms_to_x(block.start_ms)
        y = self.get_track_y(track_idx) + (self.track_height - self.block_height) / 2
        true_w = (block.duration_ms / 1000.0) * self.px_per_sec
        title = block.get_display_title()
        # 根据按键文字长度保证最小显示宽度（至少 26px），确保短按键按键名 100% 清晰可见且易于点击拖拽
        min_w = max(26.0, len(title) * 8.5 + 14.0)
        w = max(min_w, true_w)
        h = self.block_height
        return QRectF(x, y, w, h)

    def get_block_at(self, pos: QPointF) -> Optional[Tuple[ActionBlock, Optional[str]]]:
        """
        查找指定鼠标位置处的动作块及触碰边缘 ('left' | 'right' | None)
        """
        edge_threshold = 7.0  # 边缘调整手柄宽度 (px)
        for block in reversed(self.model.blocks):
            rect = self.get_block_rect(block)
            if rect.contains(pos):
                if pos.x() <= rect.left() + edge_threshold:
                    return block, 'left'
                elif pos.x() >= rect.right() - edge_threshold:
                    return block, 'right'
                else:
                    return block, None
        return None

    def snap_time(self, ms: float) -> float:
        """吸附时间到最近网格/帧"""
        if not self.snap_to_grid or self.snap_grid_ms <= 0:
            return ms
        return round(ms / self.snap_grid_ms) * self.snap_grid_ms

    def update_canvas(self):
        """刷新画布并通知父滚动条更新范围"""
        if self.scroll_parent and hasattr(self.scroll_parent, 'update_scrollbar'):
            self.scroll_parent.update_scrollbar()
        self.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.scroll_parent and hasattr(self.scroll_parent, 'update_scrollbar'):
            self.scroll_parent.update_scrollbar()

    # ================= 绘图系统 (Paint Event) =================

    def paintEvent(self, event: QPaintEvent):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)

        width = self.width()
        height = self.height()

        # 1. 绘制背景
        painter.fillRect(0, 0, width, height, QColor("#121316"))

        # 2. 绘制时间网格线 (Grid Lines)
        self._draw_grid_and_ticks(painter, width, height)

        # 3. 绘制轨道背景 (Tracks)
        self._draw_tracks(painter, width)

        # 4. 绘制所有动作块 (Action Blocks)
        self._draw_blocks(painter)

        # 5. 绘制框选区域 (Box Select)
        if self.drag_mode == 'box_select' and self.box_select_rect:
            painter.setPen(QPen(QColor("#38BDF8"), 1, Qt.DashLine))
            painter.setBrush(QBrush(QColor(56, 189, 248, 40)))
            painter.drawRect(self.box_select_rect)

        # 6. 绘制左侧轨道头固定面板 (Headers)
        self._draw_track_headers(painter)

        # 7. 绘制顶部时间刻度尺 (Top Ruler)
        self._draw_ruler(painter, width)

        # 8. 绘制播放游标红线 (Playhead Line)
        self._draw_playhead(painter, height)

    def _draw_grid_and_ticks(self, painter: QPainter, width: float, height: float):
        """绘制背景网格"""
        painter.save()
        # 根据当前缩放动态决定大刻度与小刻度间隔 (秒)
        if self.px_per_sec >= 400:
            major_sec = 0.5
            minor_sec = 0.1
        elif self.px_per_sec >= 150:
            major_sec = 1.0
            minor_sec = 0.2
        elif self.px_per_sec >= 50:
            major_sec = 5.0
            minor_sec = 1.0
        else:
            major_sec = 10.0
            minor_sec = 2.0

        t_start_ms = self.x_to_ms(self.header_width)
        t_end_ms = self.x_to_ms(width)
        start_sec = max(0.0, math.floor(t_start_ms / 1000.0 / minor_sec) * minor_sec)
        end_sec = math.ceil(t_end_ms / 1000.0 / minor_sec) * minor_sec

        cur_sec = start_sec
        while cur_sec <= end_sec:
            x = self.ms_to_x(cur_sec * 1000.0)
            if x >= self.header_width:
                is_major = abs(round(cur_sec / major_sec) * major_sec - cur_sec) < 0.0001
                pen_color = QColor(40, 44, 55, 180) if is_major else QColor(30, 33, 42, 100)
                painter.setPen(QPen(pen_color, 1))
                painter.drawLine(int(x), self.ruler_height, int(x), int(height))
            cur_sec += minor_sec

        painter.restore()

    def _draw_tracks(self, painter: QPainter, width: float):
        """绘制各轨道的横向背景行"""
        painter.save()
        for idx, t in enumerate(self.tracks):
            y = self.get_track_y(idx)
            # 交替色
            bg_color = QColor("#181A20") if idx % 2 == 0 else QColor("#15161B")
            painter.fillRect(QRectF(self.header_width, y, width - self.header_width, self.track_height), bg_color)
            # 轨道底部分割线
            painter.setPen(QPen(QColor("#232630"), 1))
            painter.drawLine(self.header_width, int(y + self.track_height), int(width), int(y + self.track_height))
        painter.restore()

    def _draw_blocks(self, painter: QPainter):
        """绘制所有动作块"""
        painter.save()
        font = QFont("Segoe UI", 9)
        font.setBold(True)
        painter.setFont(font)
        fm = QFontMetrics(font)

        for block in self.model.blocks:
            rect = self.get_block_rect(block)
            # 视口裁剪优化
            if rect.right() < self.header_width or rect.left() > self.width():
                continue

            is_selected = (block.id in self.model._selected_ids)
            is_hovered = (block.id == self.hovered_block_id)

            # 获取主题色
            if block.action_type == 'button':
                primary_key = block.name.split('+')[0] if '+' in block.name else block.name
                base_color_hex = BUTTON_COLORS.get(primary_key, '#3B82F6')
            else:
                base_color_hex = BUTTON_COLORS.get('stick_left' if block.stick_side == 'left' else 'stick_right', '#8B5CF6')

            base_color = QColor(base_color_hex)
            
            # 渐变填充背景
            gradient = QLinearGradient(rect.topLeft(), rect.bottomLeft())
            if is_selected:
                gradient.setColorAt(0, base_color.lighter(130))
                gradient.setColorAt(1, base_color.darker(110))
            else:
                gradient.setColorAt(0, base_color.darker(110))
                gradient.setColorAt(1, base_color.darker(140))

            path = QPainterPath()
            path.addRoundedRect(rect, 4, 4)
            painter.fillPath(path, QBrush(gradient))

            # 边框样式
            if is_selected:
                painter.setPen(QPen(QColor("#38BDF8"), 2))
            elif is_hovered:
                painter.setPen(QPen(QColor("#93C5FD"), 1.5))
            else:
                painter.setPen(QPen(base_color.lighter(120), 1))
            painter.drawPath(path)

            # 绘制动作文字标签
            title = block.get_display_title()
            desc = block.get_display_desc()
            true_w = (block.duration_ms / 1000.0) * self.px_per_sec

            # 如果实际时长小于视觉胶囊宽度，在块底部绘制一条指示真实时长的白色指示线
            if true_w < rect.width() - 4:
                true_rect = QRectF(rect.left() + 3, rect.bottom() - 3, max(3.0, min(rect.width() - 6, true_w)), 2)
                painter.fillRect(true_rect, QColor("#FFFFFF"))

            # 绘制动作文字标签（短按键始终居中显示按键名称）
            painter.setPen(QPen(QColor("#FFFFFF"), 1))
            if rect.width() >= 95:
                text_rect = rect.adjusted(6, 2, -6, -2)
                painter.drawText(text_rect, Qt.AlignLeft | Qt.AlignVCenter, f"{title}  {desc}")
            else:
                painter.drawText(rect, Qt.AlignCenter, title)

            # 如果是选中的块，左右两端绘制可拉伸把手提示点
            if is_selected and rect.width() > 14:
                painter.setPen(QPen(QColor("#FFFFFF"), 1.5))
                # 左把手
                painter.drawLine(int(rect.left() + 3), int(rect.top() + 8), int(rect.left() + 3), int(rect.bottom() - 8))
                # 右把手
                painter.drawLine(int(rect.right() - 3), int(rect.top() + 8), int(rect.right() - 3), int(rect.bottom() - 8))

        painter.restore()

    def _draw_track_headers(self, painter: QPainter):
        """绘制左侧固定轨道头部标签"""
        painter.save()
        # 头部整体背景
        painter.fillRect(0, self.ruler_height, self.header_width, self.height() - self.ruler_height, QColor("#18191E"))
        painter.setPen(QPen(QColor("#282B36"), 1))
        painter.drawLine(self.header_width, self.ruler_height, self.header_width, self.height())

        font = QFont("Segoe UI", 9)
        font.setBold(True)
        painter.setFont(font)

        for idx, t in enumerate(self.tracks):
            y = self.get_track_y(idx)
            header_rect = QRectF(0, y, self.header_width, self.track_height)

            # 轨道头部背景与色标
            painter.setPen(QPen(QColor("#232630"), 1))
            painter.drawLine(0, int(y + self.track_height), self.header_width, int(y + self.track_height))

            # 轨道色标指示条
            accent_color = QColor(t.get('color', '#3B82F6'))
            painter.fillRect(QRectF(4, y + 6, 4, self.track_height - 12), accent_color)

            # 轨道名称文字
            painter.setPen(QPen(QColor("#E2E8F0"), 1))
            text_rect = header_rect.adjusted(16, 0, -6, 0)
            painter.drawText(text_rect, Qt.AlignLeft | Qt.AlignVCenter, t['name'])

        painter.restore()

    def _draw_ruler(self, painter: QPainter, width: float):
        """绘制顶部时间刻度尺"""
        painter.save()
        # 刻度尺背景
        painter.fillRect(0, 0, width, self.ruler_height, QColor("#1E2028"))
        painter.setPen(QPen(QColor("#282B36"), 1))
        painter.drawLine(0, self.ruler_height, int(width), self.ruler_height)

        # 左上角标识
        font = QFont("Segoe UI", 9)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QPen(QColor("#38BDF8"), 1))
        painter.drawText(QRectF(10, 0, self.header_width - 10, self.ruler_height), Qt.AlignLeft | Qt.AlignVCenter, "时间 (秒/帧)")

        # 刻度尺数字与刻度线
        ruler_font = QFont("Segoe UI", 8)
        painter.setFont(ruler_font)

        if self.px_per_sec >= 400:
            major_sec = 0.5
            minor_sec = 0.1
        elif self.px_per_sec >= 150:
            major_sec = 1.0
            minor_sec = 0.2
        elif self.px_per_sec >= 50:
            major_sec = 5.0
            minor_sec = 1.0
        else:
            major_sec = 10.0
            minor_sec = 2.0

        t_start_ms = self.x_to_ms(self.header_width)
        t_end_ms = self.x_to_ms(width)
        start_sec = max(0.0, math.floor(t_start_ms / 1000.0 / minor_sec) * minor_sec)
        end_sec = math.ceil(t_end_ms / 1000.0 / minor_sec) * minor_sec

        cur_sec = start_sec
        while cur_sec <= end_sec:
            x = self.ms_to_x(cur_sec * 1000.0)
            if x >= self.header_width:
                is_major = abs(round(cur_sec / major_sec) * major_sec - cur_sec) < 0.0001
                if is_major:
                    painter.setPen(QPen(QColor("#94A3B8"), 1.5))
                    painter.drawLine(int(x), self.ruler_height - 12, int(x), self.ruler_height)
                    # 格式化时间 00:00.00
                    minutes = int(cur_sec // 60)
                    seconds = cur_sec % 60
                    if minutes > 0:
                        time_str = f"{minutes:02d}:{seconds:04.1f}"
                    else:
                        time_str = f"{seconds:.1f}s"
                    painter.drawText(QRectF(x - 30, 2, 60, 16), Qt.AlignCenter, time_str)
                else:
                    painter.setPen(QPen(QColor("#475569"), 1))
                    painter.drawLine(int(x), self.ruler_height - 6, int(x), self.ruler_height)
            cur_sec += minor_sec

        painter.restore()

    def _draw_playhead(self, painter: QPainter, height: float):
        """绘制红色高亮播放游标"""
        painter.save()
        x = self.ms_to_x(self.playhead_ms)
        if x >= self.header_width:
            # 游标竖线
            painter.setPen(QPen(QColor("#EF4444"), 1.5))
            painter.drawLine(int(x), 0, int(x), int(height))

            # 顶部三角形游标指针
            path = QPainterPath()
            path.moveTo(x - 6, 0)
            path.lineTo(x + 6, 0)
            path.lineTo(x, 10)
            path.closeSubpath()
            painter.fillPath(path, QBrush(QColor("#EF4444")))
            painter.setPen(QPen(QColor("#FFFFFF"), 1))
            painter.drawPath(path)
        painter.restore()

    # ================= 鼠标与键盘交互事件 =================

    def mousePressEvent(self, event: QMouseEvent):
        pos = event.position()
        self.drag_start_pos = pos
        self.drag_start_ms = self.x_to_ms(pos.x())

        if event.button() == Qt.LeftButton:
            # 1. 点击顶部刻度尺：拖拽游标 (Scrub)
            if pos.y() <= self.ruler_height:
                if pos.x() >= self.header_width:
                    self.drag_mode = 'scrub'
                    self.playhead_ms = self.snap_time(self.x_to_ms(pos.x()))
                    self.playhead_moved.emit(self.playhead_ms)
                    self.update()
                return

            # 2. 点击动作块
            hit = self.get_block_at(pos)
            if hit:
                block, edge = hit
                self.dragged_block_id = block.id

                # Ctrl 多选逻辑
                if event.modifiers() & Qt.ControlModifier:
                    if block.id in self.model._selected_ids:
                        self.model._selected_ids.remove(block.id)
                    else:
                        self.model._selected_ids.add(block.id)
                elif block.id not in self.model._selected_ids:
                    self.model._selected_ids = {block.id}

                self.selection_changed.emit(list(self.model._selected_ids))

                # 记录拖拽初始状态 (用于撤销与多选平移)
                self.initial_block_states = {
                    bid: (self.model.get_block_by_id(bid).start_ms, self.model.get_block_by_id(bid).duration_ms)
                    for bid in self.model._selected_ids if self.model.get_block_by_id(bid)
                }

                if edge == 'left':
                    self.drag_mode = 'resize_left'
                elif edge == 'right':
                    self.drag_mode = 'resize_right'
                else:
                    self.drag_mode = 'move_blocks'
                self.update()
                return

            # 3. 点击空白区域：框选 (Box Select) 或清空选中
            if not (event.modifiers() & Qt.ControlModifier):
                self.model._selected_ids.clear()
                self.selection_changed.emit([])

            if pos.x() >= self.header_width:
                self.drag_mode = 'box_select'
                self.box_select_rect = QRectF(pos, pos)
            self.update()

        elif event.button() == Qt.RightButton:
            # 右键菜单
            self._show_context_menu(event.globalPosition().toPoint(), pos)

    def mouseMoveEvent(self, event: QMouseEvent):
        pos = event.position()
        cur_ms = self.x_to_ms(pos.x())

        # 1. 拖拽游标
        if self.drag_mode == 'scrub':
            self.playhead_ms = self.snap_time(cur_ms)
            self.playhead_moved.emit(self.playhead_ms)
            self.update()
            return

        # 2. 拖拽平移多个动作块
        if self.drag_mode == 'move_blocks':
            delta_ms = cur_ms - self.drag_start_ms
            if self.snap_to_grid:
                delta_ms = self.snap_time(delta_ms)

            for bid, (init_start, init_dur) in self.initial_block_states.items():
                b = self.model.get_block_by_id(bid)
                if b:
                    b.start_ms = max(0.0, init_start + delta_ms)
            self.update()
            return

        # 3. 拖拽拉伸右边缘
        if self.drag_mode == 'resize_right' and self.dragged_block_id:
            b = self.model.get_block_by_id(self.dragged_block_id)
            if b:
                new_end = self.snap_time(cur_ms)
                b.duration_ms = max(FRAME_MS, new_end - b.start_ms)
            self.update()
            return

        # 4. 拖拽拉伸左边缘
        if self.drag_mode == 'resize_left' and self.dragged_block_id:
            b = self.model.get_block_by_id(self.dragged_block_id)
            init_start, init_dur = self.initial_block_states.get(self.dragged_block_id, (b.start_ms, b.duration_ms))
            init_end = init_start + init_dur
            new_start = self.snap_time(cur_ms)
            new_start = max(0.0, min(init_end - FRAME_MS, new_start))
            b.start_ms = new_start
            b.duration_ms = init_end - new_start
            self.update()
            return

        # 5. 框选多选
        if self.drag_mode == 'box_select':
            self.box_select_rect = QRectF(self.drag_start_pos, pos).normalized()
            # 寻找框选碰撞的块
            selected = set()
            for b in self.model.blocks:
                b_rect = self.get_block_rect(b)
                if self.box_select_rect.intersects(b_rect):
                    selected.add(b.id)
            self.model._selected_ids = selected
            self.selection_changed.emit(list(selected))
            self.update()
            return

        # 6. 普通悬浮光标状态检测
        hit = self.get_block_at(pos)
        if hit:
            block, edge = hit
            self.hovered_block_id = block.id
            self.hover_resize_edge = edge
            if edge in ('left', 'right'):
                self.setCursor(Qt.SizeHorCursor)
            else:
                self.setCursor(Qt.PointingHandCursor)
            tip = f"【{block.get_display_title()}】 开始: {(block.start_ms/1000.0):.3f}s | 持续: {(block.duration_ms/1000.0):.3f}s ({block.duration_ms:.0f}ms, {int(block.duration_ms/FRAME_MS)}帧) | 结束: {(block.end_ms/1000.0):.3f}s"
            if block.comment:
                tip += f"\n备注: {block.comment}"
            QToolTip.showText(event.globalPosition().toPoint(), tip, self)
        else:
            self.hovered_block_id = None
            self.hover_resize_edge = None
            QToolTip.hideText()
            if pos.y() <= self.ruler_height:
                self.setCursor(Qt.PointingHandCursor)
            else:
                self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, event: QMouseEvent):
        if self.drag_mode in ('move_blocks', 'resize_left', 'resize_right'):
            # 拖拽结束，固化修改并推送撤销栈
            self.model.set_modified(True)
            self.model.sort_blocks()
            self.model.macro_changed.emit()

        self.drag_mode = None
        self.dragged_block_id = None
        self.box_select_rect = None
        self.initial_block_states.clear()
        self.update()

    def mouseDoubleClickEvent(self, event: QMouseEvent):
        pos = event.position()
        hit = self.get_block_at(pos)
        if hit:
            block, _ = hit
            self.block_double_clicked.emit(block.id)
        else:
            # 双击空白处：直接在当前轨道和时间点插入一个默认按键动作
            track_idx = self.get_track_index_at_y(pos.y())
            if 0 <= track_idx < len(self.tracks):
                track = self.tracks[track_idx]
                click_ms = self.snap_time(self.x_to_ms(pos.x()))
                if track.get('has_stick'):
                    side = track['has_stick']
                    new_block = ActionBlock(
                        action_type='stick',
                        stick_side=side,
                        h=0.0,
                        v=1.0,
                        start_ms=click_ms,
                        duration_ms=DEFAULT_STICK_DURATION_MS
                    )
                else:
                    btn_name = track['buttons'][0] if track['buttons'] else 'a'
                    new_block = ActionBlock(
                        action_type='button',
                        name=btn_name,
                        start_ms=click_ms,
                        duration_ms=DEFAULT_BUTTON_PRESS_MS
                    )
                self.model.add_block(new_block)
                self.model._selected_ids = {new_block.id}
                self.selection_changed.emit([new_block.id])

    def wheelEvent(self, event: QWheelEvent):
        """鼠标滚轮缩放与平移"""
        if event.modifiers() & Qt.ControlModifier:
            # Ctrl + 滚轮：以鼠标当前位置为锚点缩放
            angle = event.angleDelta().y()
            zoom_factor = 1.15 if angle > 0 else (1.0 / 1.15)
            mouse_x = event.position().x()
            time_under_mouse = self.x_to_ms(mouse_x)

            new_zoom = max(self.min_px_per_sec, min(self.max_px_per_sec, self.px_per_sec * zoom_factor))
            self.px_per_sec = new_zoom

            # 调整 scroll_x 保持鼠标下时间点稳定
            new_scroll_x = (time_under_mouse / 1000.0) * self.px_per_sec - (mouse_x - self.header_width)
            self.scroll_x = max(0.0, new_scroll_x)
            self.update_canvas()
            event.accept()
        elif event.modifiers() & Qt.ShiftModifier:
            # Shift + 滚轮：横向滚动
            delta = event.angleDelta().y()
            self.scroll_x = max(0.0, self.scroll_x - delta)
            self.update_canvas()
            event.accept()
        else:
            # 普通滚轮：横向平移
            delta = event.angleDelta().y()
            self.scroll_x = max(0.0, self.scroll_x - delta)
            self.update_canvas()
            event.accept()

    def keyPressEvent(self, event: QKeyEvent):
        """键盘快捷键"""
        key = event.key()
        if key == Qt.Key_Delete or key == Qt.Key_Backspace:
            if self.model._selected_ids:
                self.model.remove_blocks_by_id(list(self.model._selected_ids))
        elif key == Qt.Key_A and (event.modifiers() & Qt.ControlModifier):
            self.model._selected_ids = {b.id for b in self.model.blocks}
            self.selection_changed.emit(list(self.model._selected_ids))
            self.update()
        elif key == Qt.Key_D and (event.modifiers() & Qt.ControlModifier):
            # Ctrl+D 快速克隆选中项
            if self.model._selected_ids:
                new_ids = self.model.duplicate_blocks(list(self.model._selected_ids), offset_ms=50.0)
                self.model._selected_ids = set(new_ids)
                self.selection_changed.emit(new_ids)
        elif key == Qt.Key_M and (event.modifiers() & Qt.ControlModifier):
            # Ctrl+M 合并为组合键
            if len(self.model._selected_ids) >= 2:
                combo = self.model.merge_button_blocks(list(self.model._selected_ids))
                if combo:
                    self.model._selected_ids = {combo.id}
                    self.selection_changed.emit([combo.id])
        elif key in (Qt.Key_Left, Qt.Key_Right):
            # 方向键微调时间
            step = 100.0 if (event.modifiers() & Qt.ShiftModifier) else FRAME_MS
            delta = step if key == Qt.Key_Right else -step
            if self.model._selected_ids:
                self.model.move_blocks(list(self.model._selected_ids), delta)
        else:
            super().keyPressEvent(event)

    # ================= 右键菜单 =================

    def _show_context_menu(self, global_pos, canvas_pos):
        menu = QMenu(self)
        hit = self.get_block_at(canvas_pos)

        if hit:
            block, _ = hit
            if block.id not in self.model._selected_ids:
                self.model._selected_ids = {block.id}
                self.selection_changed.emit([block.id])
                self.update()

            act_edit = menu.addAction("✏️ 编辑动作属性 (Edit)...")
            act_dup = menu.addAction("📑 复制/克隆动作 (Ctrl+D)")
            menu.addSeparator()

            if block.action_type == 'button':
                act_change_btn = menu.addMenu("🔄 切换按键为...")
                for b_name in BUTTON_NAMES:
                    act_b = act_change_btn.addAction(BUTTON_LABELS.get(b_name, b_name))
                    act_b.triggered.connect(lambda chk=False, bn=b_name: self._change_block_key(block.id, bn))

            if len(self.model._selected_ids) >= 2:
                act_merge = menu.addAction("🔗 合并为组合键 (Ctrl+M)")
                act_merge.triggered.connect(lambda: self.model.merge_button_blocks(list(self.model._selected_ids)))

            act_split = menu.addAction("✂️ 在当前游标处切分 (Split)")
            act_del = menu.addAction("🗑️ 删除选中动作 (Del)")
            menu.addSeparator()
            act_align_fps = menu.addAction("📐 对齐到 60 帧 (Quantize)")

            act_edit.triggered.connect(lambda: self.block_double_clicked.emit(block.id))
            act_dup.triggered.connect(lambda: self.model.duplicate_blocks(list(self.model._selected_ids)))
            act_del.triggered.connect(lambda: self.model.remove_blocks_by_id(list(self.model._selected_ids)))
            act_align_fps.triggered.connect(lambda: self.model.quantize_to_fps(60))
            act_split.triggered.connect(lambda: self._split_block_at_playhead(block.id))

        else:
            # 点击空白处的菜单
            act_add_btn = menu.addAction("➕ 在此插入按键动作")
            act_add_stick = menu.addAction("🕹️ 在此插入摇杆推杆动作")
            menu.addSeparator()
            act_align_all = menu.addAction("📐 全局对齐到 60 帧 (Quantize All)")
            act_sel_all = menu.addAction("🔍 全选所有动作 (Ctrl+A)")

            click_ms = self.snap_time(self.x_to_ms(canvas_pos.x()))
            track_idx = self.get_track_index_at_y(canvas_pos.y())
            cat_id = self.tracks[track_idx]['id'] if 0 <= track_idx < len(self.tracks) else 'abxy'

            act_add_btn.triggered.connect(lambda: self._quick_add_button(click_ms, cat_id))
            act_add_stick.triggered.connect(lambda: self._quick_add_stick(click_ms))
            act_align_all.triggered.connect(lambda: self.model.quantize_to_fps(60))
            act_sel_all.triggered.connect(lambda: self._select_all())

        menu.exec(global_pos)

    def _change_block_key(self, block_id: int, new_key: str):
        self.model.update_block(block_id, name=new_key)

    def _split_block_at_playhead(self, block_id: int):
        b = self.model.get_block_by_id(block_id)
        if not b or not (b.start_ms < self.playhead_ms < b.end_ms):
            return
        split_t = self.playhead_ms
        dur1 = split_t - b.start_ms
        dur2 = b.end_ms - split_t
        b.duration_ms = dur1
        b2 = b.clone()
        b2.start_ms = split_t
        b2.duration_ms = dur2
        self.model.add_block(b2)

    def _quick_add_button(self, start_ms: float, cat_id: str):
        default_key = 'a'
        for t in self.tracks:
            if t['id'] == cat_id and t['buttons']:
                default_key = t['buttons'][0]
                break
        nb = ActionBlock(action_type='button', name=default_key, start_ms=start_ms, duration_ms=DEFAULT_BUTTON_PRESS_MS)
        self.model.add_block(nb)
        self.model._selected_ids = {nb.id}
        self.selection_changed.emit([nb.id])

    def _quick_add_stick(self, start_ms: float):
        nb = ActionBlock(action_type='stick', stick_side='left', h=0.0, v=1.0, start_ms=start_ms, duration_ms=DEFAULT_STICK_DURATION_MS)
        self.model.add_block(nb)
        self.model._selected_ids = {nb.id}
        self.selection_changed.emit([nb.id])

    def _select_all(self):
        self.model._selected_ids = {b.id for b in self.model.blocks}
        self.selection_changed.emit(list(self.model._selected_ids))
        self.update()


class TimelineWidget(QWidget):
    """
    带集成水平滚动条的时间轴完整容器
    自动适配窗口大小，绝不拉爆父级主窗口
    """
    playhead_moved = Signal(float)
    selection_changed = Signal(list)
    block_double_clicked = Signal(int)

    def __init__(self, model: MacroModel, parent=None):
        super().__init__(parent)
        self.model = model

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # 核心画布
        self.canvas = TimelineCanvas(model, self)
        self.canvas.scroll_parent = self
        layout.addWidget(self.canvas, 1)

        # 水平滚动条
        self.h_scrollbar = QScrollBar(Qt.Horizontal)
        self.h_scrollbar.valueChanged.connect(self._on_scrollbar_changed)
        layout.addWidget(self.h_scrollbar)

        # 信号转发
        self.canvas.playhead_moved.connect(self.playhead_moved)
        self.canvas.selection_changed.connect(self.selection_changed)
        self.canvas.block_double_clicked.connect(self.block_double_clicked)

        self.update_scrollbar()

    def update_scrollbar(self):
        total_ms = self.model.get_total_duration_ms()
        total_w = (total_ms / 1000.0) * self.canvas.px_per_sec + 200
        vis_w = max(100, self.canvas.width() - self.canvas.header_width)
        max_val = max(0, int(total_w - vis_w))
        self.h_scrollbar.blockSignals(True)
        self.h_scrollbar.setRange(0, max_val)
        self.h_scrollbar.setPageStep(int(vis_w))
        self.h_scrollbar.setValue(int(self.canvas.scroll_x))
        self.h_scrollbar.blockSignals(False)

    def _on_scrollbar_changed(self, value):
        self.canvas.scroll_x = float(value)
        self.canvas.update()

    # 属性与方法透传给 canvas
    @property
    def playhead_ms(self):
        return self.canvas.playhead_ms

    @playhead_ms.setter
    def playhead_ms(self, val):
        self.canvas.playhead_ms = val

    @property
    def snap_to_grid(self):
        return self.canvas.snap_to_grid

    @snap_to_grid.setter
    def snap_to_grid(self, val):
        self.canvas.snap_to_grid = val

    def snap_time(self, ms: float) -> float:
        return self.canvas.snap_time(ms)

    def set_playhead(self, val: float, auto_scroll: bool = True):
        self.canvas.set_playhead(val, auto_scroll=auto_scroll)

    def set_zoom(self, val):
        self.canvas.set_zoom(val)
        self.update_scrollbar()

    def zoom_fit(self):
        self.canvas.zoom_fit()
        self.update_scrollbar()

    def update_canvas(self):
        self.canvas.update_canvas()

    def update(self):
        self.canvas.update()
        super().update()

    def __getattr__(self, name):
        if 'canvas' in self.__dict__ and hasattr(self.canvas, name):
            return getattr(self.canvas, name)
        raise AttributeError(f"'{type(self).__name__}' object has no attribute '{name}'")

