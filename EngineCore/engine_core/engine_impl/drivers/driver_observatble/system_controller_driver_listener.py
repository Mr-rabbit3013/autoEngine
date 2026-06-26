# -*- coding:utf-8 -*-
# Time:3/25/25 AM10:29
# Author:秋田
# FileName:user_controller_driver_listener.py
# SoftWare:PyCharm
import json5 as json

from engine_bridge.cloud_bridge.engine_context import EngineContext
from engine_core.engine_impl.beans.action_done_proto_model import UploadProtoModel
from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
from engine_core.engine_impl.drivers.driver_observatble import DriverListener
from engine_core.logger import logger


class SystemDriverListener(DriverListener):
    """系统监听器（与具体协议无关）。"""

    def __init__(self, driver=None, driver_name=None, driver_topic="@@@system", driver_role=None):
        super().__init__(driver, driver_name, driver_topic, driver_role)

    def connect_complete(self, is_reconnect: bool) -> None:
        """连接/重连完成回调

        Args:
            is_reconnect: 是否为重新连接
        """
        pass

    def connection_lost(self, cause: Exception) -> None:
        """连接异常断开回调

        Args:
            cause: 断开原因异常对象
        """
        pass

    def connect_failed(self, exception: Exception) -> None:
        """连接失败回调

        Args:
            exception: 连接失败异常
        """
        pass

    def driver_ready(self, driver, payload) -> None:
        """收到指定主题消息的回调

        Args:
            topic: 消息主题
            message: 消息内容
        """
        """收到指定主题消息的回调

                Args:
                    payload: 消息内容
                """
        # fixme 优化设备中心相关
        if isinstance(payload, str):
            payload = json.dumps(payload)
        elif not isinstance(payload, dict):
            raise ValueError("入参异常")
        if payload.get("data", None) is None or payload['data'].get('payload', None) is None:
            logger.warning("payload  is None")
        else:
            #
            cloud_rpa_context.append_system_locals("payload", payload['data']['payload'])
        device_id = str(payload.get("data", {}).get("deviceId"))
        logger.info(f'远程设备准备完成，deviceId={device_id}')
        engine_support_types = payload.get("data", {}).get("engineSupportTypes")
        engine_connect_way = payload.get("data", {}).get("engineConnectWay")
        engine_device = payload.get("data", {}).get('engineRunDevice', 'LOCAL')
        engine_clients = {}
        if isinstance(engine_support_types, str):
            engine_context = EngineContext(device_id, engine_support_types, engine_connect_way=engine_connect_way,
                                           role=driver.role)
            engine_context.engine_remote_devices = engine_device
            engine_clients.update({f"{device_id}": {f"{device_id}_{engine_support_types}": engine_context}})
            cloud_rpa_context.append_system_locals('engine_current_client', f"{device_id}_{engine_support_types}")
        elif isinstance(engine_support_types, list):
            # 支持多个驱动的
            engine_contexts = {}
            engine = ''
            for engine in engine_support_types:
                engine_context = EngineContext(device_id, engine, engine_connect_way=engine_connect_way,
                                               role=driver.role)
                engine_contexts.update({f"{device_id}_{engine}": engine_context})
            engine_clients.update({f"{device_id}": engine_contexts})
            cloud_rpa_context.append_system_locals('engine_current_client', f"{device_id}_{engine}")
        else:
            raise ValueError("un support value about engine")
        from engine_core.client_devices_manager import client_device_manager
        client_device_manager.register_robot_client(device_id, engine_clients)
        pass

    def notify_message_to_topic(self, from_topic, message):
        """
            处理单个消息（包括重组后的完整消息）。
        """
        try:
            payload = message
            if not isinstance(message, dict):
                payload = json.loads(message)
        except BaseException as e:
            logger.exception(e)
            return
        action = payload.get('action', None)
        action_id = payload.get('actionId', None)
        result = payload.get('data', None)
        if action == 'uploadActionData':
            logger.info(f'[uploadActionData],payload={str(payload)}')
            self.driver.clear_done_action_id(action_id, result)
        elif action == 'switchDevices':
            logger.info(f'[switchDevices],payload={str(payload)}')
            self.switch_devices(payload)
        elif action == 'eventAction':
            from engine_core.client_devices_manager import client_device_manager
            logger.info(f'[eventHandler],payload={payload}')
            data = payload.get('data', None)
            method_name = data.get('methodName', None)
            parameters = data['params']
            client_device_manager.call_event_handler(method_name, parameters)
            action_done_proto = UploadProtoModel()
            action_done_proto.actionId = payload.get('actionId', '')
            self.driver.p2p_push_message(payload.get('eventFromTopic', self.driver.device_p2p_topic),
                                         action_done_proto)
        return True

    def get_current_topic(self) -> str:
        """获取当前订阅的主题

        Returns:
            当前订阅的主题名称
        """
        return self.topic

    def get_current_roles(self) -> str:
        """获取当前订阅的主题

        Returns:
            当前订阅的主题名称
        """
        return 'user'

    def switch_devices(self, payload):
        pass
