# -*- coding:utf-8 -*-
# Time:1/20/25 AM11:22
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
import inspect
import json
import uuid
from datetime import datetime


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
        self.actionId = str(uuid.uuid4()).replace("-", "")
        self.from_topic = ''
        self.timestamp = int(datetime.now().timestamp() * 1000)
        self.formattedTime = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.traceId = str(uuid.uuid4()).replace("-", "")
        self.serverTraceId = str(uuid.uuid4()).replace("-", "")

    def is_custom_object(self, obj):
        """检查对象是否为自定义对象（非Python内置类型）"""
        return not (isinstance(obj, (
            int, float, complex, str, list, tuple, dict, set, frozenset, bool, bytes, bytearray, memoryview, range,
            type(None))) or inspect.isbuiltin(obj))

    def is_serializable_object(self, obj):
        """检查对象是否有to_dict方法"""
        return hasattr(obj, 'to_dict') and callable(getattr(obj, 'to_dict'))

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象转换为JSON字符串
        
        Args:
            ensure_ascii (bool): 是否确保ASCII编码，默认False支持中文
            indent (int): JSON缩进，默认4个空格
            
        Returns:
            str: JSON字符串
        """
        try:
            # 优先使用自定义的to_dict方法
            if hasattr(self, 'to_dict') and callable(getattr(self, 'to_dict')):
                data = self.to_dict()
            else:
                data = self._to_dict(self)
            
            return json.dumps(data, ensure_ascii=ensure_ascii, indent=indent, default=self._json_serializer)
        except Exception as e:
            # 如果出错，尝试使用CustomJSONEncoder
            try:
                from engine_bridge.cloud_bridge.data_cast import CustomJSONEncoder
                return json.dumps(self, cls=CustomJSONEncoder, ensure_ascii=ensure_ascii, indent=indent)
            except:
                # 最后的备用方案
                return json.dumps(self._to_dict(self), ensure_ascii=ensure_ascii, indent=indent, default=str)

    def _json_serializer(self, obj):
        """自定义JSON序列化器，处理无法直接序列化的对象"""
        if self.is_serializable_object(obj):
            return obj.to_dict()
        elif self.is_custom_object(obj):
            return self._to_dict(obj)
        elif hasattr(obj, '__dict__'):
            return obj.__dict__
        elif isinstance(obj, (set, frozenset)):
            return list(obj)
        elif hasattr(obj, '__str__'):
            return str(obj)
        else:
            return repr(obj)

    def _to_dict(self, obj):
        """
        递归地将对象转换为字典
        
        Args:
            obj: 要转换的对象
            
        Returns:
            dict: 转换后的字典
        """
        if obj is None:
            return None
            
        # 如果对象有to_dict方法，直接使用
        if self.is_serializable_object(obj):
            return obj.to_dict()
            
        # 处理基础类型
        if not self.is_custom_object(obj):
            return obj
            
        result = {}
        
        # 获取对象的所有属性
        if hasattr(obj, '__dict__'):
            obj_dict = obj.__dict__
        else:
            return str(obj)  # 如果没有__dict__，返回字符串表示
            
        for item_key, item_value in obj_dict.items():
            # 跳过私有属性和方法
            if item_key.startswith('_'):
                continue
                
            try:
                if item_value is None:
                    result[item_key] = None
                elif self.is_serializable_object(item_value):
                    # 如果有to_dict方法，使用它
                    result[item_key] = item_value.to_dict()
                elif self.is_custom_object(item_value):
                    # 递归处理自定义对象
                    result[item_key] = self._to_dict(item_value)
                elif isinstance(item_value, (list, tuple)):
                    # 处理列表和元组
                    result[item_key] = [self._to_dict(item) if self.is_custom_object(item) else item for item in item_value]
                elif isinstance(item_value, (set, frozenset)):
                    # 处理集合
                    result[item_key] = [self._to_dict(item) if self.is_custom_object(item) else item for item in item_value]
                elif isinstance(item_value, dict):
                    # 处理字典
                    result[item_key] = {
                        k: self._to_dict(v) if self.is_custom_object(v) else v 
                        for k, v in item_value.items()
                    }
                else:
                    # 基础类型直接赋值
                    result[item_key] = item_value
            except Exception as e:
                # 如果某个属性转换失败，记录为字符串
                result[item_key] = str(item_value)
                
        return result

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        try:
            if isinstance(data, str):
                data = json.dumps(data)
            for key, value in data.items():
                if hasattr(instance, key):
                    setattr(instance, key, value)
        except BaseException as e:
            print(e)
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
    from engine_bridge.cloud_bridge import ParametersDTO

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
