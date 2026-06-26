# -*- coding:utf-8 -*-
"""
EngineContextAdapter — 进程内引擎上下文适配器

职责:
  - 替代 EngineBridgeClient（WebSocket 客户端），在引擎进程内直接访问引擎对象
  - 通过 cloud_rpa_context 和 client_device_manager 直接调用引擎能力
  - 提供 invoke_native_method 直接调用引擎客户端方法
  - 提供反控事件直接分发能力

架构变化:
  旧: Agent Service ──WebSocket──▶ Engine Service
  新: Agent Service (同进程线程) ──直接调用──▶ Engine Core 对象
"""
import os
import sys
import threading
from typing import Any, Dict, Optional

# 确保 engine_core / DesktopClientSdk 可导入
_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = os.path.abspath(os.path.join(_script_dir, "..", ".."))
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
_engine_core_dir = os.path.join(_repo_root, "EngineCore")
for _p in (_sdk_dir, _engine_core_dir, _repo_root):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)


class EngineContextAdapter:
    """
    进程内引擎上下文适配器。

    在 Agent 服务融入引擎进程后，Agent 不再需要通过 WebSocket 连接引擎，
    而是直接通过 cloud_rpa_context / client_device_manager 访问引擎对象。
    """

    def __init__(self):
        self._connected = False
        self._lock = threading.Lock()

    # ------------------------------------------------------------------
    # 连接状态管理
    # ------------------------------------------------------------------
    def connect(self, timeout: float = 10.0) -> bool:
        """
        检查引擎上下文是否就绪。

        与 EngineBridgeClient 不同，此处不需要建立 WebSocket 连接，
        只需确认 cloud_rpa_context 中的引擎客户端已初始化。
        """
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            with self._lock:
                self._connected = (
                    hasattr(cloud_rpa_context, 'engine_current_client')
                    and cloud_rpa_context.engine_current_client is not None
                )
            if self._connected:
                print("[EngineContextAdapter] 引擎上下文已就绪")
            else:
                print("[EngineContextAdapter] 引擎上下文尚未就绪（客户端未连接）")
            return self._connected
        except ImportError:
            print("[EngineContextAdapter] engine_core 未安装")
            return False
        except Exception as e:
            print("[EngineContextAdapter] 检查引擎上下文失败: {}".format(e))
            return False

    def is_connected(self) -> bool:
        """检查引擎上下文是否就绪"""
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            with self._lock:
                self._connected = (
                    hasattr(cloud_rpa_context, 'engine_current_client')
                    and cloud_rpa_context.engine_current_client is not None
                )
            return self._connected
        except Exception:
            return False

    def disconnect(self):
        """适配器不需要断开连接（同进程），保留接口兼容"""
        with self._lock:
            self._connected = False

    # ------------------------------------------------------------------
    # 引擎上下文访问
    # ------------------------------------------------------------------
    def get_engine_context(self):
        """获取当前引擎上下文 (EngineContext)"""
        try:
            from engine_core.client_devices_manager import client_device_manager
            return client_device_manager.get_current_engine_context()
        except Exception as e:
            print("[EngineContextAdapter] 获取引擎上下文失败: {}".format(e))
            return None

    # ------------------------------------------------------------------
    # 远程方法调用 (直接调用引擎 API，绕过 WebSocket)
    # ------------------------------------------------------------------
    def invoke_native_method(
        self,
        className: str,
        methodName: str,
        parameterTypes: list = None,
        params: list = None,
    ) -> str:
        """
        直接调用引擎的 invoke_native_method。

        走 EngineApi → EngineContext → bridge → engine_core RPC 链路，
        无需通过 WebSocket 桥接。
        """
        try:
            from engine_api.remote.remote_controller import invoke_native_method
            return invoke_native_method(
                className=className,
                methodName=methodName,
                parameterTypes=parameterTypes,
                params=params,
            )
        except Exception as e:
            print("[EngineContextAdapter] invoke_native_method 失败: {}".format(e))
            return None

    def invoke_native_ui_method(
        self,
        className: str,
        methodName: str,
        parameterTypes: list = None,
        params: list = None,
    ) -> str:
        """直接调用引擎的 invoke_native_ui_method"""
        try:
            from engine_api.remote.remote_controller import invoke_native_ui_method
            return invoke_native_ui_method(
                className=className,
                methodName=methodName,
                parameterTypes=parameterTypes,
                params=params,
            )
        except Exception as e:
            print("[EngineContextAdapter] invoke_native_ui_method 失败: {}".format(e))
            return None

    # ------------------------------------------------------------------
    # 反控事件分发 (直接调用 client_device_manager)
    # ------------------------------------------------------------------
    def call_event_handler(self, method_name: str, params: dict) -> Any:
        """
        直接调用 client_device_manager.call_event_handler()。

        替代 EngineBridgeClient.send_event_action()，
        绕过 WebSocket 往返，在进程内直接分发反控事件。
        """
        try:
            from engine_core.client_devices_manager import client_device_manager
            return client_device_manager.call_event_handler(method_name, params)
        except Exception as e:
            print("[EngineContextAdapter] call_event_handler 失败: {}".format(e))
            return None

    def add_system_callback(self, callback) -> bool:
        """注册系统级回调到 client_device_manager"""
        try:
            from engine_core.client_devices_manager import client_device_manager
            client_device_manager.add_system_callback(callback)
            return True
        except Exception as e:
            print("[EngineContextAdapter] add_system_callback 失败: {}".format(e))
            return False

    def remove_system_callback(self, callback) -> bool:
        """移除系统级回调"""
        try:
            from engine_core.client_devices_manager import client_device_manager
            client_device_manager.remove_system_callback(callback)
            return True
        except Exception as e:
            print("[EngineContextAdapter] remove_system_callback 失败: {}".format(e))
            return False

    # ------------------------------------------------------------------
    # 兼容属性 (对齐 EngineBridgeClient 接口)
    # ------------------------------------------------------------------
    @property
    def ws_url(self) -> str:
        """兼容 EngineBridgeClient.ws_url — 返回进程内标识"""
        return "in-process://engine"

    @property
    def target_id(self) -> str:
        """兼容 EngineBridgeClient.target_id"""
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            return getattr(cloud_rpa_context, 'current_devices_id', 'in-process')
        except Exception:
            return 'in-process'


# ------------------------------------------------------------------
# 全局单例
# ------------------------------------------------------------------
_global_adapter: Optional[EngineContextAdapter] = None


def get_engine_context_adapter() -> EngineContextAdapter:
    """获取全局 EngineContextAdapter 单例"""
    global _global_adapter
    if _global_adapter is None:
        _global_adapter = EngineContextAdapter()
    return _global_adapter


def reset_engine_context_adapter():
    """重置全局单例"""
    global _global_adapter
    if _global_adapter:
        _global_adapter.disconnect()
    _global_adapter = None


# ------------------------------------------------------------------
# 兼容旧接口: get_engine_bridge / reset_engine_bridge
# 保持对 agent_service 其他模块的向后兼容
# ------------------------------------------------------------------
def get_engine_bridge(**kwargs) -> EngineContextAdapter:
    """兼容旧接口 — 返回 EngineContextAdapter 单例"""
    return get_engine_context_adapter()


def reset_engine_bridge():
    """兼容旧接口 — 重置适配器"""
    reset_engine_context_adapter()
