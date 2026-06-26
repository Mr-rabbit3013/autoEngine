# -*- coding:utf-8 -*-
# Time:2/5/25 PM1:54
# Author:秋田
# FileName:message_subject_manager.py
# SoftWare:PyCharm
from functools import wraps


# 事件处理
class EventHandler:
    def __init__(self):
        self.func_map = {}

    def __call__(self, func):
        self.func_map[func.__name__] = func

        @wraps(func)
        def wrapper(*args, **kwargs):
            ret = func(*args, **kwargs)
            return ret

        return wrapper

    def get(self, func_name):
        return self.func_map.get(func_name)


event_handler = EventHandler()
