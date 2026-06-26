# -*- coding:utf-8 -*-
"""
反控业务函数模块 — invoke_native_method 可调用

提供反控状态的查询和管理功能，可被远程 Client 通过 invoke_native_method 调用。

远程调用示例:
  invoke_native_method(
      className='rpa_service_app.reversal_control.reversal_module',
      methodName='list_known_res_ids',
      parameterTypes=[],
      params=[]
  )
"""
import json
from typing import Any, Dict

# 已知 resId 定义 — 与 rpa_service.py 中的常量保持一致
KNOWN_SYS_RES_IDS = {
    "BUSY": "系统繁忙（自动转发）",
    "EVENT_MODEL_SETTINGS_CHANGED": "模型配置变更",
}

KNOWN_USER_RES_IDS = {
    "ASK_LARGE_MODE": "用户大模型提问",
    "EVENT_PLANNING_ENSURE": "用户确认规划",
    "EVENT_PLANNING_REPLAY": "用户要求重规划",
    "EVENT_MAKE_QT_SCRIPT": "制作QT脚本",
    "EVENT_MAKE_PERSONAL_SCRIPT": "制作个人脚本",
    "EVENT_REPLAY_PERSONAL_SCRIPT": "回放个人脚本",
    "EVENT_TEST_PLUGIN": "测试插件",
    "EVENT_REPLAY_PLUGIN": "回放插件",
    "EVENT_SWITCH_SESSION": "切换会话",
    "EVENT_CREATE_SESSION": "创建会话",
}


def get_reversal_status() -> str:
    """获取当前反控处理器状态（已注册的 handler 列表等）

    Returns:
        JSON 字符串，包含系统级和用户级 handler 映射
    """
    try:
        from rpa_service_app.reversal_control import sys_reversal_handler, user_reversal_handler
        sys_handlers = sys_reversal_handler.get_registered_handlers()
        user_handlers = user_reversal_handler.get_registered_handlers()
    except Exception as e:
        return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)

    return json.dumps({
        "ok": True,
        "sys_handlers": sys_handlers,
        "user_handlers": user_handlers,
    }, ensure_ascii=False)


def list_known_res_ids() -> str:
    """列出所有已知 resId 及其含义

    Returns:
        JSON 字符串，包含系统级和用户级 resId 列表
    """
    return json.dumps({
        "ok": True,
        "sys_res_ids": KNOWN_SYS_RES_IDS,
        "user_res_ids": KNOWN_USER_RES_IDS,
        "total": len(KNOWN_SYS_RES_IDS) + len(KNOWN_USER_RES_IDS),
    }, ensure_ascii=False)


def register_sys_handler(res_id: str, handler_name: str = "") -> str:
    """查看系统级已注册的 handler 信息

    注意: 实际注册 handler 需要通过 sys_reversal_handler.register_handler(res_id, callback)
    此函数仅返回当前注册状态。

    Args:
        res_id: 要查询的事件类型标识
        handler_name: (预留) handler 名称

    Returns:
        JSON 字符串
    """
    try:
        from rpa_service_app.reversal_control import sys_reversal_handler
        handlers = sys_reversal_handler.get_registered_handlers()
        matched = handlers.get(res_id, None)
    except Exception as e:
        return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)

    return json.dumps({
        "ok": True,
        "res_id": res_id,
        "registered_handler": matched,
        "all_handlers": handlers,
    }, ensure_ascii=False)


def register_user_handler(res_id: str, handler_name: str = "") -> str:
    """查看用户级已注册的 handler 信息

    注意: 实际注册 handler 需要通过 user_reversal_handler.register_handler(res_id, callback)
    此函数仅返回当前注册状态。

    Args:
        res_id: 要查询的事件类型标识
        handler_name: (预留) handler 名称

    Returns:
        JSON 字符串
    """
    try:
        from rpa_service_app.reversal_control import user_reversal_handler
        handlers = user_reversal_handler.get_registered_handlers()
        matched = handlers.get(res_id, None)
    except Exception as e:
        return json.dumps({"ok": False, "error": str(e)}, ensure_ascii=False)

    return json.dumps({
        "ok": True,
        "res_id": res_id,
        "registered_handler": matched,
        "all_handlers": handlers,
    }, ensure_ascii=False)


__all__ = [
    "KNOWN_SYS_RES_IDS",
    "KNOWN_USER_RES_IDS",
    "get_reversal_status",
    "list_known_res_ids",
    "register_sys_handler",
    "register_user_handler",
]