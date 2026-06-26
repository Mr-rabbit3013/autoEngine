# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:17
# Author:秋田
# FileName:robot_ready_model.py
# SoftWare:PyCharm
import json
import platform

from auto_engine_client.cloud_engine_context import CloudEngineContext
from auto_engine_client.models import BaseProtoModel
from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder


class RobotReadyModel(BaseProtoModel):
    class ReadyReplayInfo:
        def __init__(self):
            self.deviceId = ""
            self.os = ''
            self.engineDevice = ''
            self.engineSupportTypes = ''
            self.engineVersion = ""
            self.engineConnectWay = ''
            self.osVersion = ""
            self.payload = ""
            self.extra = ""

        def to_dict(self):
            """
            将 ReadyReplayInfo 对象转换为字典格式。
            """
            return {
                "deviceId": self.deviceId,
                "os": self.os,
                "engineRunDevice": self.engineDevice,
                "engineSupportTypes": self.engineSupportTypes,
                "engineVersion": self.engineVersion,
                "engineConnectWay": self.engineConnectWay,
                "osVersion": self.osVersion,
                "payload": self.payload,
                "extra": self.extra
            }

    def __init__(self):
        super().__init__()
        self.action = "envReady"
        self.data = self.ReadyReplayInfo()

    def init_model(self, context: CloudEngineContext):
        if context is None:
            return
        self.data.engineDevice = context.engine_device
        self.data.deviceId = context.device_token
        self.data.engineVersion = context.engine_version
        self.data.payload = context.task_payload
        self.data.engineSupportTypes = context.support_engine_type_list
        self.data.os = platform.system()
        self.data.osVersion = platform.platform()
        self.data.engineConnectWay = context.engine_connect_way

    def to_dict(self):
        """
        将对象转换为字典格式。
        """
        return {
            "action": self.action,
            "fromTopic": self.from_topic,
            "data": self.data.to_dict()
        }

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象序列化为 JSON 字符串。
        使用BaseProtoModel的优化to_json方法
        """
        return super().to_json(ensure_ascii=ensure_ascii, indent=indent)


# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudEngineContext 实例
    context = CloudEngineContext()

    context.device_id = "device123",
    context.engine_version = "1.0.0",
    context.task_payload = "task_payload_data"

    # 创建一个 RobotReadyModel 实例
    robot_ready_model = RobotReadyModel()

    # 初始化模型
    robot_ready_model.init_model(context)

    # 打印 data 属性
    print(f"Device ID: {robot_ready_model.data.deviceId}")
    print(f"Engine Version: {robot_ready_model.data.engineVersion}")
    print(f"Payload: {robot_ready_model.data.payload}")

    print(json.dumps(robot_ready_model, cls=CustomJSONEncoder))
