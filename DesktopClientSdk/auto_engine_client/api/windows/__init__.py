# -*- coding:utf-8 -*-
# Time:4/17/25 PM2:54
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm

def find_windows_by_keyword(keyword):
    """
    查找标题包含指定关键字的所有窗口。

    :param keyword: 要匹配的关键字
    :return: 包含窗口句柄和标题的列表
    """
    from auto_engine_client.drivers.win_api import win_screen_resolution as win_screen_api
    return win_screen_api.find_windows_by_keyword(keyword=keyword)


def split_window_app_window(window_left_app: str, window_right_app: str):
    from auto_engine_client.drivers.win_api import win_screen_resolution as win_screen_api
    return win_screen_api.split_window_app_window(window_left_app=window_left_app, window_right_app=window_right_app)


def maximize_window(window_title):
    """
    将指定窗口最大化。

    :param window_title: 窗口的标题
    """
    from auto_engine_client.drivers.win_api import win_screen_resolution as win_screen_api
    return win_screen_api.maximize_window(window_title=window_title)

