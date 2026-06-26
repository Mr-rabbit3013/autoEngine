# -*- coding:utf-8 -*-
# Time:2/10/25 PM7:24
# Author:秋田
# FileName:data_cast.py
# SoftWare:PyCharm
import json
from enum import Enum
from typing import Any, MutableMapping, Optional, Type

from engine_bridge.cloud_bridge import ParametersDTO, TextUtils
from engine_bridge.cloud_bridge.engine_api.remote_obj import RemoteEnvObject


class CustomJSONEncoder(json.JSONEncoder):
    """
    自定义 JSON 编码器，支持 ParametersDTO 对象。
    """

    def default(self, obj):
        if hasattr(obj, 'to_dict'):
            return obj.to_dict()
        return super().default(obj)


def get_item_attributes(item):
    if isinstance(item, dict):
        return item.get('type', ''), item.get('value', '')

    for attr in ['type', 'value']:
        if not hasattr(item, attr):
            return '', ''

    return getattr(item, 'type', ''), getattr(item, 'value', '')


class CloudEngineDataClass(Enum):
    # 基本数据类型
    ENGINE_INT = 'int'
    ENGINE_FLOAT = 'float'
    ENGINE_STRING = 'str'
    ENGINE_BOOL = 'bool'
    ENGINE_NONE = 'None'

    # 复合数据类型
    ENGINE_LIST = 'list'
    ENGINE_TUPLE = 'tuple'
    ENGINE_DICT = 'dict'
    ENGINE_SET = 'set'

    # 对象类型
    ENGINE_OBJECT = 'RemoteObject'


DEF_DATA_CAST_MAP = {
    # 定义 DEF_DATA_CAST_MAP 字典
    int: CloudEngineDataClass.ENGINE_INT.value,
    float: CloudEngineDataClass.ENGINE_FLOAT.value,
    str: CloudEngineDataClass.ENGINE_STRING.value,
    bool: CloudEngineDataClass.ENGINE_BOOL.value,
    type(None): CloudEngineDataClass.ENGINE_NONE.value,

    # 复合数据类型
    list: CloudEngineDataClass.ENGINE_LIST.value,
    tuple: CloudEngineDataClass.ENGINE_TUPLE.value,
    dict: CloudEngineDataClass.ENGINE_DICT.value,
    set: CloudEngineDataClass.ENGINE_SET.value,

    # 对象类型
    type: CloudEngineDataClass.ENGINE_OBJECT.value
}


def _convert_to_native_parameters(type_name, value) -> Any:
    if type_name == "str":
        return str(value)
    elif type_name == "bool":
        return bool(value)
    elif type_name == "int":
        return int(value)
    elif type_name == "float":
        return float(value)
    elif type_name == 'void':
        return None
    else:
        raise ValueError(f"Unsupported type: {type_name}")


def _convert_to_remote_parameters(value) -> Any:
    if isinstance(value, str):
        return ParametersDTO(CloudEngineDataClass.ENGINE_STRING.value, str(value))
    elif isinstance(value, bool):
        return ParametersDTO(CloudEngineDataClass.ENGINE_BOOL.value, value)
    elif isinstance(value, int):
        return ParametersDTO(CloudEngineDataClass.ENGINE_INT.value, value)
    elif isinstance(value, float):
        return ParametersDTO(CloudEngineDataClass.ENGINE_FLOAT.value, value)
    else:
        raise ValueError(f"Unsupported type: {type(value)}")


def _is_normal_type(obj: Any) -> bool:
    if obj is None:
        return False
    if isinstance(obj, (str, bool, int, float)):
        return True
    return False


def _is_base_cloud_engine_class(parameters_dto: ParametersDTO) -> bool:
    return parameters_dto.type in ['list', 'tuple', 'BaseProtoModel', 'RemoteObject']


def class_for_name(name: str) -> Type:
    components = name.split('.')
    mod = __import__(components[0])
    for comp in components[1:]:
        mod = getattr(mod, comp)
    return mod


def remote_obj_to_native_object(parameters_dto: ParametersDTO, cached_map=None):
    if cached_map is None:
        cached_map = {}
    try:
        if cached_map is not None:
            obj = cached_map.get(parameters_dto.value, None)
            # clz = class_for_name(parameters_dto.type)
            if obj is not None:
                return obj
            else:
                return None
        else:
            clz = class_for_name(parameters_dto.type)
            return clz(parameters_dto.value)
    except BaseException as e:
        return None


def _convert_to_remote_dict_parameters(object_value_list, data_cached_map: MutableMapping):
    obj_list = {}
    for obj_key in object_value_list.keys():
        obj_item = object_value_list.get(obj_key)
        if _is_normal_type(obj_item):
            obj_list.update({obj_key: ParametersDTO(
                DEF_DATA_CAST_MAP.get(type(obj_item)), obj_item)})
        elif isinstance(obj_item, list):
            obj_list.update({
                obj_key: _convert_to_remote_list_parameters(obj_item, data_cached_map)})
        elif isinstance(obj_item, dict):
            obj_list.update({
                obj_key: _convert_to_remote_dict_parameters(obj_item, data_cached_map)})
        elif isinstance(obj_item, tuple):
            obj_list.update(
                {obj_key: _convert_to_remote_tuple_parameters(
                    obj_item,
                    data_cached_map)})
        elif isinstance(obj_item, set):
            obj_list.update(
                {obj_key: _convert_to_remote_tuple_parameters(
                    obj_item,
                    data_cached_map)})
        elif isinstance(obj_item, object):
            obj_key = str(hash(obj_item))
            data_cached_map.update({obj_key: obj_item})
            module_name = obj_item.__class__.__module__
            class_name = obj_item.__class__.__name__
            class_type = f"{module_name}.{class_name}"
            obj_list.update(
                {obj_key: ParametersDTO(class_type, obj_key)})
        else:
            obj_list.update({obj_key: ParametersDTO(
                CloudEngineDataClass.ENGINE_NONE, None)})
    return ParametersDTO(CloudEngineDataClass.ENGINE_DICT.value, obj_list)


def _convert_to_remote_tuple_parameters(object_value_list, data_cached: MutableMapping):
    obj_list = []
    for obj_item in object_value_list:
        if _is_normal_type(obj_item):
            obj_list.append(ParametersDTO(DEF_DATA_CAST_MAP.get(type(obj_item)), obj_item))
        elif isinstance(obj_item, list):
            obj_list.append(_convert_to_remote_list_parameters(obj_item, data_cached))
        elif isinstance(obj_item, dict):
            obj_list.append(_convert_to_remote_dict_parameters(obj_item, data_cached))
        elif isinstance(obj_item, tuple):
            obj_list.append(_convert_to_remote_tuple_parameters(obj_item, data_cached))
        elif isinstance(obj_item, set):
            obj_list.append(_convert_to_remote_tuple_parameters(obj_item, data_cached))
        elif isinstance(obj_item, object):
            obj_key = str(hash(obj_item))
            data_cached.update({obj_key: obj_item})
            module_name = obj_item.__class__.__module__
            class_name = obj_item.__class__.__name__
            class_type = f"{module_name}.{class_name}"
            obj_list.append(ParametersDTO(class_type, obj_key))
        else:
            obj_list.append(ParametersDTO(CloudEngineDataClass.ENGINE_NONE, None))
    return ParametersDTO(CloudEngineDataClass.ENGINE_TUPLE.value, obj_list)


def _convert_to_remote_set_parameters(object_value_list, data_cached: MutableMapping):
    obj_list = []
    for obj_item in object_value_list:
        if _is_normal_type(obj_item):
            obj_list.append(ParametersDTO(DEF_DATA_CAST_MAP.get(type(obj_item)), obj_item))
        elif isinstance(obj_item, list):
            obj_list.append(_convert_to_remote_list_parameters(obj_item, data_cached))
        elif isinstance(obj_item, dict):
            obj_list.append(_convert_to_remote_dict_parameters(obj_item, data_cached))
        elif isinstance(obj_item, tuple):
            obj_list.append(_convert_to_remote_tuple_parameters(obj_item, data_cached))
        elif isinstance(obj_item, set):
            obj_list.append(_convert_to_remote_tuple_parameters(obj_item, data_cached))
        elif isinstance(obj_item, object):
            obj_key = str(hash(obj_item))
            data_cached.update({obj_key: obj_item})
            module_name = obj_item.__class__.__module__
            class_name = obj_item.__class__.__name__
            class_type = f"{module_name}.{class_name}"
            obj_list.append(ParametersDTO(class_type, obj_key))
        else:
            obj_list.append(ParametersDTO(CloudEngineDataClass.ENGINE_NONE, None))
    return ParametersDTO(CloudEngineDataClass.ENGINE_SET.value, obj_list)


def _convert_to_remote_list_parameters(object_value_list, data_cached: MutableMapping):
    obj_list = []
    for obj_item in object_value_list:
        if _is_normal_type(obj_item):
            obj_list.append(ParametersDTO(DEF_DATA_CAST_MAP.get(type(obj_item)), obj_item))
        elif isinstance(obj_item, list):
            obj_list.append(_convert_to_remote_list_parameters(obj_item, data_cached))
        elif isinstance(obj_item, dict):
            obj_list.append(_convert_to_remote_dict_parameters(obj_item, data_cached))
        elif isinstance(obj_item, tuple):
            obj_list.append(_convert_to_remote_tuple_parameters(obj_item, data_cached))
        elif isinstance(obj_item, set):
            obj_list.append(_convert_to_remote_tuple_parameters(obj_item, data_cached))
        elif isinstance(obj_item, object):
            obj_key = str(hash(obj_item))
            data_cached.update({obj_key: obj_item})
            module_name = obj_item.__class__.__module__
            class_name = obj_item.__class__.__name__
            class_type = f"{module_name}.{class_name}"
            obj_list.append(ParametersDTO(class_type, obj_key))
        else:
            obj_list.append(ParametersDTO(CloudEngineDataClass.ENGINE_NONE, None))
    return ParametersDTO(CloudEngineDataClass.ENGINE_LIST.value, obj_list)


def native_data_to_remote(object_value, data_cached: Optional[MutableMapping] = None):
    if data_cached is None:
        data_cached = {}
    result = None
    if _is_normal_type(object_value):
        result = _convert_to_remote_parameters(object_value)
    elif isinstance(object_value, list):
        result = _convert_to_remote_list_parameters(object_value, data_cached)
    elif isinstance(object_value, tuple):
        result = _convert_to_remote_tuple_parameters(object_value, data_cached)
    elif isinstance(object_value, set):
        result = _convert_to_remote_set_parameters(object_value, data_cached)
    elif isinstance(object_value, dict):
        result = _convert_to_remote_dict_parameters(object_value, data_cached)
    elif isinstance(object_value, RemoteEnvObject):
        result = ParametersDTO(object_value.remote_class_name, object_value.remote_obj_point)
    elif isinstance(object_value, object):
        obj_key = str(hash(object_value))
        data_cached.update({obj_key: object_value})
        module_name = object_value.__class__.__module__
        class_name = object_value.__class__.__name__
        result = ParametersDTO(f"{module_name}.{class_name}", obj_key)
    else:
        raise ValueError("键值对错误")
    return result


def _convert_remote_str_tuple_to_native(data, data_cached: MutableMapping):
    """
    将包含字符串的列表转换为包含整数的元组。

    参数:
        lst (list of str): 包含字符串的列表。

    返回:
        tuple: 包含整数的元组。
    """
    parsed_data = []
    for item in data:
        item_type, item_value = get_item_attributes(item)
        if item_type in ["str", "bool", "int", "float"]:
            parsed_data.append(_convert_to_native_parameters(item_type, item_value))
        elif CloudEngineDataClass.ENGINE_LIST.value == item_type:
            parsed_data.append(_convert_remote_str_list_to_native(item_value, data_cached))
        elif CloudEngineDataClass.ENGINE_TUPLE.value == item_type:
            parsed_data.append(_convert_remote_str_tuple_to_native(item_value, data_cached))
        elif CloudEngineDataClass.ENGINE_DICT.value == item_type:
            parsed_data.append(_convert_remote_dict_to_native(item_value, data_cached))
        elif CloudEngineDataClass.ENGINE_SET.value == item_type:
            parsed_data.append(_convert_remote_set_to_native(item_value, data_cached))
        elif item_value in data_cached.keys():
            # 直接使用列表
            parsed_data.append(data_cached.get(item_value))
        else:
            print(f"Missing 'tuple' or 'list' key in item: {item}")
    return tuple(parsed_data)


def _convert_remote_dict_to_native(item_value_dict: dict, data_cached: MutableMapping):
    value_dict = {}
    if not isinstance(item_value_dict, dict):
        if hasattr(item_value_dict, 'to_json'):
            item_value_dict = json.loads(item_value_dict.to_json())
        else:
            item_value_dict = item_value_dict.__dict__
    for item_key in item_value_dict.keys():
        item_type = ''
        item_value = ''
        if isinstance(item_value_dict, dict):
            item = item_value_dict.get(item_key, {})
            item_type, item_value = get_item_attributes(item)
            if item_type is None:
                continue
        elif isinstance(item_value_dict, ParametersDTO):
            item_type = item_value_dict.type
            item_value = item_value_dict.value
        if item_type in ["str", "bool", "int", "float"]:
            value_dict.update({item_key: _convert_to_native_parameters(item_type, item_value)})
        elif CloudEngineDataClass.ENGINE_LIST.value == item_type:
            value_dict.update({item_key: _convert_remote_str_list_to_native(item_value, data_cached)})

        elif CloudEngineDataClass.ENGINE_TUPLE.value == item_type:
            value_dict.update({item_key: _convert_remote_str_tuple_to_native(item_value, data_cached)})

        elif CloudEngineDataClass.ENGINE_DICT.value == item_type:
            value_dict.update({item_key: _convert_remote_dict_to_native(item_value, data_cached)})

        elif CloudEngineDataClass.ENGINE_SET.value == item_type:
            value_dict.update({item_key: _convert_remote_set_to_native(item_value, data_cached)})
        elif item_value in data_cached.keys():
            # 直接使用列表
            value_dict.update({item_key: data_cached.get(item_value)})
        elif not TextUtils.isEmpty(item_type):
            value = RemoteEnvObject(item_type, "")
            value.remote_obj_point = item_value
            value_dict.update({item_key: value})
        else:
            pass
            # print(f"Missing 'tuple' or 'list' key in item: {item_value}")
    return value_dict


def _convert_remote_set_to_native(data, data_cached: MutableMapping):
    parsed_data = []
    for item in data:
        item_type = ''
        item_value = ''
        item_type, item_value = get_item_attributes(item)
        if item_type is None:
            continue
        if item_type in ["str", "bool", "int", "float"]:
            parsed_data.append(_convert_to_native_parameters(item_type, item_value))
        elif CloudEngineDataClass.ENGINE_LIST.value == item_type:
            parsed_data.append(_convert_remote_str_list_to_native(item_value, data_cached))
        elif CloudEngineDataClass.ENGINE_TUPLE.value == item_type:
            parsed_data.append(_convert_remote_str_tuple_to_native(item_value, data_cached))
        elif CloudEngineDataClass.ENGINE_DICT.value == item_type:
            parsed_data.append(_convert_remote_dict_to_native(item_value, data_cached))
        elif CloudEngineDataClass.ENGINE_SET.value == item_type:
            parsed_data.append(_convert_remote_set_to_native(item_value, data_cached))
        elif item_value in data_cached.keys():
            # 直接使用列表
            parsed_data.append(data_cached.get(item_value))
        else:
            print(f"Missing 'tuple' or 'list' key in item: {item}")
    return set(parsed_data)


def _convert_remote_str_list_to_native(data, data_cached: MutableMapping):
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
        try:
            item_type, item_value = get_item_attributes(item)
            if item_type is None:
                continue
            if item_type in ["str", "bool", "int", "float"]:
                parsed_data.append(_convert_to_native_parameters(item_type, item_value))
            elif CloudEngineDataClass.ENGINE_LIST.value == item_type:
                parsed_data.append(_convert_remote_str_list_to_native(item_value, data_cached))
            elif CloudEngineDataClass.ENGINE_TUPLE.value == item_type:
                parsed_data.append(_convert_remote_str_tuple_to_native(item_value, data_cached))
            elif CloudEngineDataClass.ENGINE_DICT.value == item_type:
                parsed_data.append(_convert_remote_dict_to_native(item_value, data_cached))
            elif CloudEngineDataClass.ENGINE_SET.value == item_type:
                parsed_data.append(_convert_remote_set_to_native(item_value, data_cached))
            elif item_value in data_cached.keys():
                # 直接使用列表
                parsed_data.append(data_cached.get(item_value))
            else:
                print(f"Missing 'tuple' or 'list' key in item: {item}")
        except BaseException as e:
            print(e)
    return parsed_data


def remote_data_to_native(parameters_dto: ParametersDTO, cached_map=None):
    if cached_map is None:
        cached_map = {}
    if parameters_dto.type in ["str", "bool", "int", "float", 'void']:
        return _convert_to_native_parameters(parameters_dto.type, parameters_dto.value)
    elif parameters_dto.type == CloudEngineDataClass.ENGINE_LIST.value:
        return _convert_remote_str_list_to_native(parameters_dto.value, cached_map)
    elif parameters_dto.type == CloudEngineDataClass.ENGINE_TUPLE.value:
        return _convert_remote_str_tuple_to_native(parameters_dto.value, cached_map)
    elif parameters_dto.type == CloudEngineDataClass.ENGINE_SET.value:
        return None
    elif parameters_dto.type == CloudEngineDataClass.ENGINE_DICT.value:
        return _convert_remote_dict_to_native(parameters_dto.value, cached_map)
    elif parameters_dto.type == CloudEngineDataClass.ENGINE_OBJECT.value:
        return remote_obj_to_native_object(parameters_dto, cached_map)
    elif parameters_dto.value in cached_map.keys():
        return remote_obj_to_native_object(parameters_dto, cached_map)
    elif TextUtils.isEmpty(parameters_dto.type):
        raise ValueError("键值对错误")
    elif TextUtils.isEmpty(parameters_dto.type) is not None and TextUtils.isEmpty(parameters_dto.value) is not None:
        if parameters_dto.type == 'auto_engine_client.tests.run_script.NormalResponse':
            return parameters_dto.value
        remote_obj = RemoteEnvObject()
        remote_obj.remote_obj_point = parameters_dto.value
        remote_obj.remote_class_name = parameters_dto.type
        return remote_obj
    return None


if __name__ == '__main__':
    data_cached = {}
    from auto_engine_client.models import BaseProtoModel

    model = BaseProtoModel()
    model2 = BaseProtoModel()

    print(native_data_to_remote(model, data_cached).value)

    abc = ['1', 2, '3', (4, 5), {6}, {"1": "7"}]
    print(native_data_to_remote(abc, data_cached).value)

    abcd = ['1', 2, model, [1, '2', model2]]
    print(native_data_to_remote(abcd, data_cached).value)

    jsond = [
        {
            "type": "str",
            "value": "1"
        },
        {
            "type": "int",
            "value": 2
        },
        {
            "type": "str",
            "value": "3"
        },
        {
            "type": "tuple",
            "value": [
                {
                    "type": "int",
                    "value": 4
                },
                {
                    "type": "int",
                    "value": 5
                }
            ]
        },
        {
            "type": "engine_core.engine_api.base_model.BaseProtoModel",
            "value": str(hash(model))
        },
        {
            "type": "tuple",
            "value": [
                {
                    "type": "int",
                    "value": 6
                }
            ]
        },
        {
            "type": "dict",
            "value": {
                "1": {
                    "type": "str",
                    "value": "7"
                },
                '2': {
                    "type": "engine_core.engine_api.base_model.BaseProtoModel",
                    "value": str(hash(model2))
                }
            }
        }
    ]
    parameter = ParametersDTO('list', jsond)
    print(remote_data_to_native(parameter, cached_map=data_cached))

    string = '1234452'
    print(native_data_to_remote(string).value)

    string = '1234452'
    print(native_data_to_remote(string).value)

    oty = ParametersDTO()
    oty.type = 'str'
    oty.value = json.dumps({
        "type": "str",
        "value": "1234452"
    })

    print(remote_data_to_native(oty))
    var = {
        "text": {
            "type": "str",
            "value": "“□"
        },
        "rect": {
            "type": "tuple",
            "value": [{
                "type": "int",
                "value": 429
            }, {
                "type": "int",
                "value": 29
            }, {
                "type": "int",
                "value": 579
            }, {
                "type": "int",
                "value": 48
            }]
        },
        "type": "void",
        "value": ""
    }

    text = ParametersDTO("str", '123')
    rect = ParametersDTO("str", 'abcd')

    print(remote_data_to_native(ParametersDTO('dict', {"rect": rect, "text": text})))
