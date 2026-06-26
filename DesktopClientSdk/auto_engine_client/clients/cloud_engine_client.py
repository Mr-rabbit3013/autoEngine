# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:22
# Author:秋田
# FileName:cloud_engine_client.py
# SoftWare:PyCharm
import atexit
import json
import signal
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, Future
from enum import Enum
from threading import Lock

from auto_engine_client.clients.base_engine_client import BaseEngineClient
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.communications.base_comm_adapter import CommunicationConfig
from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.communications.observables.comm_observatble import CommunicationListener
from auto_engine_client.error.target_not_found_error import TargetNotFoundError
from auto_engine_client.execute.execute_script_mode import (
    execute_script_model,
    OcrSelectorModel,
    Rect,
    KEY_RUN_APPIUM_SCRIPT_FUNCTION,
    KEY_RUN_APPIUM_CALL_FUNCTION,
)
from auto_engine_client.models.call_auto_method_model import CallAutoMethodModel
from auto_engine_client.models.run_automator_script_model import RunAutoScriptModel
from auto_engine_client.models.run_windows_script_model import RunWindowScriptModel
from engine_bridge.cloud_bridge import NormalResponse
from engine_bridge.cloud_bridge.data_cast import native_data_to_remote
from auto_engine_client.models import BaseProtoModel

from auto_engine_client.models.call_method_model import CallMethodModel
from auto_engine_client.models.native_function_model import NativeFunctionModel
from auto_engine_client.models.run_script_model import RunScriptModel
from auto_engine_client.models.upload_proto_model import UploadProtoModel
from auto_engine_client.runtime.limited_size_dict import LimitedSizeDict
from auto_engine_client.clients.engine_manager import EngineManager, EngineType


class CloudEngineClientListener(CommunicationListener):
    """
    定义通信监听器的接口（WebSocket）。
    """

    def __init__(self, topic, engine_client: BaseEngineClient):
        self.topic = topic
        self.engine_client = engine_client

    def connect_complete(self, reconnect: bool, server_uri: str) -> None:
        """
        连接完成时的回调。

        :param reconnect: 是否重新连接。
        :param server_uri: 服务器 URI。
        """
        logger.info('CloudEngineClientListener connect_complete')
        if self.engine_client:
            self.engine_client.connect_complete(reconnect, server_uri)
        pass

    def connection_lost(self, cause: Exception) -> None:
        """
        连接丢失时的回调。

        :param cause: 连接丢失的原因。
        """
        logger.info('connect_lost')
        if self.engine_client:
            self.engine_client.connection_lost(cause)

    def connect_failed(self, exception: Exception) -> None:
        """
        连接失败时的回调。

        :param exception: 连接失败的异常。
        """
        logger.info('connect_failed')
        if self.engine_client:
            self.engine_client.connect_failed(exception)

    def message_arrived(self, topic, message) -> None:
        """
        收到消息时的回调。

        :param topic: 消息的主题。
        :param message: 消息内容。
        """
        logger.info('connect_array')
        if self.engine_client:
            self.engine_client.message_arrived(topic, message)
        pass

    def delivery_complete(self, token) -> None:
        """
        消息传递完成时的回调。

        :param token: 传递令牌。
        """
        logger.info('delivery_complete')
        if self.engine_client:
            self.engine_client.delivery_complete(token)

        pass

    def get_current_topic(self) -> str:
        """
        获取当前订阅的主题。

        :return: 当前订阅的主题。
        """
        return self.topic


# 进程退出时置位，避免解释器关闭阶段再向线程池提交任务
_ce_shutdown_flag = False
# 主进程保活：wait_until_shutdown() 会阻塞在此 Event 上，直到收到退出信号或 atexit
_ce_keep_alive_event = threading.Event()


def _ce_set_shutdown():
    global _ce_shutdown_flag
    _ce_shutdown_flag = True
    _ce_keep_alive_event.set()
    # 停止 WebSocket 服务 loop，使服务线程退出，避免主进程已退而线程仍在
    try:
        WebSocketCommunicationAdapter.get_instance().stop_server_loop()
    except Exception:
        pass
    # 不在此处调用 executor shutdown，以便 atexit 里能执行 shutdown(wait=True) 等待工作线程结束


# 收到退出信号时立即置位并关闭线程池（仅主线程/主进程有效）
try:
    signal.signal(signal.SIGINT, lambda n, f: _ce_set_shutdown())
    if getattr(signal, "SIGTERM", None) is not None:
        signal.signal(signal.SIGTERM, lambda n, f: _ce_set_shutdown())
except Exception:
    pass


def _safe_executor_submit(fn, *args, **kwargs):
    """
    安全地向 mExecutorService 提交任务：
    - 一旦标记关闭或解释器正在终结，不再调用底层 submit，直接返回已完成的 Future。
    - 若 submit 抛出任何异常（含 cannot schedule new futures），置位并返回已完成 Future，绝不向外抛；
      此时会在当前线程同步执行 fn，保证业务逻辑（如 do_flow_data/process_flow_data）仍会执行。
    注意：不根据主线程是否存活判断，因 Service 模式下主线程可能已退出而由服务线程保活，此时仍需执行消息回调（如 process_flow_data）。
    """
    global _ce_shutdown_flag
    if _ce_shutdown_flag or sys.is_finalizing():
        f = Future()
        f.set_result(None)
        return f
    # 提交前打点：确认主进程/主线程状态，便于排查 "cannot schedule new futures" 是否与主线程退出有关
    try:
        main_alive = threading.main_thread().is_alive()
    except Exception:
        main_alive = False
    logger.debug(
        "[_safe_executor_submit] before submit: main_thread.is_alive=%s, _ce_shutdown_flag=%s, sys.is_finalizing=%s",
        main_alive,
        _ce_shutdown_flag,
        sys.is_finalizing(),
    )
    try:
        return mExecutorService.submit(fn, *args, **kwargs)
    except RuntimeError as e:
        msg = str(e)
        if "cannot schedule new futures" in msg or "interpreter shutdown" in msg:
            print(
                "[_safe_executor_submit] 已吞掉 RuntimeError(解释器关闭): main_thread.is_alive=%s, _ce_shutdown_flag=%s, msg=%s"
                % (main_alive, _ce_shutdown_flag, msg)
            )
            logger.debug(
                "[_safe_executor_submit] swallowed RuntimeError (interpreter shutdown): main_alive=%s, msg=%s",
                main_alive,
                msg,
            )
            _ce_shutdown_flag = True
            _run_in_current_thread(fn, *args, **kwargs)
            f = Future()
            f.set_result(None)
            return f
        raise
    except BaseException as e:
        logger.debug("[_safe_executor_submit] submit failed: %s", e)
        _ce_shutdown_flag = True
        _run_in_current_thread(fn, *args, **kwargs)
        f = Future()
        f.set_result(None)
        return f


def _run_in_current_thread(fn, *args, **kwargs):
    """当线程池不可用时，在当前线程同步执行任务，保证 do_flow_data/process_flow_data 仍会执行。"""
    try:
        return fn(*args, **kwargs)
    except Exception as e:
        logger.warning("[_safe_executor_submit] 当前线程同步执行任务异常: %s", e)


def _ce_on_exit():
    """进程退出时标记关闭并优雅关闭线程池。"""
    import sys
    global _ce_shutdown_flag
    _ce_shutdown_flag = True
    _ce_keep_alive_event.set()
    print("[atexit] _ce_on_exit 开始，关闭线程池...", file=sys.stderr, flush=True)
    try:
        mExecutorService.shutdown(wait=True, timeout=10)
        print("[atexit] 线程池 shutdown 完成", file=sys.stderr, flush=True)
    except TypeError:
        try:
            mExecutorService.shutdown(wait=True)
            print("[atexit] 线程池 shutdown 完成(fallback)", file=sys.stderr, flush=True)
        except Exception as e:
            print("[atexit] 线程池 shutdown fallback 异常: %s" % e, file=sys.stderr, flush=True)
    except Exception as e:
        print("[atexit] 线程池 shutdown 异常: %s" % e, file=sys.stderr, flush=True)
    print("[atexit] _ce_on_exit 完成", file=sys.stderr, flush=True)


atexit.register(_ce_on_exit)


def wait_until_shutdown():
    """
    阻塞当前线程（通常为主线程）直到收到退出信号或进程退出。
    ClientServer 启动后，在主线程中调用此函数可保活主进程，避免主线程结束后解释器因仅剩 daemon 线程而退出。
    收到 SIGINT/SIGTERM 或 atexit 时会自动 set，使本函数返回。

    注意：使用带超时的循环等待代替无限阻塞。
    Windows 上 threading.Event.wait() 无超时会在 C 层无限阻塞（WaitForSingleObject(INFINITE)），
    导致 Ctrl+C 的 SIGINT 信号无法被 Python 捕获，信号 handler 不会执行，进程卡死。
    改为每秒超时一次，让主线程有机会处理信号/KeyboardInterrupt。
    """
    while not _ce_keep_alive_event.wait(timeout=1.0):
        pass


mExecutorService = ThreadPoolExecutor()


class FunctionAction(Enum):
    INVOKE_NATIVE_METHOD = "invokeNativeMethod"
    RUN_SCRIPT = "runScript"
    CALL_METHOD = "callMethod"
    RUN_AUTO_SCRIPT = "runAutoScript"
    RUN_WIN_SCRIPT = "runWinScript"
    CALL_AUTO_METHOD = "callAutoMethod"
    # Appium 协议 Action（移动端）
    RUN_APPIUM_SCRIPT = "runAppiumScript"
    CALL_APPIUM_METHOD = "callAppiumMethod"
    INVOKE_APPIUM_NATIVE_METHOD = "invokeAppiumNativeMethod"


class CloudEngineClientBase(BaseEngineClient):
    """
    数据处理与脚本执行逻辑（WebSocket）。
    子类实现传输层：init_client、send_command_to_service、send_file_to_service、destroy、message_arrived 的解码部分。
    """
    client_comm = None

    def __init__(self, config: CommunicationConfig):
        super().__init__(config)
        self.topic = config.topic
        self.push_topic = config.push_topic
        self.cloud_engine_listener = None
        self.normal_data_case = (int, float, str, bool, list, tuple, dict, set)
        self.function_invokers = []
        self.limited_proto_dict = LimitedSizeDict(maxlen=1000)
        self.limited_object_dict = LimitedSizeDict(maxlen=10000)
        self.lock = Lock()
        self.engine_manager = EngineManager.get_instance()

    def _convert_with_object_cache(self, value):
        with self.limited_object_dict.borrow_builtin_dict() as cache_dict:
            return native_data_to_remote(object_value=value, data_cached=cache_dict)

    def exchange_context_to_remote(self, context: dict):
        return self._convert_with_object_cache(context)

    def _on_message_body(self, body: str, message) -> None:
        """消息体解码后的统一处理。"""
        topic = getattr(message, "topic", "")
        logger.debug(f"messageArrived topic: {topic} message: {body}")
        if len(self.limited_proto_dict) == 1 and self.callback:
            self.callback.on_start_task()
        model = BaseProtoModel.from_json(body)
        action_key = model.actionId
        with self.lock:
            if not action_key:
                action_key = str(model.timestamp)
            if action_key in self.limited_proto_dict.keys():
                return
            self.limited_proto_dict.update({action_key: message})
        if model.action == "finishScript":
            finish_task_model = json.loads(body)
            upload_proto_model = UploadProtoModel()
            upload_proto_model.actionId = finish_task_model.get("actionId")
            self.send_command_to_service(upload_proto_model)
            if self.callback:
                _safe_executor_submit(lambda: self.callback.on_finish_task(finish_task_model.get("data")))
        else:
            _safe_executor_submit(lambda: self.do_flow_data({"action": model.action, "data": body}))

    def do_flow_data(self, flowable_data):
        self.process_flow_data(flowData=flowable_data)

    def process_flow_data(self, flowData):
        run_script_model = None
        if flowData["action"] == FunctionAction.RUN_SCRIPT.value:
            run_script_model = RunScriptModel.from_json(flowData["data"])
        elif flowData["action"] == FunctionAction.CALL_METHOD.value:
            run_script_model = CallMethodModel.from_json(flowData["data"])
        elif flowData["action"] == FunctionAction.RUN_AUTO_SCRIPT.value:
            run_script_model = RunAutoScriptModel.from_json(flowData["data"])
        elif flowData["action"] == FunctionAction.CALL_AUTO_METHOD.value:
            run_script_model = CallAutoMethodModel.from_json(flowData["data"])
        elif flowData["action"] == FunctionAction.RUN_APPIUM_SCRIPT.value:
            run_script_model = RunScriptModel.from_json(flowData["data"])
            # 替换为执行器可识别的三端命令 key
            run_script_model.action = KEY_RUN_APPIUM_SCRIPT_FUNCTION
        elif flowData["action"] == FunctionAction.CALL_APPIUM_METHOD.value:
            run_script_model = CallMethodModel.from_json(flowData["data"])
            run_script_model.action = KEY_RUN_APPIUM_CALL_FUNCTION
        elif flowData["action"] == FunctionAction.INVOKE_APPIUM_NATIVE_METHOD.value:
            # Appium native 调用无需独立 handler，仍走 invokeNativeMethod
            run_script_model = NativeFunctionModel.from_json(flowData["data"])
            run_script_model.action = FunctionAction.INVOKE_NATIVE_METHOD.value
        elif flowData["action"] == FunctionAction.INVOKE_NATIVE_METHOD.value:
            run_script_model = NativeFunctionModel.from_json(flowData["data"])
        elif flowData["action"] == FunctionAction.RUN_WIN_SCRIPT.value:
            run_script_model = RunWindowScriptModel.from_json(flowData["data"])
        if run_script_model is None:
            return
        future_task = _safe_executor_submit(lambda: self.handle_run_script(run_script_model, flowData))
        try:
            if run_script_model.timeout < 360:
                run_script_model.timeout = 360
            future_task.result(timeout=600)
        except (TimeoutError, Exception):
            upload_proto_model = self.create_upload_proto_model(run_script_model)
            upload_proto_model.data.response.code = -1
            upload_proto_model.data.response.message = "function timeout"
            self.send_command_to_service(upload_proto_model)

    def create_upload_proto_model(self, run_script_model: BaseProtoModel):
        upload_proto_model = UploadProtoModel()
        upload_proto_model.actionId = run_script_model.actionId
        upload_proto_model.serverTraceId = run_script_model.serverTraceId
        upload_proto_model.traceId = run_script_model.traceId
        return upload_proto_model

    def handle_run_script(self, run_script_model, flowData):
        if flowData is None:
            return ""
        from auto_engine_client.enums.run_error_code import CloudEngineDefine
        logger.info(f"FlowableOnSubscribe will done {run_script_model.data.method}")
        result = ""
        upload_proto_model = self.create_upload_proto_model(run_script_model)
        try:
            with self.limited_object_dict.borrow_builtin_dict() as cache_dict:
                result = execute_script_model.handler_model(run_script_model, cache_dict)
            if isinstance(result, self.normal_data_case):
                remote_result = self._convert_with_object_cache(result)
                upload_proto_model.data.response = NormalResponse(0, "done", remote_result)
            elif isinstance(result, NormalResponse):
                if result.code == CloudEngineDefine.ERROR_METHOD_HAS_DOING:
                    return ""
            elif isinstance(result, TargetNotFoundError):
                upload_proto_model.data.response = NormalResponse(
                    -1, str(result.message), self._convert_with_object_cache(str(result))
                )
            elif isinstance(result, (Exception, BaseException)):
                upload_proto_model.data.response = NormalResponse(
                    -1, str(result), self._convert_with_object_cache(str(result))
                )
            elif result is not None:
                result_point = str(hash(result))
                self.limited_object_dict[result_point] = result
                upload_proto_model.data.response = NormalResponse(0, "done", self._convert_with_object_cache(result))
            else:
                upload_proto_model.data.response = NormalResponse()
        except BaseException as e:
            upload_proto_model.data.response = NormalResponse(-1, "error", self._convert_with_object_cache(str(e)))
        self.send_command_to_service(upload_proto_model)
        return ""


class WebSocketCloudEngineClient(CloudEngineClientBase):
    """WebSocket 通道的 CloudEngine 客户端。"""

    def __init__(self, config: CommunicationConfig):
        super().__init__(config)
        self.ws_client = None

    def init_client(self):
        if not WebSocketCommunicationAdapter.get_instance().is_connected():
            raise RuntimeError("WebSocket 通道未连接，无法创建 runtime client")
        self.client_comm = WebSocketCommunicationAdapter.get_instance()
        self.limited_proto_dict.clear()
        self.limited_object_dict.clear()
        # 幂等保护：若已有旧 listener（destroy → re-init 场景），先 unregister 防止叠加
        if self.cloud_engine_listener is not None:
            try:
                WebSocketCommunicationAdapter.get_instance().unregister_listener(self.cloud_engine_listener)
                logger.debug("init_client: 旧 cloud_engine_listener 已清理")
            except Exception as e:
                logger.warning("init_client: 清理旧 cloud_engine_listener 异常: %s", e)
            self.cloud_engine_listener = None
        self.cloud_engine_listener = CloudEngineClientListener(self.topic, self)
        WebSocketCommunicationAdapter.get_instance().register_listener(self.cloud_engine_listener)

    def send_command_to_service(self, base_proto: BaseProtoModel):
        if base_proto is None or hasattr(base_proto, "serverTraceId") is False:
            return
        base_proto.serverTraceId = self.server_trace_id
        WebSocketCommunicationAdapter.get_instance().publish_message(
            from_client=self.topic,
            to_client=self.push_topic,
            proto_model=base_proto,
        )

    def send_file_to_service(self, file_name, file_path):
        WebSocketCommunicationAdapter.get_instance().send_file_to_service(file_name, file_path)

    def destroy(self):
        logger.info("websocket cloud engine client destroy")
        self.limited_proto_dict.clear()
        self.callback = None
        WebSocketCommunicationAdapter.get_instance().unregister_listener(self.cloud_engine_listener)

    def message_arrived(self, topic, message):
        """WebSocket：payload 可能为 str 或 bytes，解码后走统一 _on_message_body。"""
        body_raw = message.payload
        body = body_raw.decode("utf-8") if isinstance(body_raw, bytes) else str(body_raw)
        self._on_message_body(body, message)

    def set_engine(self, engine_type: str) -> bool:
        if engine_type.lower() == "webdriver":
            return self.engine_manager.set_engine(EngineType.WEBDRIVER)
        elif engine_type.lower() == "automator":
            return self.engine_manager.set_engine(EngineType.AUTOMATOR)
        logger.error("不支持的引擎类型: %s", engine_type)
        return False

    def get_engine_type(self) -> str:
        return self.engine_manager.get_engine_type().value

    def get_current_engine(self) -> object:
        engine = self.engine_manager.get_current_engine()
        if engine is None:
            raise RuntimeError("当前没有可用的引擎实例")
        return engine


if __name__ == '__main__':
    rect = Rect(1, 2, 3, 45)
    ocr_model = OcrSelectorModel(text='text', rect=rect)

    print(ocr_model.__dict__)
