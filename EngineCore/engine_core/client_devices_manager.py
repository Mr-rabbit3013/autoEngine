# -*- coding:utf-8 -*-
# Time:3/24/25 PM4:13
# Author:秋田
# FileName:client_devices_manager.py
# SoftWare:PyCharm

from engine_core.engine_impl.client_devices_manager_impl import ClientDeviceManagerImpl
from engine_core.engine_impl.engine_client_adapter import DriverAdapter


class ClientDeviceManager(ClientDeviceManagerImpl):
    """多设备管理"""

    def __init__(self):
        super().__init__()

    def get_system_clients(self):
        return super().get_system_clients()

    def add_system_callback(self, callback):
        """
        添加一个回调函数到列表中。

        :param callback: 要添加的回调函数
        """
        super().add_system_callback(callback)

    def remove_system_callback(self, callback):
        """
        从列表中移除一个回调函数。

        :param callback: 要移除的回调函数
        """
        super().remove_system_callback(callback)

    def get_engine_robot_clients(self):
        return super().get_engine_robot_clients()

    def get_device(self, client_id: str) -> DriverAdapter:
        """获取设备实例"""
        return super().get_device(client_id)

    def get_engine_Context(self, client_id: str) -> DriverAdapter:
        """获取设备实例"""
        return super().get_engine_Context(client_id)

    def get_engine_robot_client_ids(self, client_id):
        return super().get_engine_robot_client_ids(client_id)

    def get_current_engine_context(self):
        return super().get_current_engine_context()

    def remove_device(self, client_id: str):
        return super().remove_device(client_id)

    def is_has_robot_client(self):
        return super().is_has_robot_client()

    def is_has_user_client(self):
        return super().is_has_user_client()

    def switch_current_controller_robot_engine(self, engine_id: str):
        return super().switch_current_controller_robot_engine(engine_id)

    def add_user_client(self, client_id: str, engine_client):
        return super().add_user_client(client_id, engine_client)

    def get_user_client(self):
        return super().get_user_client()

    def register_client(self, client_id, engine_client):
        return super().register_client(client_id, engine_client)

    def unregister_client(self, client_id):
        return super().unregister_client(client_id)

    def register_robot_client(self, client_id, engine_client):
        return super().register_robot_client(client_id, engine_client)

    def unregister_robot_client(self, client_id):
        return super().unregister_robot_client(client_id)

    def notify_script_running(self):
        return super().notify_script_running()

    def set_user_agent_callback(self, callback):
        return super().set_user_agent_callback(callback)

    def call_event_handler(self, method_name: str, parameters):
        return super().call_event_handler(method_name, parameters)

    def call_event_user_input(self, from_topic: str, message: str):
        return super().call_event_user_input(from_topic, message)

    def notify_user_message(self, action_id: str, message: str):
        """
        发送用户请求

        :param action_id:
        :param message:
        :return:
        """
        return super().notify_user_message(action_id, message)

    def activity_engine_client_device(self, target_id, role):
        # todo activity devices
        # 将目标函数封装到新线程中
        return super().activity_engine_client_device(target_id, role)

    def get_engine_clients(self):
        return super().get_engine_clients()

    def switch_engine_context_by_type(self, engine_type='webdriver'):
        return super().switch_engine_context_by_type(engine_type)

    def switch_engine_context_by_engine_id(self, engine_id=''):
        return super().switch_engine_context_by_engine_id(engine_id)


client_device_manager = ClientDeviceManager()
