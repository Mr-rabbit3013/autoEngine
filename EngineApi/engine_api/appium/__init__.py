# -*- coding:utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:__init__.py
# SoftWare:PyCharm
"""
EngineApi - Appium API（仅暴露最小两接口）：

- get_android_device_list(): 获取 adb 设备列表（用于选择 udid/deviceId）
- get_android_device_config(udid=None): 获取指定设备的基础配置（用于生成 Appium caps）

说明：
该模块通过 cloud_rpa_context -> engine_modules -> appium_device 桥接到不同端的实现。
"""

from engine_api.appium.device import get_android_device_list, get_android_device_config

