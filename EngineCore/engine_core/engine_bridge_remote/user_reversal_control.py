# -*- coding:utf-8 -*-
# Time:2023/7/24 10:32
# Author:秋田
# SoftWare:PyCharm
import threading
import time
import logging
from functools import wraps
from typing import Optional, Any, Callable
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError

from func_timeout import func_set_timeout, FunctionTimedOut

from engine_api.events import event_handler
from engine_api.remote.remote_context import callback_context_to_local, assignment_context_finished
from engine_core import cloud_rpa_context

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class UiUserDoneConfig(object):
    """用户操作完成配置类"""

    def __init__(self):
        self.event_obj = threading.Event()
        self.is_auto_done = False
        self.reversal_callback: Optional[Callable] = None
        self.function_param: Optional[Any] = None
        self._lock = threading.Lock()
        self._timeout_occurred = False
        self._last_wait_time = 0.0
        self._waiting = False  # 新增：等待状态标志
        self._result_received = False  # 新增：结果接收标志

    def reset(self):
        """重置配置状态"""
        with self._lock:
            self.event_obj.clear()
            self.function_param = None
            self._timeout_occurred = False
            self._last_wait_time = 0.0
            self._waiting = False
            self._result_received = False

    def set_timeout_flag(self):
        """设置超时标志"""
        with self._lock:
            self._timeout_occurred = True

    def is_timeout_occurred(self) -> bool:
        """检查是否发生过超时"""
        with self._lock:
            return self._timeout_occurred

    def set_waiting(self, waiting: bool):
        """设置等待状态"""
        with self._lock:
            self._waiting = waiting

    def is_waiting(self) -> bool:
        """检查是否正在等待"""
        with self._lock:
            return self._waiting

    def set_result_received(self, received: bool):
        """设置结果接收状态"""
        with self._lock:
            self._result_received = received

    def is_result_received(self) -> bool:
        """检查是否已接收到结果"""
        with self._lock:
            return self._result_received


user_auto_cfg = UiUserDoneConfig()


def safe_wait_for_user_reversal(timeout_seconds: int = 3000, retry_count: int = 3) -> Optional[Any]:
    """
    安全的等待用户反转操作，支持重试和超时处理

    Args:
        timeout_seconds: 超时时间（秒）
        retry_count: 重试次数

    Returns:
        用户操作参数或None（如果超时）
    """
    user_auto_cfg.reset()

    for attempt in range(retry_count):
        try:
            logger.info(f"等待用户操作，第 {attempt + 1} 次尝试，超时时间: {timeout_seconds}秒")

            # 记录开始时间
            start_time = time.time()
            user_auto_cfg._last_wait_time = start_time
            user_auto_cfg.set_waiting(True)

            # 等待事件
            if user_auto_cfg.event_obj.wait(timeout=timeout_seconds):
                # 成功获取到用户操作
                elapsed_time = time.time() - start_time
                logger.info(f"用户操作完成，耗时: {elapsed_time:.2f}秒")
                user_auto_cfg.set_waiting(False)
                return user_auto_cfg.function_param
            else:
                # 超时
                elapsed_time = time.time() - start_time
                logger.warning(f"等待用户操作超时，第 {attempt + 1} 次尝试，耗时: {elapsed_time:.2f}秒")
                user_auto_cfg.set_timeout_flag()
                user_auto_cfg.set_waiting(False)

                if attempt < retry_count - 1:
                    logger.info(f"准备第 {attempt + 2} 次重试...")
                    time.sleep(1)  # 重试前等待1秒
                else:
                    logger.error(f"等待用户操作失败，已重试 {retry_count} 次")

        except Exception as e:
            logger.error(f"等待用户操作时发生异常，第 {attempt + 1} 次尝试: {e}")
            user_auto_cfg.set_waiting(False)
            if attempt < retry_count - 1:
                logger.info(f"准备第 {attempt + 2} 次重试...")
                time.sleep(1)
            else:
                logger.error(f"等待用户操作最终失败，异常: {e}")
                break

    return None


def wait_for_user_reversal(timeout_seconds: int = 3000) -> Optional[Any]:
    """
    等待用户反转操作函数 - 优化版本
    同步等待系统回调函数common_user_reversal_control，返回参数给上游函数

    Args:
        timeout_seconds: 超时时间（秒），默认3000秒

    Returns:
        用户操作参数或None（如果超时）

    Raises:
        TimeoutError: 如果等待超时
        Exception: 其他异常
    """
    try:
        # 重置状态
        user_auto_cfg.reset()

        # 设置等待状态
        user_auto_cfg.set_waiting(True)
        user_auto_cfg.set_result_received(False)

        # 记录开始时间
        start_time = time.time()
        user_auto_cfg._last_wait_time = start_time

        logger.info(f"开始等待用户操作，超时时间: {timeout_seconds}秒")

        # 同步等待事件
        if user_auto_cfg.event_obj.wait(timeout=timeout_seconds):
            # 成功接收到回调
            elapsed_time = time.time() - start_time
            logger.info(f"成功接收到用户操作回调，耗时: {elapsed_time:.2f}秒")

            # 获取参数（中间变量）
            result_param = user_auto_cfg.function_param
            user_auto_cfg.set_result_received(True)
            user_auto_cfg.set_waiting(False)

            # 清理事件对象，准备下次使用
            user_auto_cfg.event_obj.clear()

            logger.info(f"返回用户操作参数: {result_param}")
            return result_param

        else:
            # 超时处理
            elapsed_time = time.time() - start_time
            logger.error(f"等待用户操作超时，耗时: {elapsed_time:.2f}秒")

            # 设置超时标志
            user_auto_cfg.set_timeout_flag()
            user_auto_cfg.set_waiting(False)

            # 清理状态
            user_auto_cfg.event_obj.clear()

            # 抛出超时异常
            raise TimeoutError(f"等待用户操作超时，超时时间: {timeout_seconds}秒")

    except TimeoutError:
        # 重新抛出超时异常
        raise
    except Exception as e:
        # 其他异常处理
        logger.error(f"等待用户操作时发生异常: {e}")
        user_auto_cfg.set_waiting(False)
        user_auto_cfg.event_obj.clear()
        raise
    finally:
        # 确保状态被正确清理
        if user_auto_cfg.is_waiting():
            user_auto_cfg.set_waiting(False)
            logger.warning("强制清理等待状态")


def set_user_reversal_control_callback(callback: Callable):
    """设置用户反转控制回调函数"""
    if callback and callable(callback):
        user_auto_cfg.reversal_callback = callback
        logger.info("用户反转控制回调函数设置成功")
    else:
        logger.warning("无效的回调函数")


@event_handler
def common_user_reversal_control(params):
    """通用用户反转控制事件处理器 - 系统回调函数"""
    try:
        logger.info(f"收到用户反转控制事件: {params}")

        # 如果当前系统正在处理中（busy），则将事件回调给系统回调函数，用于通知上层 UI/Agent 做繁忙提示等
        # 仅在“当前没有等待中的请求”时触发，避免打断正常的 wait_for_user_reversal 流程
        if not user_auto_cfg.is_waiting():
            is_processing = False
            try:
                # 优先读取属性（BaseAutoMMAgents 会直接赋值 cloud_rpa_context.is_processing）
                if hasattr(cloud_rpa_context, "is_processing"):
                    is_processing = bool(getattr(cloud_rpa_context, "is_processing"))
            except Exception:
                is_processing = False

            if not is_processing:
                # 兼容：有些实现把状态放在 system_locals 里
                try:
                    is_processing = bool(cloud_rpa_context.get_system_locals("is_processing"))
                except Exception:
                    pass

            if is_processing:
                try:
                    busy_event = {
                        "resId": "BUSY",
                        "text": {
                            "message": "system is processing",
                            "source": "common_user_reversal_control",
                            "params": params,
                        }
                    }
                    common_sys_reversal_callback(busy_event)
                    logger.info("检测到 is_processing=True，已触发系统回调(BUSY)")
                except Exception as e:
                    logger.error(f"触发系统回调(BUSY)失败: {e}")
            else:
                logger.warning("收到用户操作回调，但当前没有等待中的请求")
            return

        # 设置参数（中间变量）
        user_auto_cfg.function_param = params

        # 记录接收时间
        current_time = time.time()
        if user_auto_cfg._last_wait_time > 0:
            wait_duration = current_time - user_auto_cfg._last_wait_time
            logger.info(f"用户响应等待时间: {wait_duration:.2f}秒")

        # 设置事件，通知等待函数
        user_auto_cfg.event_obj.set()
        logger.info("已设置事件，等待函数将被唤醒")

        # 调用自定义回调（如果存在）
        if user_auto_cfg.reversal_callback:
            try:
                logger.debug("执行用户自定义回调函数")
                user_auto_cfg.reversal_callback(params)
                logger.debug("用户自定义回调函数执行完成")
            except Exception as e:
                logger.error(f"执行用户反转控制回调时出错: {e}")

    except Exception as e:
        logger.error(f"处理用户反转控制事件时出错: {e}")
        # 即使出错也要尝试设置事件，避免等待函数永远阻塞
        try:
            user_auto_cfg.event_obj.set()
            logger.warning("由于异常，强制设置事件避免阻塞")
        except:
            pass


def safe_execute_in_thread(func: Callable, *args, **kwargs) -> threading.Thread:
    """
    安全地在线程中执行函数

    Args:
        func: 要执行的函数
        *args: 函数参数
        **kwargs: 函数关键字参数

    Returns:
        创建的线程对象
    """

    def safe_wrapper():
        try:
            logger.debug(f"在线程中执行函数: {func.__name__}")
            result = func(*args, **kwargs)
            logger.debug(f"函数 {func.__name__} 执行完成")
            return result
        except Exception as e:
            logger.error(f"函数 {func.__name__} 执行时出错: {e}")
            raise

    thread = threading.Thread(target=safe_wrapper, daemon=True)
    thread.start()
    return thread


@event_handler
def common_sys_reversal_callback(params):
    """通用系统反转回调事件处理器"""
    logger.info(f"收到系统反转回调事件: {params}")

    def thread_function(input_params):
        try:
            logger.info(f"执行系统反转回调，参数: {input_params}")
            from engine_core.client_devices_manager import client_device_manager

            if not hasattr(client_device_manager, 'engine_system_callback'):
                logger.warning("client_device_manager 没有 engine_system_callback 属性")
                return

            for i, callback in enumerate(client_device_manager.engine_system_callback):
                try:
                    if callback and callable(callback):
                        logger.debug(
                            f"执行回调函数 {i}: {callback.__name__ if hasattr(callback, '__name__') else 'anonymous'}")
                        result = callback(input_params)
                        logger.debug(f"回调函数 {i} 执行成功，结果: {result}")
                    else:
                        logger.warning(f"跳过无效的回调函数 {i}: {callback}")
                except Exception as e:
                    logger.error(f"执行回调函数 {i} 时出错: {e}")


        except Exception as e:
            logger.error(f"系统反转回调执行失败: {e}")

    # 使用安全的线程执行
    safe_execute_in_thread(thread_function, params)


@event_handler
def query_context_reversal_callback(params):
    """查询上下文反转回调事件处理器"""
    logger.info(f'收到查询上下文反转回调事件: {params}')

    def thread_function(input_params):
        try:
            logger.info(f'执行查询上下文反转回调，参数: {input_params}')

            context_key = input_params.get('context_key', None)
            if context_key is None:
                logger.warning("未提供 context_key 参数")
                callback_context_to_local('')
                return

            try:
                if hasattr(cloud_rpa_context, context_key):
                    obj_dict = eval(f'cloud_rpa_context.{context_key}')
                    logger.debug(f"获取到上下文对象: {obj_dict}")
                    callback_context_to_local(obj_dict)
                else:
                    logger.warning(f"cloud_rpa_context 中没有找到键: {context_key}")
                    callback_context_to_local('')
            except Exception as e:
                logger.error(f"获取上下文对象时出错: {e}")
                callback_context_to_local('')

        except Exception as e:
            logger.error(f"查询上下文反转回调执行失败: {e}")
            callback_context_to_local('')

    # 使用安全的线程执行
    safe_execute_in_thread(thread_function, params)


@event_handler
def assignment_context_reversal_callback(params):
    """分配上下文反转回调事件处理器"""
    logger.info(f'收到分配上下文反转回调事件: {params}')

    def thread_function(input_params):
        try:
            logger.info(f'执行分配上下文反转回调，参数: {input_params}')

            context_key = input_params.get('context_key', None)
            context_value = input_params.get('context_value', None)

            if context_key is None:
                logger.warning("未提供 context_key 参数")
                assignment_context_finished()
                return

            try:
                cloud_rpa_context.append_locals(context_key, context_value)
                logger.debug(f"成功分配上下文: {context_key} = {context_value}")
                assignment_context_finished()
            except Exception as e:
                logger.error(f"分配上下文时出错: {e}")
                assignment_context_finished()

        except Exception as e:
            logger.error(f"分配上下文反转回调执行失败: {e}")
            assignment_context_finished()

    # 使用安全的线程执行
    safe_execute_in_thread(thread_function, params)


def init_event_handler():
    """初始化事件处理器"""
    try:
        logger.info("初始化事件处理器...")

        # 重置用户配置
        user_auto_cfg.reset()

        # 这里可以添加其他初始化逻辑
        logger.info("事件处理器初始化完成")

    except Exception as e:
        logger.error(f"初始化事件处理器时出错: {e}")


def get_user_operation_status() -> dict:
    """获取用户操作状态信息"""
    return {
        'is_waiting': user_auto_cfg.is_waiting(),
        'has_timeout': user_auto_cfg.is_timeout_occurred(),
        'last_wait_time': user_auto_cfg._last_wait_time,
        'has_callback': user_auto_cfg.reversal_callback is not None,
        'current_param': user_auto_cfg.function_param,
        'result_received': user_auto_cfg.is_result_received()
    }


def reset_user_operation():
    """重置用户操作状态"""
    user_auto_cfg.reset()
    logger.info("用户操作状态已重置")


def force_wakeup_waiting_function():
    """强制唤醒等待中的函数（用于紧急情况）"""
    try:
        if user_auto_cfg.is_waiting():
            logger.warning("强制唤醒等待中的函数")
            user_auto_cfg.event_obj.set()
            user_auto_cfg.set_waiting(False)
            return True
        else:
            logger.info("当前没有等待中的函数")
            return False
    except Exception as e:
        logger.error(f"强制唤醒等待函数时出错: {e}")
        return False


# 导出主要函数
__all__ = [
    'wait_for_user_reversal',
    'safe_wait_for_user_reversal',
    'set_user_reversal_control_callback',
    'common_user_reversal_control',
    'common_sys_reversal_callback',
    'query_context_reversal_callback',
    'assignment_context_reversal_callback',
    'init_event_handler',
    'get_user_operation_status',
    'reset_user_operation',
    'force_wakeup_waiting_function'
]
