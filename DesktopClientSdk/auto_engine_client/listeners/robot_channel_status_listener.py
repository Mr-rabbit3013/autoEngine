# -*- coding:utf-8 -*-
# Time:1/24/25 AM9:39
# Author:秋田
# FileName:robot_channel_status_listener.py
# SoftWare:PyCharm
from abc import abstractmethod

from auto_engine_client.cloud_engine_context import CloudEngineContext


class RobotConnectionStatusListener(object):
    @abstractmethod
    def connect(self, context: CloudEngineContext):
        """
        链接状态变化，与Cloud RPA运行时
        :param context: CloudRpaContext 对象
        """
        pass

    @abstractmethod
    def disconnected(self):
        """
        与服务断开连接，长连接
        """
        pass

    @abstractmethod
    def connect_failed(self, exception: str):
        """
        连接失败
        :param exception: 异常信息
        """
        pass
