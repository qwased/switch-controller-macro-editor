# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Raw JSON Code Viewer & Editor
"""

import json
from PySide6.QtCore import Qt
from PySide6.QtGui import QFont, QColor
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPlainTextEdit,
    QPushButton, QLabel, QMessageBox, QApplication
)

from .model import MacroModel


class JsonView(QWidget):
    """
    底层 JSON 代码编辑器
    支持双向同步、语法验证、一键格式化、一键复制。
    """
    def __init__(self, model: MacroModel, parent=None):
        super().__init__(parent)
        self.model = model
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        # 顶部工具栏
        tool_row = QHBoxLayout()
        self.btn_sync_from_model = QPushButton("🔄 从宏刷新 JSON")
        self.btn_apply_to_model = QPushButton("📥 应用 JSON 到宏")
        self.btn_apply_to_model.setProperty("class", "btn-primary")
        self.btn_beautify = QPushButton("✨ 格式化 (Indent)")
        self.btn_compact = QPushButton("📦 单行紧凑 (Compact)")
        self.btn_copy = QPushButton("📋 复制全部")

        self.btn_sync_from_model.clicked.connect(self.sync_from_model)
        self.btn_apply_to_model.clicked.connect(self.apply_to_model)
        self.btn_beautify.clicked.connect(self.beautify_json)
        self.btn_compact.clicked.connect(self.compact_json)
        self.btn_copy.clicked.connect(self.copy_json)

        tool_row.addWidget(self.btn_sync_from_model)
        tool_row.addWidget(self.btn_apply_to_model)
        tool_row.addWidget(self.btn_beautify)
        tool_row.addWidget(self.btn_compact)
        tool_row.addWidget(self.btn_copy)
        tool_row.addStretch()

        layout.addLayout(tool_row)

        # 提示与状态
        self.lbl_status = QLabel("就绪 (可直接粘贴或修改外部已录制的 JSON 宏文件)")
        self.lbl_status.setStyleSheet("color: #94A3B8; font-size: 11px;")
        layout.addWidget(self.lbl_status)

        # 代码编辑器
        self.editor = QPlainTextEdit()
        font = QFont("Consolas", 10)
        self.editor.setFont(font)
        self.editor.setPlaceholderText('[{"t": 0, "ev": {"type": "button", "name": "a", "pressed": true}}, ...]')
        layout.addWidget(self.editor)

    def sync_from_model(self):
        """将宏模型中的数据编译为 JSON 填入代码框"""
        raw_events = self.model.export_to_raw_events()
        json_str = json.dumps(raw_events, ensure_ascii=False, indent=2)
        self.editor.setPlainText(json_str)
        self.lbl_status.setText(f"已同步：共 {len(raw_events)} 个事件")

    def apply_to_model(self):
        """解析当前代码框中的 JSON 并应用到宏模型"""
        text = self.editor.toPlainText().strip()
        if not text:
            QMessageBox.warning(self, "警告", "JSON 内容为空！")
            return
        try:
            data = json.loads(text)
            if not isinstance(data, list):
                raise ValueError("宏 JSON 根节点必须为事件列表数组 [ { ... }, ... ]")
            self.model.load_from_raw_events(data)
            self.lbl_status.setText(f"成功加载并解析：共 {len(self.model.blocks)} 个动作块")
            QMessageBox.information(self, "成功", f"成功解析应用了 {len(self.model.blocks)} 个动作块！")
        except Exception as e:
            self.lbl_status.setText(f"JSON 解析错误：{e}")
            QMessageBox.critical(self, "JSON 解析错误", f"解析失败：\n{e}")

    def beautify_json(self):
        text = self.editor.toPlainText().strip()
        if not text:
            return
        try:
            data = json.loads(text)
            self.editor.setPlainText(json.dumps(data, ensure_ascii=False, indent=2))
        except Exception as e:
            QMessageBox.warning(self, "格式错误", f"无法格式化无效的 JSON：\n{e}")

    def compact_json(self):
        text = self.editor.toPlainText().strip()
        if not text:
            return
        try:
            data = json.loads(text)
            self.editor.setPlainText(json.dumps(data, ensure_ascii=False))
        except Exception as e:
            QMessageBox.warning(self, "格式错误", f"无法压缩无效的 JSON：\n{e}")

    def copy_json(self):
        text = self.editor.toPlainText()
        if text:
            QApplication.clipboard().setText(text)
            self.lbl_status.setText("已复制到系统剪贴板！")
