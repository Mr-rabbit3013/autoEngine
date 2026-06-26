# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:05
# Author:秋田
# FileName:exit_process_model.py
# SoftWare:PyCharm
from auto_engine_client.models import BaseProtoModel



class ExitProcessModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "exitProcess"


# 示例使用
if __name__ == "__main__":
    # 创建一个 ExitProcessModel 实例
    exit_process_model = ExitProcessModel()

    # 打印 action 属性
    print(f"Action: {exit_process_model.action}")
