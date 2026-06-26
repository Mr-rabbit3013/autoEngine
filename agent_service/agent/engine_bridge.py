# -*- coding:utf-8 -*-
"""
Engine Bridge Client — 通过 WebSocket 连接引擎服务

职责:
  - 建立到 rpa_service.py (Engine Service) 的 WebSocket 连接
  - 发送 initConfig 注册客户端
  - 发送 eventAction 触发反控事件
  - 接收 envReady / eventActionResult / checkHealth 等消息
  - 管理连接生命周期
"""
import json
import threading
import time
import uuid
from typing import Any, Callable, Dict, Optional

import sys
import os

_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
_engine_core_dir = os.path.join(_repo_root, "EngineCore")
for _p in (_sdk_dir, _engine_core_dir, _repo_root):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

try:
    import websocket as ws_client_lib
    HAS_WS_CLIENT = True
except ImportError:
    HAS_WS_CLIENT = False


class EngineBridgeClient:
    """WebSocket 客户端，连接 Engine Service"""

    def __init__(
        self,
        ws_url: str,
        target_id: str,
        role: str = "robot",
        on_env_ready: Optional[Callable] = None,
        on_event_action_result: Optional[Callable[[dict], None]] = None,
        on_connection_lost: Optional[Callable[[], None]] = None,
    ):
        self.ws_url = ws_url
        self.target_id = target_id
        self.role = role
        self.client_id = "RPA_{}".format(uuid.uuid4().hex[:10])

        self._on_env_ready = on_env_ready
        self._on_event_action_result = on_event_action_result
        self._on_connection_lost = on_connection_lost

        self._ws_app = None
        self._ws_thread: Optional[threading.Thread] = None
        self._running = False
        self._lock = threading.Lock()
        self._connected = False

        # pending eventAction requests
        self._pending_events: Dict[str, threading.Event] = {}
        self._pending_results: Dict[str, dict] = {}

    # ------------------------------------------------------------------
    # 连接管理
    # ------------------------------------------------------------------
    def connect(self, timeout: float = 30.0) -> bool:
        """同步连接引擎服务，等待 envReady"""
        if not HAS_WS_CLIENT:
            print("ERROR: 需要安装 websocket-client: pip install websocket-client")
            return False

        try:
            self._ws_app = ws_client_lib.WebSocketApp(
                self.ws_url,
                on_open=self._on_open,
                on_message=self._on_message,
                on_error=self._on_error,
                on_close=self._on_close,
            )
            self._running = True
            self._ws_thread = threading.Thread(
                target=self._ws_app.run_forever,
                kwargs={"ping_interval": 20, "ping_timeout": 10},
                name="EngineBridgeClient-{}".format(self.client_id),
                daemon=True,
            )
            self._ws_thread.start()

            # 等待 envReady
            deadline = time.time() + timeout
            while time.time() < deadline and not self._connected:
                time.sleep(0.1)

            if not self._connected:
                print("[EngineBridge] 连接超时，未收到 envReady")
                self.disconnect()
                return False

            print("[EngineBridge] 已连接: ws_url={} target_id={}".format(
                self.ws_url, self.target_id))
            return True

        except Exception as e:
            print("[EngineBridge] 连接失败: {}".format(e))
            self.disconnect()
            return False

    def disconnect(self):
        """断开连接"""
        self._running = False
        if self._ws_app:
            try:
                self._ws_app.close()
            except Exception:
                pass
            self._ws_app = None
        with self._lock:
            self._connected = False
            self._pending_events.clear()
            self._pending_results.clear()
        print("[EngineBridge] 已断开连接")

    def is_connected(self) -> bool:
        """检查是否已连接"""
        return self._connected

    # ------------------------------------------------------------------
    # WebSocket 回调
    # ------------------------------------------------------------------
    def _on_open(self, ws):
        """连接建立后发送 initConfig"""
        print("[EngineBridge] WebSocket 已打开，发送 initConfig")
        self._send_init_config()

    def _on_message(self, ws, message: str):
        """处理收到的消息"""
        try:
            payload = json.loads(message)
        except json.JSONDecodeError:
            return

        action = payload.get("action", "")

        if action == "envReady":
            print("[EngineBridge] 收到 envReady，连接就绪")
            with self._lock:
                self._connected = True
            if self._on_env_ready:
                self._on_env_ready(payload)

        elif action == "eventActionResult":
            action_id = payload.get("actionId", "")
            result_data = payload.get("data", {})
            with self._lock:
                evt = self._pending_events.pop(action_id, None)
                if evt:
                    self._pending_results[action_id] = result_data
                    evt.set()
            if self._on_event_action_result:
                self._on_event_action_result(payload)

        elif action == "checkHealth":
            self._send_health_reply()

    def _on_error(self, ws, error):
        print("[EngineBridge] WebSocket 错误: {}".format(error))

    def _on_close(self, ws, close_status_code, close_msg):
        print("[EngineBridge] WebSocket 关闭: code={} msg={}".format(
            close_status_code, close_msg))
        with self._lock:
            self._connected = False
        if self._on_connection_lost:
            self._on_connection_lost()

    # ------------------------------------------------------------------
    # 消息发送
    # ------------------------------------------------------------------
    def _send_init_config(self):
        """发送 initConfig 消息"""
        msg = {
            "action": "initConfig",
            "data": {
                "clientTopic": "RPA_{}".format(self.target_id),
                "serverDeviceId": self.client_id,
                "serverTopic": "TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(
                    self.client_id),
                "taskPayload": "{}",
                "timestamp": int(time.time() * 1000),
                "traceId": uuid.uuid4().hex,
            },
            "timestamp": int(time.time() * 1000),
            "formattedTime": time.strftime("%Y-%m-%d %H:%M:%S"),
            "traceId": uuid.uuid4().hex,
            "topic": "TP_CHAT_RPA_DEVICE/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(
                self.target_id),
        }
        try:
            self._ws_app.send(json.dumps(msg, ensure_ascii=False))
        except Exception as e:
            print("[EngineBridge] 发送 initConfig 失败: {}".format(e))

    def _send_health_reply(self):
        """回复心跳"""
        msg = {
            "action": "checkHealthMsg",
            "data": {"timestamp": int(time.time() * 1000)},
            "timestamp": int(time.time() * 1000),
            "traceId": uuid.uuid4().hex,
            "topic": "",
        }
        try:
            self._ws_app.send(json.dumps(msg, ensure_ascii=False))
        except Exception:
            pass

    def send_event_action(
        self,
        method_name: str,
        params: dict,
        timeout: float = 10.0,
    ) -> Optional[dict]:
        """
        发送 eventAction 消息到引擎服务

        Returns:
            引擎返回的 result_data dict 或 None(超时)
        """
        if not self._connected or not self._ws_app:
            print("[EngineBridge] 未连接，无法发送 eventAction")
            return None

        action_id = uuid.uuid4().hex
        event = threading.Event()

        with self._lock:
            self._pending_events[action_id] = event

        try:
            msg = {
                "action": "eventAction",
                "actionId": action_id,
                "timestamp": int(time.time() * 1000),
                "formattedTime": time.strftime("%Y-%m-%d %H:%M:%S"),
                "traceId": uuid.uuid4().hex,
                "topic": "TP_CHAT_RPA_DEVICE/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(
                    self.target_id),
                "data": {
                    "methodName": method_name,
                    "params": params,
                },
            }
            self._ws_app.send(json.dumps(msg, ensure_ascii=False))
            print("[EngineBridge] 发送 eventAction: methodName={} actionId={}".format(
                method_name, action_id))

            # 等待回复
            event.wait(timeout=timeout)

            with self._lock:
                result = self._pending_results.pop(action_id, None)

            if result:
                print("[EngineBridge] 收到 eventActionResult: actionId={}".format(action_id))
                return result
            else:
                print("[EngineBridge] 等待 eventActionResult 超时: actionId={}".format(
                    action_id))
                return None

        except Exception as e:
            print("[EngineBridge] 发送 eventAction 失败: {}".format(e))
            with self._lock:
                self._pending_events.pop(action_id, None)
            return None


# ------------------------------------------------------------------
# 全局单例
# ------------------------------------------------------------------
_global_bridge: Optional[EngineBridgeClient] = None


def get_engine_bridge(
    ws_url: str = "ws://127.0.0.1:8765",
    target_id: str = "robot_target_id",
    role: str = "robot",
    **kwargs,
) -> EngineBridgeClient:
    """获取全局 EngineBridgeClient 单例"""
    global _global_bridge
    if _global_bridge is None:
        _global_bridge = EngineBridgeClient(
            ws_url=ws_url, target_id=target_id, role=role, **kwargs,
        )
    return _global_bridge


def reset_engine_bridge():
    """重置全局单例"""
    global _global_bridge
    if _global_bridge:
        _global_bridge.disconnect()
    _global_bridge = None