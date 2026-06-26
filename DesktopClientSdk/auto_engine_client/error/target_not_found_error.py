# -*- coding:utf-8 -*-
# Time:1/20/25 PM5:01
# Author:秋田
# FileName:target_not_found_error.py
# SoftWare:PyCharm

class TargetNotFoundError(Exception):
    def __init__(self, message):
        Exception.__init__(self)
        self.message = message
