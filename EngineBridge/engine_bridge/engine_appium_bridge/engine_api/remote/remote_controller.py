# -*- coding:utf-8 -*-
# Time:2026/3/17
# Author:自动生成
# FileName:remote_controller.py
# SoftWare:PyCharm


def invoke_native_method(obj: str = None,
                         packageName: str = None,
                         className: str = None,
                         methodName: str = None,
                         parameterTypes: list = None,
                         params: list = None) -> str:
    from engine_core import invoke_native_method as invoke_remote_native_method
    return invoke_remote_native_method(
        obj=obj,
        className=className,
        packageName=packageName,
        methodName=methodName,
        parameterTypes=parameterTypes,
        params=params,
        isCoats=False)


def invoke_native_ui_method(obj: str = None,
                            packageName: str = None,
                            className: str = None,
                            methodName: str = None,
                            parameterTypes: list = None,
                            params: list = None) -> str:
    from engine_core import invoke_native_ui_method as invoke_remote_native_ui_method
    return invoke_remote_native_ui_method(
        obj=obj,
        className=className,
        packageName=packageName,
        methodName=methodName,
        parameterTypes=parameterTypes,
        params=params,
        isCoats=False)


def called_remote_function(obj, *args, **kwargs):
    from engine_core import called_remote_function_impl
    return called_remote_function_impl(obj, *args, **kwargs)


def called_remote_in_main_looper_function(obj, *args, **kwargs):
    from engine_core import called_remote_in_main_looper_function_impl
    return called_remote_in_main_looper_function_impl(obj, *args, **kwargs)