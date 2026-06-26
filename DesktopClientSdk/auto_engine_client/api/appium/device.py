#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:device.py
# SoftWare:PyCharm
"""
Appium 设备相关 API。
"""

from typing import Any, Dict, List, Optional

from auto_engine_client.drivers.appium_impl.android_device_config import (
    get_android_device_config as _get_android_device_config,
    get_android_device_list as _get_android_device_list,
)


def get_android_device_config(udid: Optional[str] = None) -> Dict[str, Any]:
    """
    获取 Android 设备配置信息（用于 Appium desired capabilities 或环境诊断）。

    :param udid: 可选，指定设备序列号；不传则自动选择 adb devices 中第一台 device 状态设备。
    :return: 配置字典（包含 platformName/deviceName/udid/platformVersion/automationName 等）
    """
    return _get_android_device_config(udid=udid)


def get_android_device_list() -> List[Dict[str, Any]]:
    """
    获取当前 adb 可见的设备列表（可用于选择 deviceId/udid 配置）。

    :return: 设备信息列表；每项至少包含 udid/state，尽量包含 model/product/device/transport_id 等字段。
    """
    return _get_android_device_list()

