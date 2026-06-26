# -*- coding:utf-8 -*-
# Time:2/10/25 PM7:17
# Author:秋田
# FileName:engine_data_class.py
# SoftWare:PyCharm
from enum import Enum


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
