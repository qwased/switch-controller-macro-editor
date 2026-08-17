# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Core Model & Algorithms
"""

import json
import math
import copy
from typing import List, Dict, Any, Optional, Tuple
from PySide6.QtCore import QObject, Signal

from .config import (
    BUTTON_NAMES, BUTTON_LABELS, BUTTON_SHORT_LABELS,
    DEFAULT_BUTTON_PRESS_MS, DEFAULT_BUTTON_GAP_MS,
    DEFAULT_STICK_DURATION_MS, FRAME_MS
)


class ActionBlock:
    """
    高层动作块数据结构
    统一表示按键按下/组合键，或摇杆推杆/保持动作。
    """
    _next_id = 1

    def __init__(self,
                 action_type: str = 'button',  # 'button' | 'stick'
                 name: str = 'a',
                 start_ms: float = 0.0,
                 duration_ms: float = DEFAULT_BUTTON_PRESS_MS,
                 gap_ms: float = 0.0,
                 stick_side: str = 'left',  # 'left' | 'right'
                 h: float = 0.0,
                 v: float = 0.0,
                 keyframes: Optional[List[Dict[str, float]]] = None,
                 comment: str = "",
                 block_id: Optional[int] = None):
        if block_id is None:
            self.id = ActionBlock._next_id
            ActionBlock._next_id += 1
        else:
            self.id = block_id
            if block_id >= ActionBlock._next_id:
                ActionBlock._next_id = block_id + 1

        self.action_type = action_type  # 'button' or 'stick'
        self.name = name  # 按键名，如 'a', 'zr', 'a+b' 或摇杆 'left', 'right'
        self.start_ms = max(0.0, float(start_ms))
        self.duration_ms = max(FRAME_MS, float(duration_ms))
        self.gap_ms = max(0.0, float(gap_ms))
        self.stick_side = stick_side  # 'left' or 'right'
        self.h = max(-1.0, min(1.0, float(h)))
        self.v = max(-1.0, min(1.0, float(v)))
        self.keyframes = keyframes or []  # 摇杆连续轨迹关键帧 [{"rel_t": ms, "h": float, "v": float}]
        self.comment = comment or ""

    @property
    def end_ms(self) -> float:
        return self.start_ms + self.duration_ms

    @property
    def total_span_ms(self) -> float:
        return self.duration_ms + self.gap_ms

    def get_track_category(self) -> str:
        """获取所属轨道分类"""
        if self.action_type == 'stick':
            return 'l_stick_dir' if self.stick_side == 'left' else 'r_stick_dir'
        
        # 按键分类
        primary_btn = self.name.split('+')[0] if '+' in self.name else self.name
        if primary_btn in ('a', 'b', 'x', 'y'):
            return 'abxy'
        elif primary_btn in ('l', 'r', 'zl', 'zr'):
            return 'shoulders'
        elif primary_btn in ('up', 'down', 'left', 'right'):
            return 'dpad'
        elif primary_btn in ('l_stick', 'r_stick'):
            return 'l_stick_dir' if primary_btn == 'l_stick' else 'r_stick_dir'
        else:
            return 'system'

    def get_display_title(self) -> str:
        """获取界面显示的简明标题"""
        if self.action_type == 'button':
            if '+' in self.name:
                parts = [BUTTON_SHORT_LABELS.get(p, p) for p in self.name.split('+')]
                return "+".join(parts)
            return BUTTON_SHORT_LABELS.get(self.name, self.name)
        else:
            side_str = "左摇杆" if self.stick_side == 'left' else "右摇杆"
            angle = self.get_stick_angle()
            power = int(self.get_stick_magnitude() * 100)
            return f"{side_str} {power}%"

    def get_display_desc(self) -> str:
        """获取界面显示的详情说明"""
        if self.action_type == 'button':
            return f"按住 {(self.duration_ms/1000.0):.2f}s"
        else:
            angle = self.get_stick_angle()
            return f"({self.h:+.2f}, {self.v:+.2f}) {angle:.0f}°"

    def get_stick_angle(self) -> float:
        """计算摇杆角度 (0~360度，0/360为正上，90为正右，180为正下，270为正左)"""
        if abs(self.h) < 0.001 and abs(self.v) < 0.001:
            return 0.0
        # math.atan2(h, v) -> 0 is up, pi/2 is right, pi is down, -pi/2 is left
        rad = math.atan2(self.h, self.v)
        deg = math.degrees(rad)
        if deg < 0:
            deg += 360.0
        return deg

    def get_stick_magnitude(self) -> float:
        """计算摇杆推杆力度 (0.0 ~ 1.0)"""
        return min(1.0, math.sqrt(self.h * self.h + self.v * self.v))

    def clone(self) -> 'ActionBlock':
        """深拷贝当前动作块（生成新ID）"""
        nb = ActionBlock(
            action_type=self.action_type,
            name=self.name,
            start_ms=self.start_ms,
            duration_ms=self.duration_ms,
            gap_ms=self.gap_ms,
            stick_side=self.stick_side,
            h=self.h,
            v=self.v,
            keyframes=copy.deepcopy(self.keyframes),
            comment=self.comment
        )
        return nb

    def to_raw_events(self) -> List[Dict[str, Any]]:
        """将高层动作块展开为底层标准 JSON 事件"""
        events = []
        t_start = round(self.start_ms, 2)
        t_end = round(self.end_ms, 2)

        if self.action_type == 'button':
            btn_names = self.name.split('+')
            for b in btn_names:
                b = b.strip()
                if b in BUTTON_NAMES:
                    events.append({'t': t_start, 'ev': {'type': 'button', 'name': b, 'pressed': True}})
            for b in btn_names:
                b = b.strip()
                if b in BUTTON_NAMES:
                    events.append({'t': t_end, 'ev': {'type': 'button', 'name': b, 'pressed': False}})
        elif self.action_type == 'stick':
            side = self.stick_side
            if self.keyframes and len(self.keyframes) > 0:
                for kf in self.keyframes:
                    t_kf = round(self.start_ms + kf.get('rel_t', 0.0), 2)
                    events.append({
                        't': t_kf,
                        'ev': {
                            'type': 'stick',
                            'stick': side,
                            'h': round(float(kf.get('h', 0.0)), 4),
                            'v': round(float(kf.get('v', 0.0)), 4)
                        }
                    })
            else:
                events.append({
                    't': t_start,
                    'ev': {
                        'type': 'stick',
                        'stick': side,
                        'h': round(self.h, 4),
                        'v': round(self.v, 4)
                    }
                })
            # 结束时发送回中事件
            if abs(self.h) > 0.005 or abs(self.v) > 0.005:
                events.append({
                    't': t_end,
                    'ev': {'type': 'stick', 'stick': side, 'h': 0.0, 'v': 0.0}
                })

        return events


class MacroModel(QObject):
    """
    宏核心数据模型
    维护 ActionBlock 列表，处理高低层转换、批量操作、帧量化、时间缩放及回放模拟计算。
    """
    # Qt 信号通知视图更新
    macro_changed = Signal()
    block_selected = Signal(list)  # [block_ids]
    playback_tick = Signal(float)  # 当前回放时间戳 (ms)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.blocks: List[ActionBlock] = []
        self.filename: str = ""
        self.is_modified: bool = False
        self._undo_stack: List[List[ActionBlock]] = []
        self._redo_stack: List[List[ActionBlock]] = []
        self._selected_ids: set = set()

    def set_modified(self, modified: bool = True):
        self.is_modified = modified

    def _push_undo(self):
        """记录撤销快照"""
        snapshot = [b.clone() for b in self.blocks]
        # 保留原ID
        for orig, snap in zip(self.blocks, snapshot):
            snap.id = orig.id
        self._undo_stack.append(snapshot)
        if len(self._undo_stack) > 50:
            self._undo_stack.pop(0)
        self._redo_stack.clear()
        self.set_modified(True)

    def can_undo(self) -> bool:
        return len(self._undo_stack) > 0

    def can_redo(self) -> bool:
        return len(self._redo_stack) > 0

    def undo(self):
        if not self.can_undo():
            return
        # 保存当前状态到 redo
        current = [b.clone() for b in self.blocks]
        for orig, snap in zip(self.blocks, current):
            snap.id = orig.id
        self._redo_stack.append(current)

        self.blocks = self._undo_stack.pop()
        self.macro_changed.emit()

    def redo(self):
        if not self.can_redo():
            return
        current = [b.clone() for b in self.blocks]
        for orig, snap in zip(self.blocks, current):
            snap.id = orig.id
        self._undo_stack.append(current)

        self.blocks = self._redo_stack.pop()
        self.macro_changed.emit()

    def clear(self):
        self._push_undo()
        self.blocks.clear()
        self._selected_ids.clear()
        self.macro_changed.emit()

    def get_block_by_id(self, block_id: int) -> Optional[ActionBlock]:
        for b in self.blocks:
            if b.id == block_id:
                return b
        return None

    def get_total_duration_ms(self) -> float:
        """获取宏总时长（毫秒）"""
        if not self.blocks:
            return 0.0
        return max(b.end_ms for b in self.blocks)

    def sort_blocks(self):
        """按起始时间升序排序"""
        self.blocks.sort(key=lambda b: (b.start_ms, b.id))

    def add_block(self, block: ActionBlock, push_undo: bool = True):
        """添加单个动作块"""
        if push_undo:
            self._push_undo()
        self.blocks.append(block)
        self.sort_blocks()
        self.macro_changed.emit()

    def add_blocks(self, new_blocks: List[ActionBlock], push_undo: bool = True):
        """批量添加动作块"""
        if not new_blocks:
            return
        if push_undo:
            self._push_undo()
        self.blocks.extend(new_blocks)
        self.sort_blocks()
        self.macro_changed.emit()

    def remove_blocks_by_id(self, block_ids: List[int], push_undo: bool = True):
        """按 ID 删除动作块"""
        if not block_ids:
            return
        if push_undo:
            self._push_undo()
        target_set = set(block_ids)
        self.blocks = [b for b in self.blocks if b.id not in target_set]
        self._selected_ids -= target_set
        self.macro_changed.emit()

    def update_block(self, block_id: int, push_undo: bool = True, **kwargs):
        """更新动作块属性"""
        b = self.get_block_by_id(block_id)
        if not b:
            return
        if push_undo:
            self._push_undo()
        for k, v in kwargs.items():
            if hasattr(b, k):
                setattr(b, k, v)
        self.sort_blocks()
        self.macro_changed.emit()

    def move_blocks(self, block_ids: List[int], delta_ms: float, push_undo: bool = True):
        """平移选中的动作块"""
        if not block_ids or abs(delta_ms) < 0.001:
            return
        if push_undo:
            self._push_undo()
        for b_id in block_ids:
            b = self.get_block_by_id(b_id)
            if b:
                b.start_ms = max(0.0, b.start_ms + delta_ms)
        self.sort_blocks()
        self.macro_changed.emit()

    def duplicate_blocks(self, block_ids: List[int], offset_ms: float = 100.0) -> List[int]:
        """复制选中的动作块"""
        if not block_ids:
            return []
        self._push_undo()
        new_ids = []
        new_blocks = []
        for b_id in block_ids:
            b = self.get_block_by_id(b_id)
            if b:
                nb = b.clone()
                nb.start_ms += offset_ms
                new_blocks.append(nb)
                new_ids.append(nb.id)
        self.blocks.extend(new_blocks)
        self.sort_blocks()
        self.macro_changed.emit()
        return new_ids

    def merge_button_blocks(self, block_ids: List[int]) -> Optional[ActionBlock]:
        """将选中的多个按键块合并为一个组合键块 (如 A + ZR)"""
        target_blocks = [self.get_block_by_id(bid) for bid in block_ids if self.get_block_by_id(bid)]
        target_blocks = [b for b in target_blocks if b and b.action_type == 'button']
        if len(target_blocks) < 2:
            return None

        self._push_undo()
        # 收集所有按键名称
        all_keys = []
        for b in target_blocks:
            for k in b.name.split('+'):
                k = k.strip()
                if k and k not in all_keys:
                    all_keys.append(k)

        combo_name = "+".join(all_keys)
        min_start = min(b.start_ms for b in target_blocks)
        max_end = max(b.end_ms for b in target_blocks)
        duration = max(FRAME_MS, max_end - min_start)

        combo_block = ActionBlock(
            action_type='button',
            name=combo_name,
            start_ms=min_start,
            duration_ms=duration
        )

        # 移除原按键块
        del_ids = [b.id for b in target_blocks]
        self.blocks = [b for b in self.blocks if b.id not in del_ids]
        self.blocks.append(combo_block)
        self.sort_blocks()
        self.macro_changed.emit()
        return combo_block

    # ================= 导入与导出 =================

    def load_from_raw_events(self, events: List[Dict[str, Any]]):
        """
        从标准原始事件流解析导入为 ActionBlock 列表
        支持自动识别毫秒/秒格式，智能按键配对，摇杆运动聚合。
        """
        self._push_undo()
        self.blocks.clear()
        if not events or not isinstance(events, list):
            self.macro_changed.emit()
            return

        # 判断时间单位 (毫秒 vs 秒)
        first_t = float(events[0].get('t', 0.0))
        max_t = max(float(e.get('t', 0.0)) for e in events)
        is_seconds = (max_t < 300.0 and first_t < 10.0 and any('.' in str(e.get('t', '')) for e in events))
        time_factor = 1000.0 if is_seconds else 1.0

        # 按键事件智能配对 (Press -> Release)
        active_presses: Dict[str, Tuple[float, Dict]] = {}
        new_blocks: List[ActionBlock] = []

        # 摇杆状态跟踪
        last_stick_state = {
            'left': {'h': 0.0, 'v': 0.0, 't_start': 0.0, 'active': False, 'kfs': []},
            'right': {'h': 0.0, 'v': 0.0, 't_start': 0.0, 'active': False, 'kfs': []}
        }

        # 先按时间排序原始事件
        sorted_events = sorted(events, key=lambda x: float(x.get('t', 0.0)))
        t0 = float(sorted_events[0].get('t', 0.0)) * time_factor if sorted_events else 0.0

        for item in sorted_events:
            t_raw = float(item.get('t', 0.0)) * time_factor - t0
            t_cur = max(0.0, t_raw)
            ev = item.get('ev', {})
            ev_type = ev.get('type')

            if ev_type == 'button':
                btn_name = str(ev.get('name', '')).lower()
                pressed = bool(ev.get('pressed', False))
                if pressed:
                    # 如果之前有未释放的同名按键，先结算之前的
                    if btn_name in active_presses:
                        prev_t, _ = active_presses[btn_name]
                        dur = max(FRAME_MS, t_cur - prev_t)
                        new_blocks.append(ActionBlock(
                            action_type='button',
                            name=btn_name,
                            start_ms=prev_t,
                            duration_ms=dur
                        ))
                    active_presses[btn_name] = (t_cur, ev)
                else:
                    if btn_name in active_presses:
                        prev_t, _ = active_presses.pop(btn_name)
                        dur = max(FRAME_MS, t_cur - prev_t)
                        new_blocks.append(ActionBlock(
                            action_type='button',
                            name=btn_name,
                            start_ms=prev_t,
                            duration_ms=dur
                        ))
                    else:
                        # 只有单独的 release 事件，补全一个微短按键
                        new_blocks.append(ActionBlock(
                            action_type='button',
                            name=btn_name,
                            start_ms=max(0.0, t_cur - DEFAULT_BUTTON_PRESS_MS),
                            duration_ms=DEFAULT_BUTTON_PRESS_MS
                        ))

            elif ev_type == 'stick':
                side = str(ev.get('stick', 'left')).lower()
                if side not in last_stick_state:
                    side = 'left'
                h = float(ev.get('h', 0.0))
                v = float(ev.get('v', 0.0))
                st = last_stick_state[side]

                is_zero = (abs(h) < 0.005 and abs(v) < 0.005)

                if is_zero:
                    if st['active']:
                        # 结束当前摇杆动作段
                        dur = max(FRAME_MS, t_cur - st['t_start'])
                        new_blocks.append(ActionBlock(
                            action_type='stick',
                            stick_side=side,
                            h=st['h'],
                            v=st['v'],
                            start_ms=st['t_start'],
                            duration_ms=dur,
                            keyframes=st['kfs'] if len(st['kfs']) > 1 else []
                        ))
                        st['active'] = False
                        st['kfs'] = []
                else:
                    if not st['active']:
                        # 开始新的摇杆动作段
                        st['active'] = True
                        st['t_start'] = t_cur
                        st['h'] = h
                        st['v'] = v
                        st['kfs'] = [{'rel_t': 0.0, 'h': h, 'v': v}]
                    else:
                        # 连续摇杆移动中
                        st['h'] = h
                        st['v'] = v
                        st['kfs'].append({'rel_t': t_cur - st['t_start'], 'h': h, 'v': v})

        # 结算未闭合的按键与摇杆
        for btn_name, (prev_t, _) in active_presses.items():
            new_blocks.append(ActionBlock(
                action_type='button',
                name=btn_name,
                start_ms=prev_t,
                duration_ms=DEFAULT_BUTTON_PRESS_MS
            ))

        for side, st in last_stick_state.items():
            if st['active']:
                new_blocks.append(ActionBlock(
                    action_type='stick',
                    stick_side=side,
                    h=st['h'],
                    v=st['v'],
                    start_ms=st['t_start'],
                    duration_ms=DEFAULT_STICK_DURATION_MS,
                    keyframes=st['kfs'] if len(st['kfs']) > 1 else []
                ))

        self.blocks = new_blocks
        self.sort_blocks()
        self.macro_changed.emit()

    def load_from_json_file(self, filepath: str) -> bool:
        """从 JSON 文件加载宏"""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                data = json.load(f)
            self.load_from_raw_events(data)
            self.filename = filepath
            self.set_modified(False)
            return True
        except Exception as e:
            print(f"Error loading macro file: {e}")
            return False

    def load_from_json_str(self, json_str: str) -> bool:
        """从 JSON 字符串加载宏"""
        try:
            data = json.loads(json_str)
            self.load_from_raw_events(data)
            self.set_modified(True)
            return True
        except Exception as e:
            print(f"Error parsing JSON: {e}")
            return False

    def export_to_raw_events(self) -> List[Dict[str, Any]]:
        """将所有动作块编译导出为标准底层事件流 JSON"""
        raw_events = []
        for b in self.blocks:
            raw_events.extend(b.to_raw_events())

        # 按时间戳排序
        raw_events.sort(key=lambda x: (float(x.get('t', 0.0)), 0 if x.get('ev', {}).get('pressed', False) else 1))

        # 确保时间从 0 开始
        if raw_events:
            t0 = float(raw_events[0].get('t', 0.0))
            if t0 > 0:
                for e in raw_events:
                    e['t'] = round(float(e['t']) - t0, 1)

        return raw_events

    def export_to_json_str(self, indent: Optional[int] = None) -> str:
        """导出为 JSON 文本"""
        events = self.export_to_raw_events()
        return json.dumps(events, ensure_ascii=False, indent=indent)

    def save_to_file(self, filepath: str) -> bool:
        """保存宏到 JSON 文件"""
        try:
            content = self.export_to_json_str(indent=None)  # 与官方格式保持单行紧凑或美化
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(content)
            self.filename = filepath
            self.set_modified(False)
            return True
        except Exception as e:
            print(f"Error saving macro file: {e}")
            return False

    # ================= 实时模拟与状态查询 =================

    def get_controller_state_at(self, time_ms: float) -> Dict[str, Any]:
        """
        计算给定时间点上的手柄按键和摇杆实际状态（用于模拟器高亮与回放联动）
        返回: {'buttons': set(['a', 'zr']), 'left_stick': (h, v), 'right_stick': (h, v)}
        """
        active_buttons = set()
        l_stick = (0.0, 0.0)
        r_stick = (0.0, 0.0)

        for b in self.blocks:
            if b.start_ms <= time_ms <= b.end_ms:
                if b.action_type == 'button':
                    for k in b.name.split('+'):
                        k = k.strip()
                        if k in BUTTON_NAMES:
                            active_buttons.add(k)
                elif b.action_type == 'stick':
                    if b.keyframes and len(b.keyframes) > 1:
                        # 插值或寻找最近关键帧
                        rel = time_ms - b.start_ms
                        h, v = b.h, b.v
                        for kf in b.keyframes:
                            if kf.get('rel_t', 0.0) <= rel:
                                h, v = float(kf.get('h', 0.0)), float(kf.get('v', 0.0))
                        if b.stick_side == 'left':
                            l_stick = (h, v)
                        else:
                            r_stick = (h, v)
                    else:
                        if b.stick_side == 'left':
                            l_stick = (b.h, b.v)
                        else:
                            r_stick = (b.h, b.v)

        return {
            'buttons': active_buttons,
            'left_stick': l_stick,
            'right_stick': r_stick
        }

    # ================= 批处理与辅助算法 =================

    def quantize_to_fps(self, fps: float = 60.0):
        """
        将所有动作块的起始时间与持续时间对齐到帧率网格（默认 60 FPS，每帧 16.667ms）
        消除录制造成的微抖动与漂移。
        """
        if not self.blocks:
            return
        self._push_undo()
        grid_ms = 1000.0 / fps
        for b in self.blocks:
            b.start_ms = round(b.start_ms / grid_ms) * grid_ms
            b.duration_ms = max(grid_ms, round(b.duration_ms / grid_ms) * grid_ms)
        self.sort_blocks()
        self.macro_changed.emit()

    def scale_time(self, scale_factor: float, pivot_ms: float = 0.0):
        """
        宏时间整体倍速缩放（例如 0.8x 加速，1.2x 减速）
        """
        if not self.blocks or scale_factor <= 0:
            return
        self._push_undo()
        for b in self.blocks:
            rel_start = b.start_ms - pivot_ms
            b.start_ms = max(0.0, pivot_ms + rel_start * scale_factor)
            b.duration_ms = max(FRAME_MS, b.duration_ms * scale_factor)
        self.sort_blocks()
        self.macro_changed.emit()

    def shift_time(self, delta_ms: float, after_time_ms: float = 0.0):
        """
        时间平移与插入空隙：将指定时间之后的动作块整体向后或向前推移 delta_ms
        """
        if not self.blocks or abs(delta_ms) < 0.001:
            return
        self._push_undo()
        for b in self.blocks:
            if b.start_ms >= after_time_ms - 0.001:
                b.start_ms = max(0.0, b.start_ms + delta_ms)
        self.sort_blocks()
        self.macro_changed.emit()

    def batch_replace_button(self, old_name: str, new_name: str, block_ids: Optional[List[int]] = None):
        """
        批量替换按键名称（如全部将 'a' 改为 'b'，支持组合键内的成分替换）
        """
        if not old_name or not new_name:
            return
        self._push_undo()
        targets = [self.get_block_by_id(bid) for bid in block_ids] if block_ids else self.blocks
        for b in targets:
            if b and b.action_type == 'button':
                parts = b.name.split('+')
                new_parts = []
                for p in parts:
                    p = p.strip()
                    if p == old_name:
                        new_parts.append(new_name)
                    else:
                        new_parts.append(p)
                # 去重
                seen = set()
                uniq_parts = []
                for p in new_parts:
                    if p not in seen:
                        seen.add(p)
                        uniq_parts.append(p)
                b.name = "+".join(uniq_parts)
        self.macro_changed.emit()

    def compress_stick_noise(self, deadzone: float = 0.05):
        """
        摇杆智能降噪与平滑：过滤死区微小漂移，简化冗余轨迹
        """
        if not self.blocks:
            return
        self._push_undo()
        for b in self.blocks:
            if b.action_type == 'stick':
                if abs(b.h) < deadzone:
                    b.h = 0.0
                if abs(b.v) < deadzone:
                    b.v = 0.0
                if b.keyframes:
                    cleaned_kfs = []
                    last_h, last_v = None, None
                    for kf in b.keyframes:
                        kh = 0.0 if abs(kf['h']) < deadzone else kf['h']
                        kv = 0.0 if abs(kf['v']) < deadzone else kf['v']
                        if last_h is None or abs(kh - last_h) > 0.03 or abs(kv - last_v) > 0.03:
                            cleaned_kfs.append({'rel_t': kf['rel_t'], 'h': kh, 'v': kv})
                            last_h, last_v = kh, kv
                    b.keyframes = cleaned_kfs
        self.macro_changed.emit()

    def generate_turbo(self, button: str, count: int, press_ms: float, gap_ms: float, start_ms: float):
        """
        一键连点器序列生成（如连按 A 键 20 次）
        """
        if count <= 0 or not button:
            return
        self._push_undo()
        cur_t = max(0.0, start_ms)
        new_blocks = []
        for i in range(count):
            new_blocks.append(ActionBlock(
                action_type='button',
                name=button,
                start_ms=cur_t,
                duration_ms=press_ms
            ))
            cur_t += press_ms + gap_ms
        self.blocks.extend(new_blocks)
        self.sort_blocks()
        self.macro_changed.emit()

    def generate_loop(self, loops: int, loop_gap_ms: float = 0.0):
        """
        宏循环生成器：将当前整个宏重复 N 次
        """
        if loops <= 1 or not self.blocks:
            return
        self._push_undo()
        total_dur = self.get_total_duration_ms()
        base_blocks = [b.clone() for b in self.blocks]
        for loop_idx in range(1, loops):
            offset = loop_idx * (total_dur + loop_gap_ms)
            for b in base_blocks:
                nb = b.clone()
                nb.start_ms += offset
                self.blocks.append(nb)
        self.sort_blocks()
        self.macro_changed.emit()
