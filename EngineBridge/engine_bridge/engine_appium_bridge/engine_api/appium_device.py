#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# @File: appium_device.py

from typing import Any, Dict, List, Optional

from engine_core.engine_impl.bridge_client_core import remote_appium_call_selector_decorator


@remote_appium_call_selector_decorator()
def get_android_device_list() -> List[Dict[str, Any]]:
    """
    获取 adb 设备列表（用于选择 udid/deviceId）。
    具体实现由运行时注入/远端实现完成，这里仅定义一致的桥接签名。
    """
    return []


@remote_appium_call_selector_decorator()
def get_android_device_config(udid: Optional[str] = None) -> Dict[str, Any]:
    """
    获取 Android 设备基础配置（用于生成 Appium caps）。
    """
    return {}

