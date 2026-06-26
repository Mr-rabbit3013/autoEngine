# -*- coding:utf-8 -*-
# Time:2024/7/30 16:56
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from engine_core.cloud_rpa_ext.cloud_rpa_exists_obj import *
from engine_core.engine_route import *
from engine_core.cloud_rpa_ext import *
from engine_core.engine_bridge_remote import *
from engine_core.engine_impl.drivers import *
from engine_core.cloud_engine_task import *

from engine_core import *
from engine_core.engine_impl.beans.response_type import *
from engine_core.engine_impl.beans.engine_function_type import *
from engine_core.engine_impl.generated.engine_processor import *
from engine_core.engine_impl.cloud_rpa_route_impl import *
from engine_core.engine_impl.engine_client_adapter import *
from engine_core.engine_impl.engine_context_impl import *
from engine_core.engine_impl.engine_func_remote_call import *
from engine_core.engine_impl.engine_remote_impl import *
from engine_core.engine_impl.engine_sdk_ext_impl import *
from engine_core.engine_impl.bridge_client_core import *
from engine_core.agent_plugin_event_manager import agent_notify_manager


# 兼容导出：engine_appium_bridge.remote.remote_context 通过 `from engine_core import ...` 引用这些函数。
# 这里使用惰性导入，避免 package 初始化时引入循环依赖。
def sync_local_to_remote_context():
    from engine_api.remote.remote_context import sync_local_to_remote_context as _impl
    return _impl()


def callback_context_to_local(values):
    from engine_api.remote.remote_context import callback_context_to_local as _impl
    return _impl(values)


def assignment_context_finished():
    from engine_api.remote.remote_context import assignment_context_finished as _impl
    return _impl()
