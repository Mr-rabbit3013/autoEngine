# -*- coding:utf-8 -*-
# Time:4/15/25 AM9:38
# Author:秋田
# FileName:run_automator_script_model.py
# SoftWare:PyCharm
import ast
import base64
import pickle
import json
from typing import List, Dict, Any, Type

from engine_bridge.cloud_bridge import ParametersDTO
from engine_bridge.cloud_bridge.data_cast import remote_data_to_native
from auto_engine_client.models import BaseProtoModel


class RunWindowScriptModel(BaseProtoModel):
    class ScriptBody:
        def __init__(self):
            self.actionId = ""
            self.method = ""
            self.parameters: List[ParametersDTO] = []
            self.obj = ""
            self.className = ""
            self.packageName = ""
            self.returnInfo = ""
            self.version = ""
            self.traceId = ""
            self.timestamp = 0

        def to_dict(self):
            return {
                "actionId": self.actionId,
                "method": self.method,
                "parameters": [param.to_dict() for param in self.parameters],
                "obj": self.obj,
                "className": self.className,
                "packageName": self.packageName,
                "returnInfo": self.returnInfo,
                "version": self.version,
                "traceId": self.traceId,
                "timestamp": self.timestamp
            }

        @classmethod
        def from_dict(cls, data):
            instance = cls()
            instance.actionId = data.get("actionId", "")
            instance.method = data.get("method", "")
            instance.parameters = [ParametersDTO.from_dict(param) for param in data.get("parameters", [])]
            instance.obj = data.get("obj", "")
            instance.className = data.get("className", "")
            instance.packageName = data.get("packageName", "")
            instance.returnInfo = data.get("returnInfo", "")
            instance.version = data.get("version", "")
            instance.traceId = data.get("traceId", "")
            instance.timestamp = data.get("timestamp", 0)
            return instance

    def __init__(self):
        super().__init__()
        self.action = "runWinScript"
        self.data = self.ScriptBody()
        self.timeout = 0

    def is_normal_type(self, obj: Any) -> bool:
        if obj is None:
            return False
        if isinstance(obj, (str, bool, int, float)):
            return True
        return False

    def obj2_parameters(self, obj: Any) -> ParametersDTO:
        result = ParametersDTO()
        if obj is None:
            return result
        result.type = type(obj).__name__
        if self.is_normal_type(obj):
            result.value = str(obj)
        else:
            result.value = str(hash(obj))
        return result

    def parse_class(self) -> List[Type]:
        thread_clazzs = [None] * len(self.data.parameters)
        for i, parameters_dto in enumerate(self.data.parameters):
            if self.is_base_java_class(parameters_dto):
                thread_clazzs[i] = self.convert_parameters_type(parameters_dto)
            else:
                try:
                    thread_clazzs[i] = self.class_for_name(parameters_dto.type)
                except Exception as e:
                    raise RuntimeError(e)
        return thread_clazzs

    def parse_objects(self, obj_cached_map: Dict[str, Any]) -> List[Any]:
        objects = [None] * len(self.data.parameters)
        for i, parameters_dto in enumerate(self.data.parameters):
            try:
                object_value = remote_data_to_native(parameters_dto, obj_cached_map)
                objects[i] = object_value
            except Exception as e:
                objects[i] = None
        return objects

    def base64_to_selector(self) -> Any:
        if not self.data.obj:
            return None
        try:
            objs = pickle.loads(base64.b64decode(self.data.obj))
            return objs
        except Exception as e:
            return None

    def is_base_java_class(self, parameters_dto: ParametersDTO) -> bool:
        # 这里可以根据实际情况添加更多的基础类型判断
        return parameters_dto.type in ["str", "bool", "int", "float"]

    def is_base_cloud_engine_class(self, parameters_dto: ParametersDTO) -> bool:
        return parameters_dto.type in ['list', 'tuple', 'BaseProtoModel', 'RemoteObject']

    def convert_parameters_type(self, parameters_dto: ParametersDTO) -> Type:
        if parameters_dto.type == "str":
            return str
        elif parameters_dto.type == "bool":
            return bool
        elif parameters_dto.type == "int":
            return int
        elif parameters_dto.type == "float":
            return float
        else:
            raise ValueError(f"Unsupported type: {parameters_dto.type}")

    def convert_parameters(self, parameters_dto: ParametersDTO) -> Any:
        if parameters_dto.type == "str":
            return str(parameters_dto.value)
        elif parameters_dto.type == "bool":
            return bool(parameters_dto.value)
        elif parameters_dto.type == "int":
            return int(parameters_dto.value)
        elif parameters_dto.type == "float":
            return float(parameters_dto.value)
        else:
            raise ValueError(f"Unsupported type: {parameters_dto.type}")

    def convert_str_tuple(self, lst):
        """
        将包含字符串的列表转换为包含整数的元组。

        参数:
            lst (list of str): 包含字符串的列表。

        返回:
            tuple: 包含整数的元组。
        """
        try:
            # 使用列表推导式将每个字符串转换为整数
            int_list = [int(item) for item in lst]
            # 将列表转换为元组
            return tuple(int_list)
        except ValueError as e:
            print(f"Error converting list to tuple: {e}")
            return None

    def convert_str_list(self, data):
        """
        将元组中的所有字符串元素转换为整数，支持嵌套元组。

        :param tup: 输入的元组（可以包含嵌套结构）
        :return: 转换后的元组，其中所有字符串被转换为整数
        """
        """
            解析包含字符串形式元组和列表的字典列表。

            参数:
                data (list of dict): 包含字符串形式元组和列表的字典列表。

            返回:
                list: 解析后的数据列表。
            """
        parsed_data = []
        for item in data:
            if 'tuple' in item:
                try:
                    # 使用 ast.literal_eval 安全地解析字符串形式的元组
                    parsed_tuple = ast.literal_eval(item['tuple'])
                    if isinstance(parsed_tuple, tuple):
                        parsed_data.append(parsed_tuple)
                    else:
                        raise ValueError(f"Expected a tuple, but got {type(parsed_tuple)}")
                except (ValueError, SyntaxError) as e:
                    print(f"Failed to parse tuple: {item['tuple']}. Error: {e}")
            elif 'list' in item:
                # 直接使用列表
                parsed_list = item['list']
                if isinstance(parsed_list, list):
                    parsed_data.append(parsed_list)
                else:
                    raise ValueError(f"Expected a list, but got {type(parsed_list)}")
            else:
                print(f"Missing 'tuple' or 'list' key in item: {item}")

        return parsed_data

    def convert_engine_parameters(self, parameters_dto):
        if parameters_dto.type == "list":
            return self.convert_str_list(json.loads(parameters_dto.value))
        elif parameters_dto.type == "tuple":
            return self.convert_str_list(json.loads(parameters_dto.value))
        elif parameters_dto.type == "BaseProtoModel":
            return int(parameters_dto.value)
        elif parameters_dto.type == "RemoteObject":
            return float(parameters_dto.value)
        else:
            raise ValueError(f"Unsupported type: {parameters_dto.type}")

    def class_for_name(self, name: str) -> Type:
        components = name.split('.')
        mod = __import__(components[0])
        for comp in components[1:]:
            mod = getattr(mod, comp)
        return mod

    def to_dict(self):
        return {
            "action": self.action,
            "data": self.data.to_dict(),
            "fromTopic": self.from_topic,
            "timeout": self.timeout
        }

    @classmethod
    def from_dict(cls, data):
        instance = cls()
        instance.action = data.get("action", "runScript")
        instance.data = cls.ScriptBody.from_dict(data.get("data", {}))
        instance.timeout = data.get("timeout", 0)
        instance.actionId = data.get("actionId", '')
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
    # 创建一个 RunWindowScriptModel 实例
    run_script_model = RunWindowScriptModel()

    # 设置 data 属性
    run_script_model.data.actionId = "action123"
    run_script_model.data.method = "method123"
    run_script_model.data.parameters = [
        ParametersDTO(type="str", value="param1"),
        ParametersDTO(type="int", value="42")
    ]
    run_script_model.data.obj = base64.b64encode(pickle.dumps({"key": "value"})).decode('utf-8')
    run_script_model.data.className = "ClassName"
    run_script_model.data.returnInfo = "returnInfo"
    run_script_model.data.version = "1.0.0"
    run_script_model.data.traceId = "trace123"
    run_script_model.data.timestamp = 1633072800000

    # 解析类
    classes = run_script_model.parse_class()
    print(f"Parsed Classes: {classes}")

    # 解析对象
    cached_map = {"param1": "cached_value"}
    objects = run_script_model.parse_objects(cached_map)
    print(f"Parsed Objects: {objects}")

    # 解码 Base64 对象
    selector = run_script_model.base64_to_selector()
    print(f"Decoded Selector: {selector}")

    # 将实例转换为 JSON 字符串
    json_str = run_script_model.to_json()
    print(f"JSON String: {json_str}")

    # 从 JSON 字符串创建一个新的 RunScriptModel 实例
    new_run_script_model = RunWindowScriptModel.from_json(json_str)

    # 打印新实例的属性
    print(f"New Action: {new_run_script_model.action}")
    print(f"New Data: {new_run_script_model.data.to_dict()}")
    print(f"New Timeout: {new_run_script_model.timeout}")

    data = [{"tuple": "(300, 200)"}, {"tuple": "(300, 400)"}, {"tuple": "(500, 600)"}]

    print(run_script_model.convert_str_list(data))

    [{'tuple': "('300', '200')"}, {'tuple': "('300', '400')"}, {'tuple': "('500', '600')"}]
    data = ["1", "2", "3"]
    print(run_script_model.convert_str_tuple(data))
