# -*- coding:utf-8 -*-
# Time:6/12/25 PM7:54
# Author:秋田
# FileName:__init__.py
# SoftWare:PyCharm
# -*- coding:utf-8 -*-
# Time:3/25/25 AM10:08
# Author:秋田
# @File: __init__.py# SoftWare:PyCharm
import sys
from abc import ABC, abstractmethod
from typing import Dict
from threading import RLock

from engine_core.logger import logger


class DriverListener(ABC):
    """通信驱动监听器抽象基类，定义标准回调接口（与具体协议无关）。"""

    def __init__(self, driver, driver_name, driver_topic, driver_role):
        from engine_core.engine_impl.engine_client_adapter import DriverAdapter
        self.driver: DriverAdapter = driver
        self.name = driver_name
        self.topic = driver_topic.split('@@@')[-1]
        self.role = driver_role

    @abstractmethod
    def connect_complete(self, is_reconnect: bool) -> None:
        """连接/重连完成回调

        Args:
            is_reconnect: 是否为重新连接
        """
        pass

    @abstractmethod
    def connection_lost(self, cause: Exception) -> None:
        """连接异常断开回调

        Args:
            cause: 断开原因异常对象
        """
        pass

    @abstractmethod
    def connect_failed(self, exception: Exception) -> None:
        """连接失败回调

        Args:
            exception: 连接失败异常
        """
        pass

    @abstractmethod
    def driver_ready(self, driver, payload: dict) -> None:
        """收到指定主题消息的回调

        Args:
            payload: 消息内容
        """
        pass

    @abstractmethod
    def get_current_topic(self) -> str:
        """获取当前订阅的主题

        Returns:
            当前订阅的主题名称
        """
        return ""

    @abstractmethod
    def get_current_roles(self) -> str:
        """获取当前订阅的主题

        Returns:
            当前订阅的主题名称
        """
        return ""

    @abstractmethod
    def notify_message_to_topic(self, from_topic, payload):
        pass


class MessageSubjectManager:
    """主题观察者管理器，实现线程安全的观察者模式<sup>2</sup><sup>8</sup>"""

    def __init__(self):
        self._observers: Dict[str, DriverListener] = {}
        self._lock = RLock()  # 可重入锁应对嵌套调用

    def attach(self, observer: DriverListener) -> None:
        """注册观察者

        Args:
            observer: 需注册的监听器实例
        """
        with self._lock:
            if observer not in self._observers:
                self._observers.update({observer.name: observer})

    def detach(self, observer: DriverListener) -> None:
        """注销观察者

        Args:
            observer: 需注销的监听器实例
        """
        with self._lock:
            try:
                self._observers.pop(observer.name)
            except ValueError:
                pass
            if len(self._observers) == 0:
                logger.info('[deactivateEngine],clientId={}', observer.name)
                from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context

                cloud_rpa_context.get_payload().exit = True
                sys.exit(0)

    def notify_connect_complete(self, is_reconnect: bool) -> None:
        """通知所有观察者连接完成"""
        with self._lock:
            for observer in self._observers.values():
                observer.connect_complete(is_reconnect)

    def notify_connection_lost(self, cause: Exception) -> None:
        """通知所有观察者连接丢失"""
        with self._lock:
            for observer in self._observers.values():
                observer.connection_lost(cause)

    def notify_connect_failed(self, exception: Exception) -> None:
        """通知所有观察者连接失败"""
        with self._lock:
            for observer in self._observers.values():
                observer.connect_failed(exception)

    def notify_driver_ready(self, driver, topic: str, message: str) -> None:
        """通知匹配主题的观察者消息到达"""
        with self._lock:
            matched_observers = [
                obs for obs in self._observers.values()
                if obs.get_current_topic() == topic
            ]
            for observer in matched_observers:
                observer.driver_ready(driver, message)

    def notify_message_to_topic(self, from_topic: str, to_topic: str, message: dict) -> None:
        """通知匹配主题的观察者消息到达"""
        matched_observers = [
            obs for obs in self._observers.values()
            if obs.get_current_topic() in from_topic
        ]
        for observer in matched_observers:
            observer.notify_message_to_topic(from_topic, message)

    def notify_message_to_user(self, role: str = '', from_topic: str = '', to_topic: str = '',
                               message: dict = None) -> None:
        """通知匹配主题的观察者消息到达"""
        matched_observers = [
            obs for obs in self._observers.values()
            if obs.get_current_roles() == role
        ]
        for observer in matched_observers:
            observer.notify_message_to_topic(from_topic, message)

    def call_event_handler(self, method_name, parameters):
        pass


driver_subject_manager = MessageSubjectManager()
