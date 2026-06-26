# -*- coding:utf-8 -*-
# Time:2/5/25 AM11:27
# Author:秋田
# FileName:engine_context.py
# SoftWare:PyCharm
import importlib
from enum import Enum


class EngineSupportType(Enum):
    ENGINE_TYPE_ANDROID = 'phone'
    ENGINE_TYPE_APPIUM = 'appium'
    ENGINE_TYPE_WEBDRIVER = 'webdriver'
    ENGINE_TYPE_WINDOWS_AUTOMATION = 'automation'

    def __str__(self):
        return self.name


class EngineSupportConnectType(Enum):
    ENGINE_CONNECTED_TYPE_MQTT = 'Mqtt'
    ENGINE_CONNECTED_TYPE_WEBSOCKET = 'Websocket'

    def __str__(self):
        return self.name


class EngineRemoteRuntime(Enum):
    ENGINE_REMOTE_PYTHON = 'PYTHON'
    ENGINE_REMOTE_JAVA = 'JAVA'

    def __str__(self):
        return self.name


class EngineContext(object):

    def __init__(self, devices_id, engine_type: EngineSupportType, engine_connect_way: EngineSupportConnectType,
                 role=''):
        if engine_type == 'mqtt':
            pass
        self.devices_id = devices_id
        if isinstance(engine_type, EngineSupportType):
            self.engine_type = engine_type.value
        else:
            self.engine_type = engine_type
        if isinstance(engine_connect_way, EngineSupportConnectType):
            self.engine_connect_way = engine_connect_way.value
        else:
            self.engine_connect_way = engine_connect_way
        self.engine_modules = None
        self.engine_remote_runtime = ''
        self.role = role
        self._init_engine()

    def _init_engine(self):
        if self.engine_type.lower() == EngineSupportType.ENGINE_TYPE_WEBDRIVER.value:
            self.engine_modules = importlib.import_module('engine_bridge.engine_webdriver_bridge.engine_api')
            self.engine_remote_runtime = EngineRemoteRuntime.ENGINE_REMOTE_PYTHON
        elif self.engine_type.lower() in (
            EngineSupportType.ENGINE_TYPE_ANDROID.value,
            EngineSupportType.ENGINE_TYPE_APPIUM.value,
        ):
            self.engine_remote_runtime = EngineRemoteRuntime.ENGINE_REMOTE_JAVA
            # 兼容历史 "phone" 与新 "appium" 类型，统一走 appium bridge。
            self.engine_modules = importlib.import_module('engine_bridge.engine_appium_bridge.engine_api')
        elif self.engine_type.lower() == EngineSupportType.ENGINE_TYPE_WINDOWS_AUTOMATION.value:
            self.engine_remote_runtime = EngineRemoteRuntime.ENGINE_REMOTE_PYTHON
            self.engine_modules = importlib.import_module('engine_bridge.engine_automator_bridge.engine_api')
        else:
            raise BaseException('not support drivers')
        pass
