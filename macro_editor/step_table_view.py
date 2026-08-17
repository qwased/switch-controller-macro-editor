# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Structured Step Table View
"""

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QHeaderView, QAbstractItemView, QLabel, QDoubleSpinBox,
    QComboBox, QMessageBox
)

from .config import BUTTON_LABELS, BUTTON_SHORT_LABELS, BUTTON_NAMES
from .model import MacroModel, ActionBlock


class StepTableView(QWidget):
    """
    结构化动作步骤表格视图
    支持多选、表格内直接编辑时间/持续/按键、上下移动、排序与批量操作。
    """
    step_selected = Signal(list)  # [block_ids]

    def __init__(self, model: MacroModel, parent=None):
        super().__init__(parent)
        self.model = model
        self._is_updating_table = False
        self.init_ui()

        self.model.macro_changed.connect(self.refresh_table)

    def init_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        # 顶部工具栏
        tool_row = QHBoxLayout()
        self.btn_add = QPushButton("➕ 添加步骤")
        self.btn_del = QPushButton("🗑️ 删除选中")
        self.btn_up = QPushButton("⬆️ 上移")
        self.btn_down = QPushButton("⬇️ 下移")
        self.btn_dup = QPushButton("📑 复制")
        self.btn_merge = QPushButton("🔗 合并组合键")
        self.btn_reflow = QPushButton("📐 紧凑重排时间")

        self.btn_add.clicked.connect(self._on_add_clicked)
        self.btn_del.clicked.connect(self._on_del_clicked)
        self.btn_up.clicked.connect(self._on_up_clicked)
        self.btn_down.clicked.connect(self._on_down_clicked)
        self.btn_dup.clicked.connect(self._on_dup_clicked)
        self.btn_merge.clicked.connect(self._on_merge_clicked)
        self.btn_reflow.clicked.connect(self._on_reflow_clicked)

        tool_row.addWidget(self.btn_add)
        tool_row.addWidget(self.btn_del)
        tool_row.addWidget(self.btn_up)
        tool_row.addWidget(self.btn_down)
        tool_row.addWidget(self.btn_dup)
        tool_row.addWidget(self.btn_merge)
        tool_row.addWidget(self.btn_reflow)
        tool_row.addStretch()

        layout.addLayout(tool_row)

        # 步骤表格
        self.table = QTableWidget()
        self.table.setColumnCount(8)
        self.table.setHorizontalHeaderLabels([
            "序号", "开始时间(s)", "类型", "按键/目标", "按住时长(s)", "结束时间(s)", "摇杆坐标/角度", "备注"
        ])
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setAlternatingRowColors(True)

        header = self.table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(1, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(2, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(3, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(4, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(5, QHeaderView.ResizeToContents)
        header.setSectionResizeMode(6, QHeaderView.Stretch)
        header.setSectionResizeMode(7, QHeaderView.Stretch)

        self.table.itemSelectionChanged.connect(self._on_table_selection_changed)
        self.table.itemChanged.connect(self._on_item_changed)
        layout.addWidget(self.table)

        self.refresh_table()

    def refresh_table(self):
        """重新填充表格数据"""
        self._is_updating_table = True
        self.table.setRowCount(len(self.model.blocks))

        for row, block in enumerate(self.model.blocks):
            # 序号
            item_id = QTableWidgetItem(f"#{block.id}")
            item_id.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            item_id.setData(Qt.UserRole, block.id)
            self.table.setItem(row, 0, item_id)

            # 开始时间 (s)
            item_start = QTableWidgetItem(f"{(block.start_ms/1000.0):.3f}")
            self.table.setItem(row, 1, item_start)

            # 类型
            kind_str = "按键" if block.action_type == 'button' else "摇杆"
            item_type = QTableWidgetItem(kind_str)
            item_type.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 2, item_type)

            # 按键/目标
            target_str = block.get_display_title()
            item_target = QTableWidgetItem(target_str)
            self.table.setItem(row, 3, item_target)

            # 按住时长 (s)
            item_dur = QTableWidgetItem(f"{(block.duration_ms/1000.0):.3f}")
            self.table.setItem(row, 4, item_dur)

            # 结束时间 (s)
            item_end = QTableWidgetItem(f"{(block.end_ms/1000.0):.3f}")
            item_end.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 5, item_end)

            # 摇杆参数
            item_stick = QTableWidgetItem(block.get_display_desc() if block.action_type == 'stick' else "-")
            if block.action_type != 'stick':
                item_stick.setFlags(Qt.ItemIsEnabled | Qt.ItemIsSelectable)
            self.table.setItem(row, 6, item_stick)

            # 备注
            item_comment = QTableWidgetItem(block.comment)
            self.table.setItem(row, 7, item_comment)

        # 恢复选中状态
        for row in range(self.table.rowCount()):
            item_id = self.table.item(row, 0)
            if item_id and item_id.data(Qt.UserRole) in self.model._selected_ids:
                self.table.selectRow(row)

        self._is_updating_table = False

    def _on_table_selection_changed(self):
        if self._is_updating_table:
            return
        selected_ids = []
        for index in self.table.selectedIndexes():
            if index.column() == 0:
                item = self.table.item(index.row(), 0)
                if item:
                    bid = item.data(Qt.UserRole)
                    if bid:
                        selected_ids.append(bid)
        self.model._selected_ids = set(selected_ids)
        self.step_selected.emit(selected_ids)

    def _on_item_changed(self, item: QTableWidgetItem):
        if self._is_updating_table:
            return
        row = item.row()
        col = item.column()
        id_item = self.table.item(row, 0)
        if not id_item:
            return
        bid = id_item.data(Qt.UserRole)
        block = self.model.get_block_by_id(bid)
        if not block:
            return

        try:
            val_text = item.text().strip()
            if col == 1:  # 开始时间
                new_start = float(val_text) * 1000.0
                self.model.update_block(bid, start_ms=max(0.0, new_start))
            elif col == 3:  # 按键名称
                if block.action_type == 'button':
                    self.model.update_block(bid, name=val_text.lower())
            elif col == 4:  # 持续时长
                new_dur = float(val_text) * 1000.0
                self.model.update_block(bid, duration_ms=max(16.0, new_dur))
            elif col == 7:  # 备注
                self.model.update_block(bid, comment=val_text)
        except Exception as e:
            print(f"Edit item error: {e}")

    def _on_add_clicked(self):
        nb = ActionBlock(action_type='button', name='a', start_ms=self.model.get_total_duration_ms(), duration_ms=120.0)
        self.model.add_block(nb)

    def _on_del_clicked(self):
        if self.model._selected_ids:
            self.model.remove_blocks_by_id(list(self.model._selected_ids))

    def _on_up_clicked(self):
        """上移选中的行（与前一行交换时间位置）"""
        sel_ids = list(self.model._selected_ids)
        if not sel_ids:
            return
        for bid in sel_ids:
            idx = next((i for i, b in enumerate(self.model.blocks) if b.id == bid), -1)
            if idx > 0:
                prev_b = self.model.blocks[idx - 1]
                cur_b = self.model.blocks[idx]
                # 交换时间
                tmp_start = cur_b.start_ms
                cur_b.start_ms = prev_b.start_ms
                prev_b.start_ms = tmp_start
        self.model.sort_blocks()
        self.model.macro_changed.emit()

    def _on_down_clicked(self):
        """下移选中的行（与后一行交换时间位置）"""
        sel_ids = list(self.model._selected_ids)
        if not sel_ids:
            return
        for bid in reversed(sel_ids):
            idx = next((i for i, b in enumerate(self.model.blocks) if b.id == bid), -1)
            if 0 <= idx < len(self.model.blocks) - 1:
                next_b = self.model.blocks[idx + 1]
                cur_b = self.model.blocks[idx]
                # 交换时间
                tmp_start = cur_b.start_ms
                cur_b.start_ms = next_b.start_ms
                next_b.start_ms = tmp_start
        self.model.sort_blocks()
        self.model.macro_changed.emit()

    def _on_dup_clicked(self):
        if self.model._selected_ids:
            self.model.duplicate_blocks(list(self.model._selected_ids), offset_ms=50.0)

    def _on_merge_clicked(self):
        if len(self.model._selected_ids) >= 2:
            self.model.merge_button_blocks(list(self.model._selected_ids))

    def _on_reflow_clicked(self):
        """按顺序紧凑重排所有动作的时间（前一个动作结束后紧接着下一个动作）"""
        if not self.model.blocks:
            return
        self.model._push_undo()
        cur_t = 0.0
        for b in self.model.blocks:
            b.start_ms = cur_t
            cur_t += b.duration_ms + 100.0  # 默认紧凑间隔 100ms
        self.model.sort_blocks()
        self.model.macro_changed.emit()
