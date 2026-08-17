# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Config & Constants
"""

APP_NAME = "Switch Controller Macro Editor"
APP_VERSION = "2.0.0"
APP_TITLE = "Nintendo Switch 宏编辑器 (可视化专业版)"

# Switch 控制器全部标准按键列表
BUTTON_NAMES = [
    'a', 'b', 'x', 'y',
    'l', 'r', 'zl', 'zr',
    'up', 'down', 'left', 'right',
    'plus', 'minus', 'home', 'capture',
    'l_stick', 'r_stick'
]

# 按键中文显示名称
BUTTON_LABELS = {
    'a': 'A 键',
    'b': 'B 键',
    'x': 'X 键',
    'y': 'Y 键',
    'l': 'L 肩键',
    'r': 'R 肩键',
    'zl': 'ZL 扳机',
    'zr': 'ZR 扳机',
    'up': '十字 ↑',
    'down': '十字 ↓',
    'left': '十字 ←',
    'right': '十字 →',
    'plus': '+ (Plus)',
    'minus': '− (Minus)',
    'home': 'Home 键',
    'capture': '截图/Capture',
    'l_stick': 'L3 (左摇杆下压)',
    'r_stick': 'R3 (右摇杆下压)'
}

# 简写标签
BUTTON_SHORT_LABELS = {
    'a': 'A',
    'b': 'B',
    'x': 'X',
    'y': 'Y',
    'l': 'L',
    'r': 'R',
    'zl': 'ZL',
    'zr': 'ZR',
    'up': '↑',
    'down': '↓',
    'left': '←',
    'right': '→',
    'plus': '+',
    'minus': '−',
    'home': 'Home',
    'capture': '📷',
    'l_stick': 'L3',
    'r_stick': 'R3'
}

# 轨道分类定义（用于时间轴多轨视图）
TRACK_CATEGORIES = [
    {
        'id': 'abxy',
        'name': '动作按键 (ABXY)',
        'buttons': ['a', 'b', 'x', 'y'],
        'color': '#3B82F6',  # 蓝色系
        'accent': '#60A5FA'
    },
    {
        'id': 'shoulders',
        'name': '肩键/扳机 (L/R/ZL/ZR)',
        'buttons': ['l', 'r', 'zl', 'zr'],
        'color': '#EC4899',  # 粉紫系
        'accent': '#F472B6'
    },
    {
        'id': 'dpad',
        'name': '方向十字键 (D-Pad)',
        'buttons': ['up', 'down', 'left', 'right'],
        'color': '#10B981',  # 绿色系
        'accent': '#34D399'
    },
    {
        'id': 'l_stick_dir',
        'name': '左摇杆 (移动/L3)',
        'buttons': ['l_stick'],
        'has_stick': 'left',
        'color': '#8B5CF6',  # 紫色系
        'accent': '#A78BFA'
    },
    {
        'id': 'r_stick_dir',
        'name': '右摇杆 (视角/R3)',
        'buttons': ['r_stick'],
        'has_stick': 'right',
        'color': '#F59E0B',  # 琥珀橙色
        'accent': '#FBBF24'
    },
    {
        'id': 'system',
        'name': '系统按键 (+/-/Home/截图)',
        'buttons': ['plus', 'minus', 'home', 'capture'],
        'color': '#6B7280',  # 灰色系
        'accent': '#9CA3AF'
    }
]

# 单个按键专属色彩
BUTTON_COLORS = {
    'a': '#EF4444',      # 红色
    'b': '#F59E0B',      # 黄色
    'x': '#3B82F6',      # 蓝色
    'y': '#10B981',      # 绿色
    'l': '#06B6D4',      # 青色
    'r': '#8B5CF6',      # 紫色
    'zl': '#0284C7',     # 深青
    'zr': '#7C3AED',     # 深紫
    'up': '#10B981',     # 绿
    'down': '#10B981',
    'left': '#10B981',
    'right': '#10B981',
    'plus': '#64748B',
    'minus': '#64748B',
    'home': '#0EA5E9',
    'capture': '#64748B',
    'l_stick': '#6366F1',
    'r_stick': '#F97316',
    'stick_left': '#8B5CF6',
    'stick_right': '#F59E0B'
}

# 默认时间参数（毫秒）
DEFAULT_BUTTON_PRESS_MS = 120    # 默认按键按下时长 (约7-8帧)
DEFAULT_BUTTON_GAP_MS = 100      # 默认按键后间隔
DEFAULT_STICK_DURATION_MS = 500  # 默认摇杆推杆时长
FRAME_MS = 16.6666666667         # 60 FPS 每帧时间（毫秒）

# 默认 WebSocket 后端配置
DEFAULT_WS_HOST = "127.0.0.1"
DEFAULT_WS_PORT = 24756
DEFAULT_WS_URL = f"ws://{DEFAULT_WS_HOST}:{DEFAULT_WS_PORT}/ws"
