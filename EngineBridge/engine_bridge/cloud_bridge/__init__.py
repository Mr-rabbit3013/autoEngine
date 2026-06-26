# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:22
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
import inspect
import json
from types import SimpleNamespace
from typing import Any


class TextUtils:
    @staticmethod
    def isEmpty(text: str) -> bool:
        """
        检查字符串是否为空或仅包含空白字符。

        :param text: 要检查的字符串
        :return: 如果字符串为空或仅包含空白字符，则返回 True；否则返回 False
        """
        return not text or text.isspace()


class ParametersDTO(SimpleNamespace):
    def __init__(self, type="void", value="", **kwargs: Any):
        super().__init__(**kwargs)
        self.type = type
        self.value = value

    def to_dict(self):
        return {
            "type": self.type,
            "value": self.value
        }

    def is_custom_object(self, obj):
        return not (isinstance(obj, (
            int, float, complex, str, list, tuple, dict, set, frozenset, bool, bytes, bytearray, memoryview, range,
            type(None))) or inspect.isbuiltin(obj))

    @classmethod
    def from_dict(cls, data):
        return cls(
            type=data.get("type", "void"),
            value=data.get("value", "")
        )

    def to_json(self):
        return json.dumps(self, default=self._to_dict, indent=4)

    def _to_dict(self, obj):
        result = {}
        obj_dict = obj.__dict__
        for item_key in obj_dict.keys():
            if self.is_custom_object(obj_dict.get(item_key)):
                result.update({item_key: self._to_dict(obj_dict.get(item_key))})
            elif isinstance(obj_dict.get(item_key), (tuple, set)):
                result.update({item_key: [self._to_dict(item) for item in obj_dict.get(item_key)]})
            elif isinstance(obj_dict.get(item_key), (list)):
                result.update({item_key: obj_dict.get(item_key)})
            elif isinstance(obj_dict.get(item_key), dict):
                result.update({item_key: {k: self._to_dict(v) for k, v in obj_dict.get(item_key).items()}})
            else:
                result.update({item_key: obj_dict.get(item_key)})
        return result

    def __repr__(self):
        return f"ParametersDTO(type={self.type}, value={self.value})"


class NormalResponse:
    def __init__(self, code=0, message="", data=None):
        self.code = code
        self.message = message
        self.data = data if data is not None else ParametersDTO()

    def to_dict(self):
        return {
            "code": self.code,
            "message": self.message,
            "data": self.data.to_dict() if isinstance(self.data, ParametersDTO) else self.data
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            code=data.get("code", 0),
            message=data.get("message", ""),
            data=ParametersDTO.from_dict(data.get("data", {})) if isinstance(data.get("data", {}), dict) else data.get(
                "data")
        )

    def __repr__(self):
        return f"NormalResponse(code={self.code}, message={self.message}, data={self.data})"


# 示例使用
if __name__ == "__main__":
    # 创建一个 ParametersDTO 实例
    params_dto = ParametersDTO(type="int", value="42")
    print(f"ParametersDTO: {params_dto}")

    # 将 ParametersDTO 实例转换为字典
    params_dict = params_dto.to_dict()
    print(f"ParametersDTO to Dict: {params_dict}")

    # 从字典创建一个新的 ParametersDTO 实例
    new_params_dto = ParametersDTO.from_dict(params_dict)
    print(f"New ParametersDTO: {new_params_dto}")

    # 创建一个 NormalResponse 实例
    response = NormalResponse(code=200, message="Success", data=params_dto)
    print(f"NormalResponse: {response}")

    # 将 NormalResponse 实例转换为字典
    response_dict = response.to_dict()
    print(f"NormalResponse to Dict: {response_dict}")

    # 从字典创建一个新的 NormalResponse 实例
    new_response = NormalResponse.from_dict(response_dict)
    print(f"New NormalResponse: {new_response}")
