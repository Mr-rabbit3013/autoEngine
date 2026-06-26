# -*- coding:utf-8 -*-
# Time:2023/12/18 17:04
# Author:秋田
# FileName:cloud_rpa_run_context.py
# SoftWare:PyCharm
from engine_bridge.cloud_bridge.engine_context import EngineContext
from engine_core.engine_impl.engine_context_impl import CloudRpaContextImpl, BaseContext


class CloudRpaContext(CloudRpaContextImpl):
    FIND_TIMEOUT = 5.0

    WAIT_TIMEOUT = 5.0

    RPC_TIMEOUT = 120.0

    INTERVAL_TIME = 5.0

    def __init__(self):
        super().__init__()
        self.payload = {}
        self.key_name = ''
        self.rpc_key = ''
        self.verify_sign = ''
        self.engine_current_client = ''
        self.engine_client = {}
        self.current_devices_id = ''
        self.devices_list = {}
        self.node_tree_dict = {}
        self.custom_plugin_path = ''
        self.desensitized_ids = {}

        # 更新受保护变量列表
        self._protected_locals.extend([
            # 新添加的受保护变量
            '_rpc_key', '_verify_sign',
            '_engine_current_client', '_engine_client', '_current_devices_id',
            '_devices_list', '_custom_plugin_path'
            # 新添加的受保护变量
                             'rpc_key', 'verify_sign',
            'engine_current_client', 'engine_client', 'current_devices_id',
            'devices_list', 'custom_plugin_path', 'desensitized_ids'
        ])

    def initialize(self):
        self.payload = {}
        self.node_tree_dict = {}

    @property
    def payload(self):
        return self._payload

    @payload.setter
    def payload(self, value):
        self._payload = value

    @property
    def key_name(self):
        return self._key_name

    @key_name.setter
    def key_name(self, value):
        self._key_name = value

    @property
    def rpc_key(self):
        return self._rpc_key

    @rpc_key.setter
    def rpc_key(self, value):
        self._rpc_key = value

    @property
    def verify_sign(self):
        return self._verify_sign

    @verify_sign.setter
    def verify_sign(self, value):
        self._verify_sign = value

    @property
    def engine_current_client(self):
        return self._engine_current_client

    @engine_current_client.setter
    def engine_current_client(self, value):
        self._engine_current_client = value

    @property
    def engine_client(self):
        return self._engine_client

    @engine_client.setter
    def engine_client(self, value):
        self._engine_client = value

    @property
    def current_devices_id(self):
        return self._current_devices_id

    @current_devices_id.setter
    def current_devices_id(self, value):
        self._current_devices_id = value

    @property
    def devices_list(self):
        return self._devices_list

    @devices_list.setter
    def devices_list(self, value):
        self._devices_list = value

    @property
    def node_tree_dict(self):
        return self._node_tree_dict

    @node_tree_dict.setter
    def node_tree_dict(self, value):
        self._node_tree_dict = value

    @property
    def custom_plugin_path(self):
        return self._custom_plugin_path

    @custom_plugin_path.setter
    def custom_plugin_path(self, value):
        self._custom_plugin_path = value

    def get_locals(self, item):
        return self.task_context.__getattribute__(item)

    def get_system_locals(self, item):
        return self.__getattribute__(item)

    def append_locals(self, key, value, is_protected=False):
        if is_protected:
            self.append_system_locals(key, value, is_protected)
        else:
            self.task_context._append_locals_impl(key, value, is_protected)

    def append_system_locals(self, key, value, is_protected=False):
        self._append_locals_impl(key, value, is_protected)

    @staticmethod
    def set_app_cfg(result):
        CloudRpaContextImpl._set_app_cfg_impl(result)

    @staticmethod
    def get_app_cfg():
        return CloudRpaContextImpl._get_app_cfg_impl()

    @staticmethod
    def get_instance():
        if CloudRpaContext._g_instance is None:
            CloudRpaContext._g_instance = CloudRpaContext()
        return CloudRpaContext._g_instance

    @staticmethod
    def get_payload():
        return CloudRpaContextImpl.get_instance().payload

    def init(self, key_name, rpc_key, verify_sign):
        self.key_name = key_name
        self.rpc_key = rpc_key
        self.verify_sign = verify_sign

    def get_current_engine_context(self) -> EngineContext:
        try:
            from engine_core.client_devices_manager import client_device_manager

            current_context = client_device_manager.get_current_engine_context()
            if current_context:
                return current_context
            else:
                raise ValueError("error context ")
        except BaseException as e:
            print(e)

    def __getattr__(self, name):
        try:
            return self.task_context.__getattribute__(name)
        except AttributeError:
            return super().__getattribute__(name)

    @custom_plugin_path.setter
    def custom_plugin_path(self, value):
        self._custom_plugin_path = value


cloud_rpa_context = CloudRpaContext.get_instance()

if __name__ == '__main__':
    cloud_rpa_context.append_locals('aws', '1234')

    print(cloud_rpa_context.get_locals("aws"))

    cloud_rpa_context.append_locals('aws', '45y6')

    print(cloud_rpa_context.aws)

    cloud_rpa_context.aws = 'def'

    print(cloud_rpa_context.aws)

    cloud_rpa_context.clear_unprotected_variables()
    try:
        print(cloud_rpa_context.aws)
    except BaseException as e:
        print("aws error :" + str(e))
    try:
        print("payload: " + str(cloud_rpa_context.payload))
    except BaseException as e:
        print("payload err" + str(e))
    cloud_rpa_context.payload = {"test": "abc"}

    print(cloud_rpa_context.payload)

    cloud_rpa_context.initialize()

    print(cloud_rpa_context.payload)

    print(cloud_rpa_context.def_max_func_error_replay_times)
