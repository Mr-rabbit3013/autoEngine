# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:22
# Author:秋田
# FileName:base_engine_client.py
# SoftWare:PyCharm
import uuid

from auto_engine_client.communications.base_comm_adapter import CommunicationConfig


class BaseEngineClient(object):

    def __init__(self, config: CommunicationConfig):
        self.cloud_engine_context = None
        self.engine_config = config
        self.client_id = config.client_id
        self.topic = config.topic
        self.push_topic = config.push_topic
        self.server_trace_id = config.service_trace_id
        self.trace_id = str(uuid.uuid4()).replace('-','')
        self.callback = None

    def set_engine_status_listener(self, callback):
        '''
        设置引擎的返回状态回调
        :param callback:
        :return:
        '''
        self.callback = callback

    def init_client(self):
        '''
        初始化客户端
        :return:
        '''
        pass

    def send_command_to_service(self, base_proto):
        '''
        发送 cmd 到云端
        :param base_proto:
        :return:
        '''
        pass

    def send_file_to_service(self, file_name, file_path):
        '''
        发送 文件到云端
        :param file_name:
        :param file_path:
        :return:
        '''
        pass

    def destroy(self):
        '''
        销毁客户端对象
        :return:
        '''
        pass

    def message_arrived(self, topic, message):
        '''
        收到消息
        :param topic:
        :param message:
        :return:
        '''
        pass

    """定义通信监听器的接口（与传输层无关）。"""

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

    def delivery_complete(self, token) -> None:
        """
        消息传递完成时的回调。

        :param token: 传递令牌。
        """
        pass

