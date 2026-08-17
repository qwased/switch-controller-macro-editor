# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Standalone Desktop Application (PySide6)
Nintendo Switch 独立可视化宏编辑器 - 主程序入口
"""

import sys
import os
import time
from PySide6.QtCore import Qt, QTimer, QSize, QUrl, QSettings
from PySide6.QtGui import QIcon, QKeySequence, QDesktopServices, QAction, QCursor
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QTabWidget, QToolBar, QStatusBar, QLabel, QPushButton,
    QSlider, QComboBox, QCheckBox, QFileDialog, QMessageBox,
    QSplitter, QDockWidget, QInputDialog
)

from macro_editor.config import (
    APP_NAME, APP_VERSION, APP_TITLE, BUTTON_NAMES, BUTTON_LABELS,
    DEFAULT_BUTTON_PRESS_MS, DEFAULT_STICK_DURATION_MS, FRAME_MS,
    DEFAULT_WS_HOST, DEFAULT_WS_PORT, DEFAULT_WS_URL
)
from macro_editor.model import MacroModel, ActionBlock
from macro_editor.styles import DARK_THEME_QSS
from macro_editor.timeline_view import TimelineWidget, TimelineCanvas
from macro_editor.controller_view import GamepadPanel
from macro_editor.step_table_view import StepTableView
from macro_editor.json_view import JsonView
from macro_editor.dialogs import (
    TurboGeneratorDialog, ScaleSpeedDialog, ShiftTimeDialog,
    BatchReplaceDialog, LoopGeneratorDialog, BlockPropertiesDialog,
    ServerConfigDialog
)
from macro_editor.switch_link import SwitchLinkClient


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(f"{APP_TITLE} v{APP_VERSION}")
        self.resize(1020, 620)
        self.setAcceptDrops(True)

        # 加载持久化配置 (后端 IP 和 端口)
        self.settings = QSettings("SwitchMacroEditor", "Config")
        self.server_host = str(self.settings.value("server_host", DEFAULT_WS_HOST))
        self.server_port = int(self.settings.value("server_port", DEFAULT_WS_PORT))

        # 核心数据模型与硬件连接客户端
        self.model = MacroModel(self)
        self.switch_client = SwitchLinkClient(self.server_host, self.server_port, self)

        # 本地模拟器播放引擎
        self.is_playing = False
        self.playback_speed = 1.0
        self.playback_loop = False
        self.play_start_time = 0.0
        self.play_start_ms = 0.0
        self.play_timer = QTimer(self)
        self.play_timer.setInterval(16)  # 60 FPS 刷新率
        self.play_timer.timeout.connect(self._on_playback_frame)

        # 初始化界面
        self.init_ui()
        self.init_menus()
        self.init_toolbar()
        self.init_statusbar()
        self.init_signals()

        # 自动尝试连接 WebSocket 后端 (静默)
        self.switch_client.connect_server(self.server_host, self.server_port)

        # 初始刷新
        self._update_title()
        self._update_status_info()

    def init_ui(self):
        # 主分割窗口
        splitter = QSplitter(Qt.Horizontal, self)
        splitter.setHandleWidth(4)

        # 左侧手柄与罗盘控制板
        self.gamepad_panel = GamepadPanel(self)
        self.gamepad_panel.setMinimumWidth(260)
        self.gamepad_panel.setMaximumWidth(320)
        splitter.addWidget(self.gamepad_panel)

        # 右侧核心多标签页
        self.tab_widget = QTabWidget(self)

        # Tab 1: 多轨时间轴画布 (带集成独立水平滚动条)
        self.timeline = TimelineWidget(self.model, self)
        self.tab_widget.addTab(self.timeline, "📑 多轨时间轴可视化 (Timeline)")

        # Tab 2: 动作步骤表
        self.step_table = StepTableView(self.model, self)
        self.tab_widget.addTab(self.step_table, "📋 动作步骤表 (Step Table)")

        # Tab 3: 底层 JSON 代码
        self.json_view = JsonView(self.model, self)
        self.tab_widget.addTab(self.json_view, "💻 原始 JSON 编辑 (Raw Code)")

        splitter.addWidget(self.tab_widget)
        splitter.setStretchFactor(0, 0)
        splitter.setStretchFactor(1, 1)
        splitter.setSizes([280, 740])

        self.setCentralWidget(splitter)

    def init_menus(self):
        mb = self.menuBar()

        # 1. 文件菜单
        file_menu = mb.addMenu("📁 文件 (File)")
        act_new = file_menu.addAction("📄 新建宏 (New)")
        act_new.setShortcut(QKeySequence.New)
        act_new.triggered.connect(self.action_new_macro)

        act_open = file_menu.addAction("📂 打开宏文件 (Open)...")
        act_open.setShortcut(QKeySequence.Open)
        act_open.triggered.connect(self.action_open_macro)

        file_menu.addSeparator()
        act_save = file_menu.addAction("💾 保存 (Save)")
        act_save.setShortcut(QKeySequence.Save)
        act_save.triggered.connect(self.action_save_macro)

        act_save_as = file_menu.addAction("💾 另存为 (Save As)...")
        act_save_as.setShortcut(QKeySequence.SaveAs)
        act_save_as.triggered.connect(self.action_save_as_macro)

        file_menu.addSeparator()
        act_exit = file_menu.addAction("❌ 退出 (Exit)")
        act_exit.setShortcut(QKeySequence.Quit)
        act_exit.triggered.connect(self.close)

        # 2. 编辑菜单
        edit_menu = mb.addMenu("✏️ 编辑 (Edit)")
        self.act_undo = edit_menu.addAction("↩️ 撤销 (Undo)")
        self.act_undo.setShortcut(QKeySequence.Undo)
        self.act_undo.triggered.connect(self.model.undo)

        self.act_redo = edit_menu.addAction("↪️ 重做 (Redo)")
        self.act_redo.setShortcut(QKeySequence.Redo)
        self.act_redo.triggered.connect(self.model.redo)

        edit_menu.addSeparator()
        act_sel_all = edit_menu.addAction("🔍 全选动作 (Select All)")
        act_sel_all.setShortcut(QKeySequence.SelectAll)
        act_sel_all.triggered.connect(self._select_all_blocks)

        act_del = edit_menu.addAction("🗑️ 删除选中 (Delete)")
        act_del.setShortcut(QKeySequence.Delete)
        act_del.triggered.connect(self._delete_selected_blocks)

        act_dup = edit_menu.addAction("📑 克隆/复制选中 (Duplicate)")
        act_dup.setShortcut(QKeySequence("Ctrl+D"))
        act_dup.triggered.connect(self._duplicate_selected_blocks)

        act_merge = edit_menu.addAction("🔗 合并为组合键 (Merge Combo)")
        act_merge.setShortcut(QKeySequence("Ctrl+M"))
        act_merge.triggered.connect(self._merge_selected_blocks)

        # 3. 工具与生成器菜单
        tool_menu = mb.addMenu("⚡ 工具 (Tools)")
        act_turbo = tool_menu.addAction("⚡ 一键生成连点器 (Turbo / Rapid Fire)...")
        act_turbo.triggered.connect(self.action_open_turbo_dialog)

        act_quantize = tool_menu.addAction("📐 全局对齐到 60 帧 (Quantize to 60 FPS)")
        act_quantize.triggered.connect(self.action_quantize_60fps)

        act_scale = tool_menu.addAction("⏩ 宏速率倍速缩放 (Scale Speed)...")
        act_scale.triggered.connect(self.action_scale_speed_dialog)

        act_shift = tool_menu.addAction("⏳ 插入空隙 / 时间整体平移 (Shift Time)...")
        act_shift.triggered.connect(self.action_shift_time_dialog)

        act_replace = tool_menu.addAction("🔄 批量按键替换 (Batch Replace)...")
        act_replace.triggered.connect(self.action_batch_replace_dialog)

        act_compress = tool_menu.addAction("🧹 摇杆录制降噪平滑 (Smooth Stick Noise)")
        act_compress.triggered.connect(self.action_compress_stick_noise)

        act_loop = tool_menu.addAction("🔁 宏循环倍增生成器 (Loop Multiplier)...")
        act_loop.triggered.connect(self.action_loop_generator_dialog)

        # 4. 真机与调试菜单
        switch_menu = mb.addMenu("🎮 真机与测试 (Switch Link)")
        act_play_switch = switch_menu.addAction("🚀 在 Switch 真机上试运行 (Play on Switch)")
        act_play_switch.setShortcut(QKeySequence("F5"))
        act_play_switch.triggered.connect(self.action_play_on_switch)

        act_stop_switch = switch_menu.addAction("🛑 停止 Switch 真机运行 (Stop Switch)")
        act_stop_switch.setShortcut(QKeySequence("Shift+F5"))
        act_stop_switch.triggered.connect(self.action_stop_on_switch)

        switch_menu.addSeparator()
        act_server_cfg = switch_menu.addAction("⚙️ 配置后端连接与端口 (Server Settings)...")
        act_server_cfg.triggered.connect(self.action_server_config)

        act_reconnect_ws = switch_menu.addAction("🔄 重新连接当前后端 (Reconnect)")
        act_reconnect_ws.triggered.connect(lambda: self.switch_client.connect_server(self.server_host, self.server_port))

        # 5. 帮助菜单
        help_menu = mb.addMenu("ℹ️ 帮助 (Help)")
        act_samples = help_menu.addAction("📂 打开宏文件样例目录 (Samples)")
        act_samples.triggered.connect(self.action_open_samples_dir)

        act_shortcuts = help_menu.addAction("⌨️ 快捷键与使用技巧 (Shortcuts)")
        act_shortcuts.triggered.connect(self.action_show_shortcuts)

        act_about = help_menu.addAction(f"ℹ️ 关于 {APP_NAME}")
        act_about.triggered.connect(self.action_show_about)

    def init_toolbar(self):
        tb = QToolBar("主工具栏", self)
        tb.setMovable(False)
        tb.setIconSize(QSize(18, 18))
        self.addToolBar(tb)

        # 文件操作
        btn_new = QPushButton("📄 新建")
        btn_new.clicked.connect(self.action_new_macro)
        tb.addWidget(btn_new)

        btn_open = QPushButton("📂 打开")
        btn_open.clicked.connect(self.action_open_macro)
        tb.addWidget(btn_open)

        btn_save = QPushButton("💾 保存")
        btn_save.clicked.connect(self.action_save_macro)
        tb.addWidget(btn_save)

        tb.addSeparator()

        # 播放与回放控制
        self.btn_play = QPushButton("▶️ 播放预览 (空格)")
        self.btn_play.setProperty("class", "btn-primary")
        self.btn_play.clicked.connect(self.toggle_playback)
        tb.addWidget(self.btn_play)

        self.btn_stop = QPushButton("⏹️ 停止")
        self.btn_stop.clicked.connect(self.stop_playback)
        tb.addWidget(self.btn_stop)

        self.chk_loop = QCheckBox("循环播放")
        self.chk_loop.toggled.connect(lambda v: setattr(self, 'playback_loop', v))
        tb.addWidget(self.chk_loop)

        # 倍速下拉
        tb.addWidget(QLabel(" 倍速: "))
        self.speed_combo = QComboBox()
        self.speed_combo.addItems(["0.25x", "0.5x", "1.0x", "2.0x", "4.0x"])
        self.speed_combo.setCurrentIndex(2)
        self.speed_combo.currentTextChanged.connect(self._on_speed_changed)
        tb.addWidget(self.speed_combo)

        # 时间指示器
        self.lbl_time_display = QLabel("  ⏱️ 00:00.000 / 00:00.000  ")
        self.lbl_time_display.setStyleSheet("font-family: Consolas, monospace; font-size: 13px; font-weight: bold; color: #38BDF8;")
        tb.addWidget(self.lbl_time_display)

        tb.addSeparator()

        # 快捷工具按钮
        btn_turbo = QPushButton("⚡ 连点器")
        btn_turbo.clicked.connect(self.action_open_turbo_dialog)
        tb.addWidget(btn_turbo)

        btn_quantize = QPushButton("📐 60帧对齐")
        btn_quantize.clicked.connect(self.action_quantize_60fps)
        tb.addWidget(btn_quantize)

        btn_scale = QPushButton("⏩ 速率缩放")
        btn_scale.clicked.connect(self.action_scale_speed_dialog)
        tb.addWidget(btn_scale)

        tb.addSeparator()

        # Switch 真机下发按钮
        self.btn_play_switch = QPushButton("🚀 在 Switch 上运行 (F5)")
        self.btn_play_switch.setProperty("class", "btn-success")
        self.btn_play_switch.clicked.connect(self.action_play_on_switch)
        tb.addWidget(self.btn_play_switch)

        self.btn_stop_switch = QPushButton("🛑 停止真机")
        self.btn_stop_switch.setProperty("class", "btn-danger")
        self.btn_stop_switch.clicked.connect(self.action_stop_on_switch)
        tb.addWidget(self.btn_stop_switch)

        btn_server_cfg = QPushButton("⚙️ 端口配置")
        btn_server_cfg.clicked.connect(self.action_server_config)
        tb.addWidget(btn_server_cfg)

        # WebSocket 连接状态指示灯 (点击可直接修改端口/IP)
        self.lbl_ws_status = QLabel("  [后端未连接]  ")
        self.lbl_ws_status.setStyleSheet("color: #EF4444; font-weight: bold; font-size: 11px;")
        self.lbl_ws_status.setCursor(QCursor(Qt.PointingHandCursor))
        self.lbl_ws_status.setToolTip("点击配置后端连接 IP 与端口")
        self.lbl_ws_status.mousePressEvent = lambda e: self.action_server_config()
        tb.addWidget(self.lbl_ws_status)

    def init_statusbar(self):
        sb = self.statusBar()

        self.lbl_sb_info = QLabel("就绪")
        sb.addWidget(self.lbl_sb_info, 1)

        # 60帧吸附复选框
        self.chk_snap = QCheckBox("🧲 60帧吸附")
        self.chk_snap.setChecked(True)
        self.chk_snap.toggled.connect(lambda v: setattr(self.timeline, 'snap_to_grid', v))
        sb.addPermanentWidget(self.chk_snap)

        # 缩放控制滑块
        sb.addPermanentWidget(QLabel("缩放: "))
        self.zoom_slider = QSlider(Qt.Horizontal)
        self.zoom_slider.setRange(10, 800)
        self.zoom_slider.setValue(120)
        self.zoom_slider.setFixedWidth(120)
        self.zoom_slider.valueChanged.connect(lambda v: self.timeline.set_zoom(float(v)))
        sb.addPermanentWidget(self.zoom_slider)

        btn_fit = QPushButton("🔍 适应窗口")
        btn_fit.clicked.connect(self.timeline.zoom_fit)
        sb.addPermanentWidget(btn_fit)

    def init_signals(self):
        # 模型修改信号
        self.model.macro_changed.connect(self._on_model_changed)

        # 时间轴与手柄交互信号
        self.timeline.playhead_moved.connect(self._on_playhead_scrubbed)
        self.timeline.selection_changed.connect(self._on_selection_changed)
        self.timeline.block_double_clicked.connect(self.action_edit_block_properties)

        # 手柄面板插入动作信号
        self.gamepad_panel.insert_button_action.connect(self._on_insert_button)
        self.gamepad_panel.insert_stick_action.connect(self._on_insert_stick)

        # 步骤表信号
        self.step_table.step_selected.connect(self._on_selection_changed)

        # 切换标签页时自动刷新 JSON 视图
        self.tab_widget.currentChanged.connect(self._on_tab_changed)

        # WebSocket 状态信号
        self.switch_client.connection_changed.connect(self._on_ws_conn_changed)
        self.switch_client.status_received.connect(self._on_ws_status_received)

    # ================= 播放与实时模拟引擎 =================

    def keyPressEvent(self, event):
        # 全局空格键：播放/暂停
        if event.key() == Qt.Key_Space and not event.isAutoRepeat():
            self.toggle_playback()
            event.accept()
            return
        super().keyPressEvent(event)

    def toggle_playback(self):
        if self.is_playing:
            self.pause_playback()
        else:
            self.start_playback()

    def start_playback(self):
        if not self.model.blocks:
            return
        total_ms = self.model.get_total_duration_ms()
        if self.timeline.playhead_ms >= total_ms - 10.0:
            self.timeline.playhead_ms = 0.0

        self.is_playing = True
        self.play_start_time = time.perf_counter()
        self.play_start_ms = self.timeline.playhead_ms
        self.btn_play.setText("⏸️ 暂停预览 (空格)")
        self.play_timer.start()

    def pause_playback(self):
        self.is_playing = False
        self.btn_play.setText("▶️ 播放预览 (空格)")
        self.play_timer.stop()

    def stop_playback(self):
        self.pause_playback()
        self.timeline.set_playhead(0.0)
        self._update_live_controller(0.0)
        self._update_time_display()

    def _on_playback_frame(self):
        if not self.is_playing:
            return
        elapsed_sec = time.perf_counter() - self.play_start_time
        cur_ms = self.play_start_ms + (elapsed_sec * 1000.0 * self.playback_speed)
        total_ms = self.model.get_total_duration_ms()

        if cur_ms >= total_ms:
            if self.playback_loop:
                self.play_start_time = time.perf_counter()
                self.play_start_ms = 0.0
                cur_ms = 0.0
            else:
                self.timeline.set_playhead(total_ms)
                self._update_live_controller(total_ms)
                self.stop_playback()
                return

        self.timeline.set_playhead(cur_ms)
        self._update_live_controller(cur_ms)
        self._update_time_display()

    def _on_playhead_scrubbed(self, time_ms: float):
        if self.is_playing:
            self.pause_playback()
        self._update_live_controller(time_ms)
        self._update_time_display()

    def _update_live_controller(self, time_ms: float):
        """实时将当前时间的手柄状态下发给虚拟手柄与摇杆罗盘高亮渲染"""
        state = self.model.get_controller_state_at(time_ms)
        self.gamepad_panel.gamepad.update_live_state(
            state['buttons'],
            state['left_stick'],
            state['right_stick']
        )
        # 同步偏转 2D 罗盘把手
        side = 'left' if self.gamepad_panel.stick_side_combo.currentIndex() == 0 else 'right'
        sh, sv = state['left_stick'] if side == 'left' else state['right_stick']
        self.gamepad_panel.compass.h = sh
        self.gamepad_panel.compass.v = sv
        self.gamepad_panel.compass.update()

    def _on_speed_changed(self, text: str):
        try:
            val = float(text.replace('x', ''))
            self.playback_speed = val
            if self.is_playing:
                # 重新计算起始时间锚点避免跳帧
                self.play_start_time = time.perf_counter()
                self.play_start_ms = self.timeline.playhead_ms
        except Exception:
            pass

    def _update_time_display(self):
        cur_ms = self.timeline.playhead_ms
        total_ms = self.model.get_total_duration_ms()
        cur_frame = int(cur_ms / FRAME_MS)

        cur_min = int(cur_ms // 60000)
        cur_sec = (cur_ms % 60000) / 1000.0

        tot_min = int(total_ms // 60000)
        tot_sec = (total_ms % 60000) / 1000.0

        self.lbl_time_display.setText(
            f"  ⏱️ {cur_min:02d}:{cur_sec:06.3f} / {tot_min:02d}:{tot_sec:06.3f} (第 {cur_frame} 帧)  "
        )

    # ================= 文件操作 =================

    def action_new_macro(self):
        if self.model.is_modified:
            res = QMessageBox.question(self, "确认", "当前宏有未保存的修改，是否放弃并新建？", QMessageBox.Yes | QMessageBox.No)
            if res != QMessageBox.Yes:
                return
        self.model.clear()
        self.model.filename = ""
        self.model.set_modified(False)
        self.timeline.playhead_ms = 0.0
        self._update_title()
        self._update_status_info()

    def action_open_macro(self):
        path, _ = QFileDialog.getOpenFileName(self, "打开宏文件 (JSON)", "", "JSON 宏文件 (*.json);;全部文件 (*.*)")
        if path:
            self.load_macro_file(path)

    def load_macro_file(self, filepath: str):
        ok = self.model.load_from_json_file(filepath)
        if ok:
            self.timeline.playhead_ms = 0.0
            self.timeline.zoom_fit()
            self._update_title()
            self._update_status_info()
            self.statusBar().showMessage(f"已加载宏文件：{os.path.basename(filepath)}，共 {len(self.model.blocks)} 个动作块", 5000)
        else:
            QMessageBox.critical(self, "错误", f"无法加载宏文件：\n{filepath}")

    def action_save_macro(self):
        if not self.model.filename:
            self.action_save_as_macro()
        else:
            ok = self.model.save_to_file(self.model.filename)
            if ok:
                self._update_title()
                self.statusBar().showMessage(f"宏已保存：{self.model.filename}", 4000)
            else:
                QMessageBox.critical(self, "错误", "保存失败！")

    def action_save_as_macro(self):
        default_name = os.path.basename(self.model.filename) if self.model.filename else "新宏.json"
        path, _ = QFileDialog.getSaveFileName(self, "保存宏文件", default_name, "JSON 宏文件 (*.json);;全部文件 (*.*)")
        if path:
            ok = self.model.save_to_file(path)
            if ok:
                self._update_title()
                self.statusBar().showMessage(f"宏已另存为：{path}", 4000)
            else:
                QMessageBox.critical(self, "错误", "保存失败！")

    # ================= 动作插入与交互 =================

    def _on_insert_button(self, button_name: str):
        """点击手柄在当前游标处插入按键"""
        cur_t = self.timeline.snap_time(self.timeline.playhead_ms)
        block = ActionBlock(
            action_type='button',
            name=button_name,
            start_ms=cur_t,
            duration_ms=DEFAULT_BUTTON_PRESS_MS
        )
        self.model.add_block(block)
        self.model._selected_ids = {block.id}
        self.timeline.update()
        self.statusBar().showMessage(f"已在 {cur_t/1000.0:.3f}s 处插入按键 【{button_name.upper()}】", 3000)
        # 游标自动后移一步
        self.timeline.set_playhead(cur_t + DEFAULT_BUTTON_PRESS_MS + 50.0)

    def _on_insert_stick(self, side: str, h: float, v: float, duration_ms: float):
        """插入摇杆动作"""
        cur_t = self.timeline.snap_time(self.timeline.playhead_ms)
        block = ActionBlock(
            action_type='stick',
            stick_side=side,
            h=h,
            v=v,
            start_ms=cur_t,
            duration_ms=duration_ms
        )
        self.model.add_block(block)
        self.model._selected_ids = {block.id}
        self.timeline.update()
        self.statusBar().showMessage(f"已在 {cur_t/1000.0:.3f}s 处插入【{'左' if side=='left' else '右'}摇杆】动作", 3000)
        self.timeline.set_playhead(cur_t + duration_ms + 50.0)

    def _on_selection_changed(self, selected_ids: list):
        self.model._selected_ids = set(selected_ids)
        self.timeline.update()
        self._update_status_info()

    def _on_tab_changed(self, index: int):
        # 切换到 JSON 代码页时自动同步最新 JSON
        if index == 2:
            self.json_view.sync_from_model()

    def _on_model_changed(self):
        self._update_title()
        self._update_status_info()
        self._update_time_display()

    def _update_title(self):
        fname = os.path.basename(self.model.filename) if self.model.filename else "未命名宏"
        mod_flag = " *" if self.model.is_modified else ""
        self.setWindowTitle(f"{fname}{mod_flag} - {APP_TITLE} v{APP_VERSION}")

    def _update_status_info(self):
        total_s = self.model.get_total_duration_ms() / 1000.0
        sel_count = len(self.model._selected_ids)
        self.lbl_sb_info.setText(
            f"总时长: {total_s:.3f}s | 动作块: {len(self.model.blocks)} 个 | 选中: {sel_count} 个"
        )

    # ================= 批处理与对话框工具 =================

    def action_open_turbo_dialog(self):
        cur_ms = self.timeline.snap_time(self.timeline.playhead_ms)
        dlg = TurboGeneratorDialog(start_ms=cur_ms, parent=self)
        if dlg.exec():
            p = dlg.get_params()
            self.model.generate_turbo(
                button=p['button'],
                count=p['count'],
                press_ms=p['press_ms'],
                gap_ms=p['gap_ms'],
                start_ms=p['start_ms']
            )
            self.statusBar().showMessage(f"已生成 {p['count']} 次 {p['button'].upper()} 连点序列", 4000)

    def action_quantize_60fps(self):
        self.model.quantize_to_fps(60.0)
        self.statusBar().showMessage("已完成 60 帧网格精确吸附对齐！", 3000)

    def action_scale_speed_dialog(self):
        dlg = ScaleSpeedDialog(self)
        if dlg.exec():
            scale = dlg.get_scale()
            self.model.scale_time(scale, pivot_ms=0.0)
            self.statusBar().showMessage(f"已按 {scale}x 比例缩放整个宏时间！", 3000)

    def action_shift_time_dialog(self):
        cur_ms = self.timeline.snap_time(self.timeline.playhead_ms)
        dlg = ShiftTimeDialog(current_playhead_ms=cur_ms, parent=self)
        if dlg.exec():
            p = dlg.get_params()
            self.model.shift_time(p['delta_ms'], after_time_ms=p['after_time_ms'])
            self.statusBar().showMessage(f"已平移时间 {p['delta_ms']/1000.0:+.2f}s", 3000)

    def action_batch_replace_dialog(self):
        dlg = BatchReplaceDialog(self)
        if dlg.exec():
            src, dst = dlg.get_replace_keys()
            sel_ids = list(self.model._selected_ids) if self.model._selected_ids else None
            self.model.batch_replace_button(src, dst, block_ids=sel_ids)
            self.statusBar().showMessage(f"已批量将按键 {src.upper()} 替换为 {dst.upper()}", 3000)

    def action_compress_stick_noise(self):
        self.model.compress_stick_noise(deadzone=0.05)
        self.statusBar().showMessage("已平滑摇杆轨迹并滤除死区微抖动！", 3000)

    def action_loop_generator_dialog(self):
        dlg = LoopGeneratorDialog(self)
        if dlg.exec():
            p = dlg.get_params()
            self.model.generate_loop(loops=p['loops'], loop_gap_ms=p['loop_gap_ms'])
            self.statusBar().showMessage(f"已生成 {p['loops']} 轮宏循环序列", 3000)

    def action_edit_block_properties(self, block_id: int):
        block = self.model.get_block_by_id(block_id)
        if not block:
            return
        dlg = BlockPropertiesDialog(block, self)
        if dlg.exec():
            dlg.apply_to_block(self.model)

    def _select_all_blocks(self):
        self.model._selected_ids = {b.id for b in self.model.blocks}
        self.timeline.selection_changed.emit(list(self.model._selected_ids))

    def _delete_selected_blocks(self):
        if self.model._selected_ids:
            self.model.remove_blocks_by_id(list(self.model._selected_ids))

    def _duplicate_selected_blocks(self):
        if self.model._selected_ids:
            new_ids = self.model.duplicate_blocks(list(self.model._selected_ids), offset_ms=100.0)
            self.model._selected_ids = set(new_ids)
            self.timeline.selection_changed.emit(new_ids)

    def _merge_selected_blocks(self):
        if len(self.model._selected_ids) >= 2:
            combo = self.model.merge_button_blocks(list(self.model._selected_ids))
            if combo:
                self.model._selected_ids = {combo.id}
                self.timeline.selection_changed.emit([combo.id])

    # ================= Switch 真机联动 =================

    def action_server_config(self):
        """打开后端连接与端口配置对话框"""
        dlg = ServerConfigDialog(self.server_host, self.server_port, parent=self)
        if dlg.exec():
            h, p = dlg.get_host_port()
            self.server_host = h
            self.server_port = p
            self.settings.setValue("server_host", self.server_host)
            self.settings.setValue("server_port", self.server_port)
            self.switch_client.connect_server(self.server_host, self.server_port)
            self.statusBar().showMessage(f"已更新目标后端为 ws://{h}:{p}/ws 并尝试连接", 4000)

    def action_play_on_switch(self):
        if not self.switch_client.is_connected:
            QMessageBox.warning(
                self, "未连接后端",
                f"尚未连接到 WebUI 后端服务 (ws://{self.server_host}:{self.server_port}/ws)。\n\n"
                f"请确保已在 WSL 或本机启动了 web_ui.py 服务。\n"
                f"若修改了服务端口，请点击工具栏【⚙️ 端口配置】修改端口。"
            )
            return
        raw_events = self.model.export_to_raw_events()
        if not raw_events:
            QMessageBox.warning(self, "提示", "宏内容为空，无法下发运行！")
            return
        ok = self.switch_client.play_macro_on_switch(raw_events, loops=1, interval=0)
        if ok:
            # 同步启动 60FPS 时间轴游标与手柄动画联动
            self.stop_playback()
            self.timeline.set_playhead(0.0)
            self.start_playback()
            self.statusBar().showMessage("🚀 宏已成功下发至 Switch 真机开始运行，时间轴游标与手柄动画已同步播放！", 5000)

    def action_stop_on_switch(self):
        if self.switch_client.is_connected:
            self.switch_client.stop_on_switch()
        self.stop_playback()
        self.statusBar().showMessage("🛑 已发送停止指令到 Switch 真机，并重置时间轴游标与手柄动画！", 3000)

    def _on_ws_conn_changed(self, is_connected: bool, msg: str):
        if is_connected:
            self.lbl_ws_status.setText("  🟢 后端已连接  ")
            self.lbl_ws_status.setStyleSheet("color: #22C55E; font-weight: bold; font-size: 11px;")
        else:
            self.lbl_ws_status.setText("  🔴 后端未连接  ")
            self.lbl_ws_status.setStyleSheet("color: #EF4444; font-weight: bold; font-size: 11px;")

    def _on_ws_status_received(self, state: str, msg: str):
        if state == 'connected':
            self.lbl_ws_status.setText("  🟢 Switch 已连接  ")
            self.lbl_ws_status.setStyleSheet("color: #22C55E; font-weight: bold; font-size: 11px;")
        elif state == 'connecting':
            self.lbl_ws_status.setText("  🟡 Switch 连接中  ")
            self.lbl_ws_status.setStyleSheet("color: #F59E0B; font-weight: bold; font-size: 11px;")
        else:
            self.lbl_ws_status.setText("  ⚪ Switch 未就绪  ")
            self.lbl_ws_status.setStyleSheet("color: #94A3B8; font-weight: bold; font-size: 11px;")

    # ================= 拖拽外部文件打开 =================

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            filepath = urls[0].toLocalFile()
            if filepath.lower().endswith('.json'):
                self.load_macro_file(filepath)

    # ================= 帮助与关于 =================

    def action_open_samples_dir(self):
        samples_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "samples")
        if os.path.exists(samples_dir):
            QDesktopServices.openUrl(QUrl.fromLocalFile(samples_dir))
        else:
            QMessageBox.information(self, "提示", f"样例目录路径：\n{samples_dir}")

    def action_show_shortcuts(self):
        msg = (
            "<h3>⌨️ 常用快捷键与操作指南</h3>"
            "<ul>"
            "<li><b>空格键 (Space)</b>: 播放 / 暂停本地手柄模拟回放</li>"
            "<li><b>Ctrl + 滚轮</b>: 以鼠标为中心缩放时间轴</li>"
            "<li><b>Shift + 滚轮</b>: 横向快速滚动时间轴</li>"
            "<li><b>鼠标拖拽动作块</b>: 改变按键按下时间 (支持开启 60 帧自动吸附)</li>"
            "<li><b>拖拽左右边缘</b>: 调整按住持续时长 (Duration)</li>"
            "<li><b>空白处框选 / Ctrl 点击</b>: 多选动作块批量平移</li>"
            "<li><b>Ctrl + D</b>: 快速克隆/复制选中的动作</li>"
            "<li><b>Ctrl + M</b>: 将选中的多个按键合并为组合键</li>"
            "<li><b>Del / Backspace</b>: 删除选中的动作块</li>"
            "<li><b>F5</b>: 一键将宏发送到 Switch 真机试运行</li>"
            "<li><b>拖拽 JSON 文件到窗口</b>: 直接打开宏</li>"
            "</ul>"
        )
        QMessageBox.information(self, "快捷键指南", msg)

    def action_show_about(self):
        msg = (
            f"<h3>{APP_TITLE}</h3>"
            f"<p>版本: <b>v{APP_VERSION}</b></p>"
            "<p>专为 Nintendo Switch 手柄打造的独立运行、可视化宏编辑器。</p>"
            "<p>功能特色：</p>"
            "<ul>"
            "<li>多轨甘特图时间轴可视化编辑 (ABXY / 肩键 / 十字键 / 摇杆)</li>"
            "<li>2D 摇杆方向与力度罗盘 + 8 方向快速吸附</li>"
            "<li>60 FPS 帧率对齐量化、连点器生成、倍速缩放、降噪平滑</li>"
            "<li>100% 兼容现存标准宏 JSON 事件流格式</li>"
            "<li>实时手柄动画模拟联动 + 1-Click 真机 WebSocket 直连</li>"
            "</ul>"
        )
        QMessageBox.about(self, "关于", msg)


def get_base_dir():
    if getattr(sys, 'frozen', False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyleSheet(DARK_THEME_QSS)

    window = MainWindow()
    window.show()

    # 如果启动时指定了参数 (如 宏编辑器.exe 天妇罗风扇L.json)，自动加载
    if len(sys.argv) > 1 and os.path.exists(sys.argv[1]):
        window.load_macro_file(sys.argv[1])
    else:
        # 默认尝试加载 samples 目录下的 天妇罗风扇L.json
        base_dir = get_base_dir()
        sample_path = os.path.join(base_dir, "samples", "天妇罗风扇L.json")
        if not os.path.exists(sample_path) and hasattr(sys, '_MEIPASS'):
            sample_path = os.path.join(sys._MEIPASS, "samples", "天妇罗风扇L.json")
        if os.path.exists(sample_path):
            window.load_macro_file(sample_path)

    sys.exit(app.exec())


if __name__ == '__main__':
    main()
