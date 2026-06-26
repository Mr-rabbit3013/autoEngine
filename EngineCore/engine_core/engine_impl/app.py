# -*- coding:utf-8 -*-
# Time:2024/7/29 16:55
# Author:秋田
# FileName:app.py
# SoftWare:PyCharm
import atexit
import random
import string
import time
import uuid

from engine_bridge.cloud_bridge import TextUtils
from engine_bridge.cloud_bridge.engine_context import EngineContext
from engine_core.client_devices_manager import client_device_manager
from engine_core.engine_impl.drivers.websocket_driver import WebSocketClientDriver
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context

DEF_TOPIC_SERVER = "GID_CHAT_RPA_TASK_CMD@@@"

DEF_TOPIC_CLIENT = "RPA_"


def progress_exit_handler():
    print("程序正在退出...")
    if cloud_rpa_context.current_robot_driver_adapter is not None:
        print("程序正在退出结束命令")
        cloud_rpa_context.current_robot_driver_adapter.push_exit_msg()
    cloud_rpa_context.logger_comm.info("日志关闭")
    cloud_rpa_context.logger.info("日志关闭")
    cloud_rpa_context.logger.remove(None)
    cloud_rpa_context.logger_comm.remove(None)


def ready_callback(payload):
    if payload.get("data", None) is None or payload['data'].get('payload', None) is None:
        cloud_rpa_context.logger.warning("payload  is None")
    else:
        cloud_rpa_context.append_system_locals("payload", payload['data']['payload'])
    device_id = payload.get("data", {}).get("deviceId")
    engine_support_types = payload.get("data", {}).get("engineSupportTypes")
    engine_connect_way = payload.get("data", {}).get("engineConnectWay")
    engine_device = payload.get("data", {}).get('engineRunDevice', 'LOCAL')
    if isinstance(engine_support_types, str):
        engine_context = EngineContext(device_id, engine_support_types, engine_connect_way=engine_connect_way)
        engine_context.engine_remote_devices = engine_device
        cloud_rpa_context.append_system_locals('engine_client',
                                        {f"{device_id}": {f"{device_id}_{engine_support_types}": engine_context}})
        cloud_rpa_context.append_system_locals('engine_current_client', f"{device_id}_{engine_support_types}")
    elif isinstance(engine_support_types, list):
        engine_contexts = {}
        engine = ''
        for engine in engine_support_types:
            engine_context = EngineContext(device_id, engine, engine_connect_way=engine_connect_way)
            engine_contexts.update({f"{device_id}_{engine}": engine_context})
        cloud_rpa_context.append_system_locals('engine_client', {f"{device_id}": engine_contexts})
        cloud_rpa_context.append_system_locals('engine_current_client', f"{device_id}_{engine}")
    else:
        raise ValueError("un support value about engine")
    cloud_rpa_context.is_running = True


def ready_for_user_impl(payload):
    # 用户交互页面
    if payload.get("data", None) is None or payload['data'].get('payload', None) is None:
        cloud_rpa_context.logger.warning("payload  is None")
    else:
        cloud_rpa_context.append_system_locals("payload", payload['data']['payload'])
    device_id = payload.get("data", {}).get("deviceId")
    engine_support_types = payload.get("data", {}).get("engineSupportTypes")
    engine_connect_way = payload.get("data", {}).get("engineConnectWay")
    engine_device = payload.get("data", {}).get('engineRunDevice', 'LOCAL')
    if isinstance(engine_support_types, str):
        engine_context = EngineContext(device_id, engine_support_types, engine_connect_way=engine_connect_way)
        engine_context.engine_remote_devices = engine_device
        cloud_rpa_context.append_system_locals('engine_client',
                                        {f"{device_id}": {f"{device_id}_{engine_support_types}": engine_context}})
        cloud_rpa_context.append_system_locals('engine_current_client', f"{device_id}_{engine_support_types}")
    elif isinstance(engine_support_types, list):
        engine_contexts = {}
        engine = ''
        for engine in engine_support_types:
            engine_context = EngineContext(device_id, engine, engine_connect_way=engine_connect_way)
            engine_contexts.update({f"{device_id}_{engine}": engine_context})
        cloud_rpa_context.append_system_locals('engine_client', {f"{device_id}": engine_contexts})
        cloud_rpa_context.append_system_locals('engine_current_client', f"{device_id}_{engine}")
    else:
        raise ValueError("un support value about engine")


def async_main_with_mqtt_impl(targetId, client_id=None, logger_switch=True, ak='', sk='', instance_id='', rpc_signed='',
                              role='robot'):
    raise RuntimeError("MQTT 协议 driver 已移除，请改用 async_main_with_websocket_impl")


def async_main_with_mqtt_token_impl(targetId,
                                    clientId=''.join(random.sample(string.digits + string.ascii_letters, 10)),
                                    logger_switch=True,
                                    ak='',
                                    token='',
                                    instance_id='',
                                    rpc_signed='',
                                    role='robot'):
    raise RuntimeError("MQTT 协议 driver 已移除，请改用 async_main_with_websocket_token_impl")


def async_main_with_websocket_impl(targetId, ws_url, client_id=None, logger_switch=True, role='robot'):
    """
    WebSocket 方式连接引擎的实现入口。

    参数:
        targetId: 目标设备 ID
        ws_url:   WebSocket 客户端连接地址
        client_id: 客户端 ID（可选）
        logger_switch: 是否保留日志
        role: 角色（robot / user）

    说明:
        这里使用 WebSocketClientDriver 作为底层通信驱动，
        并在 client_device_manager 中进行注册，与 MQTT 驱动的行为保持一致：
        - register_client 始终注册；
        - 仅当 role == 'user' 时 add_user_client。
    """
    if cloud_rpa_context.is_running:
        return

    # 生成 client_id（与 MQTT 实现保持一致的默认规则）
    if TextUtils.isEmpty(client_id):
        device_id = ''.join(random.sample(string.digits + string.ascii_letters, 10))
        client_id = f"{DEF_TOPIC_CLIENT}{device_id}"

    logger_app = cloud_rpa_context.logger
    atexit.register(progress_exit_handler)
    cloud_rpa_context.current_devices_id = targetId
    cloud_rpa_context.devices_list.update({targetId: ""})
    cloud_rpa_context.append_system_locals("clientId", DEF_TOPIC_SERVER + targetId)
    driver_targetId = targetId
    traceId = str(uuid.uuid4()).replace("-", "")

    # 创建 WebSocket 驱动并注册到设备管理器
    ws_driver = WebSocketClientDriver(
        ws_url=ws_url,
        client_id=client_id,
        target_id=driver_targetId,
        trace_id=traceId,
        sign_key_name='',
        verify_sign=True,
        role=role,
    )

    client_device_manager.register_client(targetId, ws_driver)
    # 与 MQTT 实现对齐：仅当 role 为 user 时注册 user_client
    if role == 'user':
        client_device_manager.add_user_client(targetId, ws_driver)

    # 等待远程 envReady 信号
    max_retry = 600
    while not cloud_rpa_context.is_running and max_retry > 0:
        time.sleep(1)
        max_retry -= 1
    logger_app.info("websocket_client.is_running")
    if not cloud_rpa_context.is_running:
        logger_app.error("WebSocket 初始化失败,请检查网络是否正常")
        raise RuntimeError("请检查网络是否正常，长时间未能链接到机器人")
    if not logger_switch:
        logger_app.info("日志关闭")
        logger_app.remove(None)


def async_main_with_websocket_token_impl(targetId,
                                         ws_url,
                                         clientId=''.join(
                                             random.sample(string.digits + string.ascii_letters, 10)),
                                         logger_switch=True,
                                         token='',
                                         role='robot'):
    """
    WebSocket + token 方式连接引擎的实现入口。

    当前实现中 token 未直接参与连接，仅作为预留参数，后续可扩展为拼接到 ws_url 的查询参数。
    在注册 client / user client 的逻辑上，与 async_main_with_mqtt_token_impl 保持一致：
    - 始终 register_client
    - 仅当 role == 'user' 时 add_user_client
    """
    # TODO: 按需将 token 拼接到 ws_url，例如 ws_url += f\"?token={token}\"
    if cloud_rpa_context.is_running:
        return

    logger_app = cloud_rpa_context.logger
    atexit.register(progress_exit_handler)
    cloud_rpa_context.current_devices_id = targetId
    cloud_rpa_context.devices_list.update({targetId: ""})
    cloud_rpa_context.append_system_locals("clientId", DEF_TOPIC_SERVER + targetId)
    driver_targetId = targetId
    client_id = f"{DEF_TOPIC_SERVER}{clientId}"
    traceId = str(uuid.uuid4()).replace("-", "")

    # WebSocket 模式下暂不做签名校验控制开关，默认与 MQTT token 实现保持一致
    is_rpc_signed = True

    ws_driver = WebSocketClientDriver(
        ws_url=ws_url,
        client_id=clientId,
        target_id=driver_targetId,
        trace_id=traceId,
        sign_key_name='',
        verify_sign=is_rpc_signed,
        role=role,
    )

    client_device_manager.register_client(targetId, ws_driver)
    if role == 'user':
        client_device_manager.add_user_client(targetId, ws_driver)

    # 等待远程 envReady 信号
    max_retry = 600
    while not cloud_rpa_context.is_running and max_retry > 0:
        time.sleep(1)
        max_retry -= 1
    logger_app.info("websocket_client.is_running")
    if not cloud_rpa_context.is_running:
        logger_app.error("WebSocket 初始化失败,请检查网络是否正常")
        raise RuntimeError("请检查网络是否正常，长时间未能链接到机器人")
    if not logger_switch:
        logger_app.info("日志关闭")
        logger_app.remove(None)

def set_user_agent_message_callback_impl(user_agent_callback):
    client_device_manager.set_user_agent_callback(user_agent_callback)
