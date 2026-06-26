# -*- coding:utf-8 -*-
# Time:1/21/25 PM5:14
# Author:秋田
# FileName:playwright_error.py
# SoftWare:PyCharm



class PlayWrightError(Exception):
    def __init__(self, param):
        Exception.__init__(self)
        self.message = "" % param
