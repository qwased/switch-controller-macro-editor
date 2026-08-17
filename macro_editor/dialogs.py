# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Utility & Generator Dialogs
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QFormLayout, QLabel,
    QPushButton, QSpinBox, QDoubleSpinBox, QComboBox, QLineEdit,
    QCheckBox, QRadioButton, QButtonGroup, QDialogButtonBox, QMessageBox
)

from .config import BUTTON_NAMES, BUTTON_LABELS
from .model import MacroModel, ActionBlock


class TurboGeneratorDialog(QDialog):
    """一键连点器生成对话框 (Rapid Fire Generator)"""
    def __init__(self, start_ms: float = 0.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚡ 连点器生成器 (Turbo / Rapid Fire)")
        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # 按键选择
        self.btn_combo = QComboBox()
        for b in BUTTON_NAMES:
            self.btn_combo.addItem(f"{BUTTON_LABELS.get(b, b)} ({b.upper()})", b)
        form.addRow("目标按键:", self.btn_combo)

        # 连点次数
        self.count_spin = QSpinBox()
        self.count_spin.setRange(1, 9999)
        self.count_spin.setValue(20)
        form.addRow("连点次数:", self.count_spin)

        # 按住时长 (ms)
        self.dur_spin = QDoubleSpinBox()
        self.dur_spin.setRange(10.0, 5000.0)
        self.dur_spin.setValue(100.0)
        self.dur_spin.setSuffix(" ms")
        form.addRow("每次按住时长:", self.dur_spin)

        # 间隔时长 (ms)
        self.gap_spin = QDoubleSpinBox()
        self.gap_spin.setRange(10.0, 5000.0)
        self.gap_spin.setValue(100.0)
        self.gap_spin.setSuffix(" ms")
        form.addRow("每次松开间隔:", self.gap_spin)

        # 开始时间 (ms)
        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(0.0, 999999.0)
        self.start_spin.setValue(start_ms)
        self.start_spin.setSuffix(" ms")
        form.addRow("序列起始时间:", self.start_spin)

        layout.addLayout(form)

        # 确定与取消按钮
        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def get_params(self):
        return {
            'button': self.btn_combo.currentData(),
            'count': self.count_spin.value(),
            'press_ms': self.dur_spin.value(),
            'gap_ms': self.gap_spin.value(),
            'start_ms': self.start_spin.value()
        }


class ScaleSpeedDialog(QDialog):
    """宏时间整体倍速缩放对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⏩ 宏速率缩放 / 时间伸缩")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.scale_spin = QDoubleSpinBox()
        self.scale_spin.setRange(0.1, 10.0)
        self.scale_spin.setValue(1.0)
        self.scale_spin.setSingleStep(0.1)
        self.scale_spin.setSuffix(" x")
        form.addRow("倍速比例 (如 0.8x加速, 1.2x减速):", self.scale_spin)

        # 快捷倍速按钮
        quick_row = QHBoxLayout()
        for preset in [0.5, 0.8, 1.25, 1.5, 2.0]:
            btn = QPushButton(f"{preset}x")
            btn.clicked.connect(lambda chk=False, p=preset: self.scale_spin.setValue(p))
            quick_row.addWidget(btn)
        form.addRow("常用预设:", quick_row)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def get_scale(self) -> float:
        return self.scale_spin.value()


class ShiftTimeDialog(QDialog):
    """时间平移与插入空隙对话框"""
    def __init__(self, current_playhead_ms: float = 0.0, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⏳ 插入空隙 / 时间平移")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.delta_spin = QDoubleSpinBox()
        self.delta_spin.setRange(-600.0, 600.0)
        self.delta_spin.setValue(1.0)
        self.delta_spin.setSingleStep(0.5)
        self.delta_spin.setSuffix(" 秒")
        form.addRow("平移/插入时长:", self.delta_spin)

        self.after_spin = QDoubleSpinBox()
        self.after_spin.setRange(0.0, 999999.0)
        self.after_spin.setValue(current_playhead_ms / 1000.0)
        self.after_spin.setSuffix(" 秒")
        form.addRow("作用起始时间点:", self.after_spin)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def get_params(self):
        return {
            'delta_ms': self.delta_spin.value() * 1000.0,
            'after_time_ms': self.after_spin.value() * 1000.0
        }


class BatchReplaceDialog(QDialog):
    """批量替换按键对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🔄 批量按键替换")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.src_combo = QComboBox()
        self.dst_combo = QComboBox()
        for b in BUTTON_NAMES:
            lbl = f"{BUTTON_LABELS.get(b, b)} ({b.upper()})"
            self.src_combo.addItem(lbl, b)
            self.dst_combo.addItem(lbl, b)

        form.addRow("源按键 (被替换):", self.src_combo)
        form.addRow("目标按键 (替换为):", self.dst_combo)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def get_replace_keys(self):
        return self.src_combo.currentData(), self.dst_combo.currentData()


class LoopGeneratorDialog(QDialog):
    """宏循环倍增对话框"""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🔁 宏循环生成器")
        self.setMinimumWidth(320)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.loop_spin = QSpinBox()
        self.loop_spin.setRange(2, 500)
        self.loop_spin.setValue(5)
        form.addRow("循环总次数:", self.loop_spin)

        self.gap_spin = QDoubleSpinBox()
        self.gap_spin.setRange(0.0, 60.0)
        self.gap_spin.setValue(1.0)
        self.gap_spin.setSuffix(" 秒")
        form.addRow("每轮循环间隔:", self.gap_spin)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def get_params(self):
        return {
            'loops': self.loop_spin.value(),
            'loop_gap_ms': self.gap_spin.value() * 1000.0
        }


class BlockPropertiesDialog(QDialog):
    """单个动作块属性详细编辑对话框"""
    def __init__(self, block: ActionBlock, parent=None):
        super().__init__(parent)
        self.block = block
        self.setWindowTitle(f"📝 编辑动作属性 (#{block.id})")
        self.setMinimumWidth(340)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        # 开始时间
        self.start_spin = QDoubleSpinBox()
        self.start_spin.setRange(0.0, 999999.0)
        self.start_spin.setValue(block.start_ms / 1000.0)
        self.start_spin.setDecimals(3)
        self.start_spin.setSuffix(" s")
        form.addRow("开始时间:", self.start_spin)

        # 持续时长
        self.dur_spin = QDoubleSpinBox()
        self.dur_spin.setRange(0.016, 999999.0)
        self.dur_spin.setValue(block.duration_ms / 1000.0)
        self.dur_spin.setDecimals(3)
        self.dur_spin.setSuffix(" s")
        form.addRow("按住/保持时长:", self.dur_spin)

        # 按键名称 / 摇杆
        if block.action_type == 'button':
            self.name_edit = QLineEdit(block.name)
            form.addRow("按键名 (支持 + 组合):", self.name_edit)
        else:
            self.h_spin = QDoubleSpinBox()
            self.h_spin.setRange(-1.0, 1.0)
            self.h_spin.setValue(block.h)
            self.h_spin.setSingleStep(0.05)
            form.addRow("摇杆水平 H (-1~1):", self.h_spin)

            self.v_spin = QDoubleSpinBox()
            self.v_spin.setRange(-1.0, 1.0)
            self.v_spin.setValue(block.v)
            self.v_spin.setSingleStep(0.05)
            form.addRow("摇杆垂直 V (-1~1):", self.v_spin)

        # 备注
        self.comment_edit = QLineEdit(block.comment)
        form.addRow("动作备注:", self.comment_edit)

        layout.addLayout(form)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

    def apply_to_block(self, model: MacroModel):
        kwargs = {
            'start_ms': self.start_spin.value() * 1000.0,
            'duration_ms': self.dur_spin.value() * 1000.0,
            'comment': self.comment_edit.text().strip()
        }
        if self.block.action_type == 'button':
            kwargs['name'] = self.name_edit.text().strip().lower()
        else:
            kwargs['h'] = self.h_spin.value()
            kwargs['v'] = self.v_spin.value()

        model.update_block(self.block.id, **kwargs)


class ServerConfigDialog(QDialog):
    """后端连接与端口配置对话框"""
    def __init__(self, current_host: str = "127.0.0.1", current_port: int = 24756, parent=None):
        super().__init__(parent)
        self.setWindowTitle("⚙️ 配置 WebUI 后端连接与端口")
        self.setMinimumWidth(360)

        layout = QVBoxLayout(self)
        form = QFormLayout()

        self.host_edit = QLineEdit(str(current_host))
        self.host_edit.setPlaceholderText("127.0.0.1 或 WSL IP (如 172.x.x.x)")
        form.addRow("后端 IP / 主机名:", self.host_edit)

        self.port_spin = QSpinBox()
        self.port_spin.setRange(1, 65535)
        self.port_spin.setValue(int(current_port))
        form.addRow("后端 WebSocket 端口:", self.port_spin)

        # 完整 URL 预览
        self.lbl_preview = QLabel()
        self.lbl_preview.setStyleSheet("color: #38BDF8; font-family: Consolas, monospace; font-weight: bold;")
        form.addRow("连接目标 URL:", self.lbl_preview)

        # 常用端口快捷预设
        preset_row = QHBoxLayout()
        for p_name, p_val in [("默认 (24756)", 24756), ("备用 (24757)", 24757), ("8080", 8080), ("8000", 8000)]:
            btn = QPushButton(p_name)
            btn.clicked.connect(lambda chk=False, pv=p_val: self.port_spin.setValue(pv))
            preset_row.addWidget(btn)
        form.addRow("常用端口预设:", preset_row)

        layout.addLayout(form)

        hint = QLabel("说明: 若 web_ui.py 修改了端口 (默认 24756)，在此处填入对应端口并点保存即可直连。")
        hint.setStyleSheet("color: #94A3B8; font-size: 11px;")
        hint.setWordWrap(True)
        layout.addWidget(hint)

        btn_box = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btn_box.button(QDialogButtonBox.Ok).setText("保存并连接")
        btn_box.button(QDialogButtonBox.Cancel).setText("取消")
        btn_box.accepted.connect(self.accept)
        btn_box.rejected.connect(self.reject)
        layout.addWidget(btn_box)

        self.host_edit.textChanged.connect(self._update_preview)
        self.port_spin.valueChanged.connect(self._update_preview)
        self._update_preview()

    def _update_preview(self):
        h = self.host_edit.text().strip() or "127.0.0.1"
        p = self.port_spin.value()
        self.lbl_preview.setText(f"ws://{h}:{p}/ws")

    def get_host_port(self):
        h = self.host_edit.text().strip() or "127.0.0.1"
        p = self.port_spin.value()
        return h, p
