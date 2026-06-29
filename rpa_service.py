# -*- coding:utf-8 -*-
"""
自动化测试 RPA 服务 (rpa_service.py)

【设计目标】
参考 tests/src/cloud_robot_websocket_launcher.py 的引擎 server 启动方式，
构建一个可以直接运行的 RPA 服务脚本，支持反控（reversal_control）机制。

【架构】
   ┌────────────────────────────────────────────────────────────┐
   │  rpa_service.py 主进程                                     │
   │                                                            │
   │  ├── CloudEngineCore (WebSocket 引擎 server)             │
   │  │     └─ 初始化模块级单例 engine_appium                  │
   │  │                                                         │
   │  ├── 反控模块                                             │
   │  │     ├── 系统级回调: common_sys_reversal_callback       │
   │  │     │     └─ 通过 add_system_callback 注册             │
   │  │     ├── 用户级回调: common_user_reversal_control       │
   │  │     │     └─ 通过 wait_for_user_reversal 阻塞等待     │
   │  │     └── 上抛事件: post_cloud_rpa_event                 │
   │  │                                                         │
   │  ├── Agent 服务线程 (FastAPI + MCP + LangGraph)           │
   │  │     ├── REST API: /api/v1/*                            │
   │  │     ├── MCP 工具: /mcp                                 │
   │  │     └─ 健康检查: /, /health                            │
   │  │                                                         │
   │  └── 反控心跳线程 (定时上抛状态)                          │
   └────────────────────────────────────────────────────────────┘

【远程调用】
  远程 Client 可通过 invoke_native_method / TestRemoteObject 调用 Agent 业务:
    invoke_native_method(
        className='auto_engine_client.ext_modules.agent_module',
        methodName='submit_agent_task',
        params=['帮我打开淘宝']
    )

【反控协议】
  两层回调机制:
    1. 系统级 (common_sys_reversal_callback): 系统打断/通知
       - 通过 client_device_manager.add_system_callback() 注册
       - 上抛事件时 methodName = "common_sys_reversal_callback"
    2. 用户级 (common_user_reversal_control): 等待用户指令
       - 通过 wait_for_user_reversal(timeout) 阻塞等待
       - 上抛事件时 methodName = "common_user_reversal_control"

  已知 resId:
    ASK_LARGE_MODE             用户大模型提问
    EVENT_PLANNING_ENSURE      用户确认规划
    EVENT_PLANNING_REPLAY      用户要求重规划
    EVENT_MAKE_QT_SCRIPT       制作QT脚本
    EVENT_REPLAY_PLUGIN        回放插件

【启动方式】
   python rpa_service.py                            # 启动引擎 server + 反控 + Agent
   python rpa_service.py --device-id xxx            # 指定设备 ID
   python rpa_service.py --no-agent                 # 禁用 Agent 服务线程
   python rpa_service.py --agent-port 9000          # 指定 Agent 服务端口
"""
import sys
import io

# Windows 下强制 stdout/stderr 使用 UTF-8 编码，避免 emoji 日志报 GBK 编码错误
if sys.platform == "win32":
    try:
        sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
        sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
    except Exception:
        pass

import argparse
import gc
import json
import os
import threading
import time
import uuid
from typing import Any, Dict, Optional

# ============================================================
# sys.path: 注入 DesktopClientSdk / EngineCore / tests (Agent 业务模块)
# ============================================================
_script_dir = os.path.dirname(os.path.abspath(__file__))
_repo_root = _script_dir
_sdk_dir = os.path.join(_repo_root, "DesktopClientSdk")
_engine_core_dir = os.path.join(_repo_root, "EngineCore")
_tests_dir = os.path.join(_repo_root, "tests")
_rpa_service_app_dir = os.path.join(_repo_root, "rpa_service_app")
for _p in (_sdk_dir, _engine_core_dir, _tests_dir, _repo_root, _rpa_service_app_dir):
    if os.path.isdir(_p) and _p not in sys.path:
        sys.path.insert(0, _p)

from auto_engine_client.logger import _initialize_logger

_initialize_logger(encrypt_enabled=False)

from auto_engine_client.cloud_engine_context import CloudEngineContext, logger

from auto_engine_client.clients.callback.iengine_remote_status_callback import (
    EngineRemoteStatusCallback,
)
from auto_engine_client.cloud_engine_config import CloudEngineConfig
from auto_engine_client.cloud_engine_core import CloudEngineCore
from auto_engine_client.communications.websocket_comm_adapter import (
    WebSocketCommunicationAdapter,
)
from auto_engine_client.listeners.robot_channel_status_listener import (
    RobotConnectionStatusListener,
)
from auto_engine_client.listeners.robot_task_status_listener import RpaTaskStatusCallback
from auto_engine_client.models.action_event_model import ActionEventModel
from auto_engine_client.models.activity_robot_model import ActivityRobotModel
from auto_engine_client.models.robot_client_model import RobotClientModel


# ============================================================
# 反控协议常量
# ============================================================
METHOD_COMMON_USER_REVERSAL_CONTROL = "common_user_reversal_control"
METHOD_COMMON_SYS_REVERSAL_CALLBACK = "common_sys_reversal_callback"
VIEW_ID_REVERSAL_CONTROL = "reversal_control"

RES_ASK_LARGE_MODE = "ASK_LARGE_MODE"
RES_PLANNING_ENSURE = "EVENT_PLANNING_ENSURE"
RES_PLANNING_REPLAY = "EVENT_PLANNING_REPLAY"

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
})

HEARTBEAT_INTERVAL_SEC = float(os.environ.get("REVERSAL_HEARTBEAT_INTERVAL_SEC", "5"))
RESPONSE_TIMEOUT_SEC = float(os.environ.get("REVERSAL_RESPONSE_TIMEOUT_SEC", "30"))


# ============================================================
# 反控心跳发布器 (定时上抛状态)
# ============================================================
class ReversalHeartbeatPublisher:
    """连接就绪后，定时向云端 post common_user_reversal_control 心跳

    感知事件模式（阻塞等待）：
      有感知事件时，上抛后阻塞等待云端响应（通过 notify_response 触发），
      收到响应或超时后才进入下一轮感知检测，避免重复上抛相同事件。

    空闲心跳模式（不阻塞）：
      无感知事件时，上抛 waiting 心跳后 sleep(interval) 继续。
    """

    def __init__(self, engine_core: CloudEngineCore, *, interval_sec: float, res_id: str, robot_id: str = "") -> None:
        self._engine_core = engine_core
        self._interval_sec = max(1.0, float(interval_sec))
        self._res_id = res_id
        self._robot_id = robot_id
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._seq = 0
        # 阻塞等待云端响应
        self._response_event = threading.Event()
        self._last_response: Optional[Dict[str, Any]] = None
        self._response_timeout = max(5.0, float(RESPONSE_TIMEOUT_SEC))

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._run, name="reversal-heartbeat", daemon=True)
        self._thread.start()
        # 注册全局引用，供云端响应回调通知
        _set_heartbeat_publisher(self)
        logger.info("反控心跳已启动 interval=%.1fs resId=%s", self._interval_sec, self._res_id)

    def stop(self) -> None:
        self._stop.set()
        if self._thread:
            self._thread.join(timeout=self._interval_sec + 2)

    def notify_response(self, params: Dict[str, Any]) -> None:
        """云端响应到达时调用，解除心跳线程阻塞

        由 EventActionListener 收到云端下发的 common_user_reversal_control
        指令时调用，通知心跳线程可以进入下一轮感知检测。

        Args:
            params: 云端响应参数，包含 resId/text/robotId 等
        """
        self._last_response = params
        self._response_event.set()
        logger.info("[心跳响应] 收到云端响应 resId=%s", params.get("resId", ""))

    def _take_and_upload_screenshot(self) -> Optional[str]:
        """截图并上传，返回网络图片地址"""
        try:
            from auto_engine_client.api.appium.automator import snapshot
            from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
            import tempfile

            # 截图到临时文件
            tmp_dir = os.path.join(tempfile.gettempdir(), "rpa_heartbeat_screenshots")
            os.makedirs(tmp_dir, exist_ok=True)
            filepath = os.path.join(tmp_dir, "heartbeat_{}_{}.png".format(self._robot_id or "unknown", self._seq))
            result = snapshot(filepath, use_adb=True)
            # Appium snapshot() 返回 bool(True/False)，不是文件路径；
            # 截图成功时文件保存在我们传入的 filepath
            if result is True:
                actual_path = filepath
            elif isinstance(result, str) and result and os.path.isfile(result):
                actual_path = result
            else:
                logger.debug("[心跳截图] snapshot 失败: result=%s", result)
                return None

            # 读取文件并上传
            with open(actual_path, "rb") as f:
                file_bytes = f.read()
            descriptor_str = WebSocketCommunicationAdapter.get_instance().send_file_to_service(
                os.path.basename(actual_path), file_bytes,
            )
            if descriptor_str:
                descriptor = json.loads(descriptor_str)
                ws_url = descriptor.get("ws_url", "")
                logger.debug("[心跳截图] 上传成功: %s", ws_url)
                return ws_url
            return None
        except ImportError:
            logger.debug("[心跳截图] Appium driver 未安装，跳过截图")
            return None
        except Exception as e:
            logger.debug("[心跳截图] 失败: %s", e)
            return None

    def _run(self) -> None:
        while not self._stop.is_set():
            logger.info("[反控心跳 - 感知检测] 检测开始")
            self._seq += 1

            # 感知检测：替代定死的假数据
            perception = None
            try:
                from rpa_service_app.game_hall.game_entry_module import detect_game_perception
                perception = detect_game_perception(device_id=self._robot_id)
            except Exception as e:
                logger.warning("[感知检测] 异常: %s", e)

            if perception:
                # ============================================================
                # 有感知事件 → 上抛
                # ============================================================
                res_id = perception["resId"]
                text = perception["text"]
                logger.info("反控心跳 seq=%s 感知事件 resId=%s", self._seq, res_id)

                try:
                    result = post_user_reversal_control(
                        self._engine_core,
                        res_id,
                        text,
                        robot_id=self._robot_id,
                        retries=5,
                        interval_s=0.3,
                    )
                    if result.get("ok"):
                        # 托管/服务断开/进入失败事件 → 仅上抛，不阻塞等待云端响应
                        if res_id in ("EVENT_GAME_HOSTED", "EVENT_GAME_DISCONNECTED", "EVENT_GAME_ENTER_FAILED"):
                            logger.info("反控心跳 seq=%s 事件 resId=%s 已上抛, 不等待云端响应",
                                        self._seq, res_id)
                        else:
                            # 其他感知事件 → 阻塞等待云端响应
                            self._response_event.clear()
                            self._last_response = None
                            logger.info("反控心跳 seq=%s 感知事件 resId=%s 已上抛, 等待云端响应...",
                                        self._seq, res_id)
                            responded = self._response_event.wait(timeout=self._response_timeout)

                            if responded and self._last_response:
                                logger.info("反控心跳 seq=%s 收到云端响应: resId=%s",
                                            self._seq, self._last_response.get("resId", ""))
                            else:
                                logger.warning("反控心跳 seq=%s 等待云端响应超时(%.0fs), resId=%s",
                                               self._seq, self._response_timeout, res_id)
                    else:
                        logger.warning("反控心跳失败: %s", result)
                except Exception as exc:
                    logger.warning("反控心跳异常: %s", exc)
            else:
                # ============================================================
                # 无感知事件 → 仅 sleep 等待，不上抛消息
                # ============================================================
                logger.info("反控心跳 seq=%s 无感知事件, 跳过上抛", self._seq)
                self._stop.wait(self._interval_sec)


# ============================================================
# 反控事件构造与上抛
# ============================================================
def build_reversal_action_event(
    method_name: str,
    res_id: str,
    text: str,
    *,
    robot_id: str = "",
) -> ActionEventModel:
    """构造反控 ActionEventModel"""
    params: Dict[str, Any] = {
        "viewId": VIEW_ID_REVERSAL_CONTROL,
        "resId": str(res_id or "").strip(),
        "text": text,
    }
    rid = str(robot_id or "").strip()
    if rid:
        params["robotId"] = rid

    event = ActionEventModel()
    event.data.methodName = method_name
    event.data.params = params
    seed = "{}:{}".format(method_name, json.dumps(params, ensure_ascii=False, sort_keys=True))
    try:
        from auto_engine_client.utils import generate_plugin_code_hash
        event.actionId = generate_plugin_code_hash(seed)
    except Exception:
        event.actionId = uuid.uuid4().hex
    return event


def post_user_reversal_control(
    engine_core: CloudEngineCore,
    res_id: str,
    text: str,
    *,
    robot_id: str = "",
    retries: int = 5,
    interval_s: float = 0.3,
) -> Dict[str, Any]:
    """上抛用户级反控事件 (common_user_reversal_control)"""
    event = build_reversal_action_event(
        METHOD_COMMON_USER_REVERSAL_CONTROL, res_id, text, robot_id=robot_id,
    )
    last_err = None
    for i in range(max(1, int(retries))):
        if getattr(engine_core, "cloud_engine_runtime_client", None) is None:
            last_err = RuntimeError("cloud_engine_runtime_client not ready")
        else:
            engine_core.post_cloud_rpa_event(event)
            return {"ok": True, "resId": res_id}
        if i < max(1, int(retries)) - 1:
            time.sleep(max(0.01, float(interval_s)))
    return {"ok": False, "resId": res_id, "error": str(last_err or "post_failed")}


def post_sys_reversal_callback(
    engine_core: CloudEngineCore,
    res_id: str,
    text: str,
    *,
    robot_id: str = "",
) -> Dict[str, Any]:
    """上抛系统级反控事件 (common_sys_reversal_callback)"""
    event = build_reversal_action_event(
        METHOD_COMMON_SYS_REVERSAL_CALLBACK, res_id, text, robot_id=robot_id,
    )
    if getattr(engine_core, "cloud_engine_runtime_client", None) is None:
        return {"ok": False, "error": "cloud_engine_runtime_client not ready"}
    engine_core.post_cloud_rpa_event(event)
    return {"ok": True, "resId": res_id}


# ============================================================
# 系统级回调注册 (通过 client_device_manager.add_system_callback)
# ============================================================
def register_system_callback(callback) -> bool:
    """注册系统级反控回调函数

    当 common_sys_reversal_callback 被触发时，会遍历
    client_device_manager.engine_system_callback 列表调用已注册的回调。

    Args:
        callback: 回调函数，签名为 callback(params: dict) -> None
    """
    try:
        from engine_core.client_devices_manager import client_device_manager
        client_device_manager.add_system_callback(callback)
        logger.info("系统级反控回调已注册: %s", getattr(callback, "__name__", repr(callback)))
        return True
    except ImportError:
        logger.error("EngineCore 未安装，无法注册系统级回调")
        return False
    except Exception as e:
        logger.error("注册系统级回调失败: %s", e)
        return False


def unregister_system_callback(callback) -> bool:
    """移除系统级反控回调函数"""
    try:
        from engine_core.client_devices_manager import client_device_manager
        client_device_manager.remove_system_callback(callback)
        logger.info("系统级反控回调已移除: %s", getattr(callback, "__name__", repr(callback)))
        return True
    except Exception as e:
        logger.error("移除系统级回调失败: %s", e)
        return False


# ============================================================
# 用户级反控等待 (wait_for_user_reversal)
# ============================================================
def wait_for_user_reversal(timeout_seconds: float = 120.0) -> Optional[Dict[str, Any]]:
    """阻塞等待用户级反控指令

    对齐 BaseAutoMMAgents.__get_next_command:
      wait_for_user_reversal → 解析 resId/text/viewId

    Args:
        timeout_seconds: 超时秒数

    Returns:
        {"resId": ..., "text": ..., "viewId": ...} 或 None(超时)
    """
    try:
        from engine_core.engine_bridge_remote.user_reversal_control import (
            wait_for_user_reversal as _wait,
        )
        result = _wait(timeout_seconds=timeout_seconds)
        if result is None:
            return None
        res_id = str(result.get("resId") or "")
        action_text = str(result.get("text") or "")
        action_view = str(result.get("viewId") or uuid.uuid4().hex[:12])
        return {"resId": res_id, "text": action_text, "viewId": action_view}
    except ImportError:
        logger.error("EngineCore 未安装，无法使用 wait_for_user_reversal")
        return None
    except TimeoutError:
        logger.warning("wait_for_user_reversal 超时 (%.1fs)", timeout_seconds)
        return None
    except Exception as e:
        logger.error("wait_for_user_reversal 异常: %s", e)
        return None


# ============================================================
class WyRobotWebSocketConfig(object):
    """默认连接参数（与 cloud_robot_websocket_launcher 中保持一致）"""

    server_uri = "ws://0.0.0.0:8765"
    robot_target_id = "robot_target_id"
    user_client_id = "user_baec8512_user"
    auto_mm_target_id = "AutoMM_0a3100a700ea63a138a4"
    config_id = "97ab99413570e0887b8474f3aeb6c587"
    rpc_share_key = ""
    enable_pc_worker = True
    pc_robot_target_id = ""


cloud_robot_ws_config = WyRobotWebSocketConfig()


def _apply_robot_config_from_env(c: WyRobotWebSocketConfig) -> None:
    """从环境变量覆盖配置"""
    if os.environ.get("ROBOT_SERVER_URI"):
        c.server_uri = os.environ["ROBOT_SERVER_URI"]
    if os.environ.get("ROBOT_USER_CLIENT_ID"):
        c.user_client_id = os.environ["ROBOT_USER_CLIENT_ID"]
    if os.environ.get("ROBOT_AUTO_MM_TARGET_ID"):
        c.auto_mm_target_id = os.environ["ROBOT_AUTO_MM_TARGET_ID"]
    if os.environ.get("ROBOT_CONFIG_ID"):
        c.config_id = os.environ["ROBOT_CONFIG_ID"]
    if "ROBOT_RPC_SHARE_KEY" in os.environ:
        c.rpc_share_key = os.environ["ROBOT_RPC_SHARE_KEY"]
    if os.environ.get("ROBOT_TARGET_ID"):
        c.robot_target_id = os.environ["ROBOT_TARGET_ID"]
    if os.environ.get("ROBOT_PC_ROBOT_TARGET_ID"):
        c.pc_robot_target_id = os.environ["ROBOT_PC_ROBOT_TARGET_ID"]
    v = os.environ.get("ROBOT_ENABLE_PC_WORKER", "").strip().lower()
    if v in ("0", "false", "no", "off"):
        c.enable_pc_worker = False
    elif v in ("1", "true", "yes", "on"):
        c.enable_pc_worker = True


# ============================================================
# 内存监控
# ============================================================
MAX_MEMORY_MB = 2048
MEMORY_MONITOR_ENABLED = True


def _get_memory_usage_mb():
    try:
        if sys.platform == "linux":
            with open("/proc/self/status", "r") as f:
                for line in f:
                    if line.startswith("VmRSS:"):
                        return int(line.split()[1]) / 1024
        elif sys.platform == "darwin":
            import resource
            usage = resource.getrusage(resource.RUSAGE_SELF)
            return usage.ru_maxrss / (1024.0 * 1024.0)
        else:
            try:
                import psutil
                process = psutil.Process(os.getpid())
                return process.memory_info().rss / 1024 / 1024
            except ImportError:
                return 0
    except Exception:
        return 0


def _force_gc():
    try:
        collected = gc.collect()
        if collected > 0:
            logger.debug("垃圾回收释放了 %d 个对象", collected)
    except Exception as e:
        logger.warning("垃圾回收失败: %s", e)


def _check_memory_usage(stage: str):
    if not MEMORY_MONITOR_ENABLED:
        return
    try:
        mem_usage = _get_memory_usage_mb()
        logger.info("[%s] 内存使用: %.1fMB / %dMB (%.1f%%)", stage, mem_usage, MAX_MEMORY_MB, mem_usage / MAX_MEMORY_MB * 100)
        if mem_usage > MAX_MEMORY_MB * 0.8:
            logger.warning("内存使用率超过80%%，触发垃圾回收")
            _force_gc()
            time.sleep(0.2)
        if mem_usage > MAX_MEMORY_MB * 0.95:
            logger.error("内存使用率超过95%%！当前: %.1fMB", mem_usage)
    except Exception as e:
        logger.debug("内存检查失败: %s", e)


# ============================================================
# eventAction 网络消息路由：把 WebSocket 收到的 eventAction 消息
# 转发到 client_device_manager.call_event_handler
# ============================================================
_event_action_listener_registered = False


# 全局心跳发布器引用（用于云端响应回调通知）
_heartbeat_publisher: Optional["ReversalHeartbeatPublisher"] = None


def _set_heartbeat_publisher(publisher: "ReversalHeartbeatPublisher") -> None:
    """设置全局心跳发布器引用，供云端响应回调使用

    在 ReversalHeartbeatPublisher.start() 中调用，确保心跳启动后
    能接收云端响应通知。
    """
    global _heartbeat_publisher
    _heartbeat_publisher = publisher
    logger.info("已设置全局心跳发布器引用")


def get_heartbeat_publisher() -> Optional["ReversalHeartbeatPublisher"]:
    """获取全局心跳发布器引用（供 game_entry_module 跨模块访问）

    兼容 rpa_service 作为 __main__ 运行的情况：
    当 python rpa_service.py 启动时，模块名为 __main__ 而非 rpa_service，
    导致 from rpa_service import 拿到的是另一个模块实例，变量不共享。
    因此需要同时检查 __main__ 模块中的 _heartbeat_publisher。
    """
    global _heartbeat_publisher
    if _heartbeat_publisher is not None:
        return _heartbeat_publisher
    # __main__ 场景：从 __main__ 模块中查找
    try:
        import sys
        main_mod = sys.modules.get("__main__")
        if main_mod and hasattr(main_mod, "_heartbeat_publisher"):
            return getattr(main_mod, "_heartbeat_publisher")
    except Exception:
        pass
    return None


def _notify_heartbeat_response(params: Dict[str, Any]) -> None:
    """通知心跳发布器：收到云端响应

    当 EventActionListener 收到云端下发的 common_user_reversal_control
    指令时调用，通知心跳线程可以解除阻塞。

    Args:
        params: 云端响应参数，包含 resId/text/robotId 等
    """
    global _heartbeat_publisher
    if _heartbeat_publisher:
        _heartbeat_publisher.notify_response(params)
    else:
        logger.debug("[心跳响应] 心跳发布器未初始化，跳过通知")


def _register_event_action_listener() -> None:
    """注册 eventAction 消息监听器到 WebSocketCommunicationAdapter

    SDK 的 CloudEngineServerClient.message_arrived 只处理
    initConfig/checkHealth/exitProcess 三种 action，
    eventAction 消息会被忽略。此处通过注册额外的 CommunicationListener，
    监听所有消息，将 action=eventAction 的消息路由到
    client_device_manager.call_event_handler(methodName, params)，
    从而触发反控 handler (common_user_reversal_control / common_sys_reversal_callback)。

    因为 rpa_service.py 进程内部已经通过 CloudEngineCore + WebSocketClientDriver
    启动了引擎客户端，反控 handler 已经注册到 event_handler 字典中，
    所以可以直接在 server 进程内调用 call_event_handler，无需再转发给客户端。
    """
    global _event_action_listener_registered
    if _event_action_listener_registered:
        return

    from auto_engine_client.communications.observables.comm_observatble import CommunicationListener

    class EventActionListener(CommunicationListener):
        """监听 WebSocket 消息，将 eventAction 路由到反控 handler"""

        def __init__(self):
            self.topic = ""  # 默认为空字符串，避免 startswith 报错

        def get_current_topic(self) -> str:
            return self.topic

        def connect_complete(self, reconnect: bool, server_uri: str) -> None:
            pass

        def connection_lost(self, cause: Exception) -> None:
            pass

        def connect_failed(self, exception: Exception) -> None:
            pass

        def delivery_complete(self, token) -> None:
            pass

        def message_arrived(self, topic, message) -> None:
            try:
                body = message.payload
                if isinstance(body, bytes):
                    body = body.decode("utf-8", errors="replace")
                data = json.loads(body)
            except Exception as e:
                logger.debug("[eventAction] 解析消息失败(非 JSON 忽略): %s", e)
                return

            if not isinstance(data, dict):
                return

            action = data.get("action", "")
            if action != "eventAction":
                return

            event_data = data.get("data") or {}
            method_name = event_data.get("methodName", "")
            params = event_data.get("params", {})
            action_id = data.get("actionId", "")
            if not method_name:
                logger.warning("[eventAction] 收到 eventAction 但无 methodName, 忽略")
                return

            logger.info("[eventAction] 收到网络消息: methodName=%s params=%s", method_name, params)
            from engine_core.client_devices_manager import client_device_manager
            client_device_manager.call_event_handler(method_name, params)

            # 通知心跳发布器：云端响应到达（仅用户级反控）
            if method_name == METHOD_COMMON_USER_REVERSAL_CONTROL:
                _notify_heartbeat_response(params)

            # 回复 eventActionResult 给发送方，确认反控 handler 已触发
            try:
                result_msg = json.dumps({
                    "action": "eventActionResult",
                    "actionId": action_id,
                    "data": {
                        "methodName": method_name,
                        "params": params,
                        "result": "handled",
                    },
                }, ensure_ascii=False)
                # 通过 _send_to_client 发给所有连接（找不到指定 client_id 时广播）
                adapter = WebSocketCommunicationAdapter.get_instance()
                with adapter._clients_lock:
                    ws_list = list(adapter._remote_clients.values())
                for ws in ws_list:
                    adapter._send_ws(ws, result_msg)
                logger.info("[eventAction] 已回复 eventActionResult 给发送方")
            except Exception as e:
                logger.warning("[eventAction] 回复 eventActionResult 失败: %s", e)

    listener = EventActionListener()
    WebSocketCommunicationAdapter.get_instance().register_listener(listener)
    _event_action_listener_registered = True
    logger.info("eventAction 网络消息监听器已注册（直接调用模式）")


# ============================================================
# 默认系统级回调示例
# ============================================================
def _default_sys_reversal_callback(params: Dict[str, Any]) -> None:
    """默认系统级反控回调 — 收到系统打断事件时触发"""
    res_id = params.get("resId", "")
    text = params.get("text", "")
    logger.info("[系统级反控回调] resId=%s text=%s", res_id, text[:200] if text else "")


# ============================================================
# Agent 服务线程启动 (进程内模式)
# ============================================================
_agent_thread_started = False
_agent_uvicorn_server = None


def _start_agent_service_thread(
    port: int = 8000,
    host: str = "0.0.0.0",
) -> None:
    """
    在引擎进程内启动 Agent 服务线程。

    Agent 服务提供:
      - FastAPI REST API (/api/v1/*)
      - MCP 工具端点 (/mcp)
      - 健康检查 (/health)

    使用 agent_service.main.create_app() 工厂函数创建应用。
    """
    global _agent_thread_started, _agent_uvicorn_server
    if _agent_thread_started:
        return

    try:
        import uvicorn
        from agent_service.main import create_app

        app = create_app()

        def _run_agent_server():
            """在独立线程中运行 uvicorn"""
            try:
                config = uvicorn.Config(app, host=host, port=port, log_level="info")
                server = uvicorn.Server(config)
                global _agent_uvicorn_server
                _agent_uvicorn_server = server
                server.run()
            except Exception as e:
                logger.error("Agent 服务线程异常: %s", e)

        agent_thread = threading.Thread(
            target=_run_agent_server,
            name="agent-service",
            daemon=True,
        )
        agent_thread.start()
        _agent_thread_started = True
        logger.info("Agent 服务线程已启动: host=%s port=%d", host, port)

    except ImportError as e:
        logger.warning("Agent 服务依赖未安装，跳过 Agent 线程启动: %s", e)
    except Exception as e:
        logger.error("Agent 服务线程启动失败: %s", e)


def _stop_agent_service() -> None:
    """通知 Agent uvicorn 服务优雅退出（设置 should_exit 标记）。"""
    global _agent_uvicorn_server
    if _agent_uvicorn_server is not None:
        try:
            _agent_uvicorn_server.should_exit = True
            logger.info("[退出] 已设置 Agent uvicorn should_exit 标记")
        except Exception as e:
            logger.warning("[退出] 设置 Agent should_exit 失败: %s", e)


# ============================================================
# 引擎启动时自动注册设备信息到客户端服务
# ============================================================
_RPA_SERVICE_CONFIG_PATH = os.path.join(_repo_root, "rpa_service_config.json")


def _load_register_config() -> dict:
    """从 rpa_service_config.json 加载所有配置，缺失字段用默认值兜底。

    配置项:
      server_uri            — WebSocket 服务地址（默认 ws://0.0.0.0:8765）
      agent_host            — Agent 服务监听地址（默认 0.0.0.0）
      agent_port            — Agent 服务端口（默认 8000）
      ws_port               — WebSocket 端口（默认 8765）
      package_name          — 应用包名（默认 com.uc108.mobile.gamecenter）
      register_client_host  — 客户端服务 IP（默认 127.0.0.1）
      register_client_port  — 客户端服务端口（默认 8000）
      register_api_path     — 注册接口路径（默认 /api/v1/devices/register）
      unregister_api_path   — 注销接口基路径（默认 /api/v1/devices，实际请求 DELETE {base}/{device_id}）
      register_max_retries  — 最大重试次数（默认 5）
      register_retry_interval — 重试间隔秒数（默认 2）

    环境变量可覆盖:
      ROBOT_SERVER_URI / AGENT_HOST / AGENT_PORT / RPA_WS_PORT
      RPA_REGISTER_CLIENT_HOST / RPA_REGISTER_CLIENT_PORT / RPA_REGISTER_API_PATH
      RPA_UNREGISTER_API_PATH
    """
    defaults = {
        "server_uri": "ws://0.0.0.0:8765",
        "agent_host": "0.0.0.0",
        "agent_port": 8000,
        "ws_port": 8765,
        "package_name": "com.uc108.mobile.gamecenter",
        "register_client_host": "127.0.0.1",
        "register_client_port": 8000,
        "register_api_path": "/api/v1/devices/register",
        "unregister_api_path": "/api/v1/devices",
        "register_max_retries": 5,
        "register_retry_interval": 2,
        "mock_enter_test_match": False,
        "mock_enter_url": "http://127.0.0.1:8000/api/v1/robot-sessions/mock/enter-test-match",
        "mock_robot_role_id": "",
        "mock_game_device_id": "MOCK-DEVICE-001",
        "mock_scenario_id": "",
    }

    # 从 JSON 文件读取
    if os.path.isfile(_RPA_SERVICE_CONFIG_PATH):
        try:
            with open(_RPA_SERVICE_CONFIG_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
            if isinstance(data, dict):
                for k, v in data.items():
                    if v is not None:
                        defaults[k] = v
        except Exception as e:
            logger.warning("[配置] 读取配置文件 %s 失败: %s，使用默认值", _RPA_SERVICE_CONFIG_PATH, e)

    # 环境变量覆盖
    env_server_uri = os.environ.get("ROBOT_SERVER_URI", "").strip()
    if env_server_uri:
        defaults["server_uri"] = env_server_uri

    env_agent_host = os.environ.get("AGENT_HOST", "").strip()
    if env_agent_host:
        defaults["agent_host"] = env_agent_host

    env_agent_port = os.environ.get("AGENT_PORT", "").strip()
    if env_agent_port:
        try:
            defaults["agent_port"] = int(env_agent_port)
        except ValueError:
            pass

    env_ws_port = os.environ.get("RPA_WS_PORT", "").strip()
    if env_ws_port:
        try:
            defaults["ws_port"] = int(env_ws_port)
        except ValueError:
            pass

    env_host = os.environ.get("RPA_REGISTER_CLIENT_HOST", "").strip()
    if env_host:
        defaults["register_client_host"] = env_host

    env_port = os.environ.get("RPA_REGISTER_CLIENT_PORT", "").strip()
    if env_port:
        try:
            defaults["register_client_port"] = int(env_port)
        except ValueError:
            pass

    env_path = os.environ.get("RPA_REGISTER_API_PATH", "").strip()
    if env_path:
        defaults["register_api_path"] = env_path

    env_unreg_path = os.environ.get("RPA_UNREGISTER_API_PATH", "").strip()
    if env_unreg_path:
        defaults["unregister_api_path"] = env_unreg_path

    return defaults


def _unregister_device(device_id: str) -> None:
    """通知云端注销设备信息。

    服务端注销接口为 RESTful DELETE /api/v1/devices/{device_id}
    （见 agent_service/api/v1/endpoints/devices.py）。

    为向后兼容旧配置（unregister_api_path 末尾曾带 /unregister 段），
    这里自动剥离末尾的 /unregister，再拼上 /{device_id}，使用 DELETE 方法。

    Args:
        device_id: 设备 ID（与注册时的 device_id 一致）
    """
    try:
        import requests
    except ImportError:
        logger.warning("[设备注销] requests 未安装，跳过设备注销")
        return

    reg_cfg = _load_register_config()
    client_host = str(reg_cfg["register_client_host"])
    client_port = int(reg_cfg["register_client_port"])
    api_path = str(reg_cfg.get("unregister_api_path", "/api/v1/devices")).strip().rstrip("/")

    # 兼容旧配置：末尾若带 /unregister，剥掉后按 RESTful 拼路径
    if api_path.endswith("/unregister"):
        api_path = api_path[: -len("/unregister")]
    if not api_path:
        api_path = "/api/v1/devices"

    # URL 安全拼接基路径与 device_id（避免出现 // 段）
    unregister_url = "http://{}:{}{}/{}".format(
        client_host, client_port, api_path, device_id
    )

    logger.info("[设备注销] DELETE %s", unregister_url)

    try:
        resp = requests.delete(unregister_url, timeout=5)
        if 200 <= resp.status_code < 300:
            logger.info("[设备注销] 成功: status=%d body=%s", resp.status_code, resp.text[:300])
        else:
            # 404 表示云端本就没该设备记录（可能已注销），按成功处理
            logger.warning("[设备注销] 业务失败: status=%d body=%s", resp.status_code, resp.text[:300])
    except requests.exceptions.ConnectionError:
        logger.warning("[设备注销] 连接失败，云端服务可能不可达: %s", unregister_url)
    except Exception as e:
        logger.warning("[设备注销] 注销异常: %s", e)


def _auto_register_device(
    device_id: str,
    ws_port: int,
    target_id: str,
    role: str = "mobile",
) -> bool:
    """引擎 server 启动时，主动用 requests 向客户端的 Register 接口注册设备信息。

    注册地址从 rpa_service_config.json 读取，可通过环境变量覆盖。
    失败不阻断引擎启动。

    Args:
        device_id: 设备 ID（adb devices 检测到的序列号，或配置中的 robot_target_id）
        ws_port: 引擎 WebSocket server 端口号
        target_id: engine_core 的 targetId
        role: 角色 mobile/pc

    Returns:
        True 注册成功，False 注册失败
    """
    try:
        import requests
    except ImportError:
        logger.warning("[自动注册] requests 未安装，跳过设备注册: pip install requests")
        return False

    # 从配置文件加载
    reg_cfg = _load_register_config()
    client_host = str(reg_cfg["register_client_host"])
    client_port = int(reg_cfg["register_client_port"])
    api_path = str(reg_cfg["register_api_path"])
    max_retries = int(reg_cfg["register_max_retries"])
    retry_interval = int(reg_cfg["register_retry_interval"])

    register_url = "http://{}:{}{}".format(client_host, client_port, api_path)

    # 获取本机局域网 IP
    import socket as _socket
    local_ip = "127.0.0.1"
    try:
        s = _socket.socket(_socket.AF_INET, _socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        local_ip = s.getsockname()[0]
    except Exception:
        local_ip = "127.0.0.1"
    finally:
        try:
            s.close()
        except Exception:
            pass

    payload = {
        "device_id": device_id,
        # "device_id": "RFCX60B0LBN",
        "ip": local_ip,
        "port": ws_port,
        "ws_url": "ws://{}:{}".format(local_ip, ws_port),
        "target_id": target_id,
        "device_name": "{}-{}".format(role, device_id),
        "extra": {
            "role": role,
            "platform": "android" if role == "mobile" else "pc",
        },
    }

    logger.info("[自动注册] 向 %s 注册设备信息: device_id=%s ip=%s port=%d target_id=%s",
                register_url, device_id, local_ip, ws_port, target_id)

    # Agent 服务刚启动可能还未就绪，做短时间重试
    for attempt in range(max_retries):
        try:
            resp = requests.post(register_url, json=payload, timeout=10)
            logger.info("[自动注册] 注册响应: status=%d body=%s", resp.status_code, resp.text[:500])
            if resp.status_code == 200:
                data = resp.json()
                logger.info("[自动注册] 注册成功: %s, ws_connected=%s", data.get("message"), data.get("ws_connected"))
                return True
            else:
                logger.warning("[自动注册] 注册返回非 200: status=%d body=%s", resp.status_code, resp.text[:200])
        except requests.exceptions.ConnectionError:
            if attempt < max_retries - 1:
                logger.info("[自动注册] 客户端服务尚未就绪，%ds后重试 (attempt=%d/%d)",
                            retry_interval, attempt + 1, max_retries)
                time.sleep(retry_interval)
            else:
                logger.warning("[自动注册] 客户端服务连接失败，已重试 %d 次，跳过注册", max_retries)
        except Exception as e:
            logger.error("[自动注册] 注册异常: %s", e)
            break

    return False


# ============================================================
# Mock 测试局自动进入（注册成功后触发）
# ============================================================
def _mock_enter_test_match(device_id: str) -> None:
    """注册成功后，如果开关打开，自动调用 mock 测试局接口

    配置项（rpa_service_config.json）:
      mock_enter_test_match: bool  — 是否开启 mock 测试局（默认 false）
      mock_enter_url: str          — mock 接口地址
      mock_robot_role_id: str      — 机器人角色 ID（可选）
      mock_game_device_id: str     — 游戏设备 ID（可选，默认 MOCK-DEVICE-001）
      mock_scenario_id: str        — 场景 ID（可选）

    Args:
        device_id: 注册时使用的设备 ID，作为 payload 中的 device_id
    """
    cfg = _load_register_config()
    if not cfg.get("mock_enter_test_match", False):
        return

    mock_url = str(cfg.get("mock_enter_url", "http://192.168.58.84:8000/api/v1/robot-sessions/mock/enter-test-match"))
    mock_robot_role_id = str(cfg.get("mock_robot_role_id", "") or "0")

    payload = {
        "device_id": device_id,
        "robot_role_id": mock_robot_role_id,
        "game_device_id": device_id,
        "trigger_make_deal": True,
        "reconnect_worker": True,
    }

    logger.info(
        "[Mock测试局] 启动 mock 测试局: url=%s device_id=%s payload=%s",
        mock_url, device_id, payload,
    )

    try:
        import requests
        resp = requests.post(mock_url, json=payload, timeout=10)
        resp.encoding = "utf-8"
        logger.info("[Mock测试局] 响应: status=%d body=%s", resp.status_code, resp.text[:500])
    except Exception as e:
        logger.warning("[Mock测试局] 调用失败: %s", e)


# ============================================================
# 引擎启动逻辑
# ============================================================
def run_cloud_robot_websocket(
    robot_target_id: Optional[str] = None,
    config: Optional[WyRobotWebSocketConfig] = None,
    *,
    enable_reversal_heartbeat: bool = True,
    enable_sys_callback: bool = True,
    heartbeat_res_id: str = RES_ASK_LARGE_MODE,
    heartbeat_interval: float = HEARTBEAT_INTERVAL_SEC,
    sys_callback=None,
    enable_agent: bool = True,
    agent_port: int = 8000,
    agent_host: str = "0.0.0.0",
) -> None:
    """单进程 WebSocket 云机器人，支持反控和 Agent 服务。

    Args:
        robot_target_id: 设备 token
        config: 连接配置
        enable_reversal_heartbeat: 是否启动反控心跳
        enable_sys_callback: 是否注册系统级反控回调
        heartbeat_res_id: 心跳 resId
        heartbeat_interval: 心跳间隔(秒)
        sys_callback: 自定义系统级回调函数，None 则使用默认
    """
    cfg = config or cloud_robot_ws_config
    tid = robot_target_id if robot_target_id is not None else cfg.robot_target_id

    heartbeat_publisher: Dict[str, Any] = {"pub": None}

    try:
        _check_memory_usage("启动前")

        # ---- 预导入子线程会用到的模块，避免 import lock 死锁 ----
        # _bootstrap_runtime 在独立线程中调用 start_communication_with_cloud，
        # 内部 self_check 流程会导入 auto_engine_client.api.appium.automator 等模块。
        # 若主线程此时也持有 Python 的 _ModuleLock，子线程的 import 会死锁。
        # 解决：在主线程提前导入，让子线程只做 getattr，不再触发 import lock。
        logger.info("阶段0: 预导入子线程依赖模块，避免 import lock 死锁...")
        try:
            import auto_engine_client.api.appium.automator  # noqa: F401
        except ImportError:
            logger.warning("预导入 appium.automator 失败（可能未安装 Appium）")
        try:
            from auto_engine_client.drivers.automation_impl.automator_client_impl import engine_automator  # noqa: F401
        except ImportError:
            logger.warning("预导入 automation_impl 失败")

        # ---- 注册系统级反控回调 ----
        if enable_sys_callback:
            cb = sys_callback or _default_sys_reversal_callback
            register_system_callback(cb)

        logger.info("阶段1: 初始化云引擎配置（WebSocket）... device_token=%s", tid)
        cloud_engine_cfg = CloudEngineConfig()
        cloud_engine_cfg.access_key_id = ""
        cloud_engine_cfg.access_key_secret = ""
        cloud_engine_cfg.access_token = ""
        cloud_engine_cfg.bucket_name = ""
        cloud_engine_cfg.device_token = tid
        cloud_engine_cfg.user_token = cfg.user_client_id
        cloud_engine_cfg.function_invoker_cls_list = []
        cloud_engine_cfg.instance_id = ""
        cloud_engine_cfg.is_self_check_off = False
        cloud_engine_cfg.oss_endpoint = ""
        cloud_engine_cfg.region_id = ""
        cloud_engine_cfg.rpc_share_key = cfg.rpc_share_key
        cloud_engine_cfg.run_mode = "LOCAL"
        cloud_engine_cfg.server_uri = cfg.server_uri
        cloud_engine_cfg.verify_sign_enable = bool(cfg.rpc_share_key)
        _force_gc()
        _check_memory_usage("配置初始化后")
        time.sleep(0.3)

        logger.info("阶段2: 创建引擎核心...")
        engine_core = CloudEngineCore()
        context = None
        _force_gc()
        _check_memory_usage("引擎核心创建后")
        time.sleep(0.3)

        logger.info("阶段3: 定义回调类...")

        class ITaskStatusCallback(RpaTaskStatusCallback):
            def on_finish_task(self, result: str):
                logger.info("结束任务")
                pub = heartbeat_publisher.get("pub")
                if pub:
                    pub.stop()
                engine_core.destroy_cloud_engine_runtime(context)

            def on_start_task(self):
                logger.info("开始任务")

        class EngineStatusCallback(EngineRemoteStatusCallback):
            def register_cloud_rpa_complete(self, robot_client_model: RobotClientModel):
                logger.info("云上执行器注册完成，启动通信...")
                engine_core.register_task_status_listener(ITaskStatusCallback())

                # start_communication_with_cloud 内部会同步阻塞调用 Appium 初始化（~8s HTTP POST 到 4723 端口），
                # 而本回调运行在 WebSocketCommunicationAdapter._handler 这个 asyncio 事件循环线程上，
                # 阻塞会导致 websockets 心跳超时 → 服务端主动断开客户端 → 客户端永远收不到 envReady。
                # 解决：把 start_communication_with_cloud + notify_robot_active 放到独立线程执行，
                # 让 WebSocket handler 立即返回，asyncio loop 继续处理客户端消息。
                def _bootstrap_runtime():
                    try:
                        engine_core.start_communication_with_cloud(engine_core.cloud_engine_context, "{}")
                        engine_core.notify_robot_active(tid)
                        logger.info("[register_cloud_rpa_complete] 引擎运行时引导完成（独立线程）")
                    except Exception as exc:
                        logger.exception("[register_cloud_rpa_complete] 引擎运行时引导失败: %s", exc)

                threading.Thread(
                    target=_bootstrap_runtime,
                    name="engine-runtime-bootstrap",
                    daemon=True,
                ).start()

                # 启动反控心跳
                if enable_reversal_heartbeat:
                    heartbeat_publisher["pub"] = ReversalHeartbeatPublisher(
                        engine_core,
                        interval_sec=heartbeat_interval,
                        res_id=heartbeat_res_id,
                        robot_id=tid,
                    )
                    heartbeat_publisher["pub"].start()

            def register_cloud_rpa_failed(self):
                logger.error("云上执行器创建失败")

            def on_cloud_process_destroy(self):
                logger.info("云上执行器已经销毁")
                pub = heartbeat_publisher.get("pub")
                if pub:
                    pub.stop()

        class MyRobotConnectionStatusListener(RobotConnectionStatusListener):
            def connect(self, context: CloudEngineContext):
                logger.info("已连接到 WebSocket 服务器")
                engine_core.create_cloud_engine_runtime(cfg.config_id, EngineStatusCallback())

                class RobotId:
                    role = "robot"
                    device_id = ""

                robot_context = RobotId()
                robot_context.device_id = tid
                model = ActivityRobotModel()
                model.init(robot_context)
                WebSocketCommunicationAdapter.get_instance().publish_message(
                    from_client="TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(cfg.user_client_id),
                    to_client="TP_CHAT_RPA_TASK_CMD/p2p/GID_CHAT_RPA_TASK_CMD@@@{}".format(cfg.auto_mm_target_id),
                    proto_model=model,
                )
                logger.info("已通过 WebSocket 发送机器人活动通知")

            def disconnected(self):
                logger.warning("与 WebSocket 服务器断开连接，尝试注销设备")
                pub = heartbeat_publisher.get("pub")
                if pub:
                    pub.stop()
                # 异步触发设备注销（fire-and-forget，不阻塞断连流程）
                threading.Thread(
                    target=_unregister_device,
                    args=(tid,),
                    name="device-unregister",
                    daemon=True,
                ).start()
                logger.info("[disconnected] 已启动设备注销线程")

            def connect_failed(self, exception: str):
                logger.error("WebSocket 连接失败: %s", exception)

        _force_gc()
        _check_memory_usage("回调类定义后")
        time.sleep(0.3)

        logger.info("阶段4: 初始化云引擎（WebSocket 通道）...")
        callback = MyRobotConnectionStatusListener()
        engine_core.init_cloud_engine(config=cloud_engine_cfg, callback=callback)
        _force_gc()
        _check_memory_usage("云引擎初始化后")
        time.sleep(0.3)

        logger.info("阶段5: 注册任务监听器...")
        engine_core.register_task_status_listener(ITaskStatusCallback())
        _force_gc()
        _check_memory_usage("任务监听器注册后")

        # ---- 注册 eventAction 网络消息监听器 ----
        # SDK 的 CloudEngineServerClient 只处理 initConfig/checkHealth/exitProcess，
        # eventAction 消息需要额外监听，路由到 client_device_manager.call_event_handler
        _register_event_action_listener()

        # ---- 启动 Agent 服务线程 (进程内模式) ----
        if enable_agent:
            _start_agent_service_thread(port=agent_port, host=agent_host)

        # ---- 自动注册设备信息到客户端 Register 接口 ----
        # WebSocket 端口：优先从 cfg.server_uri 解析（已被 --ws-port 更新），
        # 其次从 rpa_service_config.json 的 ws_port 读取，最后兜底 8765
        _ws_port = 0
        try:
            from urllib.parse import urlparse
            _parsed = urlparse(cfg.server_uri.replace("ws://", "http://", 1).replace("wss://", "https://", 1))
            if _parsed.port:
                _ws_port = _parsed.port
        except Exception:
            pass
        if not _ws_port:
            _svc_cfg_ws = _load_register_config()
            _ws_port = _svc_cfg_ws.get("ws_port", 0)
        if not _ws_port:
            _ws_port = 8765

        _auto_register_device(
            device_id=tid,
            ws_port=_ws_port,
            target_id=tid,
            role=os.environ.get("ROBOT_WORKER_ROLE", "mobile"),
        )

        # 注册成功后，如果 mock 开关打开，自动进入测试局
        _mock_enter_test_match(device_id=tid)

        logger.info("WebSocket 机器人初始化完成，等待任务...")
        _check_memory_usage("启动完成")
        engine_core.wait_until_shutdown()
    except MemoryError as e:
        logger.error("内存不足，机器人初始化失败: %s", str(e))
        _force_gc()
        raise
    except Exception as e:
        logger.error("机器人初始化失败: %s", str(e))
        _force_gc()
        raise
    finally:
        import sys
        # 停止反控心跳
        pub = heartbeat_publisher.get("pub")
        if pub:
            pub.stop()
        # 1. 先触发设备解注册（此时 Agent/云端服务仍存活，请求能送达；
        #    放在停服务之前避免"服务已停→注销请求不可达"导致云端仍残留注册状态）
        print("[退出] 1. 执行设备解注册: device_id=%s" % tid, file=sys.stderr, flush=True)
        try:
            _unregister_device(tid)
            print("[退出] 1. 设备解注册完成", file=sys.stderr, flush=True)
        except Exception as e:
            print("[退出] 1. 设备解注册异常: %s" % e, file=sys.stderr, flush=True)
        # 2. 停止 WebSocket 服务线程（关键！否则进程卡住不退出）
        print("[退出] 2. 停止 WebSocket 服务线程...", file=sys.stderr, flush=True)
        try:
            # 注意：此处不能再 from ... import WebSocketCommunicationAdapter，
            # 否则该名字会变成整个外层函数的局部变量，导致启动期 connect 回调
            # 引用闭包时抛 "free variable referenced before assignment"。
            # 直接使用模块顶层已导入的名字即可。
            WebSocketCommunicationAdapter.get_instance().stop_server_loop()
            print("[退出] 2. WebSocket stop_server_loop 已调用", file=sys.stderr, flush=True)
        except Exception as e:
            print("[退出] 2. WebSocket 停止异常: %s" % e, file=sys.stderr, flush=True)
        # 3. 通知 Agent uvicorn 服务退出
        print("[退出] 3. 停止 Agent 服务...", file=sys.stderr, flush=True)
        try:
            _stop_agent_service()
            print("[退出] 3. Agent should_exit 已设置", file=sys.stderr, flush=True)
        except Exception as e:
            print("[退出] 3. Agent 退出异常: %s" % e, file=sys.stderr, flush=True)
        print("[退出] finally 块执行完毕，强制退出进程", file=sys.stderr, flush=True)
        os._exit(0)


# ============================================================
# 入口
# ============================================================
def main() -> None:
    # 先加载 rpa_service_config.json，为 argparse 默认值提供来源
    _svc_cfg = _load_register_config()

    parser = argparse.ArgumentParser(description="RPA 服务 - 引擎 Server + 反控支持")
    parser.add_argument(
        "--config",
        default=os.environ.get("ROBOT_LAUNCHER_CONFIG") or None,
        help="JSON 配置文件路径，字段同 WyRobotWebSocketConfig",
    )
    parser.add_argument(
        "--device-id",
        default=None,
        help="device_token (默认取配置中的 robot_target_id)",
    )
    parser.add_argument(
        "--role",
        choices=("mobile", "pc"),
        default="mobile",
        help="角色类型: mobile (Appium) 或 pc (WebDriver/Automation)",
    )
    parser.add_argument(
        "--no-sys-callback",
        action="store_true",
        help="禁用系统级反控回调注册",
    )
    parser.add_argument(
        "--no-heartbeat",
        action="store_true",
        help="禁用反控心跳",
    )
    parser.add_argument(
        "--heartbeat-interval",
        type=float,
        default=float(os.environ.get("REVERSAL_HEARTBEAT_INTERVAL_SEC", _svc_cfg.get("heartbeat_interval_sec", HEARTBEAT_INTERVAL_SEC))),
        help="反控心跳间隔秒数 (默认 %s, 可配 rpa_service_config.json heartbeat_interval_sec)" % _svc_cfg.get("heartbeat_interval_sec", HEARTBEAT_INTERVAL_SEC),
    )
    parser.add_argument(
        "--no-agent",
        action="store_true",
        help="禁用 Agent 服务线程",
    )
    parser.add_argument(
        "--agent-port",
        type=int,
        default=int(os.environ.get("AGENT_PORT", str(_svc_cfg["agent_port"]))),
        help="Agent 服务端口 (默认 %d)" % _svc_cfg["agent_port"],
    )
    parser.add_argument(
        "--agent-host",
        default=os.environ.get("AGENT_HOST", _svc_cfg["agent_host"]),
        help="Agent 服务监听地址 (默认 %s)" % _svc_cfg["agent_host"],
    )
    parser.add_argument(
        "--ws-port",
        type=int,
        default=int(os.environ.get("RPA_WS_PORT", str(_svc_cfg["ws_port"]))),
        help="WebSocket 服务端口 (默认 %d)" % _svc_cfg["ws_port"],
    )
    parser.add_argument(
        "--appium-port",
        type=int,
        default=int(os.environ.get("APPIUM_PORT", str(_svc_cfg.get("appium_port", 4723)))),
        help="Appium Server 端口 (默认 %d)" % _svc_cfg.get("appium_port", 4723),
    )
    args = parser.parse_args()

    # 加载配置
    cfg: WyRobotWebSocketConfig = cloud_robot_ws_config
    if args.config and os.path.isfile(args.config):
        with open(args.config, "r", encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict):
            for k, v in data.items():
                if hasattr(cfg, k) and v is not None:
                    setattr(cfg, k, v)
    # 配置文件中 robot_target_id 为空字符串时，回退到默认值 "robot_target_id"
    if not cfg.robot_target_id:
        cfg.robot_target_id = "robot_target_id"
    _apply_robot_config_from_env(cfg)

    device_token = args.device_id or _svc_cfg.get("device_id", "") or cfg.robot_target_id

    # 设置移动端角色环境变量
    if args.role == "mobile":
        os.environ.setdefault("ROBOT_WORKER_ROLE", "mobile")
        # 从配置文件和命令行参数构建 Appium Server URL
        appium_host = _svc_cfg.get("appium_host", "127.0.0.1")
        appium_port = args.appium_port
        appium_url = "http://{}:{}/wd/hub".format(appium_host, appium_port)
        os.environ.setdefault(
            "AUTOENGINE_APPIUM_SERVER_URL", appium_url
        )
        if not (os.environ.get("AUTOENGINE_APPIUM_CAPS_JSON") or "").strip():
            os.environ["AUTOENGINE_APPIUM_CAPS_JSON"] = json.dumps(
                {
                    "platformName": "Android",
                    "deviceName": device_token,
                    "udid": device_token,
                    "automationName": "UiAutomator2",
                    "noReset": True,
                    "newCommandTimeout": 300,
                },
                ensure_ascii=False,
            )
    else:
        os.environ.setdefault("ROBOT_WORKER_ROLE", args.role)

    logger.info(
        "启动 RPA 引擎 server: device_token=%s role=%s server_uri=%s heartbeat=%s agent=%s",
        device_token,
        args.role,
        cfg.server_uri,
        "off" if args.no_heartbeat else "on",
        "off" if args.no_agent else "on",
    )

    # --ws-port 覆盖 server_uri 中的端口
    ws_port = args.ws_port
    if ws_port:
        # 将 server_uri 中的端口替换为 --ws-port 指定的端口
        try:
            from urllib.parse import urlparse, urlunparse
            _orig_uri = cfg.server_uri
            _parsed = urlparse(_orig_uri.replace("ws://", "http://", 1).replace("wss://", "https://", 1))
            _new_parsed = _parsed._replace(netloc="{}:{}".format(_parsed.hostname, ws_port))
            _new_uri = urlunparse(_new_parsed).replace("http://", "ws://", 1).replace("https://", "wss://", 1)
            cfg.server_uri = _new_uri
            logger.info("[配置] ws-port=%d, server_uri 更新为: %s", ws_port, cfg.server_uri)
        except Exception as e:
            logger.warning("[配置] 更新 server_uri 端口失败: %s，使用原值: %s", e, cfg.server_uri)

    # 启动引擎 (阻塞主线程)
    run_cloud_robot_websocket(
        robot_target_id=device_token,
        config=cfg,
        enable_reversal_heartbeat=not args.no_heartbeat,
        enable_sys_callback=not args.no_sys_callback,
        heartbeat_interval=args.heartbeat_interval,
        enable_agent=not args.no_agent,
        agent_port=args.agent_port,
        agent_host=args.agent_host,
    )


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        import sys
        print("[退出] main() 收到 KeyboardInterrupt，进程即将退出", file=sys.stderr, flush=True)
        sys.exit(0)