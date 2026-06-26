#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2025/10/12
# @Last Modified by:  sephyioth
# @Last Modified time: 2025/10/12
# @File: notify_user_add_robot_model.py
import time
import uuid

from engine_bridge.cloud_bridge import NormalResponse
from engine_bridge.cloud_bridge.engine_api.base_model import BaseProtoModel

import json

from engine_core import cloud_rpa_context


class NotifyUserAddRobotModel(BaseProtoModel):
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
        self.action = "notifyUserAddRobotModel"
        self.data = self.ResponseData()

    def to_dict(self):
        # 手动构建字典，避免递归调用
        return {
            "action": getattr(self, 'action', 'uploadActionData'),
            "actionId": getattr(self, 'actionId', str(uuid.uuid4())),
            "fromTopic": getattr(self, 'from_topic', ""),
            "timestamp": getattr(self, 'timestamp', str(time.time())),
            "formattedTime": getattr(self, 'formattedTime', str(time.time())),
            "traceId": getattr(self, 'traceId', str(uuid.uuid4())),
            "serverTraceId": getattr(self, 'serverTraceId', cloud_rpa_context.traceId),
            "data": self.data.to_dict() if hasattr(self, 'data') and self.data else {}
        }

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.action = data.get("action", "uploadActionData")
        instance.data = cls.ResponseData.from_dict(data.get("data", {}))
        return instance

    def to_json(self):
        return json.dumps(self.to_dict())

    @classmethod
    def from_json(cls, json_str):
        data = json.loads(json_str)
        return cls.from_dict(data)
