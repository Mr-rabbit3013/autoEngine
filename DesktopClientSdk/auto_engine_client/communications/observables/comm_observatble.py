# -*- coding:utf-8 -*-
# Time:1/22/25 PM2:50
# Author:秋田
# FileName:comm_observatble.py
# SoftWare:PyCharm


from typing import List
from threading import Lock


class CommunicationListener:
    """
    定义通信监听器的接口（与传输层无关）。
    """

    def connect_complete(self, reconnect: bool, server_uri: str) -> None:
        """
        连接完成时的回调。

        :param reconnect: 是否重新连接。
        :param server_uri: 服务器 URI。
        """
        pass

    def connection_lost(self, cause: Exception) -> None:
        """
        连接丢失时的回调。

        :param cause: 连接丢失的原因。
        """
        pass

    def connect_failed(self, exception: Exception) -> None:
        """
        连接失败时的回调。

        :param exception: 连接失败的异常。
        """
        pass

    def message_arrived(self, topic, message) -> None:
        """
        收到消息时的回调。

        :param topic: 消息的主题。
        :param message: 消息内容。
        """
        pass

    def delivery_complete(self, token) -> None:
        """
        消息传递完成时的回调。

        :param token: 传递令牌。
        """
        pass

    def get_current_topic(self) -> str:
        """
        获取当前订阅的主题。

        :return: 当前订阅的主题。
        """
        return ""


class ExtendedObservable:
    """
    实现通信回调扩展，并通知所有注册的监听器。
    """

    def __init__(self):
        self._observers: List[CommunicationListener] = []
        self._lock = Lock()  # 用于线程安全的锁

    def add_observer(self, observer: CommunicationListener) -> None:
        """
        添加观察者。

        :param observer: 要添加的观察者。
        """
        with self._lock:
            if observer not in self._observers:
                self._observers.append(observer)

    def remove_observer(self, observer: CommunicationListener) -> None:
        """
        移除观察者。

        :param observer: 要移除的观察者。
        """
        if observer in self._observers:
            self._observers.remove(observer)

    def connect_complete(self, reconnect: bool = False, server_uri: str = '') -> None:
        """
        连接完成时的回调。

        :param reconnect: 是否重新连接。
        :param server_uri: 服务器 URI。
        """
        import logging
        _logger = logging.getLogger(__name__)
        with self._lock:
            _logger.info("ExtendedObservable.connect_complete: observers count=%d", len(self._observers))
            for observer in self._observers:
                observer.connect_complete(reconnect, server_uri)

    def connection_lost(self, cause: Exception = None) -> None:
        """
        连接丢失时的回调。

        :param cause: 连接丢失的原因。
        """
        with self._lock:
            for observer in self._observers:
                observer.connection_lost(cause)

    def connect_failed(self, exception: Exception = None) -> None:
        """
        连接失败时的回调。

        :param exception: 连接失败的异常。
        """
        with self._lock:
            for observer in self._observers:
                observer.connect_failed(exception)

    def message_arrived(self, topic, message) -> None:
        """
        收到消息时的回调。

        :param topic: 消息的主题。
        :param message: 消息内容。
        """
        with self._lock:
            for observer in self._observers:
                if topic.startswith(observer.get_current_topic()):
                    observer.message_arrived(topic, message)

    def delivery_complete(self, token) -> None:
        """
        消息传递完成时的回调。

        :param token: 传递令牌。
        """
        with self._lock:
            for observer in self._observers:
                observer.delivery_complete(token)
