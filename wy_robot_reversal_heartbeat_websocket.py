# -*- coding: utf-8 -*-
"""
WebSocket 机器人 + 定时上抛 reversal_control 事件（每 5 秒一次）。

基于 ``wy_robot_websocket.py``，在 ``register_cloud_rpa_complete`` 后启动心跳线程，
经 ``CloudEngineCore.post_cloud_rpa_event`` → ``common_user_reversal_control`` 上抛云端。

运行::

    cd apps/desktop/BeeDesktopClient/tests
    python wy_robot_reversal_heartbeat_websocket.py

环境变量（可选）::
    REVERSAL_HEARTBEAT_INTERVAL_SEC=5
    REVERSAL_HEARTBEAT_RES_ID=ASK_LARGE_MODE
"""
from __future__ import annotations

import gc
import json
import os
import sys
import threading
import time
import uuid
from pathlib import Path
from typing import Any, Dict

_script_dir = Path(__file__).resolve().parent
_sdk_dir = _script_dir / "DesktopClientSdk"
if _sdk_dir.is_dir() and str(_sdk_dir) not in sys.path:
    sys.path.insert(0, str(_sdk_dir))
if str(_script_dir) not in sys.path:
    sys.path.insert(0, str(_script_dir))

from auto_engine_client.logger import _initialize_logger

_initialize_logger(encrypt_enabled=True)

from auto_engine_client.clients.callback.iengine_remote_status_callback import EngineRemoteStatusCallback
from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.engine_config import CloudEngineConfig
from auto_engine_client.engine_context import CloudEngineContext, logger
from auto_engine_client.engine_core import CloudEngineCore
from auto_engine_client.listeners.robot_channel_status_listener import RobotConnectionStatusListener
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.activity_robot_model import ActivityRobotModel
from auto_engine_client.models.action_event_model import ActionEventModel
from auto_engine_client.models.robot_client_model import RobotClientModel

# --- reversal_control 协议（对齐 qt_bridge_facade / Android CloudAppScriptApi）---
METHOD_COMMON_USER_REVERSAL_CONTROL = "common_user_reversal_control"
VIEW_ID_REVERSAL_CONTROL = "reversal_control"
RES_ASK_LARGE_MODE = "ASK_LARGE_MODE"

MEMORY_MONITOR_ENABLED = False
HEARTBEAT_INTERVAL_SEC = float(os.environ.get("REVERSAL_HEARTBEAT_INTERVAL_SEC", "5"))
HEARTBEAT_RES_ID = os.environ.get("REVERSAL_HEARTBEAT_RES_ID", RES_ASK_LARGE_MODE).strip() or RES_ASK_LARGE_MODE


def _build_reversal_control_params(res_id: str, text: str, *, robot_id: str = "") -> Dict[str, Any]:
    data: Dict[str, Any] = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": str(res_id or "").strip(),
        "text": text,
    }
    rid = str(robot_id or "").strip()
    if rid:
        data["robotId"] = rid
    return data


def _build_reversal_action_event(params: Dict[str, Any]) -> ActionEventModel:
    event = ActionEventModel()
    event.data.methodName = METHOD_COMMON_USER_REVERSAL_CONTROL
    event.data.params = params
    seed = f"{METHOD_COMMON_USER_REVERSAL_CONTROL}:{json.dumps(params, ensure_ascii=False, sort_keys=True)}"
    try:
        from auto_engine_client.utils import generate_plugin_code_hash

        event.actionId = generate_plugin_code_hash(seed)
    except Exception:
        event.actionId = uuid.uuid4().hex
    return event


def _post_reversal_control_cloud(
    engine_core: CloudEngineCore,
    res_id: str,
    text: str,
    *,
    robot_id: str = "",
    retries: int = 5,
    interval_s: float = 0.3,
) -> Dict[str, Any]:
    params = _build_reversal_control_params(res_id, text, robot_id=robot_id)
    last_err: Exception | None = None
    for i in range(max(1, int(retries))):
        if getattr(engine_core, "cloud_engine_runtime_client", None) is None:
            last_err = RuntimeError("cloud_engine_runtime_client not ready")
        else:
            engine_core.post_cloud_rpa_event(_build_reversal_action_event(params))
            return {"ok": True, "resId": res_id, "params": params}
        if i < max(1, int(retries)) - 1:
            time.sleep(max(0.01, float(interval_s)))
    return {"ok": False, "resId": res_id, "error": str(last_err or "post_failed"), "params": params}


class WyRobotWebSocketConfig(object):
    server_uri = "ws://0.0.0.0:8765"
    robot_target_id = "robot_target_id2"
    user_client_id = "user_baec8512_user"
    auto_mm_target_id = "AutoMM_0a3100a700ea63a138a4"
    config_id = "97ab99413570e0887b8474f3aeb6c587"
    rpc_share_key = ""


wy_robot_ws_config = WyRobotWebSocketConfig()


def _robot_ws_uri_for_notify(bind_uri: str) -> str:
    u = (bind_uri or "").strip()
    if not u:
        return u
    low = u.lower()
    if not (low.startswith("ws://") or low.startswith("wss://")):
        u = f"ws://{u}"
    return u.replace("0.0.0.0", "127.0.0.1")


def _build_robot_activity_context():
    class RobotActivityContext:
        role = "robot"
        device_id = ""
        channel_mode = "websocket"
        remote_server_uri = ""

    ctx = RobotActivityContext()
    ctx.device_id = wy_robot_ws_config.robot_target_id
    ctx.remote_server_uri = _robot_ws_uri_for_notify(wy_robot_ws_config.server_uri)
    return ctx


class ReversalHeartbeatPublisher:
    """连接就绪后，定时向云端 post ``common_user_reversal_control``。"""

    def __init__(self, engine_core: CloudEngineCore, *, interval_sec: float, res_id: str) -> None:
        self._engine_core = engine_core
        self._interval_sec = max(1.0, float(interval_sec))
        self._res_id = res_id
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self._seq = 0

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="reversal-heartbeat", daemon=True)
        self._thread.start()
        logger.info(
            "reversal heartbeat started interval=%.1fs resId=%s",
            self._interval_sec,
            self._res_id,
        )

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self._interval_sec + 2)

    def _run(self) -> None:
        while not self._stop.is_set():
            self._seq += 1
            text = json.dumps(
                {
                    "taskId": f"reversal_heartbeat_{self._seq}",
                    "ts": time.time(),
                    "message": f"wy_robot websocket heartbeat #{self._seq}",
                    "source": "wy_robot_reversal_heartbeat_websocket",
                },
                ensure_ascii=False,
            )
            try:
                result = _post_reversal_control_cloud(
                    self._engine_core,
                    self._res_id,
                    text,
                    robot_id=wy_robot_ws_config.robot_target_id,
                    retries=5,
                    interval_s=0.3,
                )
                if result.get("ok"):
                    logger.info(
                        "reversal heartbeat posted seq=%s resId=%s text=%s",
                        self._seq,
                        self._res_id,
                        text,
                    )
                else:
                    logger.warning("reversal heartbeat post failed: %s", result)
            except Exception as exc:
                logger.warning("reversal heartbeat exception: %s", exc)
            self._stop.wait(self._interval_sec)


if __name__ == "__main__":
    # 从 rpa_service_config.json 读取心跳间隔（环境变量优先）
    _config_path = _script_dir / "rpa_service_config.json"
    if not os.environ.get("REVERSAL_HEARTBEAT_INTERVAL_SEC") and _config_path.is_file():
        try:
            with open(_config_path, "r", encoding="utf-8") as _f:
                _cfg_data = json.load(_f)
            _cfg_interval = _cfg_data.get("heartbeat_interval_sec")
            if _cfg_interval is not None:
                HEARTBEAT_INTERVAL_SEC = float(_cfg_interval)
                logger.info("从配置文件读取心跳间隔: %.1fs", HEARTBEAT_INTERVAL_SEC)
        except Exception as _e:
            logger.warning("读取配置文件心跳间隔失败: %s，使用默认值", _e)

    heartbeat_holder: dict = {"publisher": None}
    try:
        logger.info("阶段1: 初始化云引擎配置（WebSocket + reversal heartbeat）...")
        cloud_engine_cfg = CloudEngineConfig()
        cloud_engine_cfg.access_key_id = ""
        cloud_engine_cfg.access_key_secret = ""
        cloud_engine_cfg.access_token = ""
        cloud_engine_cfg.bucket_name = ""
        cloud_engine_cfg.device_token = wy_robot_ws_config.robot_target_id
        cloud_engine_cfg.user_token = wy_robot_ws_config.user_client_id
        cloud_engine_cfg.function_invoker_cls_list = []
        cloud_engine_cfg.instance_id = ""
        cloud_engine_cfg.is_self_check_off = False
        cloud_engine_cfg.oss_endpoint = ""
        cloud_engine_cfg.region_id = ""
        cloud_engine_cfg.rpc_share_key = wy_robot_ws_config.rpc_share_key
        cloud_engine_cfg.run_mode = "LOCAL"
        cloud_engine_cfg.server_uri = wy_robot_ws_config.server_uri
        cloud_engine_cfg.verify_sign_enable = bool(wy_robot_ws_config.rpc_share_key)

        engine_core = CloudEngineCore()
        context = None
        gc.collect()

        class ITaskStatusCallback(RpaTaskStatusCallback):
            def on_finish_task(self, result: str):
                logger.info("结束任务")
                pub = heartbeat_holder.get("publisher")
                if pub:
                    pub.stop()
                engine_core.destroy_cloud_engine_runtime(context)

            def on_start_task(self):
                logger.info("开始任务")

        class EngineStatusCallback(EngineRemoteStatusCallback):
            def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
                logger.info("云上执行器注册完成，启动 reversal 心跳...")
                engine_core.register_task_status_listener(ITaskStatusCallback())
                engine_core.start_communication_with_cloud(engine_core.cloud_engine_context, "{}")
                remote_ws = _robot_ws_uri_for_notify(wy_robot_ws_config.server_uri)
                engine_core.notify_robot_active(
                    wy_robot_ws_config.robot_target_id,
                    channel_mode="websocket",
                    remote_server_uri=remote_ws,
                )
                heartbeat_holder["publisher"] = ReversalHeartbeatPublisher(
                    engine_core,
                    interval_sec=HEARTBEAT_INTERVAL_SEC,
                    res_id=HEARTBEAT_RES_ID,
                )
                heartbeat_holder["publisher"].start()

            def register_cloud_rpa_failed(self):
                logger.error("云上执行器创建失败")

            def on_cloud_process_destroy(self):
                logger.info("云上执行器已经销毁")
                pub = heartbeat_holder.get("publisher")
                if pub:
                    pub.stop()

        class MyRobotConnectionStatusListener(RobotConnectionStatusListener):
            def connect(self, context: CloudEngineContext):
                logger.info("已连接到 WebSocket 服务器")
                engine_core.create_cloud_engine_runtime(wy_robot_ws_config.config_id, EngineStatusCallback())

                robot_context = _build_robot_activity_context()
                model = ActivityRobotModel()
                model.init(robot_context)
                WebSocketCommunicationAdapter.get_instance().publish_message(
                    from_client=f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{wy_robot_ws_config.user_client_id}",
                    to_client=f"TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{wy_robot_ws_config.auto_mm_target_id}",
                    proto_model=model,
                )
                logger.info("已发送机器人活动通知")

            def disconnected(self):
                logger.warning("与 WebSocket 服务器断开连接")
                pub = heartbeat_holder.get("publisher")
                if pub:
                    pub.stop()

            def connect_failed(self, exception: str):
                logger.error("WebSocket 连接失败: %s", exception)

        callback = MyRobotConnectionStatusListener()
        engine_core.init_cloud_engine(config=cloud_engine_cfg, callback=callback)
        engine_core.register_task_status_listener(ITaskStatusCallback())
        logger.info(
            "WebSocket 机器人已启动；每 %.1fs 上抛 reversal_control resId=%s",
            HEARTBEAT_INTERVAL_SEC,
            HEARTBEAT_RES_ID,
        )
        engine_core.wait_until_shutdown()
    except Exception as exc:
        logger.error("wy_robot_reversal_heartbeat_websocket 失败: %s", exc)
        import traceback

        traceback.print_exc()
        raise
    finally:
        pub = heartbeat_holder.get("publisher")
        if pub:
            pub.stop()
