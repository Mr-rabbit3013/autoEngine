# -*- coding:utf-8 -*-
"""
用户级反控处理器 — 消息解析 + 触发逻辑

用户级通道 (methodName=common_user_reversal_control) 是同步阻塞：
云端脚本走到关键节点，必须等本地端做决策后才能继续。

运行原理:
  1. 引擎调用 wait_for_user_reversal(timeout) 阻塞当前线程
  2. Client 回复 common_user_reversal_control 事件
  3. 事件唤醒 wait，返回 params (包含 resId/text/viewId)
  4. UserReversalHandler 解析 params，按 resId 分发到具体 handler

已知用户级 resId:
  ASK_LARGE_MODE             用户大模型提问
  EVENT_PLANNING_ENSURE      用户确认规划
  EVENT_PLANNING_REPLAY      用户要求重规划
  EVENT_MAKE_QT_SCRIPT       制作QT脚本
  EVENT_MAKE_PERSONAL_SCRIPT 制作个人脚本
  EVENT_REPLAY_PERSONAL_SCRIPT 回放个人脚本
  EVENT_TEST_PLUGIN          测试插件
  EVENT_REPLAY_PLUGIN        回放插件
  EVENT_SWITCH_SESSION       切换会话
  EVENT_CREATE_SESSION       创建会话
"""
import json
import threading
from typing import Any, Callable, Dict, Optional

# 使用统一日志模块
from rpa_service_app.logger import logger


class UserReversalHandler:
    """用户级反控处理器

    负责解析 wait_for_user_reversal 返回的参数，
    按 resId 分发到对应的业务 handler。

    使用方式:
      from rpa_service_app.reversal_control import user_reversal_handler

      # 方式一: 先等待，再处理
      result = user_reversal_handler.wait_and_handle(timeout_seconds=120)

      # 方式二: 手动解析（已通过其他方式获取 params）
      user_reversal_handler.handle({"resId": "ASK_LARGE_MODE", "text": "..."})
    """

    def __init__(self):
        self._registry: Dict[str, Callable] = {}  # resId -> callback
        self._lock = threading.Lock()
        # 注册内置占位 handler
        self._builtin_handlers: Dict[str, Callable] = {
            "ASK_LARGE_MODE": self._on_ask_large_mode,
            "EVENT_PLANNING_ENSURE": self._on_planning_ensure,
            "EVENT_PLANNING_REPLAY": self._on_planning_replay,
            "EVENT_MAKE_QT_SCRIPT": self._on_make_qt_script,
            "EVENT_MAKE_PERSONAL_SCRIPT": self._on_make_personal_script,
            "EVENT_REPLAY_PERSONAL_SCRIPT": self._on_replay_personal_script,
            "EVENT_TEST_PLUGIN": self._on_test_plugin,
            "EVENT_REPLAY_PLUGIN": self._on_replay_plugin,
            "EVENT_SWITCH_SESSION": self._on_switch_session,
            "EVENT_CREATE_SESSION": self._on_create_session,
        }

    # ------------------------------------------------------------------
    # 入口方法 — 解析参数并分发
    # ------------------------------------------------------------------
    def handle(self, params: Dict[str, Any]) -> None:
        """解析用户级反控参数，按 resId 分发

        Args:
            params: wait_for_user_reversal 返回的参数，
                    包含 resId/text/viewId/robotId 等
        """
        res_id = params.get("resId", "")
        text = params.get("text", "")
        robot_id = params.get("robotId", "")

        logger.info("[用户级反控] 收到事件: resId=%s robotId=%s text=%s",
                     res_id, robot_id, str(text)[:200] if text else "")

        try:
            self._dispatch(res_id, text, robot_id)
        except Exception as e:
            logger.error("[用户级反控] 分发异常: resId=%s error=%s", res_id, e)

    # ------------------------------------------------------------------
    # 一体化方法: 等待 + 解析 + 分发
    # ------------------------------------------------------------------
    def wait_and_handle(self, timeout_seconds: float = 120.0) -> Optional[Dict[str, Any]]:
        """阻塞等待用户级反控指令，解析后自动分发

        对齐 rpa_service.py 中 wait_for_user_reversal 的用法，
        额外增加了自动分发逻辑。

        Args:
            timeout_seconds: 超时秒数

        Returns:
            解析后的参数 {"resId": ..., "text": ..., "viewId": ...} 或 None(超时)
        """
        try:
            from engine_core.engine_bridge_remote.user_reversal_control import (
                wait_for_user_reversal as _wait,
            )
        except ImportError:
            logger.error("[用户级反控] EngineCore 未安装，无法使用 wait_for_user_reversal")
            return None

        try:
            result = _wait(timeout_seconds=timeout_seconds)
        except TimeoutError:
            logger.warning("[用户级反控] 等待超时 (%.1fs)", timeout_seconds)
            return None
        except Exception as e:
            logger.error("[用户级反控] 等待异常: %s", e)
            return None

        if result is None:
            logger.warning("[用户级反控] 等待返回 None")
            return None

        # 解析返回值
        parsed = {
            "resId": str(result.get("resId") or ""),
            "text": str(result.get("text") or ""),
            "viewId": str(result.get("viewId") or ""),
        }
        robot_id = str(result.get("robotId") or "")

        # 自动分发
        self._dispatch(parsed["resId"], parsed["text"], robot_id)

        return parsed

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
    def _on_ask_large_mode(self, text: Any, robot_id: str) -> None:
        """用户大模型提问"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] ASK_LARGE_MODE: robotId=%s text=%s", robot_id, text)

    def _on_planning_ensure(self, text: Any, robot_id: str) -> None:
        """用户确认规划"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_PLANNING_ENSURE: robotId=%s text=%s", robot_id, text)

    def _on_planning_replay(self, text: Any, robot_id: str) -> None:
        """用户要求重规划"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_PLANNING_REPLAY: robotId=%s text=%s", robot_id, text)

    def _on_make_qt_script(self, text: Any, robot_id: str) -> None:
        """制作QT脚本"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_MAKE_QT_SCRIPT: robotId=%s text=%s", robot_id, text)

    def _on_make_personal_script(self, text: Any, robot_id: str) -> None:
        """制作个人脚本"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_MAKE_PERSONAL_SCRIPT: robotId=%s text=%s", robot_id, text)

    def _on_replay_personal_script(self, text: Any, robot_id: str) -> None:
        """回放个人脚本"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_REPLAY_PERSONAL_SCRIPT: robotId=%s text=%s", robot_id, text)

    def _on_test_plugin(self, text: Any, robot_id: str) -> None:
        """测试插件"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_TEST_PLUGIN: robotId=%s text=%s", robot_id, text)

    def _on_replay_plugin(self, text: Any, robot_id: str) -> None:
        """回放插件"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_REPLAY_PLUGIN: robotId=%s text=%s", robot_id, text)

    def _on_switch_session(self, text: Any, robot_id: str) -> None:
        """切换会话"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_SWITCH_SESSION: robotId=%s text=%s", robot_id, text)

    def _on_create_session(self, text: Any, robot_id: str) -> None:
        """创建会话"""
        # TODO: 实现具体触发逻辑
        logger.info("[用户级反控] EVENT_CREATE_SESSION: robotId=%s text=%s", robot_id, text)

    def _on_unknown(self, res_id: str, text: Any, robot_id: str) -> None:
        """未知 resId 兜底处理"""
        logger.warning("[用户级反控] 未知 resId=%s robotId=%s text=%s",
                        res_id, robot_id, str(text)[:200] if text else "")

    # ------------------------------------------------------------------
    # 自定义 handler 注册/移除
    # ------------------------------------------------------------------
    def register_handler(self, res_id: str, callback: Callable) -> None:
        """注册自定义 resId 处理回调

        注册后，当收到对应 resId 的用户级反控事件时，
        会优先调用此 callback，覆盖内置占位 handler。

        Args:
            res_id: 事件类型标识
            callback: 回调函数，签名 callback(text, robot_id) -> None
        """
        if not callable(callback):
            logger.warning("[用户级反控] 注册失败: callback 不可调用, resId=%s", res_id)
            return

        with self._lock:
            self._registry[res_id] = callback
        logger.info("[用户级反控] 已注册 handler: resId=%s callback=%s",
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
                logger.info("[用户级反控] 已移除 handler: resId=%s", res_id)
                return True
        logger.warning("[用户级反控] 移除失败: resId=%s 未注册", res_id)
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


__all__ = ["UserReversalHandler"]