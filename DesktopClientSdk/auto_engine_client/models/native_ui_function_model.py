# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:10
# Author:秋田
# FileName:native_ui_function_model.py
# SoftWare:PyCharm
from auto_engine_client.models import BaseProtoModel



class NativeUiFunctionModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "invokeUINativeMethod"


# 示例使用
if __name__ == "__main__":
    # 创建一个 NativeUiFunctionModel 实例
    native_ui_function_model = NativeUiFunctionModel()

    # 打印 action 属性
    print(f"Action: {native_ui_function_model.action}")

    print('json :' + native_ui_function_model.to_json())
