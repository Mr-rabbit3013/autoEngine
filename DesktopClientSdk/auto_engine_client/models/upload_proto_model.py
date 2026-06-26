# -*- coding:utf-8 -*-
# Time:1/20/25 PM4:24
# Author:秋田
# FileName:upload_proto_model.py
# SoftWare:PyCharm

import json
from auto_engine_client.models import BaseProtoModel
from engine_bridge.cloud_bridge import NormalResponse


class UploadProtoModel(BaseProtoModel):
    class ResponseData:
        def __init__(self):
            self.response = NormalResponse()

        def to_dict(self):
            return {
                "response": self.response.to_dict()
            }

        @classmethod
        def from_dict(cls, data):
            instance = cls()
            instance.response = NormalResponse.from_dict(data.get("response", {}))
            return instance

    def __init__(self):
        super().__init__()
        self.action = "uploadActionData"
        self.data = self.ResponseData()

    def to_dict(self):
        # 直接构建字典，避免递归调用
        return {
            "action": getattr(self, 'action', 'uploadActionData'),
            "actionId": getattr(self, 'actionId', None),
            "fromTopic": getattr(self, 'from_topic', None),
            "timestamp": getattr(self, 'timestamp', None),
            "formattedTime": getattr(self, 'formattedTime', None),
            "traceId": getattr(self, 'traceId', None),
            "serverTraceId": getattr(self, 'serverTraceId', None),
            "data": self.data.to_dict() if hasattr(self, 'data') and self.data else {}
        }

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.action = data.get("action", "uploadActionData")
        instance.data = cls.ResponseData.from_dict(data.get("data", {}))
        return instance

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象转换为JSON字符串
        使用BaseProtoModel的优化to_json方法
        """
        return super().to_json(ensure_ascii=ensure_ascii, indent=indent)

    @classmethod
    def from_json(cls, json_str):
        data = json.loads(json_str)
        return cls.from_dict(data)


# 示例使用
if __name__ == "__main__":
    # 创建一个 UploadProtoModel 实例
    upload_proto_model = UploadProtoModel()
    upload_proto_model.actionId = '123141312123'

    # 打印 action 和 data 属性
    print(f"Action: {upload_proto_model.action}")
    print(f"Response: {upload_proto_model.data.response}")

    # 将实例转换为 JSON 字符串
    json_str = upload_proto_model.to_json()
    print(f"JSON String: {json_str}")

    # 从 JSON 字符串创建一个新的 UploadProtoModel 实例
    new_upload_proto_model = UploadProtoModel.from_json(json_str)

    # 打印新实例的属性
    print(f"New Action: {new_upload_proto_model.action}")
    print(f"New Response: {new_upload_proto_model.data.response}")
