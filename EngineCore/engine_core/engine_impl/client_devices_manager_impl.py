# -*- coding:utf-8 -*-
# Time:3/24/25 PM4:13
# Author:秋田
# FileName:client_devices_manager.py
# SoftWare:PyCharm
import os
import threading
from typing import Dict, Union, Any


from engine_api.events import event_handler
from engine_bridge.cloud_bridge.engine_context import EngineContext
from engine_core import cloud_rpa_context
from engine_core.engine_bridge_remote.user_reversal_control import init_event_handler
from engine_core.engine_impl.drivers.driver_observatble.system_controller_driver_listener import SystemDriverListener
from engine_core.engine_impl.engine_client_adapter import DriverAdapter


class ClientDeviceManagerImpl(object):
    """多设备管理"""

    def __init__(self):
        self.engine_clients: Dict[str, Dict[str, Union[EngineContext, DriverAdapter]]] = {}
        self.engine_robot_clients: Dict[str, Dict[str, Union[EngineContext, DriverAdapter]]] = {}
        self.engine_user_clients: Dict[str, Union[EngineContext, DriverAdapter]] = {}
        self.engine_system_clients: SystemDriverListener = SystemDriverListener()
        self.engine_current_client = ""
        self.engine_system_callback = []
        self._message_queue = []
        self.user_agent_callback = None
        init_event_handler()

    def get_system_clients(self) -> SystemDriverListener:
        return self.engine_system_clients

    def add_system_callback(self, callback):
        """
        添加一个回调函数到列表中。

        :param callback: 要添加的回调函数
        """
        if callable(callback) and callback not in self.engine_system_callback:
            self.engine_system_callback.append(callback)
            print(f"回调函数 {callback.__name__} 已添加。")
        else:
            print("无效的回调函数或该函数已存在。")

    def remove_system_callback(self, callback):
        """
        从列表中移除一个回调函数。

        :param callback: 要移除的回调函数
        """
        if callback in self.engine_system_callback:
            self.engine_system_callback.remove(callback)
            print(f"回调函数 {callback.__name__} 已移除。")
        else:
            print("指定的回调函数不在列表中。")

    def get_engine_robot_clients(self):
        return self.engine_robot_clients

    def get_device(self, client_id: str) -> DriverAdapter:
        """获取设备实例"""
        return self.engine_clients.get(client_id).get("device")

    def get_engine_Context(self, client_id: str) -> DriverAdapter:
        """获取设备实例"""
        return self.engine_clients.get(client_id).get("context")

    def get_engine_robot_client_ids(self, client_id):
        return list(self.engine_robot_clients.get(client_id).keys())

    def get_current_engine_context(self):
        from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
        engine_client = self.engine_robot_clients.get(cloud_rpa_context.current_devices_id)
        if engine_client is not None:
            engine_context = engine_client.get(cloud_rpa_context.engine_current_client)
            return engine_context
        return None

    def remove_device(self, client_id: str):
        """移除设备"""
        device = self.engine_clients.pop(client_id, None)
        if not device:
            return
        try:
            # 兼容 MQTT/WebSocket 等不同 driver 的关闭方式
            if hasattr(device, "mqtt_client") and getattr(device, "mqtt_client", None) is not None:
                device.mqtt_client.disconnect()
            elif hasattr(device, "ws_app") and getattr(device, "ws_app", None) is not None:
                try:
                    device.ws_app.close()
                except Exception:
                    pass
        except Exception:
            pass

    def is_has_robot_client(self):
        if len(self.engine_robot_clients) > 0:
            return True
        else:
            return False

    def is_has_user_client(self):
        if len(self.engine_user_clients) > 0:
            return True
        else:
            return False

    def switch_robot_client(self, robot_id):
        if robot_id in self.engine_robot_clients.keys():
            cloud_rpa_context.current_devices_id = robot_id

            engine_id = next(iter(self.engine_robot_clients.get(robot_id)), "")
            cloud_rpa_context.engine_current_client = engine_id
            return engine_id
        raise BaseException("切换失败")

    def switch_current_controller_robot_engine(self, engine_id: str):
        if engine_id in self.get_engine_robot_client_ids(cloud_rpa_context.current_devices_id):
            cloud_rpa_context.engine_current_client = engine_id
        else:
            raise ValueError(f'切换引擎失败，无可用的引擎{engine_id}')

    def add_user_client(self, client_id: str, engine_client):
        self.engine_user_clients.update({client_id: engine_client})

    def get_user_client(self):
        return self.engine_user_clients

    def register_client(self, client_id, engine_client):
        self.engine_clients.update({client_id: engine_client})

    def unregister_client(self, client_id):
        self.engine_clients[client_id] = None

    def register_robot_client(self, client_id, engine_client):
        self.engine_robot_clients.update({client_id: engine_client})

    def unregister_robot_client(self, client_id):
        self.engine_robot_clients[client_id] = None

    def notify_script_running(self):
        cloud_rpa_context.is_running = True

    def set_user_agent_callback(self, callback):
        self.user_agent_callback = callback

    def call_event_handler(self, method_name: str, parameters):
        func = event_handler.get(method_name)
        if func:
            func(parameters)

    def call_event_user_input(self, from_topic: str, message: str):
        if self.user_agent_callback:
            self.user_agent_callback(from_topic, message)

    def notify_user_message(self, action_id: str, message: str):
        """
        发送用户请求

        :param action_id:
        :param message:
        :return:
        """
        if self.engine_user_clients:
            for engine_client_key in self.engine_clients.keys():
                driver = self.engine_user_clients.get(engine_client_key)
                if isinstance(driver, DriverAdapter):
                    return driver.call_remote(action_id, message, cloud_rpa_context.RPC_TIMEOUT)
        return None

    def activity_engine_client_device(self, target_id, role):
        # todo activity devices
        # 将目标函数封装到新线程中
        def async_task():
            # MQTT driver 已移除，统一改用 WebSocket driver。
            from engine_core.app import async_main_with_websocket_token

            ws_url = (
                os.getenv("WS_URL")
                or os.getenv("WSURL")
                or os.getenv("SERVER_URI")
                or os.getenv("SERVERURI")
                or os.getenv("SERVER_URI".lower())
                or "ws://127.0.0.1:8765"
            )

            async_main_with_websocket_token(
                targetId=target_id,
                ws_url=ws_url,
                clientId=os.getenv("CLIENTID") or os.getenv("clientId".upper()),
                logger_switch=True,
                token=os.getenv("ACCESSTOKEN") or os.getenv("accessToken".upper()) or "",
                role=role,
            )

        if target_id not in self.engine_clients.keys():
            # 创建并启动线程
            thread = threading.Thread(target=async_task)
            thread.start()
            pass
        else:
            self.engine_clients[target_id].push_config()

    def get_engine_clients(self):
        return self.engine_clients

    def switch_engine_context_by_type(self, engine_type='webdriver'):
        try:
            normalized = (engine_type or '').strip().lower()
            aliases = {normalized}
            if normalized == 'appium':
                aliases.add('phone')
            elif normalized == 'phone':
                aliases.add('appium')
            robot_list = list(self.engine_robot_clients.get(cloud_rpa_context.current_devices_id).keys())
            for robot_type in robot_list:
                rt = robot_type.lower()
                if any(rt.endswith(alias) for alias in aliases):
                    self.switch_current_controller_robot_engine(robot_type)
                    return robot_type.lower()
        except BaseException:
            raise BaseException("切换引擎失败")


    def switch_engine_context_by_engine_id(self, engine_id: str = '') -> str:
        """
        根据 engine_id 切换机器人及引擎。
        engine_id 格式：
            - 带下划线：robotid_engineid → 先切机器人再切引擎
            - 无下划线：robotid          → 仅切机器人
        """
        robot_id = engine_id.rsplit('_', 1)[0]
        engine_id_part = engine_id.rsplit('_', 1)[1]
        try:
            # 1. 切换机器人
            self.switch_robot_client(robot_id)

            # 2. 如果有 engine_id，再切引擎
            if engine_id_part and engine_id_part.strip():
                return self.switch_engine_context_by_type(engine_type=engine_id_part.strip())

            return robot_id  # engine_id 为空，无需切引擎
        except Exception as e:
            raise RuntimeError(f"切换引擎失败：{engine_id} -> {e}") from e
