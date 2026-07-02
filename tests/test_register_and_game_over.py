# -*- coding:utf-8 -*-
# Time:6/30/26
# Author:秋田
# FileName:test_register_and_game_over.py
# SoftWare:PyCharm
"""
注册 + 对局结束事件上抛 测试

流程：
  1. 初始化引擎 + 触发远端注册接口
  2. 睡眠 2 分钟
  3. 直接上抛对局结束事件 (EVENT_GAME_OVER)

使用方式：
  python tests/test_register_and_game_over.py
"""
import json
import os
import sys
import time

from engine_api.remote.remote_controller import invoke_native_method
from engine_core import finish_script, cloud_rpa_context
from engine_core.app import async_main_with_websocket
from engine_core.client_devices_manager import client_device_manager
from engine_core.logger import logger

from auto_engine_client.cloud_engine_core import CloudEngineCore
from auto_engine_client.models.action_event_model import ActionEventModel

# ── 配置 ──────────────────────────────────────────────────────
WS_URL = os.environ.get("RPA_WS_URL", "ws://192.168.58.27:8765")
TARGET_ID = os.environ.get("RPA_TARGET_ID", "10AD952G9H000G2")
DEVICE_ID = os.environ.get("RPA_DEVICE_ID", TARGET_ID)
SLEEP_SECONDS = 10  # 注册后等待 2 分钟

# 反控协议常量
VIEW_ID_REVERSAL_CONTROL = "reversal_control"
METHOD_COMMON_USER_REVERSAL_CONTROL = "common_user_reversal_control"
EVENT_GAME_OVER = "EVENT_GAME_OVER"


def switch_automator_robot():
    robot_list = list(client_device_manager.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
    for robot_type in robot_list:
        if robot_type.endswith("automation"):
            client_device_manager.switch_engine_context_by_engine_id(robot_type)
            break


def _get_engine_core() -> CloudEngineCore:
    """获取 CloudEngineCore 单例"""
    return CloudEngineCore()


def _register_device():
    """Step 1: 触发远端注册接口"""
    print("=" * 60)
    print("Step 1: 触发远端注册接口")
    print("=" * 60)

    from rpa_service_app.game_hall.game_entry_module import register_device

    data = json.dumps({
        "device_id": DEVICE_ID,
        "ws_port": 8766,
        "target_id": TARGET_ID,
        "role": "mobile",
    })
    result_str = register_device(data)
    try:
        result = json.loads(result_str)
        code = result.get("code", -1)
        msg = result.get("message", "")
        print("  register_device 返回: code={} message={}".format(code, msg))
        return code == 0
    except Exception:
        print("  register_device 返回: {}".format(result_str[:200]))
        return False


def _init_engine():
    """初始化引擎：WS 连接 + init_cloud_engine + start_communication_with_cloud

    async_main_with_websocket 只建立 WS 连接并等待 envReady，
    不创建 CloudEngineCore 的 context / runtime_client。
    此处补上 init_cloud_engine + start_communication_with_cloud，
    使 post_cloud_rpa_event 可用。
    """
    from auto_engine_client.cloud_engine_core import CloudEngineCore
    from auto_engine_client.models.activity_robot_model import ActivityRobotModel
    from auto_engine_client.clients.callback.client_callback import EngineRemoteStatusCallback
    from auto_engine_client.clients.callback.irobot_connection_status_listener import RobotConnectionStatusListener
    from auto_engine_client.models.robot_client_model import RobotClientModel
    from auto_engine_client.models.cloud_engine_config_model import CloudEngineConfig
    from auto_engine_client.clients.websocket_comm_adapter import WebSocketCommunicationAdapter

    engine_core = CloudEngineCore()

    # 如果 context 已存在，说明 init_cloud_engine 已被调用过
    if engine_core.cloud_engine_context is not None:
        print("  CloudEngineCore context 已存在，跳过 init_cloud_engine")
        return

    # 构造配置
    cfg = CloudEngineConfig()
    cfg.access_key_id = ""
    cfg.access_key_secret = ""
    cfg.access_token = ""
    cfg.bucket_name = ""
    cfg.device_token = TARGET_ID
    cfg.user_token = ""
    cfg.function_invoker_cls_list = []
    cfg.instance_id = ""
    cfg.is_self_check_off = False
    cfg.oss_endpoint = ""
    cfg.region_id = ""
    cfg.rpc_share_key = ""
    cfg.run_mode = "LOCAL"
    cfg.server_uri = WS_URL
    cfg.verify_sign_enable = False

    # 定义回调
    class EngineStatusCallback(EngineRemoteStatusCallback):
        def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
            print('云上执行器注册完成，启动通信...')
            engine_core.start_communication_with_cloud(engine_core.cloud_engine_context, "{}")
            engine_core.notify_robot_active(TARGET_ID)

        def register_cloud_rpa_failed(self):
            print('云上执行器注册失败')

        def on_cloud_process_destroy(self):
            print('云上执行器已销毁')

    class ConnectionListener(RobotConnectionStatusListener):
        def connect(self, context):
            print('已连接到 WebSocket 服务器')
            engine_core.create_cloud_engine_runtime("", EngineStatusCallback())

            class RobotId:
                role = "robot"
                device_id = ""
            robot_context = RobotId()
            robot_context.device_id = TARGET_ID
            model = ActivityRobotModel()
            model.init(robot_context)
            try:
                WebSocketCommunicationAdapter.get_instance().publish_message(
                    from_client="TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(cfg.user_client_id or TARGET_ID),
                    to_client="TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(TARGET_ID),
                    proto_model=model,
                )
            except Exception:
                pass

        def disconnected(self):
            print('与 WebSocket 服务器断开连接')

        def connect_failed(self, exception):
            print('WebSocket 连接失败: {}'.format(exception))

    # init_cloud_engine
    engine_core.init_cloud_engine(config=cfg, callback=ConnectionListener())
    print("  init_cloud_engine 完成")


def _build_and_post_event(engine_core: CloudEngineCore, res_id: str, text: str):
    """构造反控事件并上抛"""
    # 等待 runtime client 就绪（由 register_cloud_rpa_complete 回调创建）
    for i in range(60):
        if engine_core.cloud_engine_runtime_client is not None:
            break
        time.sleep(1)
    else:
        raise RuntimeError("cloud_engine_runtime_client 未就绪（等待60秒超时）")

    params = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": res_id,
        "text": text,
    }
    rid = str(DEVICE_ID or "").strip()
    if rid:
        params["robotId"] = rid

    event = ActionEventModel()
    event.data.methodName = METHOD_COMMON_USER_REVERSAL_CONTROL
    event.data.params = params

    engine_core.post_cloud_rpa_event(event)
    logger.info("已上抛事件: resId=%s", res_id)


def _emit_game_over():
    """Step 3: 直接上抛对局结束事件（不做感知检测，直接认为游戏已结束）"""
    print("=" * 60)
    print("Step 3: 上抛对局结束事件 (EVENT_GAME_OVER)")
    print("=" * 60)

    engine_core = _get_engine_core()
    if engine_core is None:
        print("  ❌ engine_core 未就绪，无法上抛")
        return False

    perception_data = {
        "event_type": EVENT_GAME_OVER,
        "cards": [],
        "screenshot_url": "",
        "error": None,
    }
    text = json.dumps(perception_data, ensure_ascii=False)

    try:
        _build_and_post_event(engine_core, EVENT_GAME_OVER, text)
        print("  ✅ EVENT_GAME_OVER 已上抛")
        return True
    except Exception as e:
        print("  ❌ 上抛失败: {}".format(e))
        return False


if __name__ == "__main__":
    try:
        # 初始化引擎
        print("初始化引擎: WS_URL={} TARGET_ID={}".format(WS_URL, TARGET_ID))
        async_main_with_websocket(targetId=TARGET_ID, ws_url=WS_URL, logger_switch=True, role='robot')
        switch_automator_robot()
        _init_engine()

        # Step 1: 注册
        reg_ok = _register_device()

        # Step 2: 睡眠 2 分钟
        print()
        print("=" * 60)
        print("Step 2: 等待 {} 秒".format(SLEEP_SECONDS))
        print("=" * 60)
        time.sleep(SLEEP_SECONDS)

        # Step 3: 上抛对局结束
        emit_ok = _emit_game_over()

        # 汇总
        print()
        print("=" * 60)
        print("  [{}] Step 1 注册".format("PASS" if reg_ok else "FAIL"))
        print("  [{}] Step 3 对局结束上抛".format("PASS" if emit_ok else "FAIL"))
        print("=" * 60)

    except BaseException as e:
        print(e)
    finally:
        finish_script(json.dumps({
            'SIRIUS': {
                'completionProgress': 0,
                'msg': '测试结束',
                'taskStatus': True,
            },
        }))
