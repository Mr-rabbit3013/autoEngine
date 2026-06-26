# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:22
# Author:秋田
# FileName:cloud_engine_server_client.py
# SoftWare:PyCharm
from threading import Lock

from auto_engine_client.clients.base_engine_client import BaseEngineClient
from auto_engine_client.clients.callback.channel_health_listener import ChannelHealthListener
from auto_engine_client.clients.callback.client_callback import ClientCallback
from auto_engine_client.cloud_engine_config import CloudEngineConfig
from auto_engine_client.cloud_engine_context import logger
from auto_engine_client.communications.base_comm_adapter import CommunicationConfig
from auto_engine_client.communications.websocket_comm_adapter import WebSocketCommunicationAdapter
from auto_engine_client.communications.observables.comm_observatble import CommunicationListener
from auto_engine_client.models import BaseProtoModel

from auto_engine_client.models.robot_client_model import RobotClientModel
from auto_engine_client.models.upload_proto_model import UploadProtoModel
from auto_engine_client.runtime.limited_size_dict import LimitedSizeDict


class CloudEngineServerClientListener(CommunicationListener):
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
        logger.info('connect_complete')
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


MSG_INIT_CLOUD_ENGINE = "initConfig"
MSG_CHECK_HEALTH = "checkHealthMsg"
MSG_EXIT_PROCESS = "exitProcess"


class WebSocketCloudEngineServiceClient(BaseEngineClient):
    """
    使用 WebSocket 通道的 Engine Service 端实现。
    """

    client_comm = None

    def __init__(self, config: CommunicationConfig):
        super().__init__(config)
        self.ws_client = None
        self.topic = config.topic
        self.push_topic = config.push_topic
        self.client_comm_callback = None
        self.health_listener: ChannelHealthListener = None
        self.callback: ClientCallback = None
        self.function_invokers = []
        self.limited_size_dict = LimitedSizeDict(maxlen=1000)

        self.lock = Lock()

    def init_client(self):
        # WebSocket 服务端适配器：启动服务并注册监听
        # 幂等保护：若已有旧 listener（destroy → re-init 场景），先 unregister 防止叠加
        if self.client_comm_callback is not None:
            try:
                WebSocketCommunicationAdapter.get_instance().unregister_listener(self.client_comm_callback)
                logger.debug("init_client: 旧 listener 已清理")
            except Exception as e:
                logger.warning("init_client: 清理旧 listener 异常: %s", e)
            self.client_comm_callback = None
        cloud_engine_server_listener = CloudEngineServerClientListener(self.topic, self)
        WebSocketCommunicationAdapter.get_instance().register_listener(cloud_engine_server_listener)
        self.client_comm_callback = cloud_engine_server_listener
        WebSocketCommunicationAdapter.create_server(self.engine_config)

        server_uri = getattr(
            getattr(self.engine_config, "engine_config", None),
            "server_uri",
            None,
        ) or "ws://0.0.0.0:8765"
        logger.info("[WebSocket] 服务端已启动，监听地址: %s", server_uri)

    def send_command_to_service(self, base_proto: BaseProtoModel):
        if base_proto is None:
            return
        base_proto.serverTraceId = self.server_trace_id
        WebSocketCommunicationAdapter.get_instance().publish_message(
            self.topic,
            self.push_topic,
            base_proto,
        )

    def send_file_to_service(self, file_name, file_path):
        WebSocketCommunicationAdapter.get_instance().send_file_to_service(file_name, file_path)

    def destroy(self):
        logger.info("websocket cloud engine server client destroy")
        self.limited_size_dict.clear()
        self.callback = None
        WebSocketCommunicationAdapter.get_instance().unregister_listener(self.client_comm_callback)

    def connect_complete(self, reconnect: bool, server_uri: str) -> None:
        if self.callback:
            self.callback.connect(self.cloud_engine_context)

    def connection_lost(self, cause: Exception) -> None:
        if self.callback:
            self.callback.disconnected()

    def connect_failed(self, exception: Exception) -> None:
        if self.callback:
            self.callback.connect_failed(exception)

    def set_health_listener(self, listener):
        self.health_listener = listener

    def set_channel_callback(self, callback):
        self.client_comm_callback = callback

    def set_function_ext_invoker(self, function_invoker_cls_list):
        self.function_invokers = function_invoker_cls_list

    def message_arrived(self, topic, message):
        """
        WebSocket 版本的消息处理：payload 可能是 str，需做兼容。
        """
        body_raw = message.payload
        if isinstance(body_raw, bytes):
            body = body_raw.decode("utf-8")
        else:
            body = str(body_raw)

        topic = message.topic
        logger.debug(f"WebSocket messageArrived topic: {topic} message: {body}")
        try:
            model = BaseProtoModel.from_json(body)
            action_key = model.actionId
            with self.lock:
                if not action_key:
                    action_key = str(model.timestamp)
                if action_key in self.limited_size_dict.keys():
                    return
                self.limited_size_dict.update({action_key: message})
            model.traceId = self.trace_id
            if model.action == MSG_INIT_CLOUD_ENGINE:
                robot_client = RobotClientModel.from_json(body)
                self.callback.register_cloud_rpa_complete(robot_client)
            elif model.action == MSG_CHECK_HEALTH:
                if self.health_listener:
                    self.health_listener.on_channel_heartbeat_rec(model.to_json())
            elif model.action == MSG_EXIT_PROCESS:
                upload_proto_model = UploadProtoModel()
                upload_proto_model.actionId = action_key
                self.send_command_to_service(upload_proto_model)
                if self.callback:
                    self.callback.on_cloud_process_destroy()
        except Exception as e:
            logger.error(f"Error processing websocket message: {e}")
