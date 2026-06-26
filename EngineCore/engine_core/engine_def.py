# -*- coding:utf-8 -*-
# Time:7/23/25 PM3:23
# Author:秋田
# FileName:engine_def.py
# SoftWare:PyCharm
from enum import Enum


class EngineCommandType(Enum):
    DEF_QUERY_ENGINE_STATUS = "INITIAL"
    DEF_SWITCH_ENGINE = 'EVENT_SWITCH_ENGINE'
    DEF_SWITCH_SESSION = 'EVENT_SWITCH_SESSION'
    DEF_CREATE_SESSION = 'EVENT_CREATE_SESSION'

    def __str__(self):
        return self.value
