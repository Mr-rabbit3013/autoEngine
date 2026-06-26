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


class ActivityDevicesInfoModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "activateEngine"
        self.data = self.RobotDeviceInfo()

    def init(self, context):
        # 模拟 DeviceUtils 和 CloudEngineContext 的行为
        device_info = DeviceUtils.getInstance()
        self.data.deviceId = context.device_id
        self.data.screenHeight = str(device_info.get_screen_height())
        self.data.screenWidth = str(device_info.get_screen_width())
        self.data.deviceToken = device_info.get_m_did()
        self.data.imei = device_info.get_imei()
        self.data.imsi = device_info.get_imsi()
        self.data.netType = device_info.get_m_mobile_brand()
        self.data.osType = platform.system()
        self.data.deviceType = platform.version()
        self.data.osVersion = device_info.get_os_version()
        self.data.ipAddr = "192.168.0.1"  # device_info.getNetIp()
        self.data.runMode = context.run_mode  # 假设这是运行模式
        self.data.scriptField = ""

    def to_dict(self):
        """
        将对象转换为字典格式。
        """
        return {
            "action": self.action,
            "fromTopic": self.from_topic,
            "data": self.data.to_dict()
        }

    def to_json(self):
        """
        将对象序列化为 JSON 字符串。
        """
        return json.dumps(self, default=self._custom_serializer, indent=4)

    def _custom_serializer(self, obj):
        """
        自定义序列化函数。
        """
        if isinstance(obj, (ActivityDevicesInfoModel, self.RobotDeviceInfo)):
            return obj.to_dict()
        raise TypeError(f"Object of type {obj.__class__.__name__} is not JSON serializable")

    class RobotDeviceInfo:
        def __init__(self):
            self.deviceId = ""
            self.deviceToken = ""
            self.screenWidth = ""
            self.screenHeight = ""
            self.deviceType = ""
            self.imei = ""
            self.imsi = ""
            self.netType = ""
            self.osType = ""
            self.osVersion = ""
            self.ipAddr = ""
            self.runMode = ""
            self.scriptField = ""

        def to_dict(self):
            """
            将 RobotDeviceInfo 对象转换为字典格式。
            """
            return {
                "deviceId": self.deviceId,
                "deviceToken": self.deviceToken,
                "screenWidth": self.screenWidth,
                "screenHeight": self.screenHeight,
                "deviceType": self.deviceType,
                "imei": self.imei,
                "imsi": self.imsi,
                "netType": self.netType,
                "osType": self.osType,
                "osVersion": self.osVersion,
                "ipAddr": self.ipAddr,
                "runMode": self.runMode,
                "scriptField": self.scriptField
            }


# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudEngineContext 实例
    context = CloudEngineContext()

    # 创建一个 ActivityDevicesInfoModel 实例
    activity_devices_info = ActivityDevicesInfoModel()

    # 初始化数据
    activity_devices_info.init(context)

    # 打印数据
    print(activity_devices_info.data.__dict__)

    print(json.dumps(activity_devices_info, cls=CustomJSONEncoder))
