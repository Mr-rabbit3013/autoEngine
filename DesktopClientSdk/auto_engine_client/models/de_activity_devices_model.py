# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:02
# Author:秋田
# FileName:de_activity_devices_model.py
# SoftWare:PyCharm
from auto_engine_client.cloud_engine_context import CloudEngineContext
from auto_engine_client.models import BaseProtoModel

from auto_engine_client.utils.devices_utils import DeviceUtils


class DeActivityDevicesModel(BaseProtoModel):
    class DeActivityDeviceInfo:
        def __init__(self):
            self.deviceId = None
            
        def to_dict(self):
            return {
                "deviceId": self.deviceId
            }

    def __init__(self):
        super().__init__()
        self.action = "deactivateEngine"
        self.data = None

    def init(self, context: CloudEngineContext):
        if context is None:
            self.data = self.DeActivityDeviceInfo()
            self.data.deviceId = DeviceUtils.getInstance().getmClientKey()
        else:
            self.data = self.DeActivityDeviceInfo()
            self.data.deviceId = context.device_token

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象转换为JSON字符串
        使用BaseProtoModel的优化to_json方法
        """
        return super().to_json(ensure_ascii=ensure_ascii, indent=indent)

# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudEngineContext 实例
    context = CloudEngineContext()

    # 创建一个 DeActivityDevicesModel 实例
    de_activity_devices_model = DeActivityDevicesModel()

    # 初始化模型
    de_activity_devices_model.init(context)

    # 打印 action 属性和 data 的一些属性
    print(f"Action: {de_activity_devices_model.action}")
    print(f"Device ID: {de_activity_devices_model.data.deviceId}")

    # 再次初始化模型，这次传入 None 作为上下文
    de_activity_devices_model.init(None)
    print(f"Device ID (with None context): {de_activity_devices_model.data.deviceId}")