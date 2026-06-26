# -*- coding:utf-8 -*-
# Time:2/8/25 PM5:10
# Author:秋田
# FileName:remote_object.py
# SoftWare:PyCharm
import json


class RemoteEnvObject(object):

    def __init__(self, package_name='', cls_name=''):
        self.remote_package_name = package_name
        self.remote_class_name = cls_name
        self.remote_obj_point = ''

    def to_json(self):
        return json.dumps({"obj": self.remote_obj_point, "cls_name": self.remote_class_name})
