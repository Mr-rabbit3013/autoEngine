# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:08
# Author:秋田
# FileName:native_function_model.py
# SoftWare:PyCharm
from auto_engine_client.models.run_script_model import RunScriptModel


class NativeFunctionModel(RunScriptModel):
    def __init__(self):
        super().__init__()
        self.action = "invokeNativeMethod"


# 示例使用
if __name__ == "__main__":
    # 创建一个 NativeFunctionModel 实例
    native_function_model = NativeFunctionModel()

    # 打印 action 属性
    print(f"Action: {native_function_model.action}")
