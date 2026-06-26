# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:55
# Author:秋田
# FileName:robot_check_health_model.py
# SoftWare:PyCharm
import time
from datetime import datetime
import json

from auto_engine_client.models import BaseProtoModel


class RobotCheckHealthModel(BaseProtoModel):
    class RobotCheckData:
        def __init__(self, timestamp=None, formatted_time=None):
            if timestamp is None:
                self.timestamp = int(time.time() * 1000)  # 获取当前时间戳（毫秒）
            else:
                self.timestamp = timestamp
            if formatted_time is None:
                self.formattedTime = datetime.now().strftime('%c')  # 获取当前格式化时间
            else:
                self.formattedTime = formatted_time

        def to_dict(self):
            return {
                "timestamp": self.timestamp,
                "formatted_time": self.formattedTime
            }

        @classmethod
        def from_dict(cls, data):
            return cls(
                timestamp=data.get("timestamp"),
                formatted_time=data.get("formatted_time")
            )

    def __init__(self):
        super().__init__()
        self.action = "checkHealth"
        self.data = self.RobotCheckData()

    def to_dict(self):
        # 直接构建字典，避免递归调用
        data = {
            "action": self.action,
            "actionId": self.actionId,
            "fromTopic": self.from_topic,
            "timestamp": self.timestamp,
            "formattedTime": self.formattedTime,
            "traceId": self.traceId,
            "serverTraceId": self.serverTraceId,
            "data": self.data.to_dict()
        }
        return data

    @classmethod
    def from_dict(cls, data):
        check_data = cls.RobotCheckData.from_dict(data.get("data", {}))
        instance = cls()
        instance.data = check_data
        return instance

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
    # 创建一个 RobotCheckHealthModel 实例
    robot_check_health_model = RobotCheckHealthModel()

    # 打印 action 属性和 data 的一些属性
    print(f"Action: {robot_check_health_model.action}")
    print(f"Timestamp: {robot_check_health_model.data.timestamp}")
    print(f"Formatted Time: {robot_check_health_model.data.formattedTime}")

    # 将实例转换为 JSON 字符串
    json_str = robot_check_health_model.to_json()
    print(f"JSON String: {json_str}")

    # 从 JSON 字符串创建一个新的 RobotCheckHealthModel 实例
    new_robot_check_health_model = RobotCheckHealthModel.from_json(json_str)

    # 打印新实例的属性
    print(f"New Action: {new_robot_check_health_model.action}")
    print(f"New Timestamp: {new_robot_check_health_model.data.timestamp}")
    print(f"New Formatted Time: {new_robot_check_health_model.data.formattedTime}")
