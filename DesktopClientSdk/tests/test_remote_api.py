# -*- coding:utf-8 -*-
# Time:2/11/25 PM5:35
# Author:秋田
# FileName:test_remote_api.py
# SoftWare:PyCharm


def get_dom_tree(a, b):
    print(a)
    return 'hello from native'


class TestRemoteObject():

    def print_obj(self, world):
        print('helloworld Test Remote Object' + world)

    def get_native_string(self):
        return 'this is a message from TestRemoteObject native'
