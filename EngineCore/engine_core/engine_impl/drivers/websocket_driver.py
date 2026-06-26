# -*- coding:utf-8 -*-
# Time:2026/3/5
# Author:秋田
# FileName:websocket_driver.py
# SoftWare:PyCharm

import json
import sys
import threading
from typing import Optional

# websocket-client 客户端库（pip install websocket-client），Python 3.10 兼容
# 优先使用内部路径，避免与 PyPI 的 websocket 包冲突
try:
    from websocket._app import WebSocketApp
except (ImportError, ModuleNotFoundError, AttributeError):
    try:
        from websocket import WebSocketApp
    except (ImportError, ModuleNotFoundError, AttributeError):
        raise ImportError(
            "请安装 websocket-client: pip install websocket-client\n"
            "若已安装仍报错，请先卸载冲突包: pip uninstall websocket -y"
        )

from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder
from engine_core.engine_impl.engine_client_adapter import DriverAdapter
from engine_core.engine_impl.drivers.driver_observatble import (
    driver_subject_manager,
    DriverListener,
)
from engine_core.engine_impl.drivers.driver_observatble.robot_controller_driver_listener import (
    RobotDriverListener,
)
from engine_core.engine_impl.drivers.driver_observatble.user_controller_driver_listener import (
    UserDriverListener,
)
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
from engine_core.utils import HmacUtil

DEF_TOPIC_SERVER = "GID_CHAT_RPA_TASK_CMD@@@"
DEF_TOPIC_CLIENT = "RPA_"


class WebSocketClientDriver(DriverAdapter):
    """
    使用 websocket-client 实现的引擎远程驱动。

    职责：
    - 建立到 ws_url 的 WebSocket 连接；
    - 以与旧版驱动兼容的 JSON 结构发送/接收消息；
    - 通过 driver_subject_manager 与各类 DriverListener 协作。
    """

    DRIVER_CLIENT_TOPIC = "TP_CHAT_RPA_DEVICE"
    TASK_CLIENT_TOPIC = "TP_CHAT_RPA_TASK_CMD"

    def __init__(
        self,
        ws_url: str,
        client_id: str,
        target_id: str,
        trace_id: str,
        sign_key_name: str = "",
        verify_sign: bool = True,
        role: str = "robot",
    ):
        super().__init__()
        self.logger = cloud_rpa_context.logger_comm
        self.ws_url = ws_url
        self.client_id = client_id
        self.trace_id = trace_id
        self.targetId = target_id
        self.verify_sign = verify_sign
        self.hmac_util = HmacUtil(shared_key=sign_key_name)
        self.role = role

        # 与旧版驱动保持一致的逻辑 topic 命名，方便上层路由复用
        self.device_topic = self.DRIVER_CLIENT_TOPIC
        self.task_topic = self.TASK_CLIENT_TOPIC + "/p2p/" + DEF_TOPIC_SERVER + target_id
        self.server_topic = self.TASK_CLIENT_TOPIC + "/p2p/" + DEF_TOPIC_SERVER + client_id
        self.device_p2p_topic = self.device_topic + "/p2p/" + DEF_TOPIC_SERVER + target_id
        self.task_p2p_topic = self.TASK_CLIENT_TOPIC + "/p2p/" + DEF_TOPIC_SERVER + target_id

        self.futures = {}
        # 与旧版驱动保持一致：首次连接时发送初始化配置
        self.init = True

        # 绑定 DriverListener，与旧版驱动保持一致
        if role == "robot":
            self.message_pipes: DriverListener = RobotDriverListener(
                self, target_id, self.targetId, role
            )
            if cloud_rpa_context.current_user_driver_adapter is None:
                cloud_rpa_context.current_user_driver_adapter = self
            cloud_rpa_context.current_robot_driver_adapter = self
        else:
            cloud_rpa_context.current_user_driver_adapter = self
            self.message_pipes: DriverListener = UserDriverListener(
                self, target_id, self.targetId, role
            )
        driver_subject_manager.attach(self.message_pipes)

        self.logger.info(
            "[initWebSocket],WebSocketConfig 初始化完成, ws_url={}, client_id={}",
            ws_url,
            client_id,
        )

        # 建立 WebSocket 连接
        self.ws_app: Optional[WebSocketApp] = WebSocketApp(
            ws_url,
            on_open=self._on_open,
            on_message=self._on_message,
            on_error=self._on_error,
            on_close=self._on_close,
        )
        self._thread = threading.Thread(
            target=self.ws_app.run_forever, name=f"WebSocketDriver-{client_id}", daemon=True
        )
        self._thread.start()

    # WebSocket 回调
    def _on_open(self, ws):
        # 连接建立后执行与旧版 Driver on_connect 相同的初始化逻辑：
        # 仅在首次连接时发送初始化配置
        if self.init:
            self.logger.info(
                "[WebSocketDriver _on_open],Connected ws_url={}", self.ws_url
            )
            # 复用 DriverAdapter/子类中定义的初始化配置下发逻辑
            try:
                self.push_config()
            finally:
                self.init = False

    def _on_message(self, ws, message: str):
        """
        处理从 WebSocket 收到的单个 JSON 消息。
        """
        try:
            payload = json.loads(message)
        except Exception as e:
            self.logger.exception("[WebSocketDriver] on_message JSON 解析失败: {}, {}", message, e)
            return

        try:
            if "sign" in payload and self.verify_sign:
                sign = payload["sign"]
                verify_ok = self.hmac_util.verify_message(
                    {"data": payload.get("data"), "action": payload.get("action")}, sign
                )
                self.logger.info("verify_message,result={}", str(verify_ok))

            action = payload.get("action", None)
            action_id = payload.get("actionId", None)
            result = payload.get("data", None)

            if action == "envReady":
                # 与旧版驱动保持一致，通知 ready
                self.message_pipes.driver_ready(self, payload)
                self.logger.info("WebSocket 远程设备准备完成，client_id={}", self.client_id)
            elif action == "uploadActionData":
                self.logger.info("[uploadActionData],payload={}", str(payload))
                future = self.futures.pop(action_id, None)
                if future is None:
                    return True
                if result is None:
                    future.set_exception(RuntimeError(result))
                future.set_result(result)
            elif action == "switchDevices":
                self.logger.info("[switchDevices],payload={}", str(payload))
                future = self.futures.pop(action_id, None)
                if future is None:
                    return True
                if result is None:
                    future.set_exception(RuntimeError(result))
                future.set_result(result)
            elif action == "eventAction":
                self.logger.info("[eventHandler],payload={}", payload)
                data = payload.get("data", None)
                method_name = data.get("methodName", None) if data else None
                from engine_core.client_devices_manager import client_device_manager
                client_device_manager.call_event_handler(method_name, data["params"])
            elif action == "deactivateEngine":
                self.logger.info("[deactivateEngine],clientId={}", self.client_id)
                cloud_rpa_context.get_payload().exit = True
                sys.exit(0)
            elif action == "checkHealth":
                self.push_health_msg()
            elif action == "activateEngine":
                self.logger.info("[activateEngine],引擎激活启动,payload={}", payload)
            else:
                self.logger.info("[WebSocketDriver on_message],payload={}", payload)
            return True
        except Exception as e:
            self.logger.exception("[WebSocketDriver on_message_exception],msg={},{}", message, e)
            return False

    def _on_error(self, ws, error):
        self.logger.exception("[WebSocketDriver] on_error: {}", error)

    def _on_close(self, ws, close_status_code, close_msg):
        self.logger.warning(
            "[WebSocketDriver] on_close: code={}, msg={}", close_status_code, close_msg
        )

    # 供 DriverListener / 上层调用的发送方法
    def p2p_push_message(self, topic, data):
        """
        通过 WebSocket 发送一条 JSON 消息，结构与旧版驱动的消息尽量保持一致。
        """
        # 将旧协议中的外层 topic 显式写入消息体，方便 WebSocket 服务端使用统一的解析逻辑
        if "topic" not in data:
            data["topic"] = topic

        self.logger.info("[ws_p2p_push_message_start],topic={},data={}", topic, str(data))
        if self.verify_sign:
            sign = self.hmac_util.sign_message(
                {
                    "data": data["data"],
                    "action": data["action"],
                }
            )
            data["sign"] = sign
        try:
            if self.ws_app:
                self.ws_app.send(
                    json.dumps(
                        data,
                        cls=CustomJSONEncoder,
                        ensure_ascii=False,
                    )
                )
                self.logger.info(
                    "[ws_p2p_push_message_end],topic={},data={}", topic, str(data)
                )
        except Exception as e:
            self.logger.exception("[ws_p2p_push_message_exception],topic={},{}", topic, e)
        return None

    # 心跳 / 健康检查相关占位方法（与旧版驱动接口对齐）
    def push_health_msg(self):
        """
        向对端发送健康检查消息（按需要实现）。
        """
        pass

