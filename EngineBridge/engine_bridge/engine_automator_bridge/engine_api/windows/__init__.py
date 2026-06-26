# -*- coding:utf-8 -*-
# Time:4/17/25 PM3:01
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from engine_core import remote_window_func_decorator


@remote_window_func_decorator()
def find_windows_by_keyword(keyword):
    """
    查找标题包含指定关键字的所有窗口。

    :param keyword: 要匹配的关键字
    :return: 包含窗口句柄和标题的列表
    """
    return True


@remote_window_func_decorator()
def split_window_app_window(window_left_app: str, window_right_app: str):
    return True


@remote_window_func_decorator()
def maximize_window(window_title: str):
    """
    将指定窗口最大化。

    :param window_title: 窗口的标题
    """
    return True

