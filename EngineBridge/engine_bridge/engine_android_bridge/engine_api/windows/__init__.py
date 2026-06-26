# -*- coding:utf-8 -*-
# Time:4/17/25 PM3:01
# Author:秋田
# @File: __init__.py
# SoftWare:PyCharm
from engine_core import cloud_rpa_context


def __get_selector():
    if hasattr(cloud_rpa_context, 'engine_current_client') is False:
        raise ValueError('uiautomation engine value error')
    if hasattr(cloud_rpa_context, 'current_devices_id') is False:
        raise ValueError('uiautomation engine value error')
    if hasattr(cloud_rpa_context, 'engine_client') is False:
        raise ValueError('uiautomation engine value error')

    from engine_core.client_devices_manager import client_device_manager
    engine_context = client_device_manager.get_current_engine_context()
    if engine_context == None:
        raise ValueError('uiautomation engine value error')
    else:
        if hasattr(engine_context, 'engine_modules'):
            engine_modules = engine_context.engine_modules
            if hasattr(engine_modules, "windows"):
                return engine_modules.windows.windows
            else:
                raise ValueError('uiautomation engine value error')
        else:
            raise ValueError('uiautomation engine value error')


def find_windows_by_keyword(keyword):
    """
    查找标题包含指定关键字的所有窗口。

    :param keyword: 要匹配的关键字
    :return: 包含窗口句柄和标题的列表
    """
    return __get_selector().find_windows_by_keyword(keyword=keyword)


def split_window_app_window(window_left_app: str, window_right_app: str):
    return __get_selector().split_window_app_window(window_left_app=window_left_app, window_right_app=window_right_app)


def maximize_window(window_title):
    """
    将指定窗口最大化。

    :param window_title: 窗口的标题
    """
    return __get_selector().maximize_window(window_title=window_title)
