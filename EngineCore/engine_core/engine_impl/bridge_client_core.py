#!/usr/bin/env python
# -*- coding: utf-8 -*-
# @Author: sephyioth
# @Date: 2024/7/14
# @Last Modified by:  sephyioth
# @Last Modified time: 2024/7/14
# @File: bridge_client_core.py

import inspect
import json
from functools import partial
from functools import wraps
from types import SimpleNamespace
from typing import get_type_hints
from engine_bridge.cloud_bridge.engine_api.remote_obj import RemoteEnvObject

from engine_bridge.cloud_bridge import ParametersDTO
from engine_bridge.cloud_bridge.data_cast import native_data_to_remote, remote_data_to_native, CustomJSONEncoder
from engine_core import to_java_camel_case, python_to_java_type, \
    engine_back_value_decorator, generate_script_params, python_to_remote_type
from engine_core.engine_impl.beans.engine_function_type import RunFunctionBean

DEF_ACTION_CALL_METHOD = 'callMethod'
DEF_ACTION_CALL_AUTO_METHOD = 'callAutoMethod'
DEF_ACTION_CALL_APPIUM_METHOD = 'callAppiumMethod'
DEF_ACTION_RUN_SCRIPT = 'runScript'
DEF_ACTION_RUN_AUTO_SCRIPT = 'runAutoScript'
DEF_ACTION_RUN_APPIUM_SCRIPT = 'runAppiumScript'
DEF_ACTION_RUN_WIN_SCRIPT = 'runWinScript'


def convert_list_to_str(lst):
    """
    将列表中的所有元素转换为字符串，支持嵌套列表。

    :param lst: 输入的列表（可以包含嵌套结构）
    :return: 转换后的列表，其中所有元素均为字符串
    """
    from engine_core import RemoteEnvObject

    if isinstance(lst, list):  # 检查是否是列表
        return [convert_list_to_str(item) for item in lst]  # 递归处理每个元素
    else:
        if isinstance(lst, (int, float, str, bool)):
            return str(lst)  # 将非列表元素转换为字符串
        elif isinstance(lst, tuple):
            return {"tuple": str(convert_tuple_to_str(lst))}
        elif isinstance(lst, RemoteEnvObject):
            return {"RemoteObject": str(lst.to_json())}
        else:
            raise ValueError('无法完成转化对象')


def convert_tuple_to_str(tup):
    """
    将元组中的所有元素转换为字符串，支持嵌套元组。

    :param tup: 输入的元组（可以包含嵌套结构）
    :return: 转换后的元组，其中所有元素均为字符串
    """
    from engine_core import RemoteEnvObject
    if isinstance(tup, tuple):  # 检查是否是元组
        return tuple(convert_tuple_to_str(item) for item in tup)  # 递归处理每个元素
    else:
        if isinstance(tup, (int, float, str, bool)):
            return tup  # 将非列表元素转换为字符串
        elif isinstance(tup, list):
            return {"list": convert_list_to_str(tup)}
        elif isinstance(tup, RemoteEnvObject):
            return {"RemoteObject": str(tup.to_json())}
        else:
            raise ValueError('无法完成转化对象')


def remote_java_func_decorator(f=None, tuple_fields=None, return_func=None, print_return_value=True,
                               function_alias=None,
                               cast_java=True, cast_name=True):
    """
        一个装饰器函数，用于收集和处理函数的信息，并对返回值进行转换。

        参数:
            f (function, optional): 要装饰的函数。如果提供，则立即应用装饰器；否则，返回一个装饰器函数。
            tuple_fields (tuple, optional): 一个包含字段名的元组，这些字段名将用于从传入的参数中提取信息。
            return_func (function, optional): 一个函数，用于处理原始函数的返回值。
            print_return_value (bool, optional): 是否打印原始函数的返回值。默认为 True。
            function_alias (str, optional): 函数的别名，用于在日志或输出中标识该函数。
            cast_java (bool, optional): 是否将返回值转换为 Java 对象格式。默认为 True。
            cast_name (bool, optional): 是否将字段名转换为驼峰命名法。默认为 True。

        返回:
            function: 装饰后的函数。

        用法示例:
            @collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')
            def get_user(name, age):
                return {'name': name, 'age': age}

            # 或者使用带参数的装饰器
            def get_user(name, age):
                return {'name': name, 'age': age}

            get_user = collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')(get_user)
    """
    if f is None:
        return partial(remote_java_func_decorator, tuple_fields=tuple_fields, return_func=return_func,
                       function_alias=function_alias, cast_java=cast_java, cast_name=cast_name)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        global java_type, py_cmd
        if function_alias:
            func_info = RunFunctionBean(function_alias)
        else:
            if cast_name:
                func_info = RunFunctionBean(to_java_camel_case(f.__name__))
            else:
                func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            python_type = sig.parameters[name].annotation
            if isinstance(value, tuple) and tuple_fields:
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, python_type.__args__)):
                    param_type = ''
                    if cast_java:
                        param_type = python_to_java_type(annotation_type)
                    else:
                        param_type = python_to_remote_type(annotation_type)
                    param_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": param_type, "value": str(param_value)})
                    if not isinstance(field_value, annotation_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，，实际值{},实际类型：{}".format(f.__name__,
                                                                                                   name,
                                                                                                   annotation_type,
                                                                                                   value,
                                                                                                   type(field_value)))
            else:
                match = False
                param_type = ''
                if hasattr(python_type, "__args__"):
                    for args_type in python_type.__args__:
                        if isinstance(value, args_type):
                            if cast_java:
                                param_type = python_to_java_type(args_type)
                            else:
                                param_type = python_to_remote_type(args_type)
                            java_type = python_to_java_type(args_type)
                            match = True
                            break
                    if not match:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  python_type, value,
                                                                                                  type(value)))
                else:
                    if cast_java:
                        param_type = python_to_java_type(python_type)
                    else:
                        param_type = python_to_remote_type(python_type)
                    if not isinstance(value, python_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  python_type, value,
                                                                                                  type(value)))
                param_value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": param_type, "value": param_value})
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            py_cmd = None
            result = f(*args, **kwargs)
            if cast_java:
                func_info.set_return_info(python_to_java_type(type(result)))
            else:
                func_info.set_return_info(python_to_remote_type(type(result)))
            action_id, data = generate_script_params(DEF_ACTION_RUN_SCRIPT, cloud_rpa_context.traceId, func_info)
            logger_app = cloud_rpa_context.logger
            logger_app.info("[generate_script_params],action_id={},data={}", action_id, str(data))
            py_cmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data,
                                                                                cloud_rpa_context.RPC_TIMEOUT)
            if print_return_value:
                logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, str(data), py_cmd)
            else:
                logger_app.info("method=[{}],action_id={},data={}", f.__name__, action_id, str(data))
        except BaseException as e:
            print(e)
        response: Response = json.loads(json.dumps(py_cmd["response"]), object_hook=lambda d: ParametersDTO(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        if return_func:
            return return_func(response)
        if cast_java:
            return engine_back_value_decorator(response.data.type, response.data.value)
        else:
            return remote_data_to_native(response.data)

    return wrapper


def remote_java_call_selector_decorator(f=None, tuple_fields=None, cast_java=True, cast_name=True):
    """
    By selector 对象的装饰器
    """
    if f is None:
        return partial(remote_java_call_selector_decorator, tuple_fields=tuple_fields, cast_name=cast_name,
                       cast_java=cast_java)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        if cast_name:
            func_info = RunFunctionBean(to_java_camel_case(f.__name__))
        else:
            func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
        this: BySelector = bound_args.arguments['self']
        if this.obj:
            func_info.set_class_name(this.get_class_name())
        else:
            func_info.set_class_name(this.by.get_class_name())
        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            python_type = sig.parameters[name].annotation
            params_tuple_fields = None
            if isinstance(value, tuple) and tuple_fields:
                for args_type in python_type.__args__:
                    if hasattr(args_type, "__origin__") and args_type.__origin__ == tuple:
                        params_tuple_fields = args_type.__args__
                        break
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, params_tuple_fields)):
                    if cast_java:
                        java_type = python_to_java_type(annotation_type)
                    else:
                        java_type = python_to_remote_type(annotation_type)
                    if type(field_value) != annotation_type:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{},实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  annotation_type,
                                                                                                  value,
                                                                                                  type(field_value)))
                    params_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(params_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": java_type, "value": param_value})
            else:
                if cast_java:
                    java_type = python_to_java_type(python_type)
                else:
                    java_type = python_to_remote_type(python_type)
                value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": java_type, "value": param_value})
                if type(value) != python_type:
                    raise Exception(
                        "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                              python_type, value,
                                                                                              type(value)))
        from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
        func_info.setObj(this.obj)
        result = f(*args, **kwargs)
        if cast_java:
            func_info.set_return_info(python_to_java_type(type(result)))
        else:
            func_info.set_return_info(python_to_remote_type(type(result)))
        action_id, data = generate_script_params(DEF_ACTION_CALL_METHOD, cloud_rpa_context.traceId,
                                                 func_info)
        driver_adapter = cloud_rpa_context.current_robot_driver_adapter
        logger_app = cloud_rpa_context.logger
        pyCmd = driver_adapter.call_remote(action_id, data, cloud_rpa_context.RPC_TIMEOUT)
        logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, pyCmd)
        response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))

        this.obj = response.data.value
        return this

    return wrapper


def remote_func_decorator(f=None, tuple_fields=None, return_func=None, print_return_value=True, function_alias=None):
    """
        一个装饰器函数，用于收集和处理函数的信息，并对返回值进行转换。

        参数:
            f (function, optional): 要装饰的函数。如果提供，则立即应用装饰器；否则，返回一个装饰器函数。
            tuple_fields (tuple, optional): 一个包含字段名的元组，这些字段名将用于从传入的参数中提取信息。
            return_func (function, optional): 一个函数，用于处理原始函数的返回值。
            print_return_value (bool, optional): 是否打印原始函数的返回值。默认为 True。
            function_alias (str, optional): 函数的别名，用于在日志或输出中标识该函数。
            cast_java (bool, optional): 是否将返回值转换为 Java 对象格式。默认为 True。
            cast_name (bool, optional): 是否将字段名转换为驼峰命名法。默认为 True。

        返回:
            function: 装饰后的函数。

        用法示例:
            @collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')
            def get_user(name, age):
                return {'name': name, 'age': age}

            # 或者使用带参数的装饰器
            def get_user(name, age):
                return {'name': name, 'age': age}

            get_user = collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')(get_user)
    """
    if f is None:
        return partial(remote_func_decorator, tuple_fields=tuple_fields, return_func=return_func,
                       function_alias=function_alias)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        global py_cmd
        if function_alias:
            func_info = RunFunctionBean(function_alias)
        else:
            func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        try:
            func_type_hints = get_type_hints(f)
        except Exception as e:
            # 解析失败时降级使用 inspect 获取的注解
            func_type_hints = {}

        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            # 关键优化2：优先使用 get_type_hints 的结果，降级使用 inspect 的 annotation
            if name in func_type_hints:
                python_type = func_type_hints[name]
            else:
                python_type = sig.parameters[name].annotation
            # 关键优化3：处理字符串类型的注解，转换为实际类型对象
            python_type = _resolve_annotation_type(python_type)
            if isinstance(value, tuple) and tuple_fields:
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, python_type.__args__)):
                    param_type = ''
                    param_type = python_to_remote_type(annotation_type)
                    param_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": param_type, "value": str(param_value)})
                    if not isinstance(field_value, annotation_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，，实际值{},实际类型：{}".format(f.__name__,
                                                                                                   name,
                                                                                                   annotation_type,
                                                                                                   value,
                                                                                                   type(field_value)))
            else:

                match = False
                param_type = ''
                if hasattr(python_type, "__args__"):
                    for args_type in python_type.__args__:
                        if isinstance(value, args_type):
                            param_type = python_to_remote_type(args_type)
                            match = True
                            break
                    if not match:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  python_type, value,
                                                                                                  type(value)))
                else:
                    param_type = python_to_remote_type(python_type)
                    if not isinstance(value, python_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  python_type, value,
                                                                                                  type(value)))
                param_value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": param_type, "value": param_value})
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            py_cmd = None
            result = f(*args, **kwargs)
            func_info.set_return_info(python_to_remote_type(type(result)))
            action_id, data = generate_script_params(DEF_ACTION_RUN_SCRIPT, cloud_rpa_context.traceId, func_info)
            logger_app = cloud_rpa_context.logger
            logger_app.info("[generate_script_params],action_id={},data={}", action_id, data)
            py_cmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data,
                                                                                cloud_rpa_context.RPC_TIMEOUT)
            if print_return_value:
                logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, py_cmd)
            else:
                logger_app.info("method=[{}],action_id={},data={}", f.__name__, action_id, data)
        except BaseException as e:
            print(e)
        response: Response = json.loads(json.dumps(py_cmd["response"]), object_hook=lambda d: ParametersDTO(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        if return_func:
            return return_func(response)
        return remote_data_to_native(response.data)

    return wrapper


def remote_call_selector_decorator(f=None, tuple_fields=None):
    """
    By selector 对象的装饰器
    """
    if f is None:
        return partial(remote_call_selector_decorator, tuple_fields=tuple_fields)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
        this: BySelector = bound_args.arguments['self']
        if this.remote_obj_point:
            func_info.set_class_name(this.get_class_name())
        else:
            func_info.set_class_name(this.by.get_class_name())
        try:
            func_type_hints = get_type_hints(f)
        except Exception as e:
            # 解析失败时降级使用 inspect 获取的注解
            func_type_hints = {}

        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            # 关键优化2：优先使用 get_type_hints 的结果，降级使用 inspect 的 annotation
            if name in func_type_hints:
                python_type = func_type_hints[name]
            else:
                python_type = sig.parameters[name].annotation
            # 关键优化3：处理字符串类型的注解，转换为实际类型对象
            python_type = _resolve_annotation_type(python_type)
            params_tuple_fields = None
            if isinstance(value, tuple) and tuple_fields:
                for args_type in python_type.__args__:
                    if hasattr(args_type, "__origin__") and args_type.__origin__ == tuple:
                        params_tuple_fields = args_type.__args__
                        break
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, params_tuple_fields)):

                    remote_type = python_to_remote_type(annotation_type)
                    if type(field_value) != annotation_type:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{},实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  annotation_type,
                                                                                                  value,
                                                                                                  type(field_value)))
                    params_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(params_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": remote_type, "value": param_value})
            else:
                remote_type = python_to_remote_type(python_type)
                value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": remote_type, "value": param_value})
                if type(value) != python_type:
                    raise Exception(
                        "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                              python_type, value,
                                                                                              type(value)))
        from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
        func_info.setObj(this.remote_obj_point)
        result = f(*args, **kwargs)
        func_info.set_return_info(python_to_remote_type(type(result)))
        action_id, data = generate_script_params(DEF_ACTION_CALL_METHOD, cloud_rpa_context.traceId,
                                                 func_info)
        driver_adapter = cloud_rpa_context.current_robot_driver_adapter
        logger_app = cloud_rpa_context.logger
        pyCmd = driver_adapter.call_remote(action_id, data, cloud_rpa_context.RPC_TIMEOUT)
        logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, pyCmd)
        response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        this.remote_obj_point = response.data.value
        return this

    return wrapper


def remote_window_func_decorator(f=None, tuple_fields=None, return_func=None, print_return_value=True,
                                 function_alias=None):
    """
        一个装饰器函数，用于收集和处理函数的信息，并对返回值进行转换。

        参数:
            f (function, optional): 要装饰的函数。如果提供，则立即应用装饰器；否则，返回一个装饰器函数。
            tuple_fields (tuple, optional): 一个包含字段名的元组，这些字段名将用于从传入的参数中提取信息。
            return_func (function, optional): 一个函数，用于处理原始函数的返回值。
            print_return_value (bool, optional): 是否打印原始函数的返回值。默认为 True。
            function_alias (str, optional): 函数的别名，用于在日志或输出中标识该函数。
            cast_java (bool, optional): 是否将返回值转换为 Java 对象格式。默认为 True。
            cast_name (bool, optional): 是否将字段名转换为驼峰命名法。默认为 True。

        返回:
            function: 装饰后的函数。

        用法示例:
            @collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')
            def get_user(name, age):
                return {'name': name, 'age': age}

            # 或者使用带参数的装饰器
            def get_user(name, age):
                return {'name': name, 'age': age}

            get_user = collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')(get_user)
    """
    if f is None:
        return partial(remote_window_func_decorator, tuple_fields=tuple_fields, return_func=return_func,
                       function_alias=function_alias)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        global java_type, py_cmd
        if function_alias:
            func_info = RunFunctionBean(function_alias)
        else:
            func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            python_type = sig.parameters[name].annotation
            if isinstance(value, tuple) and tuple_fields:
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, python_type.__args__)):
                    param_type = ''
                    param_type = python_to_remote_type(annotation_type)
                    param_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": param_type, "value": str(param_value)})
                    if not isinstance(field_value, annotation_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，，实际值{},实际类型：{}".format(f.__name__,
                                                                                                   name,
                                                                                                   annotation_type,
                                                                                                   value,
                                                                                                   type(field_value)))
            else:

                match = False
                param_type = ''
                if hasattr(python_type, "__args__"):
                    for args_type in python_type.__args__:
                        if isinstance(value, args_type):
                            param_type = python_to_remote_type(args_type)
                            match = True
                            break
                    if not match:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  python_type, value,
                                                                                                  type(value)))
                else:
                    param_type = python_to_remote_type(python_type)
                    if not isinstance(value, python_type):
                        if isinstance(value, RemoteEnvObject):
                            if value.remote_class_name != param_type:
                                raise Exception(
                                    "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__,
                                                                                                          name,
                                                                                                          python_type,
                                                                                                          value,
                                                                                                          type(value)))

                param_value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": param_type, "value": param_value})
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            py_cmd = None
            result = f(*args, **kwargs)
            func_info.set_return_info(python_to_remote_type(type(result)))
            action_id, data = generate_script_params(DEF_ACTION_RUN_WIN_SCRIPT, cloud_rpa_context.traceId, func_info)
            logger_app = cloud_rpa_context.logger
            logger_app.info("[generate_script_params],action_id={},data={}", action_id, data)
            py_cmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data,
                                                                                cloud_rpa_context.RPC_TIMEOUT)
            if print_return_value:
                logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, py_cmd)
            else:
                logger_app.info("method=[{}],action_id={},data={}", f.__name__, action_id, data)
        except BaseException as e:
            print(e)
        response: Response = json.loads(json.dumps(py_cmd["response"]), object_hook=lambda d: ParametersDTO(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        if return_func:
            return return_func(response)
        return remote_data_to_native(response.data)

    return wrapper


def _resolve_annotation_type(annotation):
    """
    解析注解类型，将字符串形式的类型转换为实际的类型对象

    参数:
        annotation: 原始注解（可能是类型对象、字符串、empty等）

    返回:
        解析后的实际类型对象
    """
    # 处理空注解
    if annotation is inspect.Parameter.empty:
        return annotation

    # 处理字符串类型的注解
    if isinstance(annotation, str):
        # 构建类型映射表（可根据需要扩展）
        type_mapping = {
            'int': int,
            'str': str,
            'float': float,
            'bool': bool,
            'list': list,
            'dict': dict,
            'tuple': tuple,
            'NoneType': type(None),
            'Any': object
        }
        # 移除可能的引号
        clean_anno = annotation.strip("'\"")
        # 优先从映射表获取
        if clean_anno in type_mapping:
            return type_mapping[clean_anno]
        # 尝试动态导入（处理自定义类型）
        try:
            import importlib
            if '.' in clean_anno:
                module_name, class_name = clean_anno.rsplit('.', 1)
                module = importlib.import_module(module_name)
                return getattr(module, class_name)
            else:
                # 尝试从内置类型中查找
                return __builtins__.get(clean_anno, annotation)
        except (ImportError, AttributeError):
            # 无法解析时返回原注解（或抛出异常，根据需求调整）
            return annotation

    # 处理类型对象（直接返回）
    if isinstance(annotation, type):
        return annotation

    # 处理泛型类型（如 List[int]、Union[int, str]）
    return annotation


def remote_automator_func_decorator(f=None, tuple_fields=None, return_func=None, print_return_value=True,
                                    function_alias=None):
    """
        一个装饰器函数，用于收集和处理函数的信息，并对返回值进行转换。

        参数:
            f (function, optional): 要装饰的函数。如果提供，则立即应用装饰器；否则，返回一个装饰器函数。
            tuple_fields (tuple, optional): 一个包含字段名的元组，这些字段名将用于从传入的参数中提取信息。
            return_func (function, optional): 一个函数，用于处理原始函数的返回值。
            print_return_value (bool, optional): 是否打印原始函数的返回值。默认为 True。
            function_alias (str, optional): 函数的别名，用于在日志或输出中标识该函数。
            cast_java (bool, optional): 是否将返回值转换为 Java 对象格式。默认为 True。
            cast_name (bool, optional): 是否将字段名转换为驼峰命名法。默认为 True。

        返回:
            function: 装饰后的函数。

        用法示例:
            @collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')
            def get_user(name, age):
                return {'name': name, 'age': age}

            # 或者使用带参数的装饰器
            def get_user(name, age):
                return {'name': name, 'age': age}

            get_user = collect_info_decorator(tuple_fields=('name', 'age'), function_alias='get_user_info')(get_user)
    """
    if f is None:
        return partial(remote_automator_func_decorator, tuple_fields=tuple_fields, return_func=return_func,
                       function_alias=function_alias)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        global java_type, py_cmd
        if function_alias:
            func_info = RunFunctionBean(function_alias)
        else:
            func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        try:
            func_type_hints = get_type_hints(f)
        except Exception as e:
            # 解析失败时降级使用 inspect 获取的注解
            func_type_hints = {}

        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            # 关键优化2：优先使用 get_type_hints 的结果，降级使用 inspect 的 annotation
            if name in func_type_hints:
                python_type = func_type_hints[name]
            else:
                python_type = sig.parameters[name].annotation

            # 关键优化3：处理字符串类型的注解，转换为实际类型对象
            python_type = _resolve_annotation_type(python_type)
            if isinstance(value, tuple) and tuple_fields:
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, python_type.__args__)):
                    param_type = ''
                    param_type = python_to_remote_type(annotation_type)
                    param_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": param_type, "value": str(param_value)})
                    if not isinstance(field_value, annotation_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，，实际值{},实际类型：{}".format(f.__name__,
                                                                                                   name,
                                                                                                   annotation_type,
                                                                                                   value,
                                                                                                   type(field_value)))
            else:

                match = False
                param_type = ''
                if hasattr(python_type, "__args__"):
                    for args_type in python_type.__args__:
                        if isinstance(value, args_type):
                            param_type = python_to_remote_type(args_type)
                            match = True
                            break
                    if not match:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  python_type, value,
                                                                                                  type(value)))
                else:
                    param_type = python_to_remote_type(python_type)
                    if not isinstance(value, python_type):
                        if isinstance(value, RemoteEnvObject):
                            if value.remote_class_name != param_type:
                                raise Exception(
                                    "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__,
                                                                                                          name,
                                                                                                          python_type,
                                                                                                          value,
                                                                                                          type(value)))

                param_value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": param_type, "value": param_value})
        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            py_cmd = None
            result = f(*args, **kwargs)
            func_info.set_return_info(python_to_remote_type(type(result)))
            action_id, data = generate_script_params(DEF_ACTION_RUN_AUTO_SCRIPT, cloud_rpa_context.traceId, func_info)
            logger_app = cloud_rpa_context.logger
            logger_app.info("[generate_script_params],action_id={},data={}", action_id, data)
            py_cmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data,
                                                                                cloud_rpa_context.RPC_TIMEOUT)
            if print_return_value:
                logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, py_cmd)
            else:
                logger_app.info("method=[{}],action_id={},data={}", f.__name__, action_id, data)
        except BaseException as e:
            print(e)
        response: Response = json.loads(json.dumps(py_cmd["response"]), object_hook=lambda d: ParametersDTO(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        if return_func:
            return return_func(response)
        return remote_data_to_native(response.data)

    return wrapper


def remote_automator_call_selector_decorator(f=None, tuple_fields=None):
    """
    By selector 对象的装饰器
    """
    if f is None:
        return partial(remote_automator_call_selector_decorator, tuple_fields=tuple_fields)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
        this: BySelector = bound_args.arguments['self']
        try:
            func_type_hints = get_type_hints(f)
        except Exception as e:
            # 解析失败时降级使用 inspect 获取的注解
            func_type_hints = {}
        if this.remote_obj_point:
            func_info.set_class_name(this.get_class_name())
        else:
            func_info.set_class_name(this.by.get_class_name())
        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            # 关键优化2：优先使用 get_type_hints 的结果，降级使用 inspect 的 annotation
            if name in func_type_hints:
                python_type = func_type_hints[name]
            else:
                python_type = sig.parameters[name].annotation

            # 关键优化3：处理字符串类型的注解，转换为实际类型对象
            python_type = _resolve_annotation_type(python_type)
            params_tuple_fields = None
            if isinstance(value, tuple) and tuple_fields:
                for args_type in python_type.__args__:
                    if hasattr(args_type, "__origin__") and args_type.__origin__ == tuple:
                        params_tuple_fields = args_type.__args__
                        break
                for index, (field_name, field_value, annotation_type) in enumerate(
                        zip(tuple_fields, value, params_tuple_fields)):

                    remote_type = python_to_remote_type(annotation_type)
                    if type(field_value) != annotation_type:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{},实际值{},实际类型：{}".format(f.__name__, name,
                                                                                                  annotation_type,
                                                                                                  value,
                                                                                                  type(field_value)))
                    params_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(params_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": remote_type, "value": param_value})
            else:
                remote_type = python_to_remote_type(python_type)
                value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": remote_type, "value": param_value})
                if type(value) != python_type:
                    raise Exception(
                        "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(f.__name__, name,
                                                                                              python_type, value,
                                                                                              type(value)))
        from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
        func_info.setObj(this.remote_obj_point)
        result = f(*args, **kwargs)
        func_info.set_return_info(python_to_remote_type(type(result)))
        action_id, data = generate_script_params(DEF_ACTION_CALL_AUTO_METHOD, cloud_rpa_context.traceId,
                                                 func_info)
        driver_adapter = cloud_rpa_context.current_robot_driver_adapter
        logger_app = cloud_rpa_context.logger
        pyCmd = driver_adapter.call_remote(action_id, data, cloud_rpa_context.RPC_TIMEOUT)
        logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, pyCmd)
        response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        this.remote_obj_point = response.data.value
        return this

    return wrapper


def remote_appium_func_decorator(f=None, tuple_fields=None, return_func=None, print_return_value=True,
                                 function_alias=None):
    """
    Appium 版函数装饰器（与 remote_automator_func_decorator 同语义）。

    设计目标：
    - 走与 Automator 一致的远端调用通道（runAutoScript），但在桥接层区分为 Appium 逻辑使用；
    - 便于 EngineBridge/engine_appium_bridge 在不改动上层 API 形态的前提下切换实现。
    """
    if f is None:
        return partial(remote_appium_func_decorator, tuple_fields=tuple_fields, return_func=return_func,
                       function_alias=function_alias)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        global java_type, py_cmd
        if function_alias:
            func_info = RunFunctionBean(function_alias)
        else:
            func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        try:
            func_type_hints = get_type_hints(f)
        except Exception:
            func_type_hints = {}

        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            if name in func_type_hints:
                python_type = func_type_hints[name]
            else:
                python_type = sig.parameters[name].annotation

            python_type = _resolve_annotation_type(python_type)
            if isinstance(value, tuple) and tuple_fields:
                for field_name, field_value, annotation_type in zip(tuple_fields, value, python_type.__args__):
                    param_type = python_to_remote_type(annotation_type)
                    param_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": param_type, "value": str(param_value)})
                    if not isinstance(field_value, annotation_type):
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，，实际值{},实际类型：{}".format(
                                f.__name__, name, annotation_type, value, type(field_value)))
            else:
                match = False
                if hasattr(python_type, "__args__"):
                    for args_type in python_type.__args__:
                        if isinstance(value, args_type):
                            param_type = python_to_remote_type(args_type)
                            match = True
                            break
                    if not match:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(
                                f.__name__, name, python_type, value, type(value)))
                else:
                    param_type = python_to_remote_type(python_type)
                    if not isinstance(value, python_type):
                        if isinstance(value, RemoteEnvObject):
                            if value.remote_class_name != param_type:
                                raise Exception(
                                    "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(
                                        f.__name__, name, python_type, value, type(value)))

                param_value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(param_value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": param_type, "value": param_value})

        try:
            from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
            py_cmd = None
            result = f(*args, **kwargs)
            func_info.set_return_info(python_to_remote_type(type(result)))
            action_id, data = generate_script_params(DEF_ACTION_RUN_APPIUM_SCRIPT, cloud_rpa_context.traceId, func_info)
            logger_app = cloud_rpa_context.logger
            logger_app.info("[generate_script_params],action_id={},data={}", action_id, data)
            py_cmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(
                action_id, data, cloud_rpa_context.RPC_TIMEOUT)
            if print_return_value:
                logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, py_cmd)
            else:
                logger_app.info("method=[{}],action_id={},data={}", f.__name__, action_id, data)
        except BaseException as e:
            print(e)

        response: Response = json.loads(json.dumps(py_cmd["response"]), object_hook=lambda d: ParametersDTO(**d))
        if response.code != 0:
            raise Exception(
                "函数:{},执行失败，失败原因：{}".format(f.__name__, f"{response.message}{response.data}"))
        if return_func:
            return return_func(response)
        return remote_data_to_native(response.data)

    return wrapper


def remote_appium_call_selector_decorator(f=None, tuple_fields=None):
    """
    Appium 版 BySelector 对象装饰器（与 remote_automator_call_selector_decorator 同语义）。

    说明：
    - selector 的远端调用仍走 callAutoMethod（与 automator 保持一致），便于复用现有路由与序列化；
    - EngineBridge/engine_appium_bridge 会统一使用该装饰器，避免误走 webdriver 的 callMethod 通道。
    """
    if f is None:
        return partial(remote_appium_call_selector_decorator, tuple_fields=tuple_fields)

    @wraps(f)
    def wrapper(*args, **kwargs):
        from engine_core import Response

        func_info = RunFunctionBean(f.__name__)
        sig = inspect.signature(f)
        bound_args = sig.bind(*args, **kwargs)
        bound_args.apply_defaults()
        from engine_bridge.cloud_bridge.engine_api.by_selector import BySelector
        this: BySelector = bound_args.arguments['self']
        try:
            func_type_hints = get_type_hints(f)
        except Exception:
            func_type_hints = {}

        if this.remote_obj_point:
            func_info.set_class_name(this.get_class_name())
        else:
            func_info.set_class_name(this.by.get_class_name())

        for name, value in bound_args.arguments.items():
            if name == "self":
                continue
            if name in func_type_hints:
                python_type = func_type_hints[name]
            else:
                python_type = sig.parameters[name].annotation

            python_type = _resolve_annotation_type(python_type)
            params_tuple_fields = None
            if isinstance(value, tuple) and tuple_fields:
                for args_type in python_type.__args__:
                    if hasattr(args_type, "__origin__") and args_type.__origin__ == tuple:
                        params_tuple_fields = args_type.__args__
                        break
                for field_name, field_value, annotation_type in zip(tuple_fields, value, params_tuple_fields):
                    remote_type = python_to_remote_type(annotation_type)
                    if type(field_value) != annotation_type:
                        raise Exception(
                            "函数:{},参数类型错误，参数{} 期望类型：{},实际值{},实际类型：{}".format(
                                f.__name__, name, annotation_type, value, type(field_value)))
                    params_value = native_data_to_remote(field_value).value
                    param_value = json.loads(json.dumps(params_value, cls=CustomJSONEncoder))
                    func_info.add_parameter({"name": field_name, "type": remote_type, "value": param_value})
            else:
                remote_type = python_to_remote_type(python_type)
                value = native_data_to_remote(value).value
                param_value = json.loads(json.dumps(value, cls=CustomJSONEncoder))
                func_info.add_parameter({"name": name, "type": remote_type, "value": param_value})
                if type(value) != python_type:
                    raise Exception(
                        "函数:{},参数类型错误，参数{} 期望类型：{}，实际值{},实际类型：{}".format(
                            f.__name__, name, python_type, value, type(value)))

        from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
        func_info.setObj(this.remote_obj_point)
        result = f(*args, **kwargs)
        func_info.set_return_info(python_to_remote_type(type(result)))
        action_id, data = generate_script_params(DEF_ACTION_CALL_APPIUM_METHOD, cloud_rpa_context.traceId, func_info)
        driver_adapter = cloud_rpa_context.current_robot_driver_adapter
        logger_app = cloud_rpa_context.logger
        pyCmd = driver_adapter.call_remote(action_id, data, cloud_rpa_context.RPC_TIMEOUT)
        logger_app.info("method=[{}],action_id={},data={},pyCmd={}", f.__name__, action_id, data, pyCmd)
        response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
        if response.code != 0:
            raise Exception("函数:{},执行失败，失败原因：{}".format(f.__name__, response.message))
        this.remote_obj_point = response.data.value
        return this

    return wrapper


def get_payload():
    """
    获取payload
    """
    from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
    return cloud_rpa_context.get_payload()


def finish_script(data: str) -> str:
    """
    结束
    """
    from engine_core.engine_route.cloud_rpa_run_context import cloud_rpa_context
    from engine_core import Response
    action_id, data = generate_script_params("finishScript", cloud_rpa_context.traceId, data)
    cloud_rpa_context.logger.info("[generate_script_params],action_id={},data={}", action_id, data)
    pyCmd = cloud_rpa_context.current_robot_driver_adapter.call_remote(action_id, data, cloud_rpa_context.RPC_TIMEOUT)
    cloud_rpa_context.logger.info("[call_remote_res],action_id={},pyCmd={}", action_id, pyCmd)
    response: Response = json.loads(json.dumps(pyCmd["response"]), object_hook=lambda d: SimpleNamespace(**d))
    if response.code != 0:
        raise Exception("函数:{},执行失败，失败原因：{}".format("finish_script", response.message))
    return remote_data_to_native(response.data)


if __name__ == '__main__':
    point_array = [(300, 200), (300, 400), (500, 600)]  # 拖动路径

    print(native_data_to_remote(point_array).to_json())

    point_array = ("1", "2", "3")

    print(native_data_to_remote(point_array).to_dict().get('value'))

    abcd = '1234'
    print(native_data_to_remote(abcd).to_dict().get('value'))
