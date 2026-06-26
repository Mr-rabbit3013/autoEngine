# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:46
# Author:秋田
# FileName:activity_devicesInfo_model.py
# SoftWare:PyCharm

import json
import platform

from auto_engine_client.cloud_engine_context import CloudEngineContext
from auto_engine_client.utils.devices_utils import DeviceUtils
from auto_engine_client.models import BaseProtoModel
from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder


class ActivityRobotModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "serverActivityEngine"
        self.data = self.RobotRoleInfo()

    def init(self, context):
        # 模拟 DeviceUtils 和 CloudEngineContext 的行为
        self.data.targetId = context.device_id
        self.data.role  = str(context.role)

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

    class RobotRoleInfo:
        def __init__(self):
            self.targetId = '',
            self.role = '',

        def to_dict(self):
            """
            将 RobotDeviceInfo 对象转换为字典格式。
            """
            return {
                "targetId": self.targetId,
                "role": self.role,
            }


# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudEngineContext 实例
    context = CloudEngineContext()

    # 创建一个 ActivityDevicesInfoModel 实例
    activity_devices_info = ActivityRobotModel()

    # 初始化数据
    activity_devices_info.init(context)

    # 打印数据
    print(activity_devices_info.data.__dict__)

    print(json.dumps(activity_devices_info, cls=CustomJSONEncoder))
