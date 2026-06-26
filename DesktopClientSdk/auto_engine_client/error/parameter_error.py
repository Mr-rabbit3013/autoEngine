# -*- coding:utf-8 -*-
# Time:1/20/25 PM5:01
# Author:秋田
# FileName:parameter_error.py
# SoftWare:PyCharm


class ParameterError(Exception):
    def __init__(self, param):
        Exception.__init__(self)
        self.message = "（%s） isIllegal parameter" % param