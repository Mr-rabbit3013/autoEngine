# -*- coding:utf-8 -*-
# Time:1/24/25 PM2:02
# Author:秋田
# FileName:invalid_parameter_exception.py
# SoftWare:PyCharm
class InvalidParameterException(Exception):
    def __init__(self, message="Invalid parameter"):
        self.message = message
        super().__init__(self.message)
