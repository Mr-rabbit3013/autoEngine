# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:53
# Author:秋田
# FileName:call_method_model.py
# SoftWare:PyCharm
from auto_engine_client.models.run_automator_script_model import RunAutoScriptModel


class CallAutoMethodModel(RunAutoScriptModel):
    def __init__(self):
        super().__init__()
        self.action = "callAutoMethod"


# 示例使用
if __name__ == "__main__":
    # 创建一个 CallMethodModel 实例
    call_method_model = CallAutoMethodModel()

    # 打印 action 属性
    print(f"Action: {call_method_model.action}")
