# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:15
# Author:秋田
# FileName:robot_client_model.py
# SoftWare:PyCharm
import json
import pickle

from auto_engine_client.models import BaseProtoModel


class ClientInfo:
    def __init__(self, server_uri="", client_id="", instance_id="", client_topic="", server_device_id="",
                 server_topic=""):
        self.serverUri = server_uri
        self.clientId = client_id
        self.instanceId = instance_id
        self.clientTopic = client_topic
        self.serverDeviceId = server_device_id
        self.serverTopic = server_topic

    def to_dict(self):
        return {
            "serverUri": self.serverUri,
            "clientId": self.clientId,
            "instanceId": self.instanceId,
            "clientTopic": self.clientTopic,
            "serverDeviceId": self.serverDeviceId,
            "serverTopic": self.serverTopic
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            server_uri=data.get("serverUri", ""),
            client_id=data.get("clientId", ""),
            instance_id=data.get("instanceId", ""),
            client_topic=data.get("clientTopic", ""),
            server_device_id=data.get("serverDeviceId", ""),
            server_topic=data.get("serverTopic", "")
        )

    def to_bytes(self):
        return pickle.dumps(self)

    @staticmethod
    def from_bytes(data):
        return pickle.loads(data)


class RobotClientModel(BaseProtoModel):
    def __init__(self, data=None):
        super().__init__()
        self.data = data if data is not None else ClientInfo()

    def to_dict(self):
        return {
            "fromTopic": self.from_topic,
            "data": self.data.to_dict()
        }

    @classmethod
    def from_dict(cls, data):
        client_info = ClientInfo.from_dict(data.get("data", {}))
        return cls(data=client_info)

    def to_bytes(self):
        return pickle.dumps(self)

    @staticmethod
    def from_bytes(data):
        return pickle.loads(data)

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象转换为JSON字符串
        使用BaseProtoModel的优化to_json方法
        """
        return super().to_json(ensure_ascii=ensure_ascii, indent=indent)

    @classmethod
    def from_json(cls, json_str):
        data = json.loads(json_str)
        return cls.from_dict(data)


# 示例使用
if __name__ == "__main__":
    # 创建一个 ClientInfo 实例
    client_info = ClientInfo(
        server_uri="ws://example.com",
        client_id="client123",
        instance_id="instance456",
        client_topic="topic789",
        server_device_id="device101",
        server_topic="topic112"
    )

    # 创建一个 RobotClientModel 实例
    robot_client_model = RobotClientModel(data=client_info)

    # 序列化
    serialized_data = robot_client_model.to_bytes()

    # 反序列化
    deserialized_robot_client_model = RobotClientModel.from_bytes(serialized_data)

    # 打印反序列化后的数据
    print(f"Server URI: {deserialized_robot_client_model.data.serverUri}")
    print(f"Client ID: {deserialized_robot_client_model.data.clientId}")
    print(f"Instance ID: {deserialized_robot_client_model.data.instanceId}")
    print(f"Client Topic: {deserialized_robot_client_model.data.clientTopic}")
    print(f"Server Device ID: {deserialized_robot_client_model.data.serverDeviceId}")
    print(f"Server Topic: {deserialized_robot_client_model.data.serverTopic}")

    # 从 JSON 字符串创建 RobotClientModel 实例
    json_str = json.dumps(robot_client_model.to_dict())
    robot_client_model_from_json = RobotClientModel.from_json(json_str)

    # 打印从 JSON 字符串创建的对象
    print(f"Server URI (from JSON): {robot_client_model_from_json.data.serverUri}")
    print(f"Client ID (from JSON): {robot_client_model_from_json.data.clientId}")
    print(f"Instance ID (from JSON): {robot_client_model_from_json.data.instanceId}")
    print(f"Client Topic (from JSON): {robot_client_model_from_json.data.clientTopic}")
    print(f"Server Device ID (from JSON): {robot_client_model_from_json.data.serverDeviceId}")
    print(f"Server Topic (from JSON): {robot_client_model_from_json.data.serverTopic}")
