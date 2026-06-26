# -*- coding:utf-8 -*-
# Time:1/20/25 PM2:28
# Author:秋田
# FileName:base_comm_adapter.py
# SoftWare:PyCharm
class CommunicationConfig:

    def __init__(self):
        self.client_id = ""
        self.topic = ""
        self.push_topic = ""
        self.trace_id = ""
        self.service_trace_id = ""
        self.engine_config = None


class BaseCommAdapter(object):

    def __init__(self):
        pass

    def connect_complete(self, reconnect, serverURI):
        pass

    def connection_lost(self):
        pass

    def message_arrived(self, topic, message):
        pass

    def delivery_complete(self, token):
        pass

    def connect_failed(self, failedReason):
        pass

    def send_file_to_service(self, file_name, bytes_data):
        pass

    def rev_file_from_servers(self, file_name):
        pass

    def publish_message(self, client_id, proto_model):
        pass

    def remove_subscribe_to_topic(self, topic):
        pass

    def add_subscribe_to_topic(self, topic):
        pass

    def init(self, comm_config: CommunicationConfig):
        pass
