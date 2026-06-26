# -*- coding:utf-8 -*-
"""
reversal_control — 反控消息解析与触发逻辑模块

包含系统级和用户级两条通道的处理器:
  - SysReversalHandler: 系统级回调 (common_sys_reversal_callback)
  - UserReversalHandler: 用户级回调 (common_user_reversal_control)

模块级单例:
  - sys_reversal_handler: 系统级处理器实例（可注册到 engine_system_callback）
  - user_reversal_handler: 用户级处理器实例（可调用 wait_and_handle）

使用方式:
  # 注册系统级回调
  from rpa_service_app.reversal_control import sys_reversal_handler
  from engine_core.client_devices_manager import client_device_manager
  client_device_manager.add_system_callback(sys_reversal_handler.handle)

  # 阻塞等待并自动处理用户级反控
  from rpa_service_app.reversal_control import user_reversal_handler
  result = user_reversal_handler.wait_and_handle(timeout_seconds=120)

  # 自定义 handler
  sys_reversal_handler.register_handler("BUSY", my_busy_callback)
  user_reversal_handler.register_handler("ASK_LARGE_MODE", my_ask_callback)
"""
from rpa_service_app.reversal_control.sys_reversal_handler import SysReversalHandler
from rpa_service_app.reversal_control.user_reversal_handler import UserReversalHandler
from rpa_service_app.reversal_control.reversal_module import (
    KNOWN_SYS_RES_IDS,
    KNOWN_USER_RES_IDS,
    get_reversal_status,
    list_known_res_ids,
    register_sys_handler,
    register_user_handler,
)
from rpa_service_app.reversal_control.reversal_remote_object import ReversalControlRemoteObject

# 模块级单例
sys_reversal_handler = SysReversalHandler()
user_reversal_handler = UserReversalHandler()

__all__ = [
    "SysReversalHandler",
    "UserReversalHandler",
    "ReversalControlRemoteObject",
    "sys_reversal_handler",
    "user_reversal_handler",
    "KNOWN_SYS_RES_IDS",
    "KNOWN_USER_RES_IDS",
    "get_reversal_status",
    "list_known_res_ids",
    "register_sys_handler",
    "register_user_handler",
]