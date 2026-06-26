# -*- coding:utf-8 -*-
# Time:2/11/25 PM2:04
# Author:秋田
# FileName:param_exchange.py
# SoftWare:PyCharm
import json
import inspect


class ParametersDTO:
    def __init__(self, type="void", value=""):
        self.type = type
        self.value = value

    def to_dict(self):
        """
        将对象转换为字典格式。
        """
        return {
            "type": self.type,
            "value": self._convert_value_to_serializable(self.value)
        }

    @staticmethod
    def _convert_value_to_serializable(value):
        """
        将值转换为 JSON 可序列化的格式。
        """
        if isinstance(value, (int, float, str, bool, type(None))):
            # 基本类型直接返回
            return value
        elif isinstance(value, (list, tuple, set)):
            # 列表、元组、集合递归处理每个元素
            return [ParametersDTO._convert_value_to_serializable(item) for item in value]
        elif isinstance(value, dict):
            # 字典递归处理键值对
            return {k: ParametersDTO._convert_value_to_serializable(v) for k, v in value.items()}
        elif hasattr(value, "to_dict"):
            # 如果值是自定义对象且实现了 to_dict 方法，则调用它
            return value.to_dict()
        else:
            # 对于其他不可序列化的对象，返回其字符串表示
            return str(value)

    @classmethod
    def from_dict(cls, data):
        """
        从字典创建 ParametersDTO 实例。
        """
        return cls(
            type=data.get("type", "void"),
            value=data.get("value", "")
        )

    def to_json(self):
        """
        将对象序列化为 JSON 字符串。
        """
        return json.dumps(self.to_dict(), indent=4)

    def __repr__(self):
        return f"ParametersDTO(type={self.type}, value={self.value})"

    def is_custom_object(self, obj):
        """
        检查对象是否为自定义对象。
        """
        return not (isinstance(obj, (
            int, float, complex, str, list, tuple, dict, set, frozenset, bool, bytes, bytearray, memoryview, range,
            type(None))) or inspect.isbuiltin(obj))


class CustomJSONEncoder(json.JSONEncoder):
    """
    自定义 JSON 编码器，支持 ParametersDTO 对象。
    """

    def default(self, obj):
        if hasattr(obj, 'to_dict'):
            return obj.to_dict()
        return super().default(obj)


if __name__ == '__main__':
    p_list = [ParametersDTO('str', "1234")]

    print(json.dumps(p_list, cls=CustomJSONEncoder))
