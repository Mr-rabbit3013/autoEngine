# -*- coding:utf-8 -*-
# Time:2023/7/25 10:37
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm

import json


class DataType:
    def __init__(self, type: str, value: str):
        self.type = type
        self.value = value


class Response:
    def __init__(self, code: int, message: str, data: DataType):
        self.code = code
        self.message = message
        self.data: DataType = data

    def to_json(self):
        return json.dumps(self, default=lambda o: o.__dict__, sort_keys=True, indent=4)
