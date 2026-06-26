#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:__init__.py
# SoftWare:PyCharm
"""
Appium 相关 API（面向业务脚本的薄封装）。

当前提供：
- get_android_device_config：读取 adb 设备信息，便于生成/校验 Appium capabilities。
- get_android_device_list：读取 adb 设备列表，便于选择 udid/deviceId。
- close：关闭 Appium app（target 为空关闭当前会话 app；非空按 appPackage 关闭）。
"""

from auto_engine_client.api.appium.device import get_android_device_config, get_android_device_list
from auto_engine_client.api.appium.automator import close

