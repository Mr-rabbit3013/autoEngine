# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:54
# Author:秋田
# FileName:cloud_check_health_model.py
# SoftWare:PyCharm
from auto_engine_client.models import BaseProtoModel

from auto_engine_client.models.robot_check_health_model import RobotCheckHealthModel


class CloudCheckHealthModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "checkHealth"
        self.data = RobotCheckHealthModel.RobotCheckData()


# 示例使用
if __name__ == "__main__":
    # 创建一个 CloudCheckHealthModel 实例
    cloud_check_health_model = CloudCheckHealthModel()

    # 打印 action 属性和 data 的一些属性
    print(f"Action: {cloud_check_health_model.action}")
    print(f"Data (some_attribute): {cloud_check_health_model.data.__dict__}")
