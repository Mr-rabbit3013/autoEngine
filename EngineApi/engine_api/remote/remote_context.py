# -*- coding:utf-8 -*-
# Time:7/3/25 AM9:59
# Author:秋田
# FileName:remote_context.py
# SoftWare:PyCharm
from engine_bridge.cloud_bridge.engine_context import EngineContext

from engine_core import cloud_rpa_context


def __get_selector():
    if not hasattr(cloud_rpa_context, 'engine_current_client'):
        raise ValueError('engine value error')
    if not hasattr(cloud_rpa_context, 'current_devices_id'):
        raise ValueError('engine value error')
    if not hasattr(cloud_rpa_context, 'engine_client'):
        raise ValueError('engine value error')
    from engine_core.client_devices_manager import client_device_manager
    engine_context = client_device_manager.get_current_engine_context()
    if isinstance(engine_context, EngineContext):
        pass
    else:
        raise ValueError('engine value error')
    if engine_context is None:
        raise ValueError('engine value error')
    else:
        if hasattr(engine_context, 'engine_modules'):
            engine_modules = engine_context.engine_modules
            if hasattr(engine_modules, "remote"):
                return engine_modules.remote.remote_context
            else:
                raise ValueError('engine value error')
        else:
            raise ValueError('engine value error')


def sync_local_to_remote_context():
    return __get_selector().sync_local_to_remote_context()


def callback_context_to_local(values):
    return __get_selector().callback_context_to_local(values)


def assignment_context_finished():
    return __get_selector().assignment_context_finished()
