# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:07
# Author:秋田
# FileName:finish_task_script.py
# SoftWare:PyCharm
from auto_engine_client.models import BaseProtoModel



class FinishTaskModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "finishScript"
        self.data = None


# 示例使用
if __name__ == "__main__":
    # 创建一个 FinishTaskModel 实例
    finish_task_model = FinishTaskModel()

    # 设置 data 属性
    finish_task_model.data = "Some task data"

    # 打印 action 和 data 属性
    print(f"Action: {finish_task_model.action}")
    print(f"Data: {finish_task_model.data}")
