# -*- coding: utf-8 -*-
"""
Switch Controller Macro Editor - Switch Hardware Link (WebSocket Client)
Allows 1-click test and execution directly on Nintendo Switch via web_ui backend.
"""

import json
from PySide6.QtCore import QObject, Signal, QUrl, QTimer
from PySide6.QtWebSockets import QWebSocket

from .config import DEFAULT_WS_HOST, DEFAULT_WS_PORT, DEFAULT_WS_URL


class SwitchLinkClient(QObject):
    """
    与本地/远程 web_ui.py 建立 WebSocket 通信
    支持动态修改端口和主机地址，在 Switch 真机上一键回放当前宏、停止运行、查询状态。
    """
    connection_changed = Signal(bool, str)  # (is_connected, status_msg)
    status_received = Signal(str, str)      # (state, message)

    def __init__(self, host: str = DEFAULT_WS_HOST, port: int = DEFAULT_WS_PORT, parent=None):
        super().__init__(parent)
        self.host = host
        self.port = port
        self.ws_url = f"ws://{self.host}:{self.port}/ws"
        self.ws = QWebSocket()
        self.is_connected = False
        self.status_state = "disconnected"
        self.status_msg = "未连接后端"

        self.ws.connected.connect(self._on_connected)
        self.ws.disconnected.connect(self._on_disconnected)
        self.ws.textMessageReceived.connect(self._on_message_received)
        self.ws.errorOccurred.connect(self._on_error)

        # 定时器用于查询 Switch 连接状态
        self.query_timer = QTimer(self)
        self.query_timer.setInterval(3000)
        self.query_timer.timeout.connect(self._query_status)

    def set_host_port(self, host: str, port: int):
        """设置新的主机和端口"""
        self.host = host.strip() or "127.0.0.1"
        self.port = int(port)
        self.ws_url = f"ws://{self.host}:{self.port}/ws"

    def connect_server(self, host: str = None, port: int = None):
        """连接到指定或当前配置的 WebSocket 后端"""
        if host is not None and port is not None:
            self.set_host_port(host, port)

        if self.is_connected:
            self.ws.close()

        self.status_msg = f"正在连接 ws://{self.host}:{self.port}/ws ..."
        self.connection_changed.emit(False, self.status_msg)
        self.ws.open(QUrl(self.ws_url))

    def disconnect_server(self):
        """断开连接"""
        self.query_timer.stop()
        self.ws.close()

    def _on_connected(self):
        self.is_connected = True
        self.status_msg = f"已连接到后端 (端口: {self.port})"
        self.connection_changed.emit(True, self.status_msg)
        self.query_timer.start()
        self._query_status()

    def _on_disconnected(self):
        self.is_connected = False
        self.status_state = "disconnected"
        self.status_msg = "与后端断开"
        self.connection_changed.emit(False, self.status_msg)
        self.query_timer.stop()

    def _on_error(self, error_code):
        err_str = self.ws.errorString()
        self.status_msg = f"连接错误: {err_str}"
        self.connection_changed.emit(False, self.status_msg)

    def _on_message_received(self, msg_str: str):
        try:
            data = json.loads(msg_str)
            msg_type = data.get('type')
            if msg_type == 'status':
                self.status_state = data.get('state', 'unknown')
                self.status_msg = data.get('msg', '')
                self.status_received.emit(self.status_state, self.status_msg)
        except Exception:
            pass

    def _query_status(self):
        if self.is_connected:
            self.send_json({'type': 'get_status'})

    def send_json(self, data: dict):
        if self.is_connected:
            self.ws.sendTextMessage(json.dumps(data))

    def play_macro_on_switch(self, raw_events: list, loops: int = 1, interval: float = 0.0):
        """下发宏到 Switch 真机回放"""
        if not self.is_connected:
            return False
        payload = {
            'type': 'play',
            'macro': raw_events,
            'loops': loops,
            'interval': interval
        }
        self.send_json(payload)
        return True

    def stop_on_switch(self):
        """停止 Switch 真机运行"""
        if self.is_connected:
            self.send_json({'type': 'stop'})
            return True
        return False
