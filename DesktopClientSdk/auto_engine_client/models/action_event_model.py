# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:16
# Author:秋田
# FileName:action_event_model.py
# SoftWare:PyCharm
import json

from auto_engine_client.models import BaseProtoModel


class ActionEventModel(BaseProtoModel):
    def __init__(self):
        super().__init__()
        self.action = "eventAction"
        self.data = self.ActionMethod()

    def to_dict(self):
        """
        将对象转换为字典格式。
        """
        return {
            "action": self.action,
            "actionId": self.actionId,
            "fromTopic": self.from_topic,
            "data": self.data.to_dict()
        }

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象序列化为 JSON 字符串。
        继承并使用BaseProtoModel的优化to_json方法
        """
        return super().to_json(ensure_ascii=ensure_ascii, indent=indent)

    class ActionMethod:
        def __init__(self):
            self.methodName = ""
            self.params = ""

        def to_dict(self):
            """
            将 ActionMethod 对象转换为字典格式。
            """
            return {
                "methodName": self.methodName,
                "params": self.params
            }


# 示例使用
if __name__ == "__main__":
    # 创建一个 ActionEventModel 实例
    action_event = ActionEventModel()
    print(f"Action Event Model: {action_event.__dict__}")

    action_event.actionId = '1245'
    # 设置 ActionMethod 的属性
    action_event.data.methodName = "exampleMethod"
    action_event.data.params = "exampleParams"

    # 打印 JSON 格式的字符串
    print(action_event.to_json())
