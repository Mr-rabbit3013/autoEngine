# -*- coding:utf-8 -*-
"""
系统级反控处理器 — 消息解析 + 触发逻辑

系统级通道 (methodName=common_sys_reversal_callback) 是非阻塞广播：
多个监听者各自处理，互不影响。

当 common_sys_reversal_callback 被触发时，遍历 engine_system_callback 列表，
依次调用每个 callback(params)。SysReversalHandler 作为一个 callback 注册到该列表中，
负责解析 params 中的 resId/text/robotId，并分发到对应的 handler。

已知系统级 resId:
  BUSY                    系统繁忙（自动转发）
  EVENT_MODEL_SETTINGS_CHANGED  模型配置变更
"""
import json
import threading
from typing import Any, Callable, Dict, Optional

# 使用统一日志模块
from rpa_service_app.logger import logger


class SysReversalHandler:
    """系统级反控处理器

    作为 callback 注册到 client_device_manager.engine_system_callback，
    当 common_sys_reversal_callback 触发时被调用。

    使用方式:
      from rpa_service_app.reversal_control import sys_reversal_handler
      from engine_core.client_devices_manager import client_device_manager
      client_device_manager.add_system_callback(sys_reversal_handler.handle)
    """

    def __init__(self):
        self._registry: Dict[str, Callable] = {}  # resId -> callback
        self._lock = threading.Lock()
        # 注册内置占位 handler
        self._builtin_handlers: Dict[str, Callable] = {
            "BUSY": self._on_busy,
            "EVENT_MODEL_SETTINGS_CHANGED": self._on_model_settings_changed,
        }

    # ------------------------------------------------------------------
    # 入口方法 — 注册到 engine_system_callback
    # ------------------------------------------------------------------
    def handle(self, params: Dict[str, Any]) -> None:
        """系统级反控回调入口

        Args:
            params: 反控事件参数，包含 resId/text/robotId 等
        """
        res_id = params.get("resId", "")
        text = params.get("text", "")
        robot_id = params.get("robotId", "")

        logger.info("[系统级反控] 收到事件: resId=%s robotId=%s text=%s",
                     res_id, robot_id, str(text)[:200] if text else "")

        try:
            self._dispatch(res_id, text, robot_id)
        except Exception as e:
            logger.error("[系统级反控] 分发异常: resId=%s error=%s", res_id, e)

    # ------------------------------------------------------------------
    # 分发逻辑
    # ------------------------------------------------------------------
    def _dispatch(self, res_id: str, text: Any, robot_id: str) -> None:
        """按 resId 查找并执行对应 handler

        查找顺序:
          1. 外部注册的自定义 handler (register_handler)
          2. 内置占位 handler (_builtin_handlers)
          3. 未知 resId 兜底 (_on_unknown)
        """
        with self._lock:
            handler = self._registry.get(res_id) or self._builtin_handlers.get(res_id)

        if handler:
            handler(text, robot_id)
        else:
            self._on_unknown(res_id, text, robot_id)

    # ------------------------------------------------------------------
    # 内置占位 handler（具体触发逻辑待后续实现）
    # ------------------------------------------------------------------
    def _on_busy(self, text: Any, robot_id: str) -> None:
        """BUSY 事件 — 系统繁忙通知

        当 common_user_reversal_control 被触发但没有人在 wait，
        且 is_processing=True 时，会自动转发 BUSY 事件到系统级通道。
        """
        # TODO: 实现具体触发逻辑（如通知 UI 显示繁忙提示、记录日志等）
        logger.info("[系统级反控] BUSY: robotId=%s text=%s", robot_id, text)

    def _on_model_settings_changed(self, text: Any, robot_id: str) -> None:
        """模型配置变更通知"""
        # TODO: 实现具体触发逻辑（如更新本地模型配置、通知 Agent 重新加载等）
        logger.info("[系统级反控] EVENT_MODEL_SETTINGS_CHANGED: robotId=%s text=%s", robot_id, text)

    def _on_unknown(self, res_id: str, text: Any, robot_id: str) -> None:
        """未知 resId 兜底处理"""
        logger.warning("[系统级反控] 未知 resId=%s robotId=%s text=%s",
                        res_id, robot_id, str(text)[:200] if text else "")

    # ------------------------------------------------------------------
    # 自定义 handler 注册/移除
    # ------------------------------------------------------------------
    def register_handler(self, res_id: str, callback: Callable) -> None:
        """注册自定义 resId 处理回调

        注册后，当收到对应 resId 的系统级反控事件时，
        会优先调用此 callback，覆盖内置占位 handler。

        Args:
            res_id: 事件类型标识
            callback: 回调函数，签名 callback(text, robot_id) -> None
        """
        if not callable(callback):
            logger.warning("[系统级反控] 注册失败: callback 不可调用, resId=%s", res_id)
            return

        with self._lock:
            self._registry[res_id] = callback
        logger.info("[系统级反控] 已注册 handler: resId=%s callback=%s",
                     res_id, getattr(callback, "__name__", repr(callback)))

    def unregister_handler(self, res_id: str) -> bool:
        """移除已注册的自定义 handler

        Args:
            res_id: 事件类型标识

        Returns:
            True 表示成功移除，False 表示未找到
        """
        with self._lock:
            if res_id in self._registry:
                del self._registry[res_id]
                logger.info("[系统级反控] 已移除 handler: resId=%s", res_id)
                return True
        logger.warning("[系统级反控] 移除失败: resId=%s 未注册", res_id)
        return False

    # ------------------------------------------------------------------
    # 状态查询
    # ------------------------------------------------------------------
    def get_registered_handlers(self) -> Dict[str, str]:
        """获取所有已注册的 handler 映射（resId -> callback 名称）"""
        with self._lock:
            result = {}
            for res_id, cb in self._builtin_handlers.items():
                result[res_id] = "builtin:" + getattr(cb, "__name__", "?")
            for res_id, cb in self._registry.items():
                result[res_id] = "custom:" + getattr(cb, "__name__", "?")
            return result


__all__ = ["SysReversalHandler"]