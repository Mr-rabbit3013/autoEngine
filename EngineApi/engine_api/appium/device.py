# -*- coding:utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:device.py
# SoftWare:PyCharm
"""
EngineApi 的 Appium 设备 API（桥接层）。

对外只暴露两个函数：
- get_android_device_list
- get_android_device_config
"""

from typing import Any, Dict, List, Optional

from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context


def __get_appium_device_module():
    if not hasattr(cloud_rpa_context, "engine_current_client"):
        raise ValueError("appium_device engine value error")
    if not hasattr(cloud_rpa_context, "current_devices_id"):
        raise ValueError("appium_device engine value error")
    if not hasattr(cloud_rpa_context, "engine_client"):
        raise ValueError("appium_device engine value error")

    from engine_core.client_devices_manager import client_device_manager

    engine_context = client_device_manager.get_current_engine_context()
    if engine_context is None:
        raise ValueError("appium_device engine value error")
    if not hasattr(engine_context, "engine_modules"):
        raise ValueError("appium_device engine value error")

    engine_modules = engine_context.engine_modules
    if engine_modules is None:
        raise ValueError("appium_device engine value error")

    # 约定：由不同引擎实现提供 appium_device 模块（EngineBridge 侧）
    if hasattr(engine_modules, "appium_device"):
        return engine_modules.appium_device

    raise ValueError("appium_device engine value error")


def get_android_device_list() -> List[Dict[str, Any]]:
    """
    获取当前 adb 可见的设备列表（用于选择 udid/deviceId）。
    """
    return __get_appium_device_module().get_android_device_list()


def get_android_device_config(udid: Optional[str] = None) -> Dict[str, Any]:
    """
    获取 Android 设备配置信息（用于生成 Appium desired capabilities 或环境诊断）。
    """
    return __get_appium_device_module().get_android_device_config(udid)

