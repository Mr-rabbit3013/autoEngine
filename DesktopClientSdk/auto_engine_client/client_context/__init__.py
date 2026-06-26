# -*- coding:utf-8 -*-
# Time:7/2/25 PM3:30
# Author:秋田
# FileName:__init__.py.py
# SoftWare:PyCharm
import json
import threading

from auto_engine_client.clients.base_engine_client import BaseEngineClient
from func_timeout import func_set_timeout

from auto_engine_client.models.action_event_model import ActionEventModel

from auto_engine_client.client_context.test_context import TestContext


class QueryRemoteContextEventHandler(object):
    event_obj = threading.Event()
    is_done = False
    reversal_callback = None
    function_param = None


query_context_handler = QueryRemoteContextEventHandler()


@func_set_timeout(300)
def wait_for_user_reversal():
    query_context_handler.function_param = None
    query_context_handler.event_obj.wait()
    query_context_handler.event_obj.clear()
    return query_context_handler.function_param


class SyncAutoContext(object):

    def __init__(self, cloud_client):
        from auto_engine_client.cloud_engine_core import CloudEngineCore
        self.cloud_client: CloudEngineCore = cloud_client

    def __getattr__(self, name):
        print(f'Accessing attribute: {name}')
        try:
            # 首先尝试获取本地属性
            return object.__getattribute__(self, name)
        except AttributeError:
            # 如果本地属性不存在，尝试从远程获取
            try:
                print(f'Attribute {name} not found locally, querying remote...')
                self.cloud_client.query_cloud_rpa_context(name)
                remote_value = wait_for_user_reversal()
                # 将远程获取的值设置为本地属性
                setattr(self, name, remote_value)
                return remote_value
            except Exception as e:
                raise AttributeError(f"Unable to retrieve value for '{name}' locally or remotely: {str(e)}")

    def setattr(self, key, value):
        self.__setattr__(key, value)

    def sync_context_to_remote(self):
        # 创建一个字典来存储成员变量
        context_dict = {}

        # 遍历所有成员变量
        for attr_name, attr_value in self.__dict__.items():
            # 排除 cloud_client
            if attr_name != 'cloud_client':
                # 将成员变量添加到字典中
                context_dict[attr_name] = attr_value

        # 使用 cloud_client 同步数据到云端
        try:
            self.cloud_client.sync_context_to_remote(context_dict)
            print("Context successfully synced to cloud.")
        except Exception as e:
            print(f"Failed to sync context to cloud: {str(e)}")

        return context_dict  # 返回同步的字典，方便调试或进一步处理


def query_remote_context_result(params):
    print("我是中断函数 query_remote_context_result", params)
    query_context_handler.function_param = params
    query_context_handler.event_obj.set()


def sync_context_to_remote():
    print("我是中断函数 sync_context_to_remote")
    query_context_handler.event_obj.set()


def assignment_context_finished():
    print("我是中断函数 assignment_context_finished")
    query_context_handler.event_obj.set()


if __name__ == '__main__':
    print(SyncAutoContext().app)
