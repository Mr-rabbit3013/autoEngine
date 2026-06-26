# -*- coding:utf-8 -*-
# Time:1/20/25 PM3:58
# Author:秋田
# FileName:create_obj_model.py
# SoftWare:PyCharm
import importlib
from typing import List, Dict, Any

from auto_engine_client.models import BaseProtoModel
from engine_bridge.cloud_bridge import ParametersDTO


def is_base_java_class(parameters_dto: ParametersDTO) -> bool:
    # 模拟检查是否为基础类型
    base_types = ['int', 'float', 'str', 'bool']
    return parameters_dto.type in base_types


def convert_parameters_type(parameters_dto: ParametersDTO) -> type:
    # 将字符串类型转换为实际的 Python 类型
    type_map = {
        'int': int,
        'float': float,
        'str': str,
        'bool': bool
    }
    return type_map.get(parameters_dto.type, object)


def convert_parameters(parameters_dto: ParametersDTO) -> Any:
    # 将字符串值转换为相应的基础类型
    if parameters_dto.type == 'int':
        return int(parameters_dto.value)
    elif parameters_dto.type == 'float':
        return float(parameters_dto.value)
    elif parameters_dto.type == 'str':
        return parameters_dto.value
    elif parameters_dto.type == 'bool':
        return parameters_dto.value.lower() == 'true'
    else:
        return parameters_dto.value


class CreateObjModel(BaseProtoModel):
    def __init__(self, parameters: List[ParametersDTO]):
        super().__init__()
        self.parameters = parameters

    def parse_class_types(self) -> List[type]:
        class_types = []
        for parameters_dto in self.parameters:
            clz = convert_parameters_type(parameters_dto)
            class_types.append(clz)
        return class_types

    def parse_objects(self, cached_map: Dict[str, Any]) -> List[Any]:
        objects = [None] * len(self.parameters)
        for i, parameters_dto in enumerate(self.parameters):
            try:
                if is_base_java_class(parameters_dto):
                    objects[i] = convert_parameters(parameters_dto)
                else:
                    if not parameters_dto.value:
                        objects[i] = None
                    else:
                        if cached_map and parameters_dto.value in cached_map:
                            obj = cached_map[parameters_dto.value]
                            clz = importlib.import_module(parameters_dto.type)
                            objects[i] = obj
                        else:
                            clz = importlib.import_module(parameters_dto.type)
                            objects[i] = parameters_dto.value
            except Exception as e:
                objects[i] = None
        return objects

    def to_json(self, ensure_ascii=False, indent=4):
        """
        将对象转换为JSON字符串
        使用BaseProtoModel的优化to_json方法
        """
        return super().to_json(ensure_ascii=ensure_ascii, indent=indent)


# 示例使用
if __name__ == "__main__":
    # 创建一些示例 ParametersDTO 对象
    params = [
        ParametersDTO("int", "42"),
        ParametersDTO("float", "3.14"),
        ParametersDTO("str", "Hello"),
        ParametersDTO("bool", "true"),
        ParametersDTO("com.example.MyClass", "my_instance")
    ]

    # 创建一个 CreateObjModel 实例
    create_obj_model = CreateObjModel(params)

    # 解析类类型
    class_types = create_obj_model.parse_class_types()
    print(f"Class Types: {class_types}")

    # 创建一个缓存映射
    cached_map = {
        "my_instance": "Some instance of MyClass"
    }

    # 解析对象
    objects = create_obj_model.parse_objects(cached_map)
    print(f"Objects: {objects}")
