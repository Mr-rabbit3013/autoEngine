# -*- coding:utf-8 -*-
# Time:2023/12/18 17:04
# Author:秋田
# FileName:cloud_rpa_run_context.py
# SoftWare:PyCharm
import os
import tempfile
import uuid
from loguru import logger


class BaseContext(object):
    _protected_locals = []

    _protected_params = {}

    def remove_unprotected_variable(self, key):
        """
        移除一个未受保护的变量。

        :param key: 要移除的变量名
        :return: True 如果变量被成功移除，False 如果变量不存在或受保护
        """
        if key in self._protected_params:
            return False  # 变量受保护，不能移除
        if hasattr(self, key):
            delattr(self, key)
            return True
        return False  # 变量不存在

    def clear_unprotected_variables(self):
        """
        清除所有未受保护的变量。

        :return: 被清除的变量名列表
        """
        try:
            cleared_variables = []
            for attr in list(self.__dict__.keys()):
                if attr not in self._protected_params and not attr.startswith('_'):
                    delattr(self, attr)
                    cleared_variables.append(attr)
            return cleared_variables
        except BaseException as e:
            print(e)
            return None

    def _append_locals_impl(self, key, value, is_property=False):
        if key in self._protected_params:
            raise AttributeError(f"Variable '{key}' already exists and is protected.")
        if is_property:
            # 将变量存储到受保护的字典中
            self._protected_params[key] = value
            # 动态创建只读属性
            setattr(self.__class__, key, property(lambda self, k=key: self._protected_params.get(k)))
        else:
            setattr(self, key, value)


class TaskContext(BaseContext):
    FIND_TIMEOUT = 5.0

    WAIT_TIMEOUT = 5.0

    RPC_TIMEOUT = 120.0

    INTERVAL_TIME = 5.0


class CloudRpaContextImpl(BaseContext):
    task_context: TaskContext
    _g_instance = None
    _sinks_registered = False
    _app_run_cfg = {}

    def __init__(self):
        super().__init__()
        if CloudRpaContextImpl._g_instance is None:
            CloudRpaContextImpl._g_instance = self
            self._context = {
                'run_node_tree': [],
                'run_index': 0,
                'run_index_key': 0,
                'run_status': 0,
            }
        taskId = str(uuid.uuid4()).replace("-", "")
        self._func_replay_count = 0
        self._action_func_replay_count = 0
        self._def_max_action_func_error_replay_times = 2
        self._def_max_func_error_replay_times = 2
        self._traceId = taskId
        temp_dir = tempfile.gettempdir()

        # mqtt 日志
        comm_path = os.path.join(temp_dir, 'logs', 'connect_client.log')
        comm_error_log_path = os.path.join(temp_dir, 'logs', 'connect_client_error.log')
        log_path = os.path.join(temp_dir, 'logs', 'client.log')
        error_log_path = os.path.join(temp_dir, 'logs', 'client_error.log')

        # 仅在首次构造单例时注册 sink，避免 destroy → re-init 场景重复 add 同一文件 sink 导致 Windows rotation 时句柄占用冲突
        if not CloudRpaContextImpl._sinks_registered:
            logger.add(comm_path, rotation='00:00', retention='7 days', enqueue=True, backtrace=True, diagnose=True, filter=lambda r: r['extra'].get('name') == 'logger_comm')
            logger.add(comm_error_log_path, level='ERROR', rotation='00:00', retention='7 days', enqueue=True, backtrace=True, diagnose=True, filter=lambda r: r['extra'].get('name') == 'logger_comm')
            logger.add(log_path, rotation='00:00', retention='7 days', enqueue=True, backtrace=True, diagnose=True, filter=lambda r: r['extra'].get('name') == 'logger_app')
            logger.add(error_log_path, level='ERROR', rotation='00:00', retention='7 days', enqueue=True, backtrace=True, diagnose=True, filter=lambda r: r['extra'].get('name') == 'logger_app')
            CloudRpaContextImpl._sinks_registered = True

        logger_comm = logger.bind(name='logger_comm', pid=os.getpid(), traceId=self._traceId)
        self._logger_comm = logger_comm

        logger_app = logger.bind(name='logger_app', pid=os.getpid(), traceId=self._traceId)

        self._is_running = False
        self._exit = False
        self._current_robot_driver_adapter = None
        self._current_user_driver_adapter = None
        self._logger = logger_app
        self._app_run_cfg = {}
        self._comm_client = None
        self._task_context = TaskContext()

        self._protected_locals = [
            '_context', '_func_replay_count', '_action_func_replay_count',
            '_def_max_action_func_error_replay_times', '_def_max_func_error_replay_times',
            '_traceId', '_logger_comm', '_is_running', '_exit',
            '_current_robot_driver_adapter', '_current_user_driver_adapter',
            '_logger', '_app_run_cfg', '_protected_locals', '_comm_client',
            '_task_context'
        ]

    @property
    def context(self):
        return self._context

    @context.setter
    def context(self, value):
        self._context = value

    @property
    def func_replay_count(self):
        return self._func_replay_count

    @func_replay_count.setter
    def func_replay_count(self, value):
        self._func_replay_count = value

    @property
    def action_func_replay_count(self):
        return self._action_func_replay_count

    @action_func_replay_count.setter
    def action_func_replay_count(self, value):
        self._action_func_replay_count = value

    @property
    def def_max_action_func_error_replay_times(self):
        return self._def_max_action_func_error_replay_times

    @def_max_action_func_error_replay_times.setter
    def def_max_action_func_error_replay_times(self, value):
        self._def_max_action_func_error_replay_times = value

    @property
    def def_max_func_error_replay_times(self):
        return self._def_max_func_error_replay_times

    @def_max_func_error_replay_times.setter
    def def_max_func_error_replay_times(self, value):
        self._def_max_func_error_replay_times = value

    @property
    def traceId(self):
        return self._traceId

    @traceId.setter
    def traceId(self, value):
        self._traceId = value

    @property
    def logger_comm(self):
        return self._logger_comm

    @logger_comm.setter
    def logger_comm(self, value):
        self._logger_comm = value

    @property
    def is_running(self):
        return self._is_running

    @is_running.setter
    def is_running(self, value):
        self._is_running = value

    @property
    def exit(self):
        return self._exit

    @exit.setter
    def exit(self, value):
        self._exit = value

    @property
    def current_robot_driver_adapter(self):
        return self._current_robot_driver_adapter

    @current_robot_driver_adapter.setter
    def current_robot_driver_adapter(self, value):
        self._current_robot_driver_adapter = value

    @property
    def current_user_driver_adapter(self):
        return self._current_user_driver_adapter

    @current_user_driver_adapter.setter
    def current_user_driver_adapter(self, value):
        self._current_user_driver_adapter = value

    @property
    def logger(self):
        return self._logger

    @logger.setter
    def logger(self, value):
        self._logger = value

    @property
    def app_run_cfg(self):
        return self._app_run_cfg

    @app_run_cfg.setter
    def app_run_cfg(self, value):
        self._app_run_cfg = value

    @property
    def comm_client(self):
        return self._comm_client

    @comm_client.setter
    def comm_client(self, value):
        self._comm_client = value

    @property
    def task_context(self):
        return self._task_context

    @task_context.setter
    def task_context(self, value):
        self._task_context = value

    @staticmethod
    def get_instance():
        if CloudRpaContextImpl._g_instance is None:
            CloudRpaContextImpl._g_instance = CloudRpaContextImpl()
        return CloudRpaContextImpl._g_instance

    @staticmethod
    def _set_app_cfg_impl(result):
        CloudRpaContextImpl.get_instance().app_run_cfg = result

    @staticmethod
    def _get_app_cfg_impl():
        return CloudRpaContextImpl.get_instance().app_run_cfg

    def remove_protection(self, key):
        """
        解除变量的保护，允许修改或删除。

        :param key: 要解除保护的变量名
        :return: 如果成功解除保护则返回 True，否则返回 False
        """
        if key in self._protected_params:
            # 从受保护字典中移除变量
            value = self._protected_params.pop(key)

            # 删除只读属性
            if hasattr(self.__class__, key):
                delattr(self.__class__, key)

            # 将变量设置为普通实例属性
            setattr(self, key, value)

            print(f"变量 '{key}' 的保护已解除。")
            return True
        else:
            print(f"变量 '{key}' 不在受保护列表中。")
            return False

    def reapply_protection(self, key):
        """
        重新对变量应用保护，将其转换为只读属性。

        :param key: 要重新保护的变量名
        :return: 如果成功应用保护则返回 True，否则返回 False
        """
        if hasattr(self, key) and key not in self._protected_params:
            value = getattr(self, key)

            # 从实例属性中删除该变量
            delattr(self, key)

            # 将变量添加到受保护字典中
            self._protected_params[key] = value

            # 创建只读属性
            setattr(self.__class__, key, property(lambda self, k=key: self._protected_params.get(k)))

            print(f"变量 '{key}' 已重新受到保护。")
            return True
        else:
            print(f"无法保护变量 '{key}'。它可能不存在或已经受保护。")
            return False

    @staticmethod
    def get_action_replay_count():
        return CloudRpaContextImpl.get_instance().action_func_replay_count

    @staticmethod
    def reset_action_replay_count():
        CloudRpaContextImpl.get_instance().action_func_replay_count = 0

    @staticmethod
    def add_action_replay_count():
        CloudRpaContextImpl.get_instance().action_func_replay_count = CloudRpaContextImpl.get_instance().action_func_replay_count + 1

    @staticmethod
    def is_action_replay_count_will_over():
        if CloudRpaContextImpl.get_instance().action_func_replay_count > CloudRpaContextImpl.get_instance().def_max_action_func_error_replay_times:
            return True
        else:
            return False


if __name__ == '__main__':
    CloudRpaContextImpl()
