# -*- coding:utf-8 -*-
# Time:1/24/25 AM9:49
# Author:秋田
# FileName:robot_execute_listener.py
# SoftWare:PyCharm

from abc import ABC, abstractmethod

class RobotExecuteListener(ABC):
    @abstractmethod
    def will_done_action(self, proto_json: str):
        """
        需要执行某个动作
        :param proto_json: 动作的 JSON 字符串
        """
        pass

    @abstractmethod
    def on_robot_self_check(self):
        """
        开始自检
        """
        pass

    @abstractmethod
    def on_execute_error(self, error_code: int, error_msg: str):
        """
        执行错误
        :param error_code: 错误码
        :param error_msg: 错误信息
        """
        pass
