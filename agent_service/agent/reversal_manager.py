# -*- coding:utf-8 -*-
"""
Reversal Control Manager — 反控事件管理器

职责:
  - 管理系统级回调 (add_system_callback / remove_system_callback / trigger)
  - 管理用户级反控等待与唤醒 (wait_for_user_reversal)
  - 记录反控事件历史
  - 与 EngineContextAdapter 集成，直接调用引擎内部 API

架构变化:
  旧: 通过 EngineBridgeClient (WebSocket) 发送 eventAction 到引擎服务
  新: 通过 EngineContextAdapter 直接调用 client_device_manager
"""
import json
import threading
import time
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any, Callable, Dict, List, Optional

# 视图 ID 常量
VIEW_ID_REVERSAL_CONTROL = "reversal_control"
RES_ASK_LARGE_MODE = "ASK_LARGE_MODE"
RES_PLANNING_ENSURE = "EVENT_PLANNING_ENSURE"
RES_PLANNING_REPLAY = "EVENT_PLANNING_REPLAY"
RES_BUSY = "BUSY"


@dataclass
class ReversalEvent:
    """反控事件记录"""
    timestamp: float = field(default_factory=time.time)
    datetime: str = field(default_factory=lambda: time.strftime("%Y-%m-%d %H:%M:%S"))
    method_name: str = ""
    params: Dict[str, Any] = field(default_factory=dict)
    source: str = ""  # "engine_adapter" / "local_api" / "mcp"


class ReversalControlManager:
    """反控事件管理器"""

    # 预定义的 resId 列表
    KNOWN_RES_IDS = frozenset({
        RES_ASK_LARGE_MODE,
        RES_PLANNING_ENSURE,
        RES_PLANNING_REPLAY,
        "EVENT_MAKE_QT_SCRIPT",
        "EVENT_MAKE_PERSONAL_SCRIPT",
        "EVENT_REPLAY_PERSONAL_SCRIPT",
        "EVENT_TEST_PLUGIN",
        "EVENT_REPLAY_PLUGIN",
        "EVENT_SWITCH_SESSION",
        "EVENT_CREATE_SESSION",
        RES_BUSY,
    })

    def __init__(self, engine_adapter=None):
        """
        Args:
            engine_adapter: EngineContextAdapter 实例，用于进程内引擎访问
        """
        self.engine_adapter = engine_adapter

        # 系统级回调列表
        self._sys_callbacks: List[Callable] = []
        self._sys_callbacks_lock = threading.Lock()

        # 用户级等待事件
        self._user_wait_event = threading.Event()
        self._user_result: Optional[Dict[str, Any]] = None
        self._user_result_lock = threading.Lock()

        # 反控事件历史 (保留最近 100 条)
        self._event_history: List[ReversalEvent] = []
        self._event_history_lock = threading.Lock()
        self._max_history = 100

    # ------------------------------------------------------------------
    # 系统级回调管理
    # ------------------------------------------------------------------
    def add_system_callback(self, callback: Callable) -> bool:
        """注册系统级回调"""
        if not callable(callback):
            return False
        with self._sys_callbacks_lock:
            if callback not in self._sys_callbacks:
                self._sys_callbacks.append(callback)
                print("[ReversalManager] 注册系统回调: {}".format(
                    getattr(callback, "__name__", repr(callback))))
        return True

    def remove_system_callback(self, callback: Callable) -> bool:
        """移除系统级回调"""
        with self._sys_callbacks_lock:
            if callback in self._sys_callbacks:
                self._sys_callbacks.remove(callback)
                print("[ReversalManager] 移除系统回调: {}".format(
                    getattr(callback, "__name__", repr(callback))))
                return True
        return False

    def get_system_callbacks(self) -> List[Callable]:
        """获取所有系统级回调"""
        with self._sys_callbacks_lock:
            return list(self._sys_callbacks)

    # ------------------------------------------------------------------
    # 系统级反控触发
    # ------------------------------------------------------------------
    def trigger_sys_reversal(
        self,
        res_id: str,
        text: str,
        view_id: str = VIEW_ID_REVERSAL_CONTROL,
        *,
        source: str = "local_api",
    ) -> dict:
        """
        触发系统级反控事件。

        在进程内模式下，直接调用 client_device_manager.call_event_handler()
        和 client_device_manager 的系统回调。

        Args:
            res_id: 资源 ID (如 BUSY)
            text: 文本内容
            view_id: 视图 ID (默认 reversal_control)
            source: 事件来源

        Returns:
            {"ok": True/False, "resId": ..., "error": ...}
        """
        params = {
            "viewId": view_id,
            "resId": str(res_id or "").strip(),
            "text": str(text or ""),
        }

        # 记录事件历史
        self._add_event("common_sys_reversal_callback", params, source)

        # 通过 EngineContextAdapter 直接调用引擎的 event_handler
        if self.engine_adapter and self.engine_adapter.is_connected():
            try:
                self.engine_adapter.call_event_handler(
                    "common_sys_reversal_callback", params)
                print("[ReversalManager] 系统反控已分发到引擎: resId={}".format(res_id))
            except Exception as e:
                print("[ReversalManager] 系统反控分发失败: {}".format(e))

        # 调用本地注册的系统级回调
        self._call_sys_callbacks(params)

        return {"ok": True, "resId": res_id}

    def _call_sys_callbacks(self, params: Dict[str, Any]):
        """调用所有已注册的系统级回调"""
        with self._sys_callbacks_lock:
            callbacks = list(self._sys_callbacks)

        for cb in callbacks:
            try:
                cb(params)
            except Exception as e:
                print("[ReversalManager] 系统回调执行异常: {} - {}".format(
                    getattr(cb, "__name__", repr(cb)), e))

    # ------------------------------------------------------------------
    # 用户级反控等待与唤醒
    # ------------------------------------------------------------------
    def trigger_user_reversal(
        self,
        res_id: str,
        text: str,
        view_id: str = VIEW_ID_REVERSAL_CONTROL,
        *,
        source: str = "local_api",
    ) -> dict:
        """
        触发用户级反控事件，唤醒等待中的 wait_for_user_reversal。

        Args:
            res_id: 资源 ID
            text: 文本内容
            view_id: 视图 ID
            source: 事件来源

        Returns:
            {"ok": True/False, "resId": ..., "error": ...}
        """
        params = {
            "viewId": view_id,
            "resId": str(res_id or "").strip(),
            "text": str(text or ""),
        }

        # 记录事件历史
        self._add_event("common_user_reversal_control", params, source)

        # 通过 EngineContextAdapter 分发到引擎
        if self.engine_adapter and self.engine_adapter.is_connected():
            try:
                self.engine_adapter.call_event_handler(
                    "common_user_reversal_control", params)
                print("[ReversalManager] 用户反控已分发到引擎: resId={}".format(res_id))
            except Exception as e:
                print("[ReversalManager] 用户反控分发失败: {}".format(e))

        # 设置结果并唤醒本地等待线程
        with self._user_result_lock:
            self._user_result = params
        self._user_wait_event.set()

        return {"ok": True, "resId": res_id}

    def wait_for_user_reversal(self, timeout_seconds: float = 120.0) -> Optional[Dict[str, Any]]:
        """
        阻塞等待用户级反控事件。

        优先使用引擎原生的 wait_for_user_reversal，
        如果引擎不可用则回退到本地 threading.Event。

        Args:
            timeout_seconds: 超时秒数

        Returns:
            收到的 params dict 或 None (超时)
        """
        # 尝试使用引擎原生的 wait_for_user_reversal
        try:
            from engine_core.engine_bridge_remote.user_reversal_control import (
                wait_for_user_reversal as _wait,
            )
            result = _wait(timeout_seconds=timeout_seconds)
            if result is not None:
                parsed = {
                    "resId": str(result.get("resId") or ""),
                    "text": str(result.get("text") or ""),
                    "viewId": str(result.get("viewId") or ""),
                }
                self._add_event("common_user_reversal_control", parsed, "engine_native")
                return parsed
            return None
        except ImportError:
            pass
        except Exception as e:
            print("[ReversalManager] 引擎原生等待失败，回退到本地: {}".format(e))

        # 回退: 本地 threading.Event 等待
        self._user_wait_event.clear()
        with self._user_result_lock:
            self._user_result = None

        print("[ReversalManager] 等待用户反控事件 (timeout={}s)...".format(timeout_seconds))

        wait_ok = self._user_wait_event.wait(timeout=timeout_seconds)

        if not wait_ok:
            print("[ReversalManager] 等待用户反控超时")
            return None

        with self._user_result_lock:
            result = self._user_result
            self._user_result = None

        print("[ReversalManager] 收到用户反控事件: {}".format(result))
        return result

    # ------------------------------------------------------------------
    # 引擎回传事件处理
    # ------------------------------------------------------------------
    def handle_engine_event(self, method_name: str, params: dict, source: str = "engine_adapter"):
        """
        处理引擎回传的反控事件。

        由 EngineContextAdapter 或 client_device_manager 的回调触发。
        """
        # 记录事件历史
        self._add_event(method_name, params, source)

        if method_name == "common_sys_reversal_callback":
            # 触发系统级回调
            self._call_sys_callbacks(params)

        elif method_name == "common_user_reversal_control":
            # 唤醒用户等待线程
            with self._user_result_lock:
                self._user_result = params
            self._user_wait_event.set()

        else:
            print("[ReversalManager] 收到未知 methodName: {}".format(method_name))

    # ------------------------------------------------------------------
    # 事件历史查询
    # ------------------------------------------------------------------
    def _add_event(self, method_name: str, params: dict, source: str):
        """添加事件到历史记录"""
        event = ReversalEvent(
            method_name=method_name,
            params=params,
            source=source,
        )
        with self._event_history_lock:
            self._event_history.append(event)
            # 限制历史长度
            if len(self._event_history) > self._max_history:
                self._event_history = self._event_history[-self._max_history:]

    def get_event_history(self, limit: int = 20) -> List[Dict[str, Any]]:
        """获取反控事件历史"""
        with self._event_history_lock:
            events = list(self._event_history[-limit:])
        return [
            {
                "timestamp": e.timestamp,
                "datetime": e.datetime,
                "methodName": e.method_name,
                "params": e.params,
                "source": e.source,
            }
            for e in reversed(events)
        ]

    def clear_event_history(self):
        """清空事件历史"""
        with self._event_history_lock:
            self._event_history.clear()
        print("[ReversalManager] 事件历史已清空")


# ------------------------------------------------------------------
# 全局单例
# ------------------------------------------------------------------
_global_manager: Optional[ReversalControlManager] = None


def get_reversal_manager(engine_adapter=None) -> ReversalControlManager:
    """获取全局 ReversalControlManager 单例"""
    global _global_manager
    if _global_manager is None:
        _global_manager = ReversalControlManager(engine_adapter=engine_adapter)
    elif engine_adapter is not None and _global_manager.engine_adapter is None:
        # 延迟设置 engine_adapter
        _global_manager.engine_adapter = engine_adapter
    return _global_manager


def reset_reversal_manager():
    """重置全局单例"""
    global _global_manager
    _global_manager = None