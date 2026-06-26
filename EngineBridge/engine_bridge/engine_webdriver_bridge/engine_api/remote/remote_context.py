# -*- coding:utf-8 -*-
# Time:7/3/25 AM9:59
# Author:秋田
# FileName:remote_context.py
# SoftWare:PyCharm
from engine_bridge.cloud_bridge.engine_context import EngineContext

from engine_core import cloud_rpa_context, parse_remote_params


def sync_local_to_remote_context():
    from engine_bridge.engine_webdriver_bridge.engine_api import invoke_native_method
    package_name = ''
    remote_desktop_plugin_execute = 'auto_engine_client.client_context'
    method_name = 'sync_context_to_remote'

    return invoke_native_method(
        packageName=remote_desktop_plugin_execute,
        methodName=method_name,
        parameterTypes=[],
        params=[])


def callback_context_to_local(values):
    from engine_bridge.engine_webdriver_bridge.engine_api import invoke_native_method
    package_name = ''
    remote_desktop_plugin_execute = 'auto_engine_client.client_context'
    method_name = 'sync_context_to_remote'
    param_types, param_values = parse_remote_params(values)

    return invoke_native_method(
        packageName=remote_desktop_plugin_execute,
        methodName=method_name,
        parameterTypes=param_types,
        params=param_values)


def assignment_context_finished():
    from engine_bridge.engine_webdriver_bridge.engine_api import invoke_native_method
    package_name = ''
    remote_desktop_plugin_execute = 'auto_engine_client.client_context'
    method_name = 'assignment_context_finished'

    return invoke_native_method(
        packageName=remote_desktop_plugin_execute,
        methodName=method_name,
        parameterTypes=[],
        params=[])





