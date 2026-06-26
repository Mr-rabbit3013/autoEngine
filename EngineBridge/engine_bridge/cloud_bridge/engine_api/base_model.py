# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:25
# Author:秋田
# FileName:base_model.py
# SoftWare:PyCharm
import inspect
import json
import uuid
from datetime import datetime

from engine_bridge.cloud_bridge import ParametersDTO

from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder


class Direction:
    # 假设 Direction 类的定义
    UP = "UP"
    DOWN = "DOWN"
    LEFT = "LEFT"
    RIGHT = "RIGHT"

    @staticmethod
    def value_of(value):
        if value in [Direction.UP, Direction.DOWN, Direction.LEFT, Direction.RIGHT]:
            return value
        raise ValueError(f"Invalid direction: {value}")


class BaseProtoModel:
    def __init__(self):
        self.action = None
        self.actionId = None
        self.from_topic = None
        self.timestamp = int(datetime.now().timestamp() * 1000)
        self.formattedTime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.traceId = str(uuid.uuid4()).replace("-", "")
        self.serverTraceId = str(uuid.uuid4()).replace("-", "")

    def is_custom_object(self, obj):
        return not (isinstance(obj, (
            int, float, complex, str, list, tuple, dict, set, frozenset, bool, bytes, bytearray, memoryview, range,
            type(None))) or inspect.isbuiltin(obj))

    def to_json(self):
        return json.dumps(self, cls=CustomJSONEncoder, default=self._to_dict, indent=4)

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

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        for key, value in data.items():
            if hasattr(instance, key):
                setattr(instance, key, value)
        return instance

    @classmethod
    def from_json(cls, json_str):
        data = json.loads(json_str)
        return cls.from_dict(data)

    @staticmethod
    def convert_parameters_type(parameter_dto):
        type_map = {
            "java.lang.String": str,
            "int": int,
            "boolean": bool,
            "float": float,
            "dynames.engine.uiautomator.Direction": Direction,
            "java.lang.Object": object
        }
        if parameter_dto.type in type_map:
            return type_map[parameter_dto.type]
        try:
            return globals()[parameter_dto.type]
        except KeyError:
            raise RuntimeError(f"Class not found: {parameter_dto.type}")

    def is_base_java_class(self, parameters_dto):
        base_java_classes = [
            "java.lang.String",
            "int",
            "boolean",
            "float",
            "dynames.engine.uiautomator.Direction"
        ]
        return parameters_dto.type in base_java_classes

    @staticmethod
    def convert_parameters(parameter_dto):
        if parameter_dto.type == "java.lang.String":
            return parameter_dto.value
        elif parameter_dto.type == "int":
            return int(parameter_dto.value)
        elif parameter_dto.type == "boolean":
            return bool(parameter_dto.value)
        elif parameter_dto.type == "float":
            return float(parameter_dto.value)
        elif parameter_dto.type == "dynames.engine.uiautomator.Direction":
            return Direction.value_of(parameter_dto.value)
        return None


# 示例使用
if __name__ == "__main__":
    # 创建一个 BaseProtoModel 实例
    proto_model = BaseProtoModel()
    proto_model.action = "example_action"
    proto_model.actionId = "12345"

    # 打印 JSON 格式的字符串
    print(proto_model.to_json())

    # 从 JSON 字符串创建一个新的 BaseProtoModel 实例
    new_proto_model = BaseProtoModel.from_json(proto_model.to_json())
    print(f"New Action: {new_proto_model.action}")
    print(f"New Action ID: {new_proto_model.actionId}")

    # 创建一个 ParametersDTO 实例
    param_dto = ParametersDTO("int", "42")

    # 转换参数类型
    param_type = BaseProtoModel.convert_parameters_type(param_dto)
    print(f"Converted type: {param_type}")

    # 转换参数值
    param_value = BaseProtoModel.convert_parameters(param_dto)
    print(f"Converted value: {param_value}")
