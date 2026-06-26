# -*- coding:utf-8 -*-
# Time:2023/7/25 10:37
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
class RunFunctionBean:
    def __init__(self, method):
        self.method = method
        self.parameters = []
        self.obj = None
        self.className = None
        self.packageName = None
        self.returnInfo = None
        self.version = "1.0.0"

    def keys(self):
        return 'method', 'parameters', 'obj', 'className', "packageName", 'returnInfo', 'version'

    def __getitem__(self, item):
        return getattr(self, item)

    def get_name(self):
        return self.method

    def get_parameters(self):
        return self.parameters

    def add_parameter(self, parameter):
        self.parameters.append(parameter)

    def setObj(self, obj):
        self.obj = obj

    def set_class_name(self, className):
        self.className = className

    def set_return_info(self, returnInfo):
        self.returnInfo = returnInfo

    def set_package_name(self, packageName):
        self.packageName = packageName
