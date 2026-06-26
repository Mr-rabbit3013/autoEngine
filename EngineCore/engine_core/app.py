# -*- coding:utf-8 -*-
# Time:2024/7/29 16:55
# Author:秋田
# FileName:app.py
# SoftWare:PyCharm
import random
import string


def ready_for_user(payload):
    from engine_core.engine_impl.app import ready_for_user_impl

    return ready_for_user_impl(payload)


def async_main_with_mqtt(targetId, client_id=None, logger_switch=True, ak='', sk='', instance_id='', rpc_signed='',
                         role='robot'):
    from engine_core.engine_impl.app import async_main_with_mqtt_impl
    return async_main_with_mqtt_impl(targetId, client_id, logger_switch, ak, sk, instance_id, rpc_signed, role)


def async_main_with_mqtt_token(targetId,
                               clientId=''.join(random.sample(string.digits + string.ascii_letters, 10)),
                               logger_switch=True,
                               ak='',
                               token='',
                               instance_id='',
                               rpc_signed='',
                               role='robot'):
    from engine_core.engine_impl.app import async_main_with_mqtt_token_impl
    return async_main_with_mqtt_token_impl(targetId, clientId, logger_switch, ak, token, instance_id, rpc_signed, role)


def async_main_with_websocket(targetId, ws_url, client_id=None, logger_switch=True, role='robot'):
    """
    使用 WebSocket 方式连接引擎的入口。

    注意：WebSocket 模式下不需要 AK/SK，仅依赖 WebSocket 客户端连接地址 ws_url。
    当前 EngineCore 内部使用 WebSocket driver 实现。
    """
    from engine_core.engine_impl.app import async_main_with_websocket_impl
    return async_main_with_websocket_impl(targetId, ws_url, client_id, logger_switch, role)


def async_main_with_websocket_token(targetId,
                                    ws_url,
                                    clientId=''.join(random.sample(string.digits + string.ascii_letters, 10)),
                                    logger_switch=True,
                                    token='',
                                    role='robot'):
    """
    使用 WebSocket + token 方式连接引擎的入口。

    注意：WebSocket 模式下不需要 AK/SK/instance_id，仅依赖 WebSocket 地址和 token。
    当前 EngineCore 内部使用 WebSocket driver 实现。
    """
    from engine_core.engine_impl.app import async_main_with_websocket_token_impl
    return async_main_with_websocket_token_impl(targetId, ws_url, clientId, logger_switch, token, role)


def set_user_agent_message_callback(user_agent_callback):
    from engine_core.engine_impl.app import set_user_agent_message_callback_impl
    set_user_agent_message_callback_impl(user_agent_callback)
