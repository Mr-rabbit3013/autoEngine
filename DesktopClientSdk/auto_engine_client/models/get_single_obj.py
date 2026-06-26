# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:12
# Author:秋田
# FileName:get_single_obj.py
# SoftWare:PyCharm
from auto_engine_client.models import BaseProtoModel



class GetSingleObj(BaseProtoModel):
    def __init__(self, method: str = None, class_name: str = None):
        super().__init__()
        self.method = method
        self.className = class_name


# 示例使用
if __name__ == "__main__":
    # 创建一个 GetSingleObj 实例
    get_single_obj = GetSingleObj(method="someMethod", class_name="SomeClass")

    # 打印 method 和 className 属性
    print(f"Method: {get_single_obj.method}")
    print(f"Class Name: {get_single_obj.className}")
    print(get_single_obj.to_json())
